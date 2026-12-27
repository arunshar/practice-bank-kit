"""Tests for b094. Run with: practicebank test b094 --target solution"""
import math
import random
import tracemalloc
import unittest

from solution import (
    introsort,
    quicksort,
    quicksort_hoare,
    quicksort_in_place,
    quicksort_range,
    quicksort_stable,
)

NAN = float("nan")

EXAMPLES = [
    ([9, 4, 7, 1, 8], [1, 4, 7, 8, 9]),
    ([5, 2, 5, 5, 1, 2], [1, 2, 2, 5, 5, 5]),
    ([-3, 0, -8, 2.5], [-8, -3, 0, 2.5]),
    ([4, 4, 4, 4], [4, 4, 4, 4]),
    ([], []),
]


def brute_sort(values):
    """Selection by repeated minimum. The earliest minimum goes first."""
    rest = list(values)
    out = []
    while rest:
        best = 0
        for i in range(1, len(rest)):
            if rest[i] < rest[best]:
                best = i
        out.append(rest.pop(best))
    return out


def brute_stable(records, key, reverse):
    """Insertion sort that never moves a record past an equal key."""
    out = []
    for record in records:
        pos = len(out)
        while pos > 0 and (
            key(out[pos - 1]) < key(record) if reverse
            else key(out[pos - 1]) > key(record)
        ):
            pos -= 1
        out.insert(pos, record)
    return out


def first_index(lo, hi):
    return lo


def last_index(lo, hi):
    return hi


def middle_index(lo, hi):
    return (lo + hi) // 2


def in_place_as_function(sorter):
    """Turn an in-place sorter into one that returns a list."""
    def run(values):
        data = list(values)
        returned = sorter(data)
        if returned is not None:
            raise AssertionError("an in-place sort must return None")
        return data
    return run


SORTERS = {
    "quicksort": lambda values: quicksort(values),
    "quicksort_in_place": in_place_as_function(quicksort_in_place),
    "quicksort_range": in_place_as_function(
        lambda data: quicksort_range(data, 0, len(data) - 1)),
    "quicksort_hoare": in_place_as_function(quicksort_hoare),
    "introsort": in_place_as_function(introsort),
    "quicksort_stable": lambda values: quicksort_stable(values),
}

PIVOT_SORTERS = {
    "quicksort_in_place": quicksort_in_place,
    "quicksort_hoare": quicksort_hoare,
}


class Counted:
    """A number that counts the order comparisons made on it."""

    count = 0

    def __init__(self, value):
        self.value = value

    def __lt__(self, other):
        Counted.count += 1
        return self.value < other.value

    def __gt__(self, other):
        Counted.count += 1
        return self.value > other.value


def count_comparisons(sorter, values):
    data = [Counted(v) for v in values]
    Counted.count = 0
    sorter(data)
    return Counted.count, [item.value for item in data]


class Adversary:
    """Chooses values during the sort so that each pivot turns out small.

    Values start undecided and larger than every decided value. When two
    undecided items meet, one becomes the next smallest value. The answers
    stay consistent, so the finished values form a real slow input.
    """

    def __init__(self, n):
        self.undecided = n
        self.value = [n] * n
        self.next_value = 0
        self.candidate = None
        self.count = 0
        self.items = [AdversaryItem(self, i) for i in range(n)]

    def less(self, x, y):
        self.count += 1
        value = self.value
        if value[x] == value[y] == self.undecided and x != y:
            frozen = x if x == self.candidate else y
            value[frozen] = self.next_value
            self.next_value += 1
        if value[x] == self.undecided:
            self.candidate = x
        elif value[y] == self.undecided:
            self.candidate = y
        return value[x] < value[y]


class AdversaryItem:
    def __init__(self, owner, index):
        self.owner = owner
        self.index = index

    def __lt__(self, other):
        return self.owner.less(self.index, other.index)

    def __gt__(self, other):
        return self.owner.less(other.index, self.index)


