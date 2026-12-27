"""Cyclic barrier built on a condition variable, on plain locks, and on polling.

The module also holds the driver that sends a team of threads through many rounds and
checks that no thread is released before its whole team has arrived.
"""
from __future__ import annotations

import json
import threading
import time
from typing import Any, Protocol

MAX_PARTIES = 32
MAX_ROUNDS = 1000


class BarrierLike(Protocol):
    """Any object whose wait() holds a caller until its round is complete."""

    def wait(self) -> None: ...


def _require_int(name: str, value: Any, low: int, high: int | None = None) -> int:
    """Return value if it is an integer in [low, high], and raise ValueError otherwise."""
    if not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < low:
        raise ValueError(f"{name} must be at least {low}, got {value}")
    if high is not None and value > high:
        raise ValueError(f"{name} must be at most {high}, got {value}")
    return value


class CyclicBarrier:
    """Reusable barrier that uses one condition variable.

    The barrier keeps a phase that changes each time a round completes. A waiter sleeps
    until the phase differs from the one it saw on arrival.
    """

    def __init__(self, parties: int) -> None:
        self._parties = _require_int("parties", parties, 1)
        self._arrived = 0
        self._phase = False
        self._condition = threading.Condition()

    def wait(self) -> None:
        """Block until `parties` calls have arrived in the current round."""
        with self._condition:
            my_phase = self._phase
            self._arrived += 1
            if self._arrived == self._parties:
                self._arrived = 0
                self._phase = not self._phase
                self._condition.notify_all()
                return
            while self._phase == my_phase:
                self._condition.wait()


class LockOnlyBarrier:
    """Reusable barrier whose only building block is threading.Lock.

    Each waiter blocks on its own closed lock. The last arrival of a round opens them all.
    """

    def __init__(self, parties: int) -> None:
        self._parties = _require_int("parties", parties, 1)
        self._mutex = threading.Lock()
        self._gates: list[threading.Lock] = []

    def wait(self) -> None:
        """Block until `parties` calls have arrived in the current round."""
        with self._mutex:
            if len(self._gates) + 1 == self._parties:
                to_open, self._gates = self._gates, []
                for gate in to_open:
                    gate.release()
                return
            my_gate = threading.Lock()
            my_gate.acquire()
            self._gates.append(my_gate)
        my_gate.acquire()


class PollingBarrier:
    """Reusable barrier whose waiters poll a generation number and never sleep on a lock.

    The lock guards only the short arrival update, in place of an atomic add.
    """

    def __init__(self, parties: int) -> None:
        self._parties = _require_int("parties", parties, 1)
        self._arrived = 0
        self._generation = 0
        self._update_lock = threading.Lock()

    def wait(self) -> None:
        """Spin until `parties` calls have arrived in the current round."""
        my_generation = self._generation
        with self._update_lock:
            self._arrived += 1
            if self._arrived == self._parties:
                self._arrived = 0
                self._generation += 1
                return
        while self._generation == my_generation:
            time.sleep(0)


def run_rounds(
    parties: int, rounds: int, barrier_type: type[BarrierLike] = CyclicBarrier
) -> dict[str, Any]:
    """Send `parties` threads through `rounds` rounds of one shared barrier.

    Return {"passed": counts, "valid": flag}, where counts[r] is the number of threads that
    got through round r and flag is False if any thread was released too early. An error
    raised by wait() is raised again once every thread has ended.
    """
    _require_int("parties", parties, 1, MAX_PARTIES)
    _require_int("rounds", rounds, 0, MAX_ROUNDS)
    barrier = barrier_type(parties)  # type: ignore[call-arg]
    lock = threading.Lock()
    arrived = [0] * rounds
    passed = [0] * rounds
    valid = True
    errors: list[Exception] = []

    def worker() -> None:
        nonlocal valid
        try:
            for r in range(rounds):
                with lock:
                    arrived[r] += 1
                barrier.wait()
                with lock:
                    if arrived[r] != parties:
                        valid = False
                    passed[r] += 1
        except Exception as error:
            with lock:
                errors.append(error)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(parties)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if errors:
        raise errors[0]
    return {"passed": passed, "valid": valid}


def run_json(text: str) -> str:
    """Run the driver for {"parties":P,"rounds":R} and return its result as compact JSON."""
    try:
        data = json.loads(text)
    except RecursionError:
        raise ValueError("the JSON input is nested too deeply") from None
    if not isinstance(data, dict) or set(data) != {"parties", "rounds"}:
        raise ValueError("the input must be an object with exactly the keys parties and rounds")
    return json.dumps(run_rounds(data["parties"], data["rounds"]), separators=(",", ":"))
