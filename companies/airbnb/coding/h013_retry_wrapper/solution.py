"""h013: Configurable retry wrapper.

Retryer owns the loop. Wait rules, the error filter, hooks and the breaker are separate
objects that it calls. AsyncRetryer shares every decision and changes only the waiting.
"""
from __future__ import annotations

import asyncio
import functools
import inspect
import logging
import math
import random
import threading
import time
import uuid
from itertools import count
from typing import Any, Awaitable, Callable, Iterable, Optional, Protocol

_LOG = logging.getLogger(__name__)


def _check_count(name: str, value: int) -> int:
    """Return value when it is an int of at least 1. bool is refused although it is an int."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")
    return value


def _check_seconds(name: str, value: float) -> float:
    """Return value when it is a finite number of seconds that is not negative."""
    ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    try:
        ok = ok and math.isfinite(value) and value >= 0
    except OverflowError:  # an int such as 10**400 has no float value, so nothing can sleep it
        ok = False
    if not ok:
        raise ValueError(f"{name} must be a finite number of at least 0, got {value!r}")
    return value


# ---------------------------------------------------------------- wait policies

class Backoff(Protocol):
    """Anything with this one method can be passed as `backoff`."""

    def delay(self, attempt: int) -> float:
        """Return the seconds to wait after failed attempt number `attempt` (1 is the first)."""
        ...


class FixedBackoff:
    def __init__(self, seconds: float) -> None:
        self._seconds = _check_seconds("seconds", seconds)

    def delay(self, attempt: int) -> float:
        """Return the same number of seconds for every attempt."""
        _check_count("attempt", attempt)
        return self._seconds


class LinearBackoff:
    def __init__(self, step: float) -> None:
        self._step = _check_seconds("step", step)

    def delay(self, attempt: int) -> float:
        """Return step * attempt seconds."""
        return self._step * _check_count("attempt", attempt)


class ExponentialBackoff:
    def __init__(self, base: float, cap: float = 60.0) -> None:
        self._base = _check_seconds("base", base)
        self._cap = _check_seconds("cap", cap)

    def delay(self, attempt: int) -> float:
        """Return min(cap, base * 2 ** (attempt - 1)) seconds."""
        _check_count("attempt", attempt)
        try:
            return min(self._cap, self._base * 2.0 ** (attempt - 1))
        except OverflowError:  # 2.0 ** 1024 does not fit in a float
            return self._cap if self._base > 0 else 0.0


class ExponentialJitterBackoff:
    def __init__(self, base: float, cap: float = 60.0,
                 rand: Callable[[], float] = random.random) -> None:
        self._exponential = ExponentialBackoff(base, cap)
        self._rand = rand

    def delay(self, attempt: int) -> float:
        """Return min(cap, base * 2 ** (attempt - 1)) * (0.5 + rand()) seconds."""
        return self._exponential.delay(attempt) * (0.5 + self._rand())


# ------------------------------------------------------------- filter and hooks

def retry_on(*types: type[Exception]) -> Callable[[Exception], bool]:
    """Return a predicate that is True for instances of the given exception types."""
    for t in types:
        if not (isinstance(t, type) and issubclass(t, Exception)):
            raise ValueError(f"{t!r} is not a subclass of Exception")
    return lambda error: isinstance(error, types)


class Hook:
    """Base class for observers. A subclass overrides only the events that it needs."""

    def on_attempt(self, attempt: int) -> None:
        """Runs before attempt number `attempt`."""

    def on_success(self, attempt: int, result: Any) -> None:
        """Runs after an attempt that returned."""

    def on_failure(self, attempt: int, error: Exception, delay: Optional[float]) -> None:
        """Runs after an attempt that raised. `delay` is None when the call gives up at once."""


# -------------------------------------------------------------- circuit breaker

class CircuitOpenError(Exception):
    """The breaker refused the call, so the function did not run."""


class CircuitBreaker:
    """Counts failed attempts in a row across every call that shares this object."""

    # Each admitted attempt gets a permit, which is the current generation number. Every
    # state change starts a new generation, so a late report from an older one is ignored.

    def __init__(self, failure_threshold: int, reset_timeout: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._threshold = _check_count("failure_threshold", failure_threshold)
        self._reset_timeout = _check_seconds("reset_timeout", reset_timeout)
        self._clock = clock
        self._lock = threading.Lock()
        self._state = "closed"
        self._failures = 0
        self._opened_at = 0.0
        self._generation = 0

    @property
    def state(self) -> str:
        """Return "closed", "open" or "half_open"."""
        with self._lock:
            return self._state

    def _move_to(self, state: str) -> None:
        # The caller holds the lock.
        self._state = state
        self._generation += 1

    # Only the retryers in this file call the four methods below.

    def _acquire(self) -> Optional[int]:
        """Return a permit for one attempt, or None when the attempt is refused."""
        with self._lock:
            if self._state == "half_open":
                return None  # one trial is already running
            if self._state == "open":
                if self._clock() - self._opened_at < self._reset_timeout:
                    return None
                self._move_to("half_open")
            return self._generation

    def _record_success(self, permit: int) -> None:
        with self._lock:
            if permit != self._generation:
                return
            self._failures = 0
            if self._state == "half_open":
                self._move_to("closed")

    def _record_failure(self, permit: int) -> None:
        with self._lock:
            if permit != self._generation:
                return
            self._failures += 1
            if self._failures >= self._threshold:  # a failed trial is above it as well
                self._opened_at = self._clock()
                self._move_to("open")

    def _release(self, permit: int) -> None:
        """Give back a trial that ended with no verdict. In every other case this does nothing."""
        with self._lock:
            if permit == self._generation and self._state == "half_open":
                self._move_to("open")  # _opened_at is unchanged, so the next call may try


# --------------------------------------------------------------------- retryers

class _RetryCore:
    """Every decision that the sync and async loops share. It never waits."""

    def __init__(self, max_attempts: int, backoff: Backoff, *,
                 is_retryable: Optional[Callable[[Exception], bool]] = None,
                 hooks: Iterable[Hook] = (),
                 breaker: Optional[CircuitBreaker] = None) -> None:
        self._max_attempts = _check_count("max_attempts", max_attempts)
        self._backoff = backoff
        self._is_retryable = is_retryable or (lambda error: True)
        self._hooks = tuple(hooks)
        self._breaker = breaker

    def notify(self, event: str, *args: Any) -> None:
        # A broken logger or metrics client must not change the result of the call.
        for hook in self._hooks:
            try:
                getattr(hook, event)(*args)
            except Exception:
                _LOG.exception("retry hook %s failed", event)

    def admit(self, last_error: Optional[Exception]) -> int:
        """Return a permit, or raise the last real error (CircuitOpenError if there is none)."""
        if self._breaker is None:
            return 0
        permit = self._breaker._acquire()
        if permit is None:
            # Compare with None, because an exception class may define __len__ and be falsy.
            raise CircuitOpenError("circuit is open") if last_error is None else last_error
        return permit

    def release(self, permit: int) -> None:
        if self._breaker is not None:
            self._breaker._release(permit)

    def succeeded(self, permit: int, attempt: int, result: Any) -> None:
        if self._breaker is not None:
            self._breaker._record_success(permit)
        self.notify("on_success", attempt, result)

    def failed(self, permit: int, attempt: int, error: Exception) -> Optional[float]:
        """Return the wait before the next attempt, or None when the call must give up."""
        retryable = self._is_retryable(error)
        if retryable and self._breaker is not None:
            self._breaker._record_failure(permit)
        give_up = (not retryable or attempt >= self._max_attempts
                   or (self._breaker is not None and self._breaker.state != "closed"))
        delay = None if give_up else _check_seconds("delay", self._backoff.delay(attempt))
        self.notify("on_failure", attempt, error, delay)
        return delay


def _is_async(func: Callable[..., Any]) -> bool:
    return (inspect.iscoroutinefunction(func)
            or inspect.iscoroutinefunction(getattr(type(func), "__call__", None)))


def _require_key_parameter(func: Callable[..., Any]) -> None:
    try:
        params = inspect.signature(func).parameters
    except ValueError:  # some built-in functions have no signature to read
        raise TypeError("cannot check that the function accepts idempotency_key") from None
    named = params.get("idempotency_key")
    if named is not None and named.kind is not inspect.Parameter.POSITIONAL_ONLY:
        return
    if not any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values()):
        raise TypeError("the function must accept an idempotency_key keyword argument")


class Retryer:
    def __init__(self, max_attempts: int, backoff: Backoff, *,
                 is_retryable: Optional[Callable[[Exception], bool]] = None,
                 hooks: Iterable[Hook] = (),
                 breaker: Optional[CircuitBreaker] = None,
                 sleep: Callable[[float], Any] = time.sleep) -> None:
        self._core = _RetryCore(max_attempts, backoff, is_retryable=is_retryable,
                                hooks=hooks, breaker=breaker)
        self._sleep = sleep

    def call(self, func: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Any:
        """Return func(*args, **kwargs), or raise its last exception."""
        if _is_async(func):
            # Calling it would only build a coroutine, so no failure would ever be seen here.
            raise TypeError("use AsyncRetryer for a coroutine function")
        last_error: Optional[Exception] = None
        for attempt in count(1):
            permit = self._core.admit(last_error)
            try:
                self._core.notify("on_attempt", attempt)
                result = func(*args, **kwargs)
            except Exception as error:  # KeyboardInterrupt and SystemExit pass straight through
                delay = self._core.failed(permit, attempt, error)
                if delay is None:
                    raise
                last_error = error
            else:
                self._core.succeeded(permit, attempt, result)
                return result
            finally:
                self._core.release(permit)
            self._sleep(delay)

    def wrap(self, func: Callable[..., Any]) -> Callable[..., Any]:
        """Return a function that behaves like call(func, ...) and keeps func's name."""
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return self.call(func, *args, **kwargs)
        return wrapper

    def call_with_key(self, func: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Any:
        """Return call(func, ...) with one idempotency_key that is the same on every attempt."""
        _require_key_parameter(func)
        kwargs.setdefault("idempotency_key", str(uuid.uuid4()))
        return self.call(func, *args, **kwargs)


class AsyncRetryer:
    def __init__(self, max_attempts: int, backoff: Backoff, *,
                 is_retryable: Optional[Callable[[Exception], bool]] = None,
                 hooks: Iterable[Hook] = (),
                 breaker: Optional[CircuitBreaker] = None,
                 sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep) -> None:
        self._core = _RetryCore(max_attempts, backoff, is_retryable=is_retryable,
                                hooks=hooks, breaker=breaker)
        self._sleep = sleep

    async def call(self, func: Callable[..., Awaitable[Any]], /, *args: Any, **kwargs: Any) -> Any:
        """Return await func(*args, **kwargs), or raise its last exception."""
        last_error: Optional[Exception] = None
        for attempt in count(1):
            permit = self._core.admit(last_error)
            try:
                self._core.notify("on_attempt", attempt)
                # A fresh coroutine is built each time, because one can be awaited only once.
                result = await func(*args, **kwargs)
            except Exception as error:  # asyncio.CancelledError is not an Exception
                delay = self._core.failed(permit, attempt, error)
                if delay is None:
                    raise
                last_error = error
            else:
                self._core.succeeded(permit, attempt, result)
                return result
            finally:
                self._core.release(permit)
            await self._sleep(delay)
