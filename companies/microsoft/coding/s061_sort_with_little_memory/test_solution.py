"""Tests for s061. Every input file is simulated in memory."""

import random
import tracemalloc
import unittest

from solution import sort_distinct, sort_in_passes, sort_range, sort_with_repeats

TOP = 32000
BAD_VALUES = [-1, 32001, True, False, 1.0, "1"]


def reader(values):
    """Return a get_num that gives each value, then None once, then fails."""
    items = iter(list(values) + [None])

    def get_num():
        try:
            return next(items)
        except StopIteration:
            raise AssertionError("get_num was called after the end of the input")

    return get_num


def run(function, values, *extra):
    """Run a single-pass function and return what it wrote."""
    out = []
    result = function(reader(values), out.append, *extra)
    assert result is None, "the function must return nothing"
    return out


class Opener:
    """An input file that can be opened many times. It counts the passes."""

    def __init__(self, values):
        self.values = list(values)
        self.opened = 0

    def __call__(self):
        self.opened += 1
        return reader(self.values)


def run_passes(values, max_bytes):
    out = []
    opener = Opener(values)
    passes = sort_in_passes(opener, out.append, max_bytes)
    assert passes == opener.opened, "the returned pass count is wrong"
    return out, passes


def brute_force(values):
    """Repeatedly remove the smallest value that is left."""
    left = list(values)
    out = []
    while left:
        smallest = left[0]
        for value in left:
            if value < smallest:
                smallest = value
        left.remove(smallest)
        out.append(smallest)
    return out


def full_file():
    """Return a get_num for all 32,001 values, shuffled without a stored list."""
    state = {"i": 0}

    def get_num():
        i = state["i"]
        if i > TOP:
            return None
        state["i"] = i + 1
        return (i * 7919 + 5) % (TOP + 1)  # 7919 and 32001 share no factor

    return get_num


class CountingWriter:
    """Check that the output is 0, 1, 2, ... without storing it."""

    def __init__(self):
        self.next = 0

    def __call__(self, value):
        if value != self.next:
            raise AssertionError(f"wrote {value}, expected {self.next}")
        self.next += 1


def peak_memory(action):
    tracemalloc.start()
    try:
        action()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


class SortDistinctTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run(sort_distinct, [5, 32000, 0, 17]), [0, 5, 17, 32000])
        self.assertEqual(run(sort_distinct, [3, 2, 1]), [1, 2, 3])
        self.assertEqual(run(sort_distinct, [0]), [0])
        self.assertEqual(run(sort_distinct, []), [])

    def test_both_ends_and_byte_edges(self):
        self.assertEqual(run(sort_distinct, [32000]), [32000])
        values = [32000, 31999, 16, 15, 9, 8, 7, 1, 0]
        self.assertEqual(run(sort_distinct, values), values[::-1])

    def test_zero_in_the_middle_does_not_end_the_input(self):
        self.assertEqual(run(sort_distinct, [4, 0, 2]), [0, 2, 4])

    def test_bad_value_writes_nothing(self):
        for bad in BAD_VALUES:
            out = []
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sort_distinct(reader([5, 3, bad]), out.append)
            self.assertEqual(out, [])

    def test_repeat_writes_nothing(self):
        for values in ([0, 0], [32000, 4, 32000]):
            out = []
            with self.subTest(values=values), self.assertRaises(ValueError):
                sort_distinct(reader(values), out.append)
            self.assertEqual(out, [])

    def test_random_against_brute_force(self):
        rng = random.Random(61)
        for _ in range(40):
            values = rng.sample(range(TOP + 1), rng.randint(0, 120))
            self.assertEqual(run(sort_distinct, values), brute_force(values))

    def test_full_file_in_little_memory(self):
        writer = CountingWriter()
        get_num = full_file()
        peak = peak_memory(lambda: sort_distinct(get_num, writer))
        self.assertEqual(writer.next, TOP + 1)
        self.assertLess(peak, 16 * 1024)


class SortRangeTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run(sort_range, [3, -2, 0], -2, 3), [-2, 0, 3])
        self.assertEqual(run(sort_range, [-9], -9, -9), [-9])
        self.assertEqual(run(sort_range, [], 4, 4), [])

    def test_values_just_outside(self):
        for bad in (-3, 4, True):
            out = []
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sort_range(reader([0, bad]), out.append, -2, 3)
            self.assertEqual(out, [])

    def test_repeat(self):
        with self.assertRaises(ValueError):
            run(sort_range, [-1, -1], -2, 3)

    def test_bad_limits(self):
        for low, high in ((3, 2), (True, 5), (0, 5.0), (None, 5), ("0", 5)):
            with self.subTest(low=low, high=high), self.assertRaises(ValueError):
                run(sort_range, [], low, high)

    def test_random_against_brute_force(self):
        rng = random.Random(62)
        for _ in range(300):
            low = rng.randint(-40, 40)
            high = low + rng.randint(0, 40)
            values = rng.sample(range(low, high + 1), rng.randint(0, high - low + 1))
            self.assertEqual(run(sort_range, values, low, high), brute_force(values))


