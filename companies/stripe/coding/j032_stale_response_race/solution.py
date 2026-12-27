"""Stale response race: a Python model of a React data component.

React rules that the model keeps:
- one selection of a new id is one run of the effect
- the cleanup of the old run happens before the new run starts
- selecting the same id again does not run the effect
"""
from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any

DEFAULT_ERROR = "Unable to load resource"


@dataclass(frozen=True)
class Response:
    """One HTTP response whose JSON body is already parsed."""

    status: int
    body: Any = None

    def __post_init__(self) -> None:
        if isinstance(self.status, bool) or not isinstance(self.status, int):
            raise ValueError("status must be an integer")
        if not 100 <= self.status <= 599:
            raise ValueError("status must be from 100 to 599")


OnResponse = Callable[[Response], None]
OnError = Callable[[str], None]
# send(resource_id, on_response, on_error) starts a request. It returns a
# function that cancels the request, or None when there is no way to cancel.
Send = Callable[[str, OnResponse, OnError], Callable[[], None] | None]


def _check_id(resource_id: str) -> None:
    if not isinstance(resource_id, str) or not resource_id:
        raise ValueError("resource id must be a non-empty string")


def _is_success(response: Response) -> bool:
    return 200 <= response.status <= 299


def _render(loading: bool, error: str | None, data: Any) -> str:
    if loading:
        return "Loading..."
    if error is not None:
        return f"Error: {error}"
    # Compare with None. An empty list or 0 is a real JSON body.
    if data is None:
        return "No data"
    return json.dumps(data, indent=2, ensure_ascii=False)


def _is_js_falsy(value: Any) -> bool:
    """JavaScript treats [] and {} as truthy, but null, false, 0 and "" as falsy."""
    return value is None or (isinstance(value, (bool, int, float, str)) and not value)


class OriginalPanel:
    """Warm-up: The component as shipped, with its bugs kept."""

    def __init__(self, send: Send) -> None:
        self._send = send
        self._id: str | None = None
        self._mounted = True
        self.loading = False
        self.data: Any = None
        self.error: str | None = None

    def select(self, resource_id: str) -> None:
        _check_id(resource_id)
        if not self._mounted:
            raise RuntimeError("the panel is unmounted")
        if resource_id == self._id:
            return
        self._id = resource_id
        self.loading = True

        def on_response(response: Response) -> None:
            # Bug: nothing asks whether this request still matters, and the
            # status is never checked.
            self.data = response.body
            self.loading = False

        def on_error(message: str) -> None:
            # Bug: the rejection is not handled, so loading stays on.
            return None

        self._send(resource_id, on_response, on_error)

    def unmount(self) -> None:
        self._mounted = False

    def render(self) -> str:
        if not self._mounted:
            return ""
        shown = None if _is_js_falsy(self.data) else self.data
        return _render(self.loading, self.error, shown)


class _Run:
    """One run of the effect. It plays the part of one AbortController."""

    def __init__(self) -> None:
        self.live = True
        self.cancel: Callable[[], None] | None = None


class ResourcePanel:
    """Base problem: The repaired component."""

    def __init__(self, send: Send) -> None:
        self._send = send
        self._id: str | None = None
        self._mounted = True
        self._run: _Run | None = None
        self.loading = False
        self.data: Any = None
        self.error: str | None = None

    def select(self, resource_id: str) -> None:
        _check_id(resource_id)
        if not self._mounted:
            raise RuntimeError("the panel is unmounted")
        if resource_id == self._id:
            return
        self._cleanup()
        self._id = resource_id
        run = self._run = _Run()
        self.loading, self.data, self.error = True, None, None

        # Both callbacks close over this run, never over "the latest run".
        def on_response(response: Response) -> None:
            if _is_success(response):
                self._finish(run, response.body, None)
            else:
                self._finish(run, None, f"HTTP {response.status}")

        def on_error(message: str) -> None:
            self._finish(run, None, message or DEFAULT_ERROR)

        run.cancel = self._send(resource_id, on_response, on_error)

    def unmount(self) -> None:
        self._mounted = False
        self._cleanup()

    def render(self) -> str:
        if not self._mounted:
            return ""
        return _render(self.loading, self.error, self.data)

    def _finish(self, run: _Run, data: Any, error: str | None) -> None:
        """The only place where a completion may write state."""
        if not run.live:
            return
        run.live = False
        self.loading, self.data, self.error = False, data, error

    def _cleanup(self) -> None:
        run, self._run = self._run, None
        if run is None or not run.live:
            return
        # Close the run first, because cancel() may call on_error at once.
        run.live = False
        if run.cancel is not None:
            run.cancel()


