"""s086: a SingleFlight component in front of an LLM service.

SingleFlight          equal keys share one running call (threads)
BurstFrontDoor        equal requests share one slot, and different requests travel in batches
CachingSingleFlight   variant: a good answer is also kept for a short time
AsyncSingleFlight     variant: the same sharing rule for asyncio
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections import OrderedDict
from typing import Any, Awaitable, Callable, Hashable, Sequence


def _check_seconds(name: str, seconds: float) -> None:
    """Reject non-numbers and negative, NaN, infinite and huge values."""
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        raise ValueError(f"{name} must be a number of seconds")
    # NaN fails every comparison, so it is rejected here too.
    if not 0 <= seconds <= threading.TIMEOUT_MAX:
        raise ValueError(f"{name} must be a number of seconds from 0 up")


def _check_count(name: str, count: int) -> None:
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


class _Call:
    """One upstream call (or one slot of a batch) and everybody who waits for it."""

    def __init__(self, request: Any = None) -> None:
        self.request = request
        self.owner = threading.get_ident()
        self.created = time.monotonic()
        self.waiters = 0
        self.done = threading.Event()
        # value and error are written before done is set and only read after it.
        self.value: Any = None
        self.error: BaseException | None = None

    def outcome(self) -> Any:
        if self.error is None:
            return self.value
        if isinstance(self.error, Exception):
            raise self.error
        # KeyboardInterrupt and SystemExit belong to one thread, so do not copy them.
        raise RuntimeError("the shared call was stopped before it finished") from self.error


class SingleFlight:
    """Runs at most one function per key at a time and shares its outcome."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._calls: dict[Hashable, _Call] = {}

    def do(self, key: Hashable, fn: Callable[[], Any], timeout: float | None = None) -> Any:
        """Return the result of fn(), or of the call with an equal key that is already running.

        An exception of the running call is raised in every caller that shares it.
        timeout limits how long a caller waits for somebody else's call, in seconds.
        It raises TimeoutError. It does not limit a caller that runs its own fn.
        A nested call with the same key in the same thread raises RuntimeError.
        """
        if timeout is not None:
            _check_seconds("timeout", timeout)
        with self._lock:  # look up and insert must be one step
            call = self._calls.get(key)
            leading = call is None
            if leading:
                call = self._calls[key] = _Call()
            elif call.owner == threading.get_ident():
                raise RuntimeError("fn asked for its own key, so it would wait for itself")
            else:
                call.waiters += 1

        if leading:
            return self._lead(key, call, fn)
        try:
            if not call.done.wait(timeout):
                raise TimeoutError("the shared call did not finish in time")
        finally:
            with self._lock:
                call.waiters -= 1
        return call.outcome()

    def _lead(self, key: Hashable, call: _Call, fn: Callable[[], Any]) -> Any:
        try:
            call.value = fn()  # the lock is NOT held here
            return call.value
        except BaseException as error:
            call.error = error
            raise
        finally:
            # Remove first and wake second, so a caller that arrives after anybody
            # got the answer starts a new call.
            with self._lock:
                if self._calls.get(key) is call:  # forget() may have made room for a newer call
                    del self._calls[key]
            call.done.set()

    def forget(self, key: Hashable) -> None:
        """Make the next do(key, ...) start its own call, even if one is still running.

        Callers that already share the running call still get its outcome.
        """
        with self._lock:
            self._calls.pop(key, None)

    def waiters(self, key: Hashable) -> int:
        """Return how many callers wait for the call that new callers with this key would share."""
        with self._lock:
            call = self._calls.get(key)
            return 0 if call is None else call.waiters


