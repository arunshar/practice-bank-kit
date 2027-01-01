"""Debounce: base problem, options and practice variants."""
from __future__ import annotations

import math
from concurrent.futures import Future
from typing import Any, Callable, Protocol


class Timers(Protocol):
    """The timer service that the caller supplies. All times are in milliseconds."""

    def set_timeout(self, callback: Callable[[], None], delay: float) -> Any:
        """Run `callback()` once after `delay` and return a handle that is never None."""
        ...

    def clear_timeout(self, handle: Any) -> None:
        """Stop the callback behind `handle`. Do nothing if it already ran or `handle` is None."""
        ...


def _check_duration(name: str, value: float) -> None:
    # bool is a subclass of int, and NaN passes a plain "value < 0" test.
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    # Only a float can be infinite, and isfinite overflows on a huge integer.
    is_infinite = isinstance(value, float) and not math.isfinite(value)
    if not is_number or is_infinite or value < 0:
        raise ValueError(f"{name} must be a finite number of at least 0, got {value!r}")


class Debounced:
    """A callable wrapper around `fn`. Create it with `debounce`."""

    def __init__(self, fn: Callable[..., Any], wait: float, timers: Timers,
                 leading: bool, trailing: bool, max_wait: float | None) -> None:
        self._fn = fn
        self._wait = wait
        self._timers = timers
        self._leading = leading
        self._trailing = trailing
        self._max_wait = max_wait
        # The quiet timer is set exactly while a burst is open.
        self._quiet_timer: Any = None
        # The limit timer is set only while a call is held and max_wait is in use.
        self._limit_timer: Any = None
        # The newest call that has not run yet, as (args, kwargs).
        self._held: tuple[tuple[Any, ...], dict[str, Any]] | None = None

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        """Register one call of `fn` with these arguments. Return None."""
        starts_burst = self._quiet_timer is None
        if not starts_burst:
            self._timers.clear_timeout(self._quiet_timer)
        self._quiet_timer = self._timers.set_timeout(self._on_quiet, self._wait)

        if starts_burst and self._leading:
            # The burst is already open here, so fn may safely call this wrapper.
            self._fn(*args, **kwargs)
        elif self._trailing:
            self._held = (args, kwargs)
            if self._max_wait is not None and self._limit_timer is None:
                self._limit_timer = self._timers.set_timeout(self._on_limit, self._max_wait)

    def cancel(self) -> None:
        """Drop the held call, if any, and end the burst. Do nothing when idle."""
        self._held = None
        self._stop_limit_timer()
        if self._quiet_timer is not None:
            self._timers.clear_timeout(self._quiet_timer)
            self._quiet_timer = None

    def flush(self) -> bool:
        """Run the held call now, end the burst and return True.

        Return False and change nothing when no call is held.
        """
        if self._held is None:
            return False
        held = self._held
        self.cancel()
        self._run(held)
        return True

    def pending(self) -> bool:
        """Return True exactly when a call is held and has not run yet."""
        return self._held is not None

    def _on_quiet(self) -> None:
        # Clear every field before fn runs. fn may raise or call this wrapper again.
        held = self._held
        self._quiet_timer = None
        self._held = None
        self._stop_limit_timer()
        if held is not None:
            self._run(held)

    def _on_limit(self) -> None:
        # The burst stays open, because the calls have not paused yet.
        held = self._held
        self._limit_timer = None
        self._held = None
        if held is not None:
            self._run(held)

    def _stop_limit_timer(self) -> None:
        if self._limit_timer is not None:
            self._timers.clear_timeout(self._limit_timer)
            self._limit_timer = None

    def _run(self, call: tuple[tuple[Any, ...], dict[str, Any]]) -> None:
        args, kwargs = call
        self._fn(*args, **kwargs)