class SortInPassesTest(unittest.TestCase):
    def test_pass_counts(self):
        values = [32000, 0, 31999, 8000, 7999]
        for max_bytes, expected in ((4001, 1), (4000, 2), (1000, 5), (10**9, 1)):
            with self.subTest(max_bytes=max_bytes):
                out, passes = run_passes(values, max_bytes)
                self.assertEqual(out, [0, 7999, 8000, 31999, 32000])
                self.assertEqual(passes, expected)

    def test_empty_input_takes_the_same_passes(self):
        self.assertEqual(run_passes([], 1000), ([], 5))

    def test_one_byte(self):
        out, passes = run_passes([32000, 8, 7, 0], 1)
        self.assertEqual(out, [0, 7, 8, 32000])
        self.assertEqual(passes, 4001)

    def test_bad_value_writes_nothing(self):
        for bad in BAD_VALUES:
            out = []
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sort_in_passes(Opener([1, bad]), out.append, 1000)
            self.assertEqual(out, [])

    def test_repeat_in_the_last_pass(self):
        with self.assertRaises(ValueError):
            run_passes([32000, 1, 32000], 1000)

    def test_bad_limit_is_rejected_before_reading(self):
        for bad in (0, -1, True, 1.5, None):
            opener = Opener([1])
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sort_in_passes(opener, lambda value: None, bad)
            self.assertEqual(opener.opened, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(63)
        for _ in range(25):
            values = rng.sample(range(TOP + 1), rng.randint(0, 100))
            out, _ = run_passes(values, rng.randint(300, 4500))
            self.assertEqual(out, brute_force(values))

    def test_full_file_in_less_memory_than_one_pass_needs(self):
        writer = CountingWriter()
        passes = []
        peak = peak_memory(
            lambda: passes.append(sort_in_passes(full_file, writer, 500))
        )
        self.assertEqual(writer.next, TOP + 1)
        self.assertEqual(passes, [9])
        self.assertLess(peak, 4000)


class SortWithRepeatsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run(sort_with_repeats, [7, 2, 7, 7], 3), [2, 7, 7, 7])
        self.assertEqual(run(sort_with_repeats, [], 3), [])

    def test_exact_limit_and_one_more(self):
        for limit in (1, 2, 3, 4, 7, 8, 10, 300):
            for value in (0, 1, 31999, 32000):
                with self.subTest(limit=limit, value=value):
                    copies = [value] * limit
                    self.assertEqual(run(sort_with_repeats, copies, limit), copies)
                    out = []
                    with self.assertRaises(ValueError):
                        sort_with_repeats(reader(copies + [value]), out.append, limit)
                    self.assertEqual(out, [])

    def test_neighbours_do_not_mix(self):
        values = [5] * 10 + [4] * 9 + [6] * 1 + [5 + 8] * 10
        self.assertEqual(
            run(sort_with_repeats, values, 10), [4] * 9 + [5] * 10 + [6] + [13] * 10
        )

    def test_bad_arguments(self):
        for bad in (0, -1, True, 2.0, None):
            with self.subTest(limit=bad), self.assertRaises(ValueError):
                run(sort_with_repeats, [], bad)
        for bad in BAD_VALUES:
            with self.subTest(value=bad), self.assertRaises(ValueError):
                run(sort_with_repeats, [3, bad], 2)

    def test_random_against_brute_force(self):
        rng = random.Random(64)
        for _ in range(20):
            limit = rng.randint(1, 12)
            values = []
            for value in rng.sample(range(TOP + 1), 15):
                values += [value] * rng.randint(1, limit)
            rng.shuffle(values)
            self.assertEqual(run(sort_with_repeats, values, limit), brute_force(values))


class AdversarialTest(unittest.TestCase):
    def test_pass_count_at_every_divisor_edge(self):
        for passes in (1, 2, 3, 4, 7, 40):
            smallest = -(-(TOP + 1) // (8 * passes))  # fewest bytes for this count
            values = [TOP, 0] + [8 * smallest * i for i in range(1, passes)]
            values = sorted(set(values), reverse=True)
            with self.subTest(passes=passes):
                self.assertEqual(run_passes(values, smallest), (values[::-1], passes))
                self.assertEqual(run_passes([], smallest - 1), ([], passes + 1))

    def test_no_number_is_written_before_the_input_ends(self):
        for function, extra in ((sort_distinct, ()), (sort_range, (0, 9)),
                                (sort_with_repeats, (2,))):
            out = []
            source = reader([1, 2, 3, 0])

            def get_num():
                self.assertEqual(out, [])
                return source()

            function(get_num, out.append, *extra)
            self.assertEqual(out, [0, 1, 2, 3])

    def test_range_far_from_zero(self):
        low = -(10**15)
        values = [low + 16, low, low + 7, low + 8]
        self.assertEqual(run(sort_range, values, low, low + 16), sorted(values))


if __name__ == "__main__":
    unittest.main()
