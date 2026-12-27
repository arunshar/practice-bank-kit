"""Circuit breaker, and a router that uses one breaker per database server."""

from __future__ import annotations

import contextlib
import threading
import time
from collections import deque
from typing import Any, Callable, Generic, Optional, Sequence, TypeVar

T = TypeVar("T")
Clock = Callable[[], float]
FailureTest = Callable[[Exception], bool]

CLOSED = "CLOSED"
OPEN = "OPEN"
HALF_OPEN = "HALF_OPEN"

BLOCKED_MESSAGE = "Circuit is OPEN. Request blocked."
DEFAULT_SERVERS = ("primary", "secondary_1", "secondary_2")

# A fallback returns NO_VALUE to say that it has nothing to offer.
NO_VALUE: Any = object()


class CircuitOpenError(RuntimeError):
    """The breaker refused to run the operation."""


class AllServersUnavailableError(RuntimeError):
    """No server could serve the request.

    `errors` maps each server name, in the order tried, to the exception that
    came from that server or from its breaker.
    """

    def __init__(self, errors: dict[str, Exception]) -> None:
        super().__init__("No server could serve the request.")
        self.errors = errors


class FallbackError(RuntimeError):
    """The call failed and no fallback produced a value."""


class BreakerMetrics:
    """Receiver for breaker events. Every method here does nothing."""

    def record_success(self, duration: float) -> None:
        """An operation returned after `duration` seconds."""

    def record_failure(self, duration: float, error: Exception) -> None:
        """An operation raised `error` after `duration` seconds."""

    def record_rejection(self) -> None:
        """The breaker refused to run an operation."""

    def record_state_transition(self, from_state: str, to_state: str) -> None:
        """The breaker moved from one state to another."""


class CountingMetrics(BreakerMetrics):
    """Keeps totals in memory and is safe to share between threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._successes = 0
        self._failures = 0
        self._rejections = 0
        self._total_duration = 0.0
        self._transitions: list[tuple[str, str]] = []

    def record_success(self, duration: float) -> None:
        """Count one success that took `duration` seconds."""
        with self._lock:
            self._successes += 1
            self._total_duration += duration

    def record_failure(self, duration: float, error: Exception) -> None:
        """Count one failure that took `duration` seconds."""
        with self._lock:
            self._failures += 1
            self._total_duration += duration

    def record_rejection(self) -> None:
        """Count one rejected call."""
        with self._lock:
            self._rejections += 1

    def record_state_transition(self, from_state: str, to_state: str) -> None:
        """Remember one state change."""
        with self._lock:
            self._transitions.append((from_state, to_state))

    def summary(self) -> dict[str, Any]:
        """Return the totals and rates.

        The keys are successes, failures, rejections, transitions (a list of
        (from, to) pairs), success_rate and failure_rate (shares of the
        operations that ran), rejection_rate (share of all calls) and
        average_duration (seconds per operation that ran). A rate or average
        with nothing to divide by is 0.0.
        """
        with self._lock:
            ran = self._successes + self._failures
            total = ran + self._rejections
            return {
                "successes": self._successes,
                "failures": self._failures,
                "rejections": self._rejections,
                "transitions": list(self._transitions),
                "success_rate": self._successes / ran if ran else 0.0,
                "failure_rate": self._failures / ran if ran else 0.0,
                "rejection_rate": self._rejections / total if total else 0.0,
                "average_duration": self._total_duration / ran if ran else 0.0,
            }


def _check_int(name: str, value: int, low: int, high: Optional[int]) -> None:
    """Raise ValueError unless value is a real int inside [low, high]."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range: {value}")


