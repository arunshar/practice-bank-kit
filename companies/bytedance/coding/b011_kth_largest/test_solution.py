"""Tests for b011. The brute force is a full descending sort."""
import random
import unittest

from solution import (
    find_kth_largest,
    find_kth_largest_in_place,
    find_kth_largest_introselect,
    find_kth_largest_linear,
    kth_largest_counting,
    kth_largest_distinct,
    kth_largest_read_only,
    kth_largest_stream,
    top_k_largest,
)

# Every function here answers the base question, where repeats count.
BASE_SOLVERS = [
    find_kth_largest,
    lambda nums, k: find_kth_largest_in_place(list(nums), k),
    find_kth_largest_linear,
    find_kth_largest_introselect,
    kth_largest_counting,
    kth_largest_read_only,
    kth_largest_stream,
]


def brute_force(nums, k):
    return sorted(nums, reverse=True)[k - 1]


class CountingInt:
    """An integer that counts how often two values are compared."""

    comparisons = 0

    def __init__(self, value):
        self.value = value

    def difference(self, other):
        CountingInt.comparisons += 1
        return self.value - other.value

    def __lt__(self, other):
        return self.difference(other) < 0

    def __gt__(self, other):
        return self.difference(other) > 0

    def __le__(self, other):
        return self.difference(other) <= 0

    def __ge__(self, other):
        return self.difference(other) >= 0

    def __eq__(self, other):
        return self.difference(other) == 0


class AdversaryInt(CountingInt):
    """A value that is fixed only when a comparison forces the choice.

    An open value counts as larger than every fixed value. When two open
    values meet, one of them gets the smallest number not used so far. The
    partition compares each item with the pivot, so the pivot soon becomes the
    smallest open item, whichever index the pivot rule picked.
    """

    next_value = 0
    candidate = None

    def __init__(self):
        super().__init__(None)

    def difference(self, other):
        CountingInt.comparisons += 1
        if self is other:
            return 0
        if self.value is None and other.value is None:
            chosen = self if self is AdversaryInt.candidate else other
            chosen.value = AdversaryInt.next_value
            AdversaryInt.next_value += 1
        if self.value is None:
            AdversaryInt.candidate = self
            return 1
        if other.value is None:
            AdversaryInt.candidate = other
            return -1
        return self.value - other.value


def count_comparisons(solver, values, k):
    """Return the answer as an int and the number of comparisons used."""
    CountingInt.comparisons = 0
    answer = solver([CountingInt(value) for value in values], k)
    return answer.value, CountingInt.comparisons


def count_against_adversary(solver, size):
    """Ask for the maximum of adversary items.

    Return the comparison count and whether the answer was the maximum.
    """
    CountingInt.comparisons = 0
    AdversaryInt.next_value = 0
    AdversaryInt.candidate = None
    items = [AdversaryInt() for _ in range(size)]
    answer = solver(items, 1)
    used = CountingInt.comparisons
    still_open = [item for item in items if item.value is None]
    correct = len(still_open) == 1 and still_open[0] is answer
    return used, correct