class BurstFrontDoor:
    """Answers single requests through an upstream function that takes a list of requests.

    batch_fn gets a list of 1 to max_batch different requests. It must return a list or
    tuple with one answer per request, in the same order. An answer that is an Exception
    object fails only its own request.
    A request is sent when max_batch requests are waiting, or when the oldest one has
    waited for max_wait seconds. At most max_parallel upstream calls run at the same time.
    key_of(request) returns the hashable value that decides whether two requests are equal.
    Without it, the request itself is that value.
    """

    def __init__(
        self,
        batch_fn: Callable[[list[Any]], Sequence[Any]],
        max_batch: int,
        max_wait: float,
        max_parallel: int = 1,
        key_of: Callable[[Any], Hashable] | None = None,
    ) -> None:
        _check_count("max_batch", max_batch)
        _check_count("max_parallel", max_parallel)
        _check_seconds("max_wait", max_wait)
        self._batch_fn = batch_fn
        self._max_batch = max_batch
        self._max_wait = max_wait
        self._key_of = key_of
        self._changed = threading.Condition()
        self._calls: dict[Hashable, _Call] = {}  # queued or running
        self._queue: OrderedDict[Hashable, _Call] = OrderedDict()  # queued only, oldest first
        self._closed = False
        self._workers = [
            threading.Thread(target=self._work, name=f"front-door-{i}", daemon=True)
            for i in range(max_parallel)
        ]
        for worker in self._workers:
            worker.start()

    def ask(self, request: Any, timeout: float | None = None) -> Any:
        """Return the upstream answer for request.

        Callers whose requests are equal share one upstream slot while it is unanswered.
        Raises the upstream error, or TimeoutError after timeout seconds.
        A request that has not been sent and that no caller waits for any more is never sent.
        Raises RuntimeError after close().
        """
        if timeout is not None:
            _check_seconds("timeout", timeout)
        key = request if self._key_of is None else self._key_of(request)
        with self._changed:
            if self._closed:
                raise RuntimeError("the front door is closed")
            call = self._calls.get(key)
            if call is None:
                call = _Call(request)
                self._calls[key] = self._queue[key] = call
                self._changed.notify_all()
            call.waiters += 1

        try:
            if not call.done.wait(timeout):
                raise TimeoutError("no answer in time")
        finally:
            with self._changed:
                call.waiters -= 1
                if call.waiters == 0 and self._queue.get(key) is call:
                    del self._queue[key]  # nobody wants it, so do not pay for it
                    del self._calls[key]
        return call.outcome()

    def pending(self) -> int:
        """Return how many different requests have not been sent yet."""
        with self._changed:
            return len(self._queue)

    def waiters(self, request: Any) -> int:
        """Return how many callers wait for the answer to this request."""
        key = request if self._key_of is None else self._key_of(request)
        with self._changed:
            call = self._calls.get(key)
            return 0 if call is None else call.waiters

    def close(self) -> None:
        """Refuse new requests, send the waiting ones at once, and return when all are answered."""
        with self._changed:
            self._closed = True
            self._changed.notify_all()
        for worker in self._workers:
            worker.join()

    def __enter__(self) -> "BurstFrontDoor":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _next_batch(self) -> list[tuple[Hashable, _Call]]:
        """Block until a batch is due. An empty list means that the door is closed and drained."""
        with self._changed:
            while True:
                if self._queue:
                    oldest = next(iter(self._queue.values()))
                    left = oldest.created + self._max_wait - time.monotonic()
                    if self._closed or left <= 0 or len(self._queue) >= self._max_batch:
                        size = min(self._max_batch, len(self._queue))
                        return [self._queue.popitem(last=False) for _ in range(size)]
                    self._changed.wait(left)
                elif self._closed:
                    return []
                else:
                    self._changed.wait()

    def _work(self) -> None:
        while batch := self._next_batch():
            try:
                answers = self._batch_fn([call.request for _, call in batch])
                if not isinstance(answers, (list, tuple)):
                    raise TypeError("batch_fn must return a list or a tuple")
                if len(answers) != len(batch):
                    raise ValueError(f"batch_fn got {len(batch)} requests and gave {len(answers)} answers")
                for (_, call), answer in zip(batch, answers):
                    if isinstance(answer, Exception):
                        call.error = answer
                    else:
                        call.value = answer
            except BaseException as error:  # the worker must survive, and nobody may hang
                for _, call in batch:
                    call.error = error
            with self._changed:
                for key, _ in batch:
                    del self._calls[key]
            for _, call in batch:
                call.done.set()


