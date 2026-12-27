import random
import threading
import time
import unittest

from solution import (
    ZeroEvenOdd,
    ZeroEvenOddCondition,
    expected_sequence,
    run_odd_even,
    run_round_robin,
    run_zero_even_odd,
)


def brute_force(n: int) -> str:
    out = []
    for i in range(1, n + 1):
        out.append("0")
        out.append(str(i))
    return "".join(out)


def run_with_jitter(cls, n: int, rng: random.Random) -> str:
    """Start threads in a random order and add tiny random sleeps."""
    out = []
    lock = threading.Lock()
    delays = [rng.random() * 0.0005 for _ in range(4 * n + 4)]
    counter = [0]

    def sink(x: int) -> None:
        with lock:
            out.append(str(x))
            d = delays[counter[0] % len(delays)]
            counter[0] += 1
        time.sleep(d)

    obj = cls(n)
    targets = [lambda: obj.zero(sink), lambda: obj.even(sink),
               lambda: obj.odd(sink)]
    rng.shuffle(targets)
    threads = [threading.Thread(target=t, daemon=True) for t in targets]
    for t in threads:
        t.start()
        time.sleep(rng.random() * 0.001)
    for t in threads:
        t.join(5)
        assert not t.is_alive(), "deadlock"
    return "".join(out)


class TestZeroEvenOdd(unittest.TestCase):
    def test_examples(self):
        for n, want in [(2, "0102"), (5, "0102030405"), (1, "01")]:
            for cond in (False, True):
                self.assertEqual(run_zero_even_odd(n, cond), want)

    def test_zero(self):
        self.assertEqual(run_zero_even_odd(0), "")
        self.assertEqual(run_zero_even_odd(0, True), "")

    def test_expected_sequence(self):
        for n in range(0, 30):
            self.assertEqual(expected_sequence(n), brute_force(n))

    def test_large(self):
        n = 1000
        self.assertEqual(run_zero_even_odd(n), brute_force(n))
        self.assertEqual(run_zero_even_odd(n, True), brute_force(n))

    def test_randomized_against_brute_force(self):
        rng = random.Random(1116)
        for _ in range(20):
            n = rng.randint(1, 25)
            for cls in (ZeroEvenOdd, ZeroEvenOddCondition):
                self.assertEqual(run_with_jitter(cls, n, rng), brute_force(n))


class TestVariants(unittest.TestCase):
    def test_odd_even(self):
        for n in [0, 1, 2, 7, 100]:
            self.assertEqual(run_odd_even(n), list(range(1, n + 1)))

    def test_round_robin(self):
        rng = random.Random(7)
        for k in [1, 2, 3, 5]:
            for n in [0, 1, k, 3 * k + 1]:
                self.assertEqual(run_round_robin(n, k), list(range(1, n + 1)))
        for _ in range(10):
            n, k = rng.randint(0, 60), rng.randint(1, 8)
            self.assertEqual(run_round_robin(n, k), list(range(1, n + 1)))

    def test_round_robin_more_threads_than_numbers(self):
        self.assertEqual(run_round_robin(3, 6), [1, 2, 3])

    def test_round_robin_bad_k(self):
        with self.assertRaises(ValueError):
            run_round_robin(5, 0)


class TestAdversarialReview(unittest.TestCase):
    """Added in adversarial review: every thread start order, and a slow zero thread."""

    def _run(self, cls, n, order, zero_delay=0.0):
        out = []
        lock = threading.Lock()

        def sink(x):
            with lock:
                out.append(str(x))

        obj = cls(n)

        def zero():
            time.sleep(zero_delay)
            obj.zero(sink)

        workers = {"z": zero, "e": lambda: obj.even(sink), "o": lambda: obj.odd(sink)}
        threads = [threading.Thread(target=workers[c], daemon=True) for c in order]
        for t in threads:
            t.start()
        for t in threads:
            t.join(5)
            self.assertFalse(t.is_alive(), "deadlock")
        return "".join(out)

    def test_all_start_orders(self):
        import itertools
        for order in itertools.permutations("zeo"):
            for cls in (ZeroEvenOdd, ZeroEvenOddCondition):
                for n in (1, 2, 3, 8):
                    self.assertEqual(self._run(cls, n, order), brute_force(n), (order, cls, n))

    def test_number_threads_start_long_before_zero(self):
        for cls in (ZeroEvenOdd, ZeroEvenOddCondition):
            self.assertEqual(self._run(cls, 4, "eoz", zero_delay=0.05), "01020304")


if __name__ == "__main__":
    unittest.main()