class BaseProblemTests(unittest.TestCase):
    def check_all(self, nums, k, expected):
        for index, solver in enumerate(BASE_SOLVERS):
            with self.subTest(solver=index, nums=nums, k=k):
                self.assertEqual(solver(nums, k), expected)

    def test_example_1_plain_array(self):
        self.check_all([7, 2, 9, 4, 1], 2, 7)

    def test_example_2_repeats_count(self):
        self.check_all([5, 8, 8, 3], 2, 8)
        self.check_all([5, 8, 8, 3], 3, 5)

    def test_example_3_negative_values(self):
        self.check_all([-4, -1, -7], 3, -7)

    def test_example_4_one_item(self):
        self.check_all([6], 1, 6)

    def test_every_rank_of_a_small_array(self):
        nums = [3, -2, 3, 0, 11, -2, 5]
        for k, expected in enumerate([11, 5, 3, 3, 0, -2, -2], start=1):
            self.check_all(nums, k, expected)

    def test_two_items_in_both_orders(self):
        for nums in ([1, 2], [2, 1]):
            self.check_all(nums, 1, 2)
            self.check_all(nums, 2, 1)

    def test_all_equal(self):
        for k in (1, 25, 50):
            self.check_all([4] * 50, k, 4)

    def test_sorted_and_reversed(self):
        ascending = list(range(100))
        for k in (1, 2, 50, 99, 100):
            self.check_all(ascending, k, 100 - k)
            self.check_all(ascending[::-1], k, 100 - k)

    def test_random_against_sort(self):
        rng = random.Random(11)
        for _ in range(1500):
            size = rng.randint(1, 40)
            spread = rng.choice([1, 3, 50, 1000])
            nums = [rng.randint(-spread, spread) for _ in range(size)]
            k = rng.choice([1, size, rng.randint(1, size)])
            self.check_all(nums, k, brute_force(nums, k))

    def test_medium_arrays_against_sort(self):
        rng = random.Random(12)
        for size in (124, 125, 126, 3000):
            nums = [rng.randint(-500, 500) for _ in range(size)]
            for k in (1, size // 2, size):
                self.check_all(nums, k, brute_force(nums, k))


class InputRuleTests(unittest.TestCase):
    def test_bad_ranks_raise(self):
        solvers = BASE_SOLVERS + [top_k_largest, kth_largest_distinct]
        for index, solver in enumerate(solvers):
            for nums, k in (
                ([1, 2, 3], 0),
                ([1, 2, 3], -1),
                ([1, 2, 3], 4),
                ([1, 2, 3], 1.5),
                ([1, 2, 3], True),
                ([], 1),
                ([], 0),
            ):
                with self.subTest(solver=index, nums=nums, k=k):
                    with self.assertRaises(ValueError):
                        solver(nums, k)

    def test_copying_versions_leave_the_input_alone(self):
        original = [9, 1, 8, 2, 7, 3, 7]
        for solver in (
            find_kth_largest,
            find_kth_largest_linear,
            find_kth_largest_introselect,
            kth_largest_counting,
            kth_largest_read_only,
            kth_largest_stream,
            kth_largest_distinct,
            top_k_largest,
        ):
            nums = list(original)
            solver(nums, 3)
            self.assertEqual(nums, original)

    def test_a_tuple_is_accepted(self):
        for solver in BASE_SOLVERS:
            self.assertEqual(solver((4, 6, 5), 2), 5)


class InPlaceTests(unittest.TestCase):
    def test_array_is_split_around_the_answer(self):
        rng = random.Random(13)
        for _ in range(300):
            nums = [rng.randint(0, 9) for _ in range(rng.randint(1, 30))]
            k = rng.randint(1, len(nums))
            work = list(nums)
            answer = find_kth_largest_in_place(work, k, rng)
            self.assertEqual(sorted(work), sorted(nums))
            self.assertEqual(work[k - 1], answer)
            self.assertTrue(all(value >= answer for value in work[:k]))
            self.assertTrue(all(value <= answer for value in work[k:]))


class RunningTimeTests(unittest.TestCase):
    """These tests count comparisons, so machine speed does not matter."""

    def test_random_pivots_can_be_forced_to_quadratic(self):
        # The adversary reacts to the run. A fixed input cannot do that.
        size = 400
        used, correct = count_against_adversary(find_kth_largest, size)
        self.assertTrue(correct)
        self.assertGreater(used, size * size // 2)

    def test_worst_case_versions_stay_linear_against_the_adversary(self):
        size = 4000
        for solver in (find_kth_largest_linear, find_kth_largest_introselect):
            used, correct = count_against_adversary(solver, size)
            self.assertTrue(correct)
            self.assertLess(used, 50 * size)

    def test_median_of_medians_stays_linear(self):
        rng = random.Random(14)
        size = 5000
        shuffled = list(range(size))
        rng.shuffle(shuffled)
        organ_pipe = list(range(size // 2)) + list(range(size // 2, 0, -1))
        for values in (list(range(size)), shuffled, organ_pipe):
            for k in (1, size // 2, size):
                answer, used = count_comparisons(
                    find_kth_largest_linear, values, k
                )
                self.assertEqual(answer, brute_force(values, k))
                self.assertLess(used, 30 * size)

    def test_all_equal_needs_one_pass(self):
        size = 2000
        _, used = count_comparisons(find_kth_largest, [7] * size, size // 2)
        self.assertLessEqual(used, 2 * size)

    def test_large_array_does_not_hit_the_recursion_limit(self):
        nums = list(range(50_000))
        for solver in (find_kth_largest, find_kth_largest_linear):
            self.assertEqual(solver(nums, 50_000), 0)


class VariantTests(unittest.TestCase):
    def test_top_k_matches_sort(self):
        rng = random.Random(15)
        for _ in range(300):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(1, 25))]
            k = rng.randint(1, len(nums))
            self.assertEqual(
                sorted(top_k_largest(nums, k, rng), reverse=True),
                sorted(nums, reverse=True)[:k],
            )

    def test_distinct_values(self):
        self.assertEqual(kth_largest_distinct([5, 8, 8, 3], 2), 5)
        self.assertEqual(kth_largest_distinct([5, 8, 8, 3], 3), 3)
        with self.assertRaises(ValueError):
            kth_largest_distinct([5, 8, 8, 3], 4)

    def test_counting_range_limit(self):
        self.assertEqual(kth_largest_counting([10, 14], 2, max_range=5), 10)
        with self.assertRaises(ValueError):
            kth_largest_counting([10, 15], 2, max_range=5)

    def test_read_only_with_a_wide_range(self):
        nums = [-(10**18), 10**18, 0, 1, -1]
        for k in range(1, 6):
            self.assertEqual(
                kth_largest_read_only(nums, k), brute_force(nums, k)
            )

    def test_stream_accepts_a_generator(self):
        # The values 0, 7, 14, ... modulo 101 visit 0..100 once each.
        for k in (1, 2, 50, 51, 101):
            stream = ((7 * step) % 101 for step in range(101))
            self.assertEqual(kth_largest_stream(stream, k), 101 - k)

    def test_stream_that_is_too_short(self):
        with self.assertRaises(ValueError):
            kth_largest_stream(iter([1, 2]), 3)


class AdversarialTests(unittest.TestCase):
    def test_neighbors_that_a_float_cannot_tell_apart(self):
        # float(10**18 + 1) == float(10**18), so a midpoint computed with "/" fails here.
        for base in (10**18, -(10**18)):
            nums = [base + 1, base, base + 2, base + 1]
            for solver in BASE_SOLVERS:
                got = [solver(nums, k) for k in (1, 2, 3, 4)]
                self.assertEqual(got, [base + 2, base + 1, base + 1, base])

    def test_stream_lengths_around_a_full_buffer(self):
        # The buffer is cut at 2k values, and again after each k more arrivals.
        rng = random.Random(16)
        for k in (1, 2, 3, 7):
            for size in range(k, 5 * k + 2):
                nums = [rng.randint(-2, 2) for _ in range(size)]
                self.assertEqual(
                    kth_largest_stream(iter(nums), k), brute_force(nums, k)
                )

    def test_two_values_at_the_border_between_them(self):
        # Ranks 1..size//2 are 1 and the rest are 0, so an off-by-one is visible.
        size = 2000
        nums = [step % 2 for step in range(size)]
        for solver in BASE_SOLVERS:
            self.assertEqual(solver(nums, size // 2), 1)
            self.assertEqual(solver(nums, size // 2 + 1), 0)


if __name__ == "__main__":
    unittest.main()
