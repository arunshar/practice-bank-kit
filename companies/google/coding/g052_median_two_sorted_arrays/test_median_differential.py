"""Sort every element together and read the median or the k-th value with statistics.median and list indexing."""
from __future__ import annotations

import random
import statistics
import unittest

SEED = 20261211
BIG = 10 ** 18


def oracle_median(arrays):
    merged = sorted(x for arr in arrays for x in arr)
    if not merged:
        return None
    return float(statistics.median(merged))


def oracle_kth(a, b, k):
    merged = sorted(list(a) + list(b))
    if not 1 <= k <= len(merged):
        return None
    return merged[k - 1]


class StreamModel:
    """A plain list that keeps every number added so far."""

    def __init__(self):
        self.items = []

    def add_num(self, num):
        self.items.append(num)

    def find_median(self):
        return oracle_median([self.items])


def _sorted_list(rng, n, lo, hi, as_float=False):
    values = [rng.randint(lo, hi) for _ in range(n)]
    if as_float:
        values = [v / 4 for v in values]
    return sorted(values)


class MedianDifferential(unittest.TestCase):
    def check_two(self, a, b):
        """Compare the two-array median and every k-th value. Return the count of comparisons."""
        import solution

        before = (list(a), list(b))
        checked = 0
        want = oracle_median([a, b])
        if want is None:
            with self.assertRaises(ValueError, msg=f"two empty seed {SEED} {(a, b)!r}"):
                solution.find_median_sorted_arrays(a, b)
            checked += 1
        else:
            got = solution.find_median_sorted_arrays(a, b)
            if not isinstance(got, float) or got != want:
                self.fail(f"two-array median seed {SEED} {(a, b)!r}: got {got!r}, want {want!r}")
            checked += 1
        total = len(a) + len(b)
        for k in range(1, total + 1):
            got = solution.kth_smallest_two(a, b, k)
            want_k = oracle_kth(a, b, k)
            if got != want_k:
                self.fail(f"kth seed {SEED} {(a, b, k)!r}: got {got!r}, want {want_k!r}")
            checked += 1
        for bad_k in (0, total + 1, -1):
            with self.assertRaises(ValueError, msg=f"bad k seed {SEED} {(a, b, bad_k)!r}"):
                solution.kth_smallest_two(a, b, bad_k)
            checked += 1
        if (list(a), list(b)) != before:
            self.fail(f"inputs modified seed {SEED} {before!r} became {(a, b)!r}")
        return checked

    def check_many(self, arrays, integers):
        """Compare the many-array medians. Return the count of comparisons."""
        import solution

        before = [list(arr) for arr in arrays]
        funcs = [("heap", solution.median_k_sorted_heap)]
        if integers:
            funcs.append(("value search", solution.median_k_sorted_value_search))
        want = oracle_median(arrays)
        checked = 0
        for name, func in funcs:
            if want is None:
                with self.assertRaises(ValueError, msg=f"{name} empty seed {SEED} {arrays!r}"):
                    func(arrays)
            else:
                got = func(arrays)
                if not isinstance(got, float) or got != want:
                    self.fail(f"{name} seed {SEED} {arrays!r}: got {got!r}, want {want!r}")
            checked += 1
        if [list(arr) for arr in arrays] != before:
            self.fail(f"inputs modified seed {SEED} {before!r} became {arrays!r}")
        return checked

    def check_stream(self, ops):
        """Replay add and query steps on MedianFinder and on the list model.

        question.md states the ValueError rule only for empty array input, and neither it nor the
        MedianFinder stub says what an empty stream query should do. So a query on an empty stream
        is skipped.
        """
        import solution

        finder = solution.MedianFinder()
        model = StreamModel()
        checked = 0
        for step, op in enumerate(ops):
            if op is None:
                want = model.find_median()
                if want is None:
                    continue
                got = finder.find_median()
                if not isinstance(got, float) or got != want:
                    self.fail(f"stream seed {SEED} {ops[:step + 1]!r}: got {got!r}, want {want!r}")
                checked += 1
            else:
                finder.add_num(op)
                model.add_num(op)
        return checked

    def test_five_hundred_cases(self):
        rng = random.Random(SEED)
        checked = 0

        two_samples = [
            ([], []),
            ([], [5]),
            ([5], []),
            ([1], [2]),
            ([1, 3], [2]),
            ([1, 2], [3, 4]),
            ([1, 1], [1, 1]),
            ([1, 2, 3], [10, 11, 12, 13]),
            ([10, 11, 12, 13], [1, 2, 3]),
            ([-5, -3], [-4]),
            ([-BIG], [BIG]),
            ([-BIG, BIG], [BIG]),
            ([BIG - 1, BIG], [BIG]),
            ([0.5, 1.5], [1.0, 2.0]),
            ([1, 2, 2, 2], [2, 2, 3]),
            ([0], list(range(1, 40))),
            (list(range(1, 40)), [100]),
            ([7, 7, 7], []),
        ]
        for a, b in two_samples:
            checked += self.check_two(a, b)

        many_samples = [
            ([], True),
            ([[]], True),
            ([[], []], True),
            ([[42]], True),
            ([[1, 4, 7], [2, 5], [3, 6, 8, 9]], True),
            ([[], [2], [], [1, 3, 4]], True),
            ([[3, 3], [3], [3, 3, 3]], True),
            ([[-10, -3], [-7, -1, 0]], True),
            ([[-BIG], [BIG]], True),
            ([[-BIG, 0], [BIG]], True),
            ([[0.25, 0.75], [0.5]], False),
        ]
        for arrays, integers in many_samples:
            checked += self.check_many(arrays, integers)

        stream_samples = [
            [None, 4, None],
            [1, 2, None, 3, None],
            [5, None, 5, None, 5, None],
            [-3, None, BIG, None, -BIG, None],
            [2.5, 0.5, None],
        ]
        for ops in stream_samples:
            checked += self.check_stream(ops)

        rounds = 0
        while checked < 500 or rounds < 200:
            rounds += 1
            as_float = rng.random() < 0.25
            a = _sorted_list(rng, rng.randint(0, 7), -6, 6, as_float)
            b = _sorted_list(rng, rng.randint(0, 7), -6, 6, as_float)
            checked += self.check_two(a, b)

            integers = rng.random() < 0.75
            arrays = [
                _sorted_list(rng, rng.randint(0, 5), -8, 8, not integers)
                for _ in range(rng.randint(0, 5))
            ]
            checked += self.check_many(arrays, integers)

            ops = []
            for _ in range(rng.randint(0, 10)):
                if rng.random() < 0.4:
                    ops.append(None)
                else:
                    ops.append(rng.randint(-6, 6))
            ops.append(None)
            checked += self.check_stream(ops)


if __name__ == "__main__":
    unittest.main()
