"""Debounce: base problem, options and practice variants."""
from __future__ import annotations

import math
from typing import Any, Callable, Protocol


class Timers(Protocol):
    """The timer service that the caller supplies. All times are in milliseconds."""

    def set_timeout(self, callback: Callable[[], None], delay: float) -> Any:
        """Run `callback()` once after `delay` and return a handle that is never None."""
        ...

    def clear_timeout(self, handle: Any) -> None:
        """Make sure that the callback behind `handle` does not run."""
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

    def __init__(self, fn: Callable[..., Any], delay: float, timers: Timers,
                 leading: bool, trailing: bool, max_wait: float | None) -> None:
        self._fn = fn
        self._delay = delay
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
        self._quiet_timer = self._timers.set_timeout(self._on_quiet, self._delay)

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


def debounce(fn: Callable[..., Any], delay: float, timers: Timers, *,
             leading: bool = False, trailing: bool = True,
             max_wait: float | None = None) -> Callable[..., None]:
    """Return a debounced version of `fn` that uses `timers` for every wait.

    A burst is a run of calls in which each gap is shorter than `delay`.
    `leading` runs the first call of a burst at once. `trailing` runs the newest
    call that has not run yet, `delay` after the last call of the burst. With
    `max_wait`, no call is held back longer than `max_wait` after the oldest
    call that is still waiting, and the newest one runs at that limit.

    Raise TypeError if `fn` is not callable. Raise ValueError if `delay` or
    `max_wait` is negative or not finite, if both `leading` and `trailing` are
    False, or if `max_wait` is below `delay` or is given without `trailing`.
    """
    if not callable(fn):
        raise TypeError("fn must be callable")
    _check_duration("delay", delay)
    if not leading and not trailing:
        raise ValueError("at least one of leading and trailing must be True")
    if max_wait is not None:
        _check_duration("max_wait", max_wait)
        if max_wait < delay:
            raise ValueError("max_wait must be at least delay")
        if not trailing:
            raise ValueError("max_wait needs trailing=True")
    return Debounced(fn, delay, timers, leading, trailing, max_wait)
