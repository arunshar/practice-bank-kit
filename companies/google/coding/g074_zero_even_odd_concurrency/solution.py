"""g074: Zero-Even-Odd concurrency (LC 1116) and its variants.

Each class takes n in its constructor. Worker methods receive a callback
print_number(x) and must be called from separate threads.
"""

from __future__ import annotations

import threading
from typing import Callable, List

PrintFn = Callable[[int], None]


def expected_sequence(n: int) -> str:
    """Return the target output string 0 1 0 2 ... 0 n with no separators."""
    return "".join(f"0{i}" for i in range(1, n + 1))


class ZeroEvenOdd:
    """Base problem, solved with three semaphores that pass a single token.

    There is exactly one token, held either by a semaphore or by the thread
    that just acquired it, so only one thread may print at a time. The zero
    semaphore starts with the token.
    """

    def __init__(self, n: int) -> None:
        self.n = n
        self._zero = threading.Semaphore(1)
        self._odd = threading.Semaphore(0)
        self._even = threading.Semaphore(0)

    def zero(self, print_number: PrintFn) -> None:
        for i in range(1, self.n + 1):
            self._zero.acquire()
            print_number(0)
            # Hand the token to whichever thread owns the next number.
            (self._odd if i % 2 == 1 else self._even).release()

    def even(self, print_number: PrintFn) -> None:
        for i in range(2, self.n + 1, 2):
            self._even.acquire()
            print_number(i)
            self._zero.release()

    def odd(self, print_number: PrintFn) -> None:
        for i in range(1, self.n + 1, 2):
            self._odd.acquire()
            print_number(i)
            self._zero.release()


class ZeroEvenOddCondition:
    """Variant 1: one lock, one condition variable and a small state machine.

    State: step counts printed items (0 .. 2n). Even steps belong to the zero
    thread. Odd step 2i-1 prints i, owned by the odd or even thread.
    """

    def __init__(self, n: int) -> None:
        self.n = n
        self._step = 0
        self._cv = threading.Condition()

    def _run(self, owns: Callable[[int], bool], value: Callable[[int], int],
             count: int, print_number: PrintFn) -> None:
        for _ in range(count):
            with self._cv:
                # Loop guards against spurious wakeups and stale notifies.
                self._cv.wait_for(lambda: owns(self._step))
                print_number(value(self._step))
                self._step += 1
                self._cv.notify_all()

    def zero(self, print_number: PrintFn) -> None:
        self._run(lambda s: s % 2 == 0, lambda s: 0, self.n, print_number)

    def odd(self, print_number: PrintFn) -> None:
        # Step s is odd and the number (s + 1) // 2 is odd.
        self._run(lambda s: s % 2 == 1 and ((s + 1) // 2) % 2 == 1,
                  lambda s: (s + 1) // 2, (self.n + 1) // 2, print_number)

    def even(self, print_number: PrintFn) -> None:
        self._run(lambda s: s % 2 == 1 and ((s + 1) // 2) % 2 == 0,
                  lambda s: (s + 1) // 2, self.n // 2, print_number)


class OddEvenPrinter:
    """Variant 2: two threads print 1..n in order (odd thread, even thread)."""

    def __init__(self, n: int) -> None:
        self.n = n
        self._odd = threading.Semaphore(1)
        self._even = threading.Semaphore(0)

    def odd(self, print_number: PrintFn) -> None:
        for i in range(1, self.n + 1, 2):
            self._odd.acquire()
            print_number(i)
            self._even.release()

    def even(self, print_number: PrintFn) -> None:
        for i in range(2, self.n + 1, 2):
            self._even.acquire()
            print_number(i)
            self._odd.release()


class RoundRobinPrinter:
    """Variant 3: k threads print 1..n in order.

    Worker w (1-based) prints every x with (x - 1) % k == w - 1. Semaphore w
    holds the token when worker w owns the next number.
    """

    def __init__(self, n: int, k: int) -> None:
        if k < 1:
            raise ValueError("k must be at least 1")
        self.n = n
        self.k = k
        self._sems: List[threading.Semaphore] = [
            threading.Semaphore(1 if w == 0 else 0) for w in range(k)
        ]

    def worker(self, w: int, print_number: PrintFn) -> None:
        idx = w - 1
        for x in range(w, self.n + 1, self.k):
            self._sems[idx].acquire()
            print_number(x)
            self._sems[(idx + 1) % self.k].release()


def _run_threads(targets: List[Callable[[], None]], timeout: float) -> None:
    threads = [threading.Thread(target=t, daemon=True) for t in targets]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout)
        if t.is_alive():
            raise TimeoutError("a worker thread did not finish (deadlock?)")


def run_zero_even_odd(n: int, use_condition: bool = False,
                      timeout: float = 5.0) -> str:
    """Run the three workers on real threads and return the joined output."""
    out: List[str] = []
    lock = threading.Lock()

    def sink(x: int) -> None:
        with lock:
            out.append(str(x))

    obj = ZeroEvenOddCondition(n) if use_condition else ZeroEvenOdd(n)
    _run_threads([lambda: obj.zero(sink), lambda: obj.even(sink),
                  lambda: obj.odd(sink)], timeout)
    return "".join(out)


def run_odd_even(n: int, timeout: float = 5.0) -> List[int]:
    out: List[int] = []
    obj = OddEvenPrinter(n)
    _run_threads([lambda: obj.even(out.append), lambda: obj.odd(out.append)],
                 timeout)
    return out


def run_round_robin(n: int, k: int, timeout: float = 5.0) -> List[int]:
    out: List[int] = []
    obj = RoundRobinPrinter(n, k)
    _run_threads([(lambda w=w: obj.worker(w, out.append))
                  for w in range(k, 0, -1)], timeout)
    return out