class CachingSingleFlight:
    """Like SingleFlight.do, and a successful result is also reused for ttl seconds."""

    def __init__(self, ttl: float, clock: Callable[[], float] = time.monotonic) -> None:
        _check_seconds("ttl", ttl)
        if ttl == 0:
            raise ValueError("ttl must be above 0")
        self._ttl = ttl
        self._clock = clock
        self._lock = threading.Lock()
        self._flight = SingleFlight()
        self._kept: OrderedDict[Hashable, tuple[float, Any]] = OrderedDict()  # oldest first

    def do(self, key: Hashable, fn: Callable[[], Any], timeout: float | None = None) -> Any:
        """Return a kept result younger than ttl seconds, or else act like SingleFlight.do.

        The age counts from the moment when fn returned. Exceptions are never kept.
        """
        found, value = self._look_up(key)
        if found:
            return value

        def load() -> Any:
            # Another call may have finished between the look-up above and this point.
            found, value = self._look_up(key)
            if found:
                return value
            value = fn()
            with self._lock:
                self._kept.pop(key, None)
                self._kept[key] = (self._clock(), value)
            return value

        return self._flight.do(key, load, timeout)

    def size(self) -> int:
        """Return how many unexpired results are kept."""
        with self._lock:
            self._drop_expired()
            return len(self._kept)

    def _look_up(self, key: Hashable) -> tuple[bool, Any]:
        with self._lock:
            self._drop_expired()
            if key in self._kept:
                return True, self._kept[key][1]
            return False, None

    def _drop_expired(self) -> None:
        # All entries have the same ttl, so the oldest entry expires first.
        now = self._clock()
        while self._kept:
            stored, _ = next(iter(self._kept.values()))
            if now - stored < self._ttl:
                return
            self._kept.popitem(last=False)


class _AsyncCall:
    def __init__(self) -> None:
        self.task: asyncio.Task[Any] | None = None
        self.waiters = 0


class AsyncSingleFlight:
    """Runs at most one coroutine per key at a time on one event loop and shares its outcome."""

    def __init__(self) -> None:
        self._calls: dict[Hashable, _AsyncCall] = {}

    async def do(self, key: Hashable, fn: Callable[[], Awaitable[Any]]) -> Any:
        """Return the result of await fn(), or of the call with an equal key that is running.

        An exception of the running call is raised in every caller that shares it.
        Cancelling one caller does not disturb the others, whichever came first.
        When every caller has been cancelled, the running call is cancelled too.
        A nested call with the same key inside fn raises RuntimeError.
        """
        # No lock is needed, because nothing awaits between the look-up and the insert.
        call = self._calls.get(key)
        if call is None:
            call = self._calls[key] = _AsyncCall()
            call.task = asyncio.create_task(self._fly(key, call, fn))
        elif call.task is asyncio.current_task():
            raise RuntimeError("fn asked for its own key, so it would wait for itself")
        call.waiters += 1
        try:
            await asyncio.wait({call.task})  # cancelling this wait does not cancel the task
        finally:
            call.waiters -= 1
            if call.waiters == 0 and not call.task.done():
                self._remove(key, call)
                call.task.cancel()
        return call.task.result()

    async def _fly(self, key: Hashable, call: _AsyncCall, fn: Callable[[], Awaitable[Any]]) -> Any:
        try:
            return await fn()
        finally:
            self._remove(key, call)

    def _remove(self, key: Hashable, call: _AsyncCall) -> None:
        if self._calls.get(key) is call:
            del self._calls[key]