class UncancellablePanel:
    """Variant 1: The transport offers no way to cancel a request."""

    def __init__(self, send: Send) -> None:
        self._send = send
        self._id: str | None = None
        self._mounted = True
        self._sequence = 0  # the number of the only request that may write
        self.loading = False
        self.data: Any = None
        self.error: str | None = None

    def select(self, resource_id: str) -> None:
        _check_id(resource_id)
        if not self._mounted:
            raise RuntimeError("the panel is unmounted")
        if resource_id == self._id:
            return
        self._id = resource_id
        self._sequence += 1
        mine = self._sequence
        self.loading, self.data, self.error = True, None, None

        def finish(data: Any, error: str | None) -> None:
            if mine != self._sequence:
                return
            self._sequence += 1  # a second completion is now stale too
            self.loading, self.data, self.error = False, data, error

        def on_response(response: Response) -> None:
            if _is_success(response):
                finish(response.body, None)
            else:
                finish(None, f"HTTP {response.status}")

        self._send(resource_id, on_response,
                   lambda message: finish(None, message or DEFAULT_ERROR))

    def unmount(self) -> None:
        self._mounted = False
        self._sequence += 1

    def render(self) -> str:
        if not self._mounted:
            return ""
        return _render(self.loading, self.error, self.data)


def replay(events: Sequence[tuple], panel_class: type = ResourcePanel) -> list[str]:
    """Return the rendered text after each event of a scripted timeline."""
    callbacks: list[tuple[OnResponse, OnError]] = []
    settled: set[int] = set()

    def send(resource_id: str, on_response: OnResponse, on_error: OnError):
        callbacks.append((on_response, on_error))
        # Cancelling does nothing here, so a cancelled request still delivers
        # its scripted result. That is the hardest case for the panel.
        return lambda: None

    def claim(number: Any) -> tuple[OnResponse, OnError]:
        if isinstance(number, bool) or not isinstance(number, int):
            raise ValueError("a request number must be an integer")
        if not 1 <= number <= len(callbacks):
            raise ValueError(f"request {number} was not sent")
        if number in settled:
            raise ValueError(f"request {number} already finished")
        settled.add(number)
        return callbacks[number - 1]

    panel = panel_class(send)
    mounted = True
    clock = 0
    frames: list[str] = []
    for event in events:
        if len(event) < 2:
            raise ValueError("an event needs a kind and a time")
        kind, now, *rest = event
        if isinstance(now, bool) or not isinstance(now, int) or now < clock:
            raise ValueError("times must be integers from 0 that never decrease")
        clock = now
        if kind == "select" and len(rest) == 1:
            if not mounted:
                raise ValueError("a select event cannot follow unmount")
            panel.select(rest[0])
        elif kind == "respond" and len(rest) == 3:
            number, status, body = rest
            response = Response(status, body)
            claim(number)[0](response)
        elif kind == "fail" and len(rest) == 2:
            number, message = rest
            claim(number)[1](message)
        elif kind == "unmount" and not rest:
            mounted = False
            panel.unmount()
        else:
            raise ValueError(f"unknown or malformed event: {event!r}")
        frames.append(panel.render())
    return frames


class Superseded(Exception):
    """A newer call replaced this one."""


def latest_only(function: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Variant 2: Wrap an async SDK call so that only the newest call gets an answer."""
    current: asyncio.Future | None = None

    async def call(*args: Any, **kwargs: Any) -> Any:
        nonlocal current
        caller = asyncio.current_task()
        earlier_cancels = caller.cancelling()
        previous = current
        task = current = asyncio.ensure_future(function(*args, **kwargs))
        if previous is not None and not previous.done():
            previous.cancel()
        result, error = None, None
        try:
            result = await task
        except (Exception, asyncio.CancelledError) as raised:
            error = raised
        # The caller itself may have been cancelled during this call, for
        # example by a timeout. That must stay a cancellation, even when the
        # function ignored it. Cancels from before this call do not count.
        if caller.cancelling() > earlier_cancels:
            raise asyncio.CancelledError from error
        # An old call has no answer, whether its function returned or raised.
        if task is not current:
            raise Superseded from None
        if error is not None:
            raise error
        return result

    return call


if __name__ == "__main__":
    timeline = [
        ("select", 0, "A"),
        ("select", 10, "B"),
        ("respond", 50, 2, 200, {"id": "B"}),
        ("respond", 100, 1, 200, {"id": "A"}),
    ]
    print("original:", replay(timeline, OriginalPanel)[-1])
    print("repaired:", replay(timeline)[-1])
