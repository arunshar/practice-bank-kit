import random
import unittest
from itertools import combinations

from solution import (
    SequenceTracker,
    longest_for_each_k,
    longest_ordered_subsequence,
    longest_sequence,
    longest_sequence_faster,
    longest_sequence_values,
    longest_sequence_with_repeats,
)

# (nums, k, expected) for the base problem.
EXAMPLES = [
    ([100, 4, 200, 1, 3, 2], 1, 4),
    ([10, 4, 20, 1, 3, 12], 2, 3),
    ([8, 2, 9, 3, 10, 40], 1, 3),
    ([5, 5, 5, 7], 2, 2),
    ([-3, 0, 3], 3, 3),
    ([-3, 0, 3], 2, 1),
    ([], 4, 0),
]


def brute_component(items, k):
    """Largest group of positions linked by steps of at most k."""
    unseen = set(range(len(items)))
    best = 0
    while unseen:
        stack = [unseen.pop()]
        size = 0
        while stack:
            i = stack.pop()
            size += 1
            near = [j for j in unseen if abs(items[i] - items[j]) <= k]
            unseen.difference_update(near)
            stack.extend(near)
        best = max(best, size)
    return best


def brute_row(values, k):
    """Longest row by trying every arrangement of the distinct values."""
    values = list(set(values))

    def extend(last, rest):
        best = 0
        for v in rest:
            if last is None or abs(v - last) <= k:
                best = max(best, 1 + extend(v, [w for w in rest if w != v]))
        return best

    return extend(None, values)


def brute_ordered(nums, k):
    for size in range(len(nums), 0, -1):
        for pick in combinations(nums, size):
            if all(abs(a - b) <= k for a, b in zip(pick, pick[1:])):
                return size
    return 0


class BaseTests(unittest.TestCase):
    def check(self, nums, k, expected):
        with self.subTest(nums=nums, k=k):
            self.assertEqual(longest_sequence(nums, k), expected)
            self.assertEqual(longest_sequence_faster(nums, k), expected)

    def test_examples(self):
        for nums, k, expected in EXAMPLES:
            self.check(nums, k, expected)

    def test_single_value(self):
        self.check([7], 0, 1)
        self.check([7, 7, 7], 5, 1)

    def test_zero_gap(self):
        self.check([1, 2, 3, 3], 0, 1)

    def test_step_of_exactly_k_and_one_more(self):
        self.check([0, 5, 10, 15], 5, 4)
        self.check([0, 6, 12, 18], 5, 1)
        self.check([4, 5, 9, 10, 16], 5, 4)

    def test_negative_values_and_zero_crossing(self):
        self.check([-7, -5, -1, 1, 3], 2, 3)
        self.check([-1, 0, 1], 1, 3)

    def test_last_run_is_the_longest(self):
        self.check([1, 2, 50, 51, 52, 53], 1, 4)

    def test_large_k_joins_everything(self):
        self.check([-10**9, 0, 10**9], 10**9, 3)

    def test_input_is_not_changed(self):
        nums = [3, 1, 2, 3]
        for function in (
            longest_sequence,
            longest_sequence_faster,
            longest_sequence_with_repeats,
            longest_sequence_values,
            longest_ordered_subsequence,
        ):
            function(nums, 1)
            self.assertEqual(nums, [3, 1, 2, 3])
        longest_for_each_k(nums, [1])
        self.assertEqual(nums, [3, 1, 2, 3])

    def test_negative_k_is_rejected(self):
        for function in (
            longest_sequence,
            longest_sequence_faster,
            longest_sequence_with_repeats,
            longest_sequence_values,
            longest_ordered_subsequence,
        ):
            for nums in ([], [1, 2]):
                with self.assertRaises(ValueError):
                    function(nums, -1)
        with self.assertRaises(ValueError):
            longest_for_each_k([1, 2], [1, -1])
        with self.assertRaises(ValueError):
            longest_for_each_k([], [-1])
        with self.assertRaises(ValueError):
            SequenceTracker(-1)

    def test_random_against_every_arrangement(self):
        rng = random.Random(106)
        for _ in range(300):
            nums = [rng.randint(-8, 8) for _ in range(rng.randint(0, 6))]
            k = rng.randint(0, 5)
            self.check(nums, k, brute_row(nums, k))

    def test_random_against_linked_groups(self):
        rng = random.Random(1061)
        for _ in range(1500):
            reach = rng.choice([10, 40, 200])
            nums = [rng.randint(-reach, reach) for _ in range(rng.randint(0, 25))]
            k = rng.randint(0, 12)
            self.check(nums, k, brute_component(list(set(nums)), k))

    def test_gap_of_one_matches_successive_integers(self):
        rng = random.Random(1067)
        for _ in range(500):
            nums = [rng.randint(-15, 15) for _ in range(rng.randint(0, 25))]
            present = set(nums)
            expected = 0
            for start in present:
                end = start
                while end in present:
                    end += 1
                expected = max(expected, end - start)
            self.check(nums, 1, expected)

    def test_large_input(self):
        nums = [3 * i for i in range(100_000)]
        random.Random(5).shuffle(nums)
        self.check(nums, 3, 100_000)
        self.check(nums, 2, 1)


