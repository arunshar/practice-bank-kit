"""Reusable barrier for a team of threads, plus two builds with fewer allowed tools."""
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


def _check_int(name: str, value: Any, low: int, high: int | None = None) -> int:
    """Return value if it is a plain int in [low, high], and raise ValueError otherwise."""
    if type(value) is not int:  # This also rejects bool, which is a subclass of int.
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range: {value}")
    return value


class CyclicBarrier:
    """Hold each caller of wait() until `parties` calls have arrived, then start a new round.

    `parties` is an integer of at least 1. Anything else raises ValueError.
    """

    def __init__(self, parties: int) -> None:
        self._parties = _check_int("parties", parties, 1)
        self._arrived = 0  # Calls that have arrived in the current round.
        self._generation = 0  # Number of rounds that are complete.
        self._condition = threading.Condition()  # One mutex plus its wait queue.

    def wait(self) -> None:
        """Return None once the round that this call belongs to is complete."""
        with self._condition:
            my_generation = self._generation
            self._arrived += 1
            if self._arrived == self._parties:
                # Close this round and open the next one in a single critical section.
                self._arrived = 0
                self._generation += 1
                self._condition.notify_all()
                return
            # The loop matters because a condition variable may wake without a reason.
            while self._generation == my_generation:
                self._condition.wait()


class LockOnlyBarrier:
    """Behave like CyclicBarrier, but build everything from threading.Lock objects."""

    def __init__(self, parties: int) -> None:
        self._parties = _check_int("parties", parties, 1)
        self._mutex = threading.Lock()
        self._gates: list[threading.Lock] = []  # One closed gate per waiting thread.

    def wait(self) -> None:
        """Return None once the round that this call belongs to is complete."""
        with self._mutex:
            is_last = len(self._gates) == self._parties - 1
            if is_last:
                # Take this round's gates away, so that the next round starts empty.
                gates, self._gates = self._gates, []
            else:
                my_gate = threading.Lock()
                my_gate.acquire()  # The gate is closed before anyone else can see it.
                self._gates.append(my_gate)
        if is_last:
            # threading.Lock may be released by a thread that did not acquire it.
            for gate in gates:
                gate.release()
        else:
            my_gate.acquire()  # This blocks until the last arrival opens the gate.


class PollingBarrier:
    """Behave like CyclicBarrier, but never put a waiting thread to sleep on a lock or signal."""

    def __init__(self, parties: int) -> None:
        self._parties = _check_int("parties", parties, 1)
        self._arrived = 0
        self._generation = 0
        # Python has no atomic add, so this lock stands in for a fetch-and-add instruction.
        self._atomic = threading.Lock()

    def wait(self) -> None:
        """Return None once the round that this call belongs to is complete."""
        with self._atomic:
            my_generation = self._generation
            self._arrived += 1
            if self._arrived == self._parties:
                self._arrived = 0
                self._generation += 1
                return
        while self._generation == my_generation:
            time.sleep(0)  # Give up the time slice, so that the other threads can arrive.


def run_rounds(
    parties: int, rounds: int, barrier_type: type[BarrierLike] = CyclicBarrier
) -> dict[str, Any]:
    """Run `parties` threads through `rounds` rounds of one shared barrier_type(parties).

    In each round a thread records its arrival, calls wait(), and then checks that all
    threads have arrived. Return {"passed": counts, "valid": flag}. counts[r] is the number
    of threads that passed round r. flag is False if any thread was let through too early.
    Raise ValueError unless 1 <= parties <= MAX_PARTIES and 0 <= rounds <= MAX_ROUNDS.
    An error raised by wait() is raised again here after all the threads have ended.
    """
    _check_int("parties", parties, 1, MAX_PARTIES)
    _check_int("rounds", rounds, 0, MAX_ROUNDS)
    barrier = barrier_type(parties)  # type: ignore[call-arg]
    record_lock = threading.Lock()
    arrived = [0] * rounds
    passed = [0] * rounds
    early_release = False
    errors: list[Exception] = []

    def work() -> None:
        nonlocal early_release
        try:
            for round_index in range(rounds):
                with record_lock:
                    arrived[round_index] += 1
                barrier.wait()
                with record_lock:
                    if arrived[round_index] != parties:
                        early_release = True
                    passed[round_index] += 1
        except Exception as error:  # Keep the error for the calling thread.
            with record_lock:
                errors.append(error)

    threads = [threading.Thread(target=work, daemon=True) for _ in range(parties)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if errors:
        raise errors[0]
    return {"passed": passed, "valid": not early_release}


def run_json(text: str) -> str:
    """Read {"parties":P,"rounds":R} and return the run_rounds result as compact JSON.

    Raise ValueError for bad JSON, for missing or extra keys, and for values out of range.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a subclass of ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or set(data) != {"parties", "rounds"}:
        raise ValueError("expected an object with exactly the keys parties and rounds")
    return json.dumps(run_rounds(data["parties"], data["rounds"]), separators=(",", ":"))
