"""Tests for b089: top K frequent elements."""
import itertools
import random
import unittest

from solution import (
    FrequencyTracker,
    heavy_hitters,
    misra_gries,
    sliding_window_top_k,
    top_k_frequent,
    top_k_frequent_heap,
    top_k_frequent_select,
    top_k_with_ties,
    top_k_words,
)


def slow_ranking(items):
    """Distinct items by count (high first), then by first occurrence."""
    distinct = []
    for item in items:
        if item not in distinct:
            distinct.append(item)
    return sorted(distinct, key=lambda x: (-items.count(x), items.index(x)))


def slow_counts(items, answer):
    """Sorted counts of the answer. Correct top-k sets all share this list."""
    return sorted((items.count(x) for x in answer), reverse=True)


EXAMPLES = [
    ([4, 7, 4, 9, 7, 4], 2, [4, 7]),
    ([8, -1, 5, -1, 5], 2, [-1, 5]),
    ([3], 1, [3]),
    ([1, 2, 3], 3, [1, 2, 3]),
    ([6, 2, 6, 2, 1], 1, [6]),
]


class CheckMixin:
    def assert_valid_top_k(self, items, k, answer):
        """Accept any correct set, in any order."""
        items = list(items)
        want = slow_ranking(items)[:k]
        self.assertEqual(len(answer), len(want))
        self.assertEqual(len(set(answer)), len(answer))
        self.assertEqual(slow_counts(items, answer), slow_counts(items, want))


class TestExactOrder(unittest.TestCase):
    """The base and heap versions share one tie rule."""

    def test_examples(self):
        for solve in (top_k_frequent, top_k_frequent_heap):
            for nums, k, want in EXAMPLES:
                with self.subTest(solve=solve.__name__, nums=nums, k=k):
                    self.assertEqual(solve(nums, k), want)

    def test_tie_at_cutoff_keeps_first_occurrence(self):
        nums = [9, 1, 5, 1, 9, 5, 7]
        for solve in (top_k_frequent, top_k_frequent_heap):
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve(nums, 1), [9])
                self.assertEqual(solve(nums, 2), [9, 1])
                self.assertEqual(solve(nums, 3), [9, 1, 5])
                self.assertEqual(solve(nums, 4), [9, 1, 5, 7])

    def test_one_value_fills_the_array(self):
        for solve in (top_k_frequent, top_k_frequent_heap):
            self.assertEqual(solve([0] * 50, 1), [0])

    def test_input_is_unchanged(self):
        nums = [2, 1, 2, 3]
        for solve in (top_k_frequent, top_k_frequent_heap, top_k_frequent_select):
            solve(nums, 2)
            self.assertEqual(nums, [2, 1, 2, 3])

    def test_random_against_brute_force(self):
        rng = random.Random(89)
        for _ in range(1500):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(1, 25))]
            ranking = slow_ranking(nums)
            k = rng.randint(1, len(ranking))
            self.assertEqual(top_k_frequent(nums, k), ranking[:k])
            self.assertEqual(top_k_frequent_heap(nums, k), ranking[:k])

    def test_every_short_array(self):
        for length in range(1, 7):
            for nums in itertools.product((-1, 0, 2), repeat=length):
                ranking = slow_ranking(nums)
                for k in range(1, len(ranking) + 1):
                    self.assertEqual(top_k_frequent(nums, k), ranking[:k])
                    self.assertEqual(top_k_frequent_heap(nums, k), ranking[:k])

    def test_large_input(self):
        nums = [value for value in range(600) for _ in range(value + 1)]
        want = list(range(599, 589, -1))
        self.assertEqual(top_k_frequent(nums, 10), want)
        self.assertEqual(top_k_frequent_heap(nums, 10), want)
        self.assertEqual(set(top_k_frequent_select(nums, 10)), set(want))


class TestInvalidK(unittest.TestCase):
    def test_bad_k(self):
        for solve in (top_k_frequent, top_k_frequent_heap,
                      top_k_frequent_select, top_k_with_ties):
            for k in (0, -1, 3, True, 1.0, "1", None):
                with self.subTest(solve=solve.__name__, k=k):
                    with self.assertRaises(ValueError):
                        solve([1, 1, 2], k)
            with self.assertRaises(ValueError):
                solve([], 1)
            with self.assertRaises(ValueError):
                solve([], 0)

    def test_bad_k_for_words(self):
        for words, k in ((["a"], 0), (["a"], -1), (["a"], 2), ([], 1)):
            with self.assertRaises(ValueError):
                top_k_words(words, k)