class VariantTests(unittest.TestCase):
    def test_repeats(self):
        self.assertEqual(longest_sequence_with_repeats([5, 5, 5, 7], 2), 4)
        self.assertEqual(longest_sequence_with_repeats([2, 1, 2, 3, 2], 0), 3)
        self.assertEqual(longest_sequence_with_repeats([], 0), 0)

    def test_repeats_random(self):
        rng = random.Random(1062)
        for _ in range(500):
            nums = [rng.randint(-20, 20) for _ in range(rng.randint(0, 15))]
            k = rng.randint(0, 5)
            self.assertEqual(
                longest_sequence_with_repeats(nums, k), brute_component(nums, k)
            )

    def test_values(self):
        self.assertEqual(
            longest_sequence_values([10, 4, 20, 1, 3, 12], 2), [1, 3, 4]
        )
        self.assertEqual(longest_sequence_values([], 2), [])
        self.assertEqual(longest_sequence_values([4, 4], 0), [4])

    def test_values_tie_takes_the_smallest_start(self):
        self.assertEqual(longest_sequence_values([11, 1, 10, 2], 1), [1, 2])
        self.assertEqual(longest_sequence_values([9, 5, 1], 0), [1])

    def test_values_random(self):
        rng = random.Random(1063)
        for _ in range(500):
            nums = [rng.randint(-30, 30) for _ in range(rng.randint(1, 15))]
            k = rng.randint(0, 6)
            size = brute_component(list(set(nums)), k)
            ordered = sorted(set(nums))
            windows = [
                ordered[i:i + size] for i in range(len(ordered) - size + 1)
            ]
            expected = next(
                w for w in windows
                if all(b - a <= k for a, b in zip(w, w[1:]))
            )
            self.assertEqual(longest_sequence_values(nums, k), expected)

    def test_ordered(self):
        cases = [
            ([5, 1, 3], 2, 2),
            ([1, 9, 2, 8, 3], 1, 3),
            ([4, 4, 4], 0, 3),
            ([0, 3, 6], 3, 3),
            ([0, 3, 6], 2, 1),
            ([], 1, 0),
        ]
        for nums, k, expected in cases:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(longest_ordered_subsequence(nums, k), expected)

    def test_ordered_random(self):
        rng = random.Random(1064)
        for _ in range(400):
            nums = [rng.randint(-8, 8) for _ in range(rng.randint(0, 9))]
            k = rng.randint(0, 5)
            self.assertEqual(
                longest_ordered_subsequence(nums, k), brute_ordered(nums, k)
            )