class CircuitBreaker(Generic[T]):
    """Runs operations and stops running them while the service looks broken.

    failure_threshold: failures in a row that open the circuit, 1 to 100.
    recovery_timeout: seconds to wait before a trial, 0.001 to 3600.
    clock: returns the current time in seconds.
    counts_as_failure: says whether an error counts. Every error counts when
        this is None.
    metrics: receives the breaker's events.
    A setting outside its range raises ValueError.
    """

    def __init__(
        self,
        failure_threshold: int,
        recovery_timeout: float,
        clock: Clock = time.monotonic,
        counts_as_failure: Optional[FailureTest] = None,
        metrics: Optional[BreakerMetrics] = None,
    ) -> None:
        _check_int("failure_threshold", failure_threshold, 1, 100)
        # Written as "not (a <= x <= b)" so that NaN is refused as well.
        if not 0.001 <= recovery_timeout <= 3600:
            raise ValueError("recovery_timeout must be 0.001 to 3600 seconds")
        self._threshold = failure_threshold
        self._timeout = recovery_timeout
        self._clock = clock
        self._counts = counts_as_failure or (lambda error: True)
        # Compare with None, because a caller's metrics object may be falsy.
        self._metrics = BreakerMetrics() if metrics is None else metrics

        # The lock guards every field below. It is never held while the
        # operation or a metrics method runs.
        self._lock = threading.Lock()
        self._state = CLOSED
        self._opened_at = 0.0
        self._trial_running = False
        # The generation grows by one at every state change. A call remembers
        # the generation that admitted it, so a late result can be recognized.
        self._generation = 0
        self._clear_history()

    def call(self, operation: Callable[[], T]) -> T:
        """Run the operation and return its result.

        An error from the operation reaches the caller unchanged. Raises
        CircuitOpenError with BLOCKED_MESSAGE, without running the operation,
        when the breaker does not admit the call.
        """
        generation = self._admit()
        start = self._clock()
        success: Optional[bool] = None  # None means "does not count".
        try:
            result = operation()
            success = True
            self._emit("record_success", self._clock() - start)
            return result
        except Exception as error:
            self._emit("record_failure", self._clock() - start, error)
            if self._counts(error):
                success = False
            raise
        finally:
            # The finally block also covers KeyboardInterrupt, so a trial that
            # is cut short always gives its slot back.
            self._record(generation, success)

    def get_state(self) -> str:
        """Return CLOSED, OPEN or HALF_OPEN.

        An open breaker reports OPEN until a call is admitted as the trial,
        even when the recovery timeout has already passed.
        """
        with self._lock:
            return self._state

    # ----- short critical sections -----

    def _admit(self) -> int:
        """Return the current generation, or raise CircuitOpenError."""
        moved = False
        with self._lock:
            admitted = self._state == CLOSED
            if (
                self._state == OPEN
                and self._clock() - self._opened_at >= self._timeout
            ):
                self._move_to(HALF_OPEN)
                moved = True
            if self._state == HALF_OPEN and not self._trial_running:
                self._trial_running = True
                admitted = True
            generation = self._generation
        if moved:
            self._emit("record_state_transition", OPEN, HALF_OPEN)
        if not admitted:
            self._emit("record_rejection")
            raise CircuitOpenError(BLOCKED_MESSAGE)
        return generation

    def _record(self, generation: int, success: Optional[bool]) -> None:
        """Apply one outcome, unless the breaker has moved on since."""
        with self._lock:
            if generation != self._generation:
                return
            before = self._state
            if before == HALF_OPEN:
                self._trial_running = False
                if success is not None:
                    self._move_to(CLOSED if success else OPEN)
            elif success is not None and self._add_result(success):
                self._move_to(OPEN)
            after = self._state
        if before != after:
            self._emit("record_state_transition", before, after)

    def _move_to(self, state: str) -> None:
        """Change state. The caller holds the lock."""
        self._state = state
        self._generation += 1
        self._trial_running = False
        self._clear_history()
        if state == OPEN:
            self._opened_at = self._clock()

    def _emit(self, method: str, *args: Any) -> None:
        """Report an event. Broken monitoring must not break the calls."""
        with contextlib.suppress(Exception):
            getattr(self._metrics, method)(*args)

    # ----- the opening rule, which a subclass can replace -----

    def _clear_history(self) -> None:
        self._failures = 0

    def _add_result(self, success: bool) -> bool:
        """Store one result in CLOSED and say whether to open."""
        self._failures = 0 if success else self._failures + 1
        return self._failures >= self._threshold