class TestEverySorter(unittest.TestCase):
    def check(self, values, expected=None):
        expected = brute_sort(values) if expected is None else expected
        for name, sorter in SORTERS.items():
            with self.subTest(sorter=name, values=values[:20]):
                self.assertEqual(sorter(values), expected)

    def test_examples(self):
        for values, expected in EXAMPLES:
            self.check(values, expected)

    def test_tiny_inputs(self):
        for values in ([7], [1, 2], [2, 1], [3, 3], [2, 1, 2], [3, 1, 2]):
            self.check(values)

    def test_every_short_array(self):
        # All arrays of length 0 to 5 over three values.
        arrays = [[]]
        for _ in range(5):
            arrays += [a + [v] for a in arrays if len(a) == len(arrays[-1])
                       for v in (0, 1, 2)]
        self.assertEqual(len(arrays), 364)
        for values in arrays:
            self.check(values)

    def test_shapes_around_the_insertion_cutoff(self):
        for n in (15, 16, 17, 18, 33, 64):
            self.check(list(range(n)))
            self.check(list(range(n, 0, -1)))
            self.check([5] * n)
            self.check([i % 2 for i in range(n)])
            self.check(list(range(n)) + list(range(n, 0, -1)))

    def test_large_and_mixed_numbers(self):
        self.check([10**30, -10**30, 0, 1.5, -1.5, 10**30 - 1])
        self.check([float("inf"), 3, float("-inf"), 0.1, 3])

    def test_signed_zeros_are_equal(self):
        self.check([0.0, -0.0, -1, 0], [-1, 0, 0, 0])

    def test_random_against_brute_force(self):
        rng = random.Random(94)
        for _ in range(400):
            n = rng.randint(0, 60)
            top = rng.choice([1, 3, 10, 1000])
            self.check([rng.randint(-top, top) for _ in range(n)])

    def test_nan_is_rejected_before_any_move(self):
        for values in ([NAN], [3, NAN, 1], [2, 1, NAN]):
            for name, sorter in SORTERS.items():
                with self.subTest(sorter=name, values=values):
                    with self.assertRaises(ValueError):
                        sorter(values)
        for sorter in (quicksort_in_place, quicksort_hoare, introsort):
            data = [3, 1, 2, NAN]
            with self.assertRaises(ValueError):
                sorter(data)
            self.assertEqual(data[:3], [3, 1, 2])


class TestContracts(unittest.TestCase):
    def test_copying_versions_leave_the_input_alone(self):
        for sorter in (quicksort, quicksort_stable):
            values = [3, 1, 2]
            result = sorter(values)
            self.assertEqual(values, [3, 1, 2])
            self.assertIsNot(result, values)

    def test_quicksort_accepts_a_tuple(self):
        self.assertEqual(quicksort((3, 1, 2)), [1, 2, 3])

    def test_fixed_pivot_rules_still_sort(self):
        rng = random.Random(7)
        for _ in range(150):
            values = [rng.randint(0, 12) for _ in range(rng.randint(0, 25))]
            expected = brute_sort(values)
            for rule in (first_index, last_index, middle_index):
                for name, sorter in PIVOT_SORTERS.items():
                    with self.subTest(sorter=name, rule=rule.__name__):
                        data = list(values)
                        sorter(data, rule)
                        self.assertEqual(data, expected)
                self.assertEqual(
                    quicksort_stable(values, choose_index=rule), expected)

    def test_bad_pivot_index_is_rejected(self):
        bad_rules = [lambda lo, hi: lo - 1, lambda lo, hi: hi + 1]
        for rule in bad_rules:
            for sorter in (quicksort, quicksort_in_place, quicksort_hoare):
                with self.assertRaises(ValueError):
                    sorter([3, 1, 2], rule)
            with self.assertRaises(ValueError):
                quicksort_stable([3, 1, 2], choose_index=rule)