class FollowUpTests(unittest.TestCase):
    def test_many_gaps(self):
        nums = [10, 4, 20, 1, 3, 12]
        self.assertEqual(
            longest_for_each_k(nums, [8, 0, 2, 1, 6, 2]), [6, 1, 3, 2, 5, 3]
        )
        self.assertEqual(longest_for_each_k(nums, []), [])
        self.assertEqual(longest_for_each_k([], [0, 3]), [0, 0])
        self.assertEqual(longest_for_each_k([4], [0, 3]), [1, 1])

    def test_many_gaps_random(self):
        rng = random.Random(1065)
        for _ in range(400):
            nums = [rng.randint(-50, 50) for _ in range(rng.randint(0, 15))]
            ks = [rng.randint(0, 20) for _ in range(rng.randint(0, 6))]
            expected = [brute_component(list(set(nums)), k) for k in ks]
            self.assertEqual(longest_for_each_k(nums, ks), expected)

    def test_tracker(self):
        tracker = SequenceTracker(2)
        results = [tracker.add(v) for v in [1, 5, 5, 3, 20, 9, 7]]
        self.assertEqual(results, [1, 1, 1, 3, 3, 3, 5])

    def test_tracker_random(self):
        rng = random.Random(1066)
        for _ in range(300):
            k = rng.randint(0, 7)
            tracker = SequenceTracker(k)
            seen = []
            for _ in range(rng.randint(1, 20)):
                seen.append(rng.randint(-40, 40))
                self.assertEqual(
                    tracker.add(seen[-1]), brute_component(list(set(seen)), k)
                )

    def test_tracker_long_chain(self):
        tracker = SequenceTracker(1)
        for value in range(20_000):
            result = tracker.add(value)
        self.assertEqual(result, 20_000)


class AdversarialTests(unittest.TestCase):
    def test_neighbor_buckets_that_do_not_join(self):
        # The pairs sit in neighbor groups of width k + 1 but are too far apart.
        for nums, k in (([0, 5], 2), ([-3, 2], 2), ([-1, 1], 1), ([0, 3], 2)):
            with self.subTest(nums=nums, k=k):
                self.assertEqual(longest_sequence(nums, k), 1)
                self.assertEqual(longest_sequence_faster(nums, k), 1)
                self.assertEqual(longest_for_each_k(nums, [k]), [1])

    def test_late_value_joins_on_either_side(self):
        # The last value lowers a minimum in one case and raises a maximum
        # in the other, and each change must join two groups.
        for first, second, last in ((0, 5, 3), (0, 5, 2), (-5, 0, -3), (-5, 0, -2)):
            tracker = SequenceTracker(3)
            with self.subTest(first=first, second=second, last=last):
                self.assertEqual(
                    [tracker.add(v) for v in (first, second, last)], [1, 1, 3]
                )

    def test_values_beyond_64_bits(self):
        big = 10**30
        nums = [big, -big, big + 7, big + 15, big]
        self.assertEqual(longest_sequence(nums, 7), 2)
        self.assertEqual(longest_sequence_faster(nums, 7), 2)
        self.assertEqual(longest_for_each_k(nums, [2 * big, 8, 7, 6]), [4, 3, 2, 1])
        self.assertEqual(longest_ordered_subsequence(nums, 7), 3)


class ReviewTests(unittest.TestCase):
    def test_copies_must_not_lengthen_a_row_of_values(self):
        nums = [1, 1, 1, 5, 6]
        self.assertEqual(longest_sequence(nums, 1), 2)
        self.assertEqual(longest_sequence_values(nums, 1), [5, 6])
        self.assertEqual(longest_sequence_with_repeats(nums, 1), 3)

    def test_one_late_value_joins_two_groups_at_once(self):
        tracker = SequenceTracker(3)
        self.assertEqual([tracker.add(v) for v in (3, 8, 5)], [1, 1, 3])


if __name__ == "__main__":
    unittest.main()