class SlidingWindowCircuitBreaker(CircuitBreaker[T]):
    """A breaker that judges the last `window_size` counted results.

    It opens when a failure arrives, `window_size` results are present since
    the circuit last closed, and at least `failure_threshold` of the last
    `window_size` results are failures. The threshold may not exceed the
    window size. Everything else matches CircuitBreaker.
    """

    def __init__(
        self,
        window_size: int,
        failure_threshold: int,
        recovery_timeout: float,
        clock: Clock = time.monotonic,
        counts_as_failure: Optional[FailureTest] = None,
        metrics: Optional[BreakerMetrics] = None,
    ) -> None:
        _check_int("window_size", window_size, 1, None)
        _check_int("failure_threshold", failure_threshold, 1, 100)
        if failure_threshold > window_size:
            raise ValueError("failure_threshold cannot exceed window_size")
        self._window_size = window_size
        super().__init__(
            failure_threshold, recovery_timeout, clock, counts_as_failure, metrics
        )

    def _clear_history(self) -> None:
        self._window: deque[bool] = deque()
        self._failures = 0

    def _add_result(self, success: bool) -> bool:
        # The running total makes each update constant time.
        self._window.append(success)
        self._failures += not success
        if len(self._window) > self._window_size:
            self._failures -= not self._window.popleft()
        return (
            not success
            and len(self._window) == self._window_size
            and self._failures >= self._threshold
        )


class ReplicaRouter(Generic[T]):
    """Sends each request to the first server that can serve it.

    servers: distinct names in the order to try them, at least one.
    The other settings apply to every server's own breaker.
    """

    def __init__(
        self,
        servers: Sequence[str] = DEFAULT_SERVERS,
        failure_threshold: int = 2,
        recovery_timeout: float = 5.0,
        clock: Clock = time.monotonic,
        counts_as_failure: Optional[FailureTest] = None,
    ) -> None:
        self._order = tuple(servers)
        if not self._order:
            raise ValueError("at least one server is required")
        if len(set(self._order)) != len(self._order):
            raise ValueError("server names must be distinct")
        self._counts = counts_as_failure or (lambda error: True)
        self._breakers: dict[str, CircuitBreaker[T]] = {
            name: CircuitBreaker(
                failure_threshold, recovery_timeout, clock, counts_as_failure
            )
            for name in self._order
        }

    def execute(self, operation: Callable[[str], T]) -> T:
        """Return the first successful operation(server_name).

        An error that does not count as a server failure reaches the caller at
        once. Raises AllServersUnavailableError when every server was skipped
        or failed.
        """
        errors: dict[str, Exception] = {}
        for name in self._order:
            ran = False

            def run() -> T:
                nonlocal ran
                ran = True
                return operation(name)

            try:
                return self._breakers[name].call(run)
            except Exception as error:
                # The flag tells a rejection by this breaker from an error of
                # the operation, which may itself be a CircuitOpenError.
                if ran and not self._counts(error):
                    raise  # The request is at fault, so a replica cannot help.
                errors[name] = error
        raise AllServersUnavailableError(errors)

    def get_state(self, server: str) -> str:
        """Return the state of one server's breaker.

        An unknown name raises ValueError.
        """
        if server not in self._breakers:
            raise ValueError(f"unknown server: {server!r}")
        return self._breakers[server].get_state()


def call_with_fallback(
    breaker: CircuitBreaker[T],
    operation: Callable[[], T],
    fallbacks: Sequence[Callable[[Exception], T]],
) -> T:
    """Return the breaker's result, or the first value a fallback offers.

    The fallbacks run in order after a rejection or a service error, and each
    one receives that exception. A fallback that returns NO_VALUE or raises is
    passed over. Raises FallbackError, caused by the original exception, when
    no fallback offers a value.
    """
    try:
        return breaker.call(operation)
    except Exception as error:
        for fallback in fallbacks:
            try:
                value = fallback(error)
            except Exception:
                continue
            if value is not NO_VALUE:
                return value
        raise FallbackError("The call failed and no fallback had a value.") from error