class TestRange(unittest.TestCase):
    def test_only_the_range_changes(self):
        data = [9, 8, 7, 6, 5, 4]
        quicksort_range(data, 1, 4)
        self.assertEqual(data, [9, 5, 6, 7, 8, 4])

    def test_empty_and_single_ranges(self):
        for lo, hi in ((0, -1), (1, 0), (3, 2), (0, 0), (2, 2)):
            data = [3, 2, 1]
            quicksort_range(data, lo, hi)
            self.assertEqual(data, [3, 2, 1])
        empty = []
        quicksort_range(empty, 0, -1)
        self.assertEqual(empty, [])

    def test_bad_ranges(self):
        bad = [(-1, 2), (0, 3), (2, 0), (0, -2), (4, 3), (0, 1.0),
               (False, 2), (0, True), (None, 2)]
        for lo, hi in bad:
            with self.subTest(lo=lo, hi=hi):
                data = [3, 2, 1]
                with self.assertRaises(ValueError):
                    quicksort_range(data, lo, hi)
                self.assertEqual(data, [3, 2, 1])

    def test_nan_outside_the_range_is_ignored(self):
        data = [NAN, 2, 1, NAN]
        quicksort_range(data, 1, 2)
        self.assertEqual(data[1:3], [1, 2])
        for lo, hi in ((0, 2), (1, 3)):
            with self.assertRaises(ValueError):
                quicksort_range(data, lo, hi)

    def test_random_ranges(self):
        rng = random.Random(11)
        for _ in range(400):
            n = rng.randint(1, 20)
            data = [rng.randint(0, 9) for _ in range(n)]
            lo = rng.randint(0, n - 1)
            hi = rng.randint(lo, n - 1)
            expected = data[:lo] + brute_sort(data[lo:hi + 1]) + data[hi + 1:]
            quicksort_range(data, lo, hi)
            self.assertEqual(data, expected)


class TestStable(unittest.TestCase):
    RECORDS = [("b", 2), ("a", 1), ("c", 2), ("d", 1), ("e", 3)]

    def test_ties_keep_input_order(self):
        self.assertEqual(
            quicksort_stable(self.RECORDS, key=lambda r: r[1]),
            [("a", 1), ("d", 1), ("b", 2), ("c", 2), ("e", 3)])

    def test_reverse_also_keeps_tie_order(self):
        self.assertEqual(
            quicksort_stable(self.RECORDS, key=lambda r: r[1], reverse=True),
            [("e", 3), ("b", 2), ("c", 2), ("a", 1), ("d", 1)])

    def test_nan_key_is_rejected(self):
        with self.assertRaises(ValueError):
            quicksort_stable(["x", "y"], key=lambda _: NAN)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(400):
            records = [(rng.randint(0, 6), i)
                       for i in range(rng.randint(0, 40))]
            for reverse in (False, True):
                self.assertEqual(
                    quicksort_stable(records, lambda r: r[0], reverse),
                    brute_stable(records, lambda r: r[0], reverse))