class TestSelect(CheckMixin, unittest.TestCase):
    def test_examples(self):
        for nums, k, _ in EXAMPLES:
            self.assert_valid_top_k(nums, k, top_k_frequent_select(nums, k))

    def test_random_against_brute_force(self):
        rng = random.Random(890)
        for _ in range(1500):
            nums = [rng.randint(0, 12) for _ in range(rng.randint(1, 40))]
            k = rng.randint(1, len(set(nums)))
            answer = top_k_frequent_select(nums, k, random.Random(rng.random()))
            self.assert_valid_top_k(nums, k, answer)

    def test_all_counts_equal(self):
        answer = top_k_frequent_select(list(range(20000)), 7)
        self.assertEqual(len(set(answer)), 7)


class TestWords(unittest.TestCase):
    def test_tied_words_use_dictionary_order(self):
        words = ["pear", "fig", "pear", "fig", "plum", "apple"]
        self.assertEqual(top_k_words(words, 1), ["fig"])
        self.assertEqual(top_k_words(words, 3), ["fig", "pear", "apple"])

    def test_code_point_order_and_prefix(self):
        self.assertEqual(top_k_words(["ab", "a", "Z"], 3), ["Z", "a", "ab"])
        self.assertEqual(top_k_words(["\u00e9", "z", ""], 3), ["", "z", "\u00e9"])

    def test_digits_from_other_scripts_are_different_words(self):
        # The full-width digit one is a separate word and sorts after ASCII "1" and "2".
        words = ["\uff11", "2", "1", "\uff11", "2", "1"]
        self.assertEqual(top_k_words(words, 3), ["1", "2", "\uff11"])

    def test_random_against_brute_force(self):
        rng = random.Random(891)
        pool = ["a", "aa", "ab", "b", "ba", "B", "c"]
        for _ in range(800):
            words = [rng.choice(pool) for _ in range(rng.randint(1, 20))]
            want = sorted(set(words), key=lambda w: (-words.count(w), w))
            k = rng.randint(1, len(want))
            self.assertEqual(top_k_words(words, k), want[:k])


