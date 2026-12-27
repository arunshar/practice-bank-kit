"""First successful result from concurrent backend calls (p023)."""

from __future__ import annotations

import asyncio
import math
import queue
import sys
import threading
import time
from collections.abc import Awaitable, Callable, Sequence
from typing import Any, TypeVar

T = TypeVar("T")

FAILED = -1
"""The result value that marks a simulated call as failed."""

TIMEOUT_TEXT = "TIMEOUT"
"""The text to print when no call succeeds in time."""


class NoSuccessError(Exception):
    """Base class for every way a group of calls can end without a success."""


class CallsTimedOut(NoSuccessError):
    """The global timeout passed before any call succeeded."""


class AllCallsFailed(NoSuccessError):
    """Every call failed before the timeout.

    The attribute `errors` holds one exception per call, in call order.
    """

    def __init__(self, errors: Sequence[BaseException]) -> None:
        super().__init__(f"all {len(errors)} calls failed")
        self.errors = tuple(errors)


# ---------------------------------------------------------------------------
# Validation and parsing
# ---------------------------------------------------------------------------

def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_simulated(calls: Sequence[tuple[int, int]], timeout_ms: int) -> None:
    if not calls:
        raise ValueError("at least one call is required")
    if not _is_int(timeout_ms) or timeout_ms < 1:
        raise ValueError("timeout_ms must be a positive integer")
    for delay, result in calls:
        if not _is_int(delay) or delay < 0:
            raise ValueError(f"bad delay: {delay!r}")
        if not _is_int(result) or result < FAILED:
            raise ValueError(f"bad result: {result!r}")


def _check_real(calls: Sequence[Any], timeout_s: float) -> None:
    if not calls:
        raise ValueError("at least one call is required")
    # The chained comparison is False for NaN, so NaN is rejected too.
    if isinstance(timeout_s, bool) or not 0 < timeout_s < math.inf:
        raise ValueError("timeout_s must be positive and finite")


def _to_int(token: str) -> int:
    # int() alone would also accept "1_000", "+5" and non-ASCII digits.
    digits = token[1:] if token.startswith("-") else token
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def parse_input(text: str) -> tuple[list[tuple[int, int]], int]:
    """Return (calls, timeout_ms) from the text input.

    The first line holds n and the timeout. Each of the next n lines holds the
    delay and the result of one call. Blank lines are skipped. Raise ValueError
    on malformed text, on a wrong number of lines, or on a value out of range.
    """
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or any(len(row) != 2 for row in rows):
        raise ValueError("every line must hold exactly two integers")
    numbers = [(_to_int(a), _to_int(b)) for a, b in rows]
    n, timeout_ms = numbers[0]
    calls = numbers[1:]
    if n != len(calls):
        raise ValueError(f"expected {n} calls but found {len(calls)}")
    _check_simulated(calls, timeout_ms)
    return calls, timeout_ms


# ---------------------------------------------------------------------------
# The answer on an ideal clock, with no waiting
# ---------------------------------------------------------------------------

def predict_first_success(
    calls: Sequence[tuple[int, int]], timeout_ms: int
) -> int | None:
    """Return the value that an ideal clock would give for simulated calls.

    Each call is (delay in ms, result), and a result of FAILED means failure.
    Return None when no call succeeds by the timeout. A delay equal to the
    timeout is in time. When successes tie, the earliest call in the input wins.
    This function does not wait. Raise ValueError on invalid input.
    """
    _check_simulated(calls, timeout_ms)
    best_delay = timeout_ms + 1  # Any delay at or below the timeout beats this.
    best_result: int | None = None
    for delay, result in calls:
        # The strict comparison keeps the earlier call on a tie.
        if result != FAILED and delay < best_delay:
            best_delay, best_result = delay, result
    return best_result


# ---------------------------------------------------------------------------
# The real race, for coroutines
# ---------------------------------------------------------------------------