def debounce(fn: Callable[..., Any], wait: float, timers: Timers, *,
             leading: bool = False, trailing: bool = True,
             max_wait: float | None = None) -> Callable[..., None]:
    """Return a debounced version of `fn` that uses `timers` for every wait.

    A burst is a run of calls in which each gap is shorter than `wait`.
    `leading` runs the first call of a burst at once. `trailing` runs the newest
    call that has not run yet, `wait` after the last call of the burst. With
    `max_wait`, no call is held back longer than `max_wait` after the oldest
    call that is still waiting, and the newest one runs at that limit.

    Raise TypeError if `fn` is not callable. Raise ValueError if `wait` or
    `max_wait` is negative or not finite, if both `leading` and `trailing` are
    False, or if `max_wait` is below `wait` or is given without `trailing`.
    """
    if not callable(fn):
        raise TypeError("fn must be callable")
    _check_duration("wait", wait)
    if not leading and not trailing:
        raise ValueError("at least one of leading and trailing must be True")
    if max_wait is not None:
        _check_duration("max_wait", max_wait)
        if max_wait < wait:
            raise ValueError("max_wait must be at least wait")
        if not trailing:
            raise ValueError("max_wait needs trailing=True")
    return Debounced(fn, wait, timers, leading, trailing, max_wait)


class CallDropped(Exception):
    """The result of a call that was replaced or canceled and will not run."""


def _new_future() -> Future[Any]:
    future: Future[Any] = Future()
    # A running future cannot be canceled from outside, so it is safe to settle later.
    future.set_running_or_notify_cancel()
    return future


class DebouncedResult:
    """A callable wrapper that returns futures. Create it with `debounce_result`."""

    def __init__(self, fn: Callable[..., Any], wait: float, timers: Timers,
                 replaced: str) -> None:
        self._fn = fn
        self._wait = wait
        self._timers = timers
        self._replaced = replaced
        self._timer: Any = None
        # The newest call, as (args, kwargs, future). It is set while the timer is.
        self._held: tuple[tuple[Any, ...], dict[str, Any], Future[Any]] | None = None

    def __call__(self, *args: Any, **kwargs: Any) -> Future[Any]:
        """Register one call and return the future of its result."""
        old = self._held
        if self._timer is not None:
            self._timers.clear_timeout(self._timer)
        share = old is not None and self._replaced == "later"
        future = old[2] if share else _new_future()
        self._held = (args, kwargs, future)
        self._timer = self._timers.set_timeout(self._on_quiet, self._wait)
        # Settle the old future last, because its callbacks may call this wrapper.
        if old is not None and self._replaced == "reject":
            old[2].set_exception(CallDropped("a newer call replaced this one"))
        return future

    def cancel(self) -> None:
        """Drop the waiting call. Do nothing when no call is waiting."""
        old = self._take()
        if old is not None and self._replaced != "pending":
            old[2].set_exception(CallDropped("the call was canceled"))

    def _take(self) -> tuple[tuple[Any, ...], dict[str, Any], Future[Any]] | None:
        held = self._held
        if self._timer is not None:
            self._timers.clear_timeout(self._timer)
        self._timer = None
        self._held = None
        return held

    def _on_quiet(self) -> None:
        self._timer = None  # This timer has fired, so there is nothing to clear.
        held = self._take()
        if held is None:
            return
        args, kwargs, future = held
        try:
            result = self._fn(*args, **kwargs)
        except Exception as error:
            future.set_exception(error)
        else:
            future.set_result(result)


def debounce_result(fn: Callable[..., Any], wait: float, timers: Timers, *,
                    replaced: str = "later") -> Callable[..., Future[Any]]:
    """Return a debounced `fn` whose calls return futures of the result.

    `fn` runs once per burst, `wait` after the last call, with the arguments of
    that call. Its future receives the return value or the exception of `fn`.
    `replaced` says what happens to an earlier call of the same burst.

    - "later": it receives the same result as the last call of the burst.
    - "reject": it fails with CallDropped as soon as a newer call arrives.
    - "pending": its future never completes.

    `cancel()` on the returned wrapper drops the waiting call. The waiting
    future then fails with CallDropped, except in "pending" mode.

    Raise TypeError if `fn` is not callable. Raise ValueError if `wait` is
    negative or not finite, or if `replaced` is not one of the three names.
    """
    if not callable(fn):
        raise TypeError("fn must be callable")
    _check_duration("wait", wait)
    if replaced not in ("later", "reject", "pending"):
        raise ValueError("replaced must be 'later', 'reject' or 'pending'")
    return DebouncedResult(fn, wait, timers, replaced)