class TestWithTies(unittest.TestCase):
    def test_cutoff_tie_returns_more_than_k(self):
        self.assertEqual(top_k_with_ties([6, 2, 6, 2, 1], 1), [6, 2])
        self.assertEqual(top_k_with_ties([6, 2, 6, 2, 1], 2), [6, 2])
        self.assertEqual(top_k_with_ties([6, 2, 6, 2, 1], 3), [6, 2, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(892)
        for _ in range(800):
            nums = [rng.randint(0, 6) for _ in range(rng.randint(1, 20))]
            ranking = slow_ranking(nums)
            k = rng.randint(1, len(ranking))
            cutoff = nums.count(ranking[k - 1])
            want = [x for x in ranking if nums.count(x) >= cutoff]
            self.assertEqual(top_k_with_ties(nums, k), want)


class TestTracker(CheckMixin, unittest.TestCase):
    def test_small_story(self):
        tracker = FrequencyTracker()
        self.assertEqual(tracker.top(3), [])
        for value in "abcb":
            tracker.add(value)
        self.assertEqual(tracker.top(1), ["b"])
        self.assertEqual(sorted(tracker.top(9)), ["a", "b", "c"])
        tracker.remove("b")
        tracker.remove("b")
        self.assertEqual(tracker.count("b"), 0)
        self.assertEqual(sorted(tracker.top(9)), ["a", "c"])
        tracker.add("c")
        self.assertEqual(tracker.top(2), ["c", "a"])

    def test_errors(self):
        tracker = FrequencyTracker()
        with self.assertRaises(ValueError):
            tracker.remove(1)
        tracker.add(1)
        tracker.remove(1)
        with self.assertRaises(ValueError):
            tracker.remove(1)
        for k in (0, -1, True):
            with self.assertRaises(ValueError):
                tracker.top(k)

    def test_one_value_climbs_past_the_others_and_leaves(self):
        tracker = FrequencyTracker()
        for value in (0, 0, 0, -1, -1, 5):
            tracker.add(value)
        for _ in range(4):
            tracker.add(5)
        self.assertEqual(tracker.top(3), [5, 0, -1])
        for _ in range(3):
            tracker.remove(5)
        self.assertEqual(tracker.top(1), [0])
        tracker.remove(5)
        tracker.remove(5)
        self.assertEqual(tracker.top(9), [0, -1])
        tracker.add(5)
        self.assertEqual(tracker.top(9), [0, -1, 5])

    def test_random_updates_against_a_plain_list(self):
        rng = random.Random(893)
        for _ in range(60):
            tracker = FrequencyTracker()
            present = []
            for _ in range(120):
                if present and rng.random() < 0.45:
                    value = present.pop(rng.randrange(len(present)))
                    tracker.remove(value)
                else:
                    value = rng.randint(0, 6)
                    present.append(value)
                    tracker.add(value)
                self.assertEqual(tracker.count(value), present.count(value))
                k = rng.randint(1, 8)
                answer = tracker.top(k)
                self.assert_valid_top_k(present, k, answer)
                shown = [present.count(x) for x in answer]
                self.assertEqual(shown, sorted(shown, reverse=True))


class TestSlidingWindow(CheckMixin, unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            sliding_window_top_k([1, 1, 2, 2, 2], 1, 3), [[1], [2], [2]])

    def test_width_limits(self):
        self.assertEqual(sliding_window_top_k([5, 6], 2, 1), [[5], [6]])
        self.assertEqual(sliding_window_top_k([5, 6, 6], 1, 3), [[6]])
        for nums, k, width in (([1], 1, 0), ([1], 1, 2), ([1], 1, -1),
                               ([1], 0, 1), ([], 1, 1), ([1], 1, True)):
            with self.assertRaises(ValueError):
                sliding_window_top_k(nums, k, width)

    def test_random_against_brute_force(self):
        rng = random.Random(894)
        for _ in range(300):
            nums = [rng.randint(0, 4) for _ in range(rng.randint(1, 18))]
            width = rng.randint(1, len(nums))
            k = rng.randint(1, 5)
            answers = sliding_window_top_k(nums, k, width)
            self.assertEqual(len(answers), len(nums) - width + 1)
            for start, answer in enumerate(answers):
                self.assert_valid_top_k(nums[start:start + width], k, answer)


class TestLimitedMemory(unittest.TestCase):
    def test_strict_threshold(self):
        # Four items and two parts: the limit is 2, and it must be exceeded.
        self.assertEqual(heavy_hitters([1, 1, 2, 3], 2), [])
        self.assertEqual(heavy_hitters([1, 1, 2, 1], 2), [1])
        self.assertEqual(heavy_hitters([1, 2, 1, 2, 3], 3), [1, 2])
        self.assertEqual(heavy_hitters([], 2), [])
        # With more parts than items, every value passes.
        self.assertEqual(heavy_hitters([0, -1, -1], 4), [-1, 0])
        self.assertEqual(heavy_hitters([0, -1, 7], 3), [])

    def test_errors(self):
        for parts in (1, 0, -2, True):
            with self.assertRaises(ValueError):
                heavy_hitters([1], parts)
        for counters in (0, -1, True):
            with self.assertRaises(ValueError):
                misra_gries([1], counters)

    def test_random_bounds_and_result(self):
        rng = random.Random(895)
        for _ in range(1200):
            size = rng.randint(0, 30)
            nums = [int(rng.random() ** 2 * 8) for _ in range(size)]
            counters = rng.randint(1, 5)
            estimate = misra_gries(iter(nums), counters)
            self.assertLessEqual(len(estimate), counters)
            for value in range(8):
                true, guess = nums.count(value), estimate.get(value, 0)
                self.assertLessEqual(guess, true)
                self.assertLessEqual((true - guess) * (counters + 1), size)
            parts = counters + 1
            answer = heavy_hitters(nums, parts)
            want = [x for x in set(nums) if nums.count(x) * parts > size]
            self.assertEqual(sorted(answer), sorted(want))
            shown = [nums.count(x) for x in answer]
            self.assertEqual(shown, sorted(shown, reverse=True))


class TestShardCounterexample(unittest.TestCase):
    def test_local_winners_can_miss_the_global_winner(self):
        first, second = [1, 1, 1, 3, 3], [2, 2, 2, 3, 3]
        self.assertEqual(top_k_frequent(first, 1), [1])
        self.assertEqual(top_k_frequent(second, 1), [2])
        self.assertEqual(top_k_frequent(first + second, 1), [3])


if __name__ == "__main__":
    unittest.main()