async def first_success_async(
    calls: Sequence[Callable[[], Awaitable[T]]], timeout_s: float
) -> T:
    """Run all calls at once and return the value of the first that succeeds.

    Each item of `calls` takes no arguments and returns an awaitable. A call
    fails when it raises. Raise AllCallsFailed as soon as every call has failed,
    and raise CallsTimedOut when timeout_s seconds pass with no success. A value
    that arrives after the timeout does not count. No call is still running when
    this function returns or raises. Raise ValueError when `calls`
    is empty or timeout_s is not positive and finite.
    """
    _check_real(calls, timeout_s)
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_s  # One deadline for the whole group.

    # Resolves to the winning task, or to None once every call has failed.
    decision: asyncio.Future[asyncio.Task[T] | None] = loop.create_future()
    unfinished = len(calls)

    async def run(call: Callable[[], Awaitable[T]]) -> T:
        # The wrapper turns an exception raised by call() itself into a failure.
        value = await call()
        # A call that blocked the event loop can end late, before the timer fires.
        if loop.time() > deadline:
            raise CallsTimedOut("the call finished after the deadline")
        return value

    def on_done(task: asyncio.Task[T]) -> None:
        nonlocal unfinished
        unfinished -= 1
        if decision.done():
            return  # The race is over, so a late result is ignored.
        # cancelled() goes first because exception() raises on such a task.
        if not task.cancelled() and task.exception() is None:
            decision.set_result(task)
        elif unfinished == 0 and loop.time() <= deadline:
            decision.set_result(None)  # After the deadline, the wait times out.

    tasks = [asyncio.create_task(run(call)) for call in calls]
    try:
        for task in tasks:
            task.add_done_callback(on_done)
        await asyncio.wait({decision}, timeout=max(0.0, deadline - loop.time()))
        if not decision.done():
            raise CallsTimedOut(f"no call succeeded within {timeout_s} s")
        winner = decision.result()
        if winner is None:
            raise AllCallsFailed([_error_of(task) for task in tasks])
        return winner.result()
    finally:
        # This block also runs when our own caller cancels us.
        decision.cancel()
        for task in tasks:
            task.cancel()
        # Waiting lets each call run its cleanup, and it also collects the
        # exceptions of losing calls so asyncio does not log them.
        await asyncio.gather(*tasks, return_exceptions=True)


def _error_of(task: asyncio.Task[Any]) -> BaseException:
    if task.cancelled():
        return asyncio.CancelledError()
    error = task.exception()
    assert error is not None  # Only called when every task has failed.
    return error


async def simulated_call(delay_ms: int, result: int) -> int:
    """Wait delay_ms milliseconds, then return result or raise RuntimeError.

    The call raises when result equals FAILED.
    """
    await asyncio.sleep(delay_ms / 1000)
    if result == FAILED:
        raise RuntimeError("simulated backend failure")
    return result


async def run_program(text: str) -> str:
    """Really run the simulated calls in the text input and return the output.

    The output is the first successful result as text, or TIMEOUT_TEXT.
    """
    calls, timeout_ms = parse_input(text)
    # Default arguments bind each pair now, not when the lambda runs.
    factories = [lambda d=d, r=r: simulated_call(d, r) for d, r in calls]
    try:
        return str(await first_success_async(factories, timeout_ms / 1000))
    except NoSuccessError:
        return TIMEOUT_TEXT


# ---------------------------------------------------------------------------
# The real race, for blocking functions
# ---------------------------------------------------------------------------

def first_success_blocking(
    calls: Sequence[Callable[[threading.Event], T]], timeout_s: float
) -> T:
    """Run all blocking calls at once and return the first successful value.

    Each call receives one shared event. The event is set when this function
    returns or raises, and a call should stop early once it sees that. This
    function does not wait for the losing calls to stop. A call fails when it
    raises. Raise AllCallsFailed, CallsTimedOut or ValueError in the same cases
    as first_success_async.
    """
    _check_real(calls, timeout_s)
    deadline = time.monotonic() + timeout_s
    stop = threading.Event()
    # Each item is (finish time, call index, value, error).
    outcomes: queue.SimpleQueue[
        tuple[float, int, T | None, BaseException | None]
    ] = queue.SimpleQueue()

    def worker(index: int, call: Callable[[threading.Event], T]) -> None:
        value: T | None = None
        error: BaseException | None = None
        try:
            value = call(stop)
        except BaseException as exc:  # Each worker must report exactly once.
            error = exc
        outcomes.put((time.monotonic(), index, value, error))

    errors: dict[int, BaseException] = {}
    try:
        for index, call in enumerate(calls):
            # A daemon thread cannot keep the process alive after the race.
            threading.Thread(target=worker, args=(index, call), daemon=True).start()
        while len(errors) < len(calls):
            try:
                finished_at, index, value, error = outcomes.get(
                    timeout=max(0.0, deadline - time.monotonic())
                )
            except queue.Empty:
                raise CallsTimedOut(
                    f"no call succeeded within {timeout_s} s"
                ) from None
            if finished_at > deadline:
                raise CallsTimedOut(f"no call succeeded within {timeout_s} s")
            if error is None:
                return value  # type: ignore[return-value]
            errors[index] = error
        raise AllCallsFailed([errors[i] for i in range(len(calls))])
    finally:
        stop.set()


if __name__ == "__main__":
    print(asyncio.run(run_program(sys.stdin.read())))