class TestCost(unittest.TestCase):
    N = 2000

    def test_ordered_inputs_stay_fast_with_random_pivots(self):
        n = self.N
        shapes = {
            "ascending": list(range(n)),
            "descending": list(range(n, 0, -1)),
            "organ pipe": list(range(n // 2)) + list(range(n // 2, 0, -1)),
        }
        limit = 6 * n * math.log2(n)   # far below n * n / 2
        for shape, values in shapes.items():
            for name, sorter in PIVOT_SORTERS.items():
                with self.subTest(shape=shape, sorter=name):
                    rule = random.Random(3).randint
                    count, out = count_comparisons(
                        lambda data: sorter(data, rule), values)
                    self.assertEqual(out, sorted(values))
                    self.assertLess(count, limit)

    def test_default_pivot_is_not_a_fixed_position(self):
        # A fixed first, middle or last pivot is quadratic on one of these.
        n = self.N
        for name, sorter in PIVOT_SORTERS.items():
            for values in (list(range(n)), list(range(n, 0, -1))):
                with self.subTest(sorter=name):
                    count, _ = count_comparisons(sorter, values)
                    self.assertLess(count, 10 * n * math.log2(n))

    def test_equal_values(self):
        n = self.N
        # Three-way partition: one pass, with at most two tests per item.
        count, _ = count_comparisons(quicksort_in_place, [1] * n)
        self.assertLessEqual(count, 2 * n)
        # Hoare: stopping on equal values splits the range near the middle.
        count, _ = count_comparisons(quicksort_hoare, [1] * n)
        self.assertLess(count, 3 * n * math.log2(n))

    def test_introsort_survives_an_adversary(self):
        n = 2048
        limit = 10 * n * math.log2(n)
        adversary = Adversary(n)
        introsort(adversary.items)
        self.assertLess(adversary.count, limit)
        values = [adversary.value[item.index] for item in adversary.items]
        self.assertEqual(values, sorted(values))
        # The same adversary makes a sort without a budget quadratic.
        weak = Adversary(n)
        quicksort_in_place(weak.items, middle_index)
        self.assertGreater(weak.count, 3 * limit)

    def test_introsort_fallback_sorts_correctly(self):
        # Many sizes, so that the heap sort step sees odd and even ranges.
        rng = random.Random(12)
        for n in range(60, 260):
            adversary = Adversary(n)
            order = list(adversary.items)
            introsort(adversary.items)
            slow_input = [adversary.value[item.index] for item in order]
            self.assertEqual(sorted(slow_input), [
                adversary.value[item.index] for item in adversary.items])
            # Shuffle the largest values among their own positions. The early
            # pivots stay small, so the heap sort step gets a random order.
            top = [i for i, v in enumerate(slow_input) if v >= n // 2]
            for _ in range(3):
                moved = [slow_input[i] for i in top]
                rng.shuffle(moved)
                values = list(slow_input)
                for i, value in zip(top, moved):
                    values[i] = value
                introsort(values)
                self.assertEqual(values, sorted(slow_input))

    def test_extra_memory_is_small_even_with_bad_pivots(self):
        # The first-index rule on ordered input gives the most uneven splits.
        n = 1500
        for name, sorter in PIVOT_SORTERS.items():
            for values in (list(range(n)), list(range(n, 0, -1))):
                with self.subTest(sorter=name):
                    data = list(values)
                    tracemalloc.start()
                    try:
                        sorter(data, first_index)
                        _, peak = tracemalloc.get_traced_memory()
                    finally:
                        tracemalloc.stop()
                    self.assertEqual(data, sorted(values))
                    # A copy of the list alone needs 8 * n = 12000 bytes.
                    self.assertLess(peak, 6000)

    def test_large_input(self):
        rng = random.Random(1)
        values = [rng.randint(-10**6, 10**6) for _ in range(30000)]
        for name, sorter in SORTERS.items():
            with self.subTest(sorter=name):
                self.assertEqual(sorter(values), sorted(values))


class TestAdversarial(unittest.TestCase):
    def test_integers_beyond_float_precision(self):
        # A cast to float would merge the neighbors of 2**53.
        base = 2**53
        values = [base + 2, base + 1, base, -base - 1, -base, base + 3]
        expected = [-base - 1, -base, base, base + 1, base + 2, base + 3]
        for name, sorter in SORTERS.items():
            with self.subTest(sorter=name):
                self.assertEqual(sorter(values), expected)

    def test_extreme_values_repeated_at_both_ends(self):
        rng = random.Random(1094)
        for n in range(2, 40):
            values = [-1] * (n // 2) + [rng.randint(-1, 1)] + [1] * (n // 2)
            for data in (values, values[::-1]):
                for name, sorter in SORTERS.items():
                    with self.subTest(sorter=name, n=n):
                        self.assertEqual(sorter(data), brute_sort(data))

    def test_stable_sort_with_the_worst_pivots_does_not_recurse(self):
        records = [(i // 2, i) for i in range(4000)]
        self.assertEqual(
            quicksort_stable(records, lambda r: r[0], choose_index=first_index),
            records)

    def test_stable_sort_calls_the_key_once_per_record(self):
        calls = []

        def key(record):
            calls.append(record)
            return -record

        self.assertEqual(quicksort_stable([1, 3, 2, 3], key), [3, 3, 2, 1])
        self.assertEqual(calls, [1, 3, 2, 3])


if __name__ == "__main__":
    unittest.main()
