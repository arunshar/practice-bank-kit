import itertools
import random
import unittest
from collections import Counter

from solution import (
    BoundedTopK, CountEstimator, LiveTopK, RecentTopK, SmallestFirst,
    top_k_frequent, top_k_frequent_baseline, top_k_frequent_ranked,
    top_k_frequent_small_k, top_k_request_ids,
)

SOLVERS = [top_k_frequent, top_k_frequent_baseline, top_k_frequent_small_k, top_k_frequent_ranked]
REQUESTS = "r1 r2 r1 r3 r2 r1 r4 r3 r3 r3"


def brute_counts(values):
    """Count by repeated comparison and return {value: count}."""
    return {v: sum(1 for w in values if w == v) for v in values}


class Checks(unittest.TestCase):
    def assert_top(self, values, k, answer, ordered=False):
        """Any tie choice is fine: the counts must match the k largest counts."""
        counts = brute_counts(values)
        want = sorted(counts.values(), reverse=True)[:k]
        self.assertEqual(len(answer), len(set(answer)), "a value is repeated")
        self.assertTrue(set(answer) <= set(counts), "an unknown value is returned")
        got = [counts[v] for v in answer]
        self.assertEqual(got if ordered else sorted(got, reverse=True), want)


class BatchTests(Checks):
    def test_source_example_integers(self):
        for solve in SOLVERS:
            with self.subTest(solve.__name__):
                self.assertEqual(sorted(solve([1, 1, 1, 2, 2, 3], 2)), [1, 2])

    def test_source_examples_request_ids(self):
        for solve in SOLVERS:
            with self.subTest(solve.__name__):
                self.assertEqual(sorted(solve("a b a c b a d".split(), 2)), ["a", "b"])
                self.assertEqual(sorted(solve(REQUESTS.split(), 3)), ["r1", "r2", "r3"])

    def test_single_value(self):
        for solve in SOLVERS:
            self.assertEqual(solve([7], 1), [7])

    def test_one_value_fills_the_whole_input(self):
        for solve in SOLVERS:
            self.assertEqual(solve([4] * 50, 1), [4])

    def test_k_equals_distinct(self):
        for solve in SOLVERS:
            self.assertEqual(sorted(solve([5, -1, 5, 0], 3)), [-1, 0, 5])

    def test_tie_at_the_cut_accepts_any_choice(self):
        values = [9, 8, 9, 8, 7, 6]
        for solve in SOLVERS:
            for k in range(1, 5):
                self.assert_top(values, k, solve(values, k))

    def test_invalid_k(self):
        for solve in SOLVERS:
            for values, k in [([1, 2], 0), ([1, 2], -1), ([1, 2], 3), ([], 1), ([1], True), ([1], 1.0)]:
                with self.subTest(solve=solve.__name__, values=values, k=k):
                    with self.assertRaises(ValueError):
                        solve(values, k)

    def test_input_is_not_changed(self):
        for solve in SOLVERS:
            values = [3, 1, 3, 2]
            solve(values, 2)
            self.assertEqual(values, [3, 1, 3, 2])

    def test_values_that_cannot_be_compared(self):
        values = [1, "a", (2, 3), "a", None, 1]
        for solve in (top_k_frequent, top_k_frequent_baseline, top_k_frequent_small_k):
            self.assertEqual(set(solve(values, 2)), {1, "a"})

    def test_ranked_rule(self):
        self.assertEqual(top_k_frequent_ranked([3, 2, 1, 3, 2, 1, 0], 2), [1, 2])
        self.assertEqual(top_k_frequent_ranked(["b", "a", "c", "c"], 3), ["c", "a", "b"])
        self.assertEqual(top_k_frequent_ranked([-1, -5, 2, 2], 2), [2, -5])

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(500):
            values = [rng.randint(-6, 6) for _ in range(rng.randint(1, 30))]
            counts = brute_counts(values)
            k = rng.randint(1, len(counts))
            for solve in SOLVERS:
                self.assert_top(values, k, solve(values, k))
            self.assertEqual(top_k_frequent_ranked(values, k),
                             sorted(counts, key=lambda v: (-counts[v], v))[:k])

    def test_zero_and_negative_values_with_ties(self):
        values = [0, -1, 0, -1, -2, 0, -1, -2, 5]
        for solve in SOLVERS:
            self.assertEqual(set(solve(values, 2)), {0, -1})
            self.assertEqual(set(solve(values, 3)), {0, -1, -2})
        self.assertEqual(top_k_frequent_ranked(values, 4), [-1, 0, -2, 5])

    def test_every_short_input(self):
        for length in range(1, 6):
            for values in itertools.product((0, -1, 2), repeat=length):
                for k in range(1, len(set(values)) + 1):
                    for solve in SOLVERS:
                        self.assert_top(values, k, solve(values, k))

    def test_largest_reported_size(self):
        values = list(range(100_000)) + [5] * 60_000 + [6] * 40_000
        for solve in SOLVERS:
            self.assertEqual(set(solve(values, 2)), {5, 6})


class RequestIdTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(sorted(top_k_request_ids("7 2\na b a c b a d\n").split(" ")), ["a", "b"])
        self.assertEqual(sorted(top_k_request_ids("10 3\n" + REQUESTS).split(" ")), ["r1", "r2", "r3"])

    def test_ids_that_look_like_numbers_stay_text(self):
        self.assertEqual(top_k_request_ids("3 1\n01 1 01"), "01")

    def test_ids_outside_ascii_are_compared_exactly(self):
        # A composed and a decomposed letter are two different IDs.
        self.assertEqual(top_k_request_ids("5 1\n\u00e9 e\u0301 \u0661 e\u0301 1"), "e\u0301")

    def test_bad_input(self):
        for text in ["", "3", "2 1\na", "1 1\na b", "1 0\na", "0 1\n", "2 3\na b", "-1 1\na",
                     "x 1\na", "1 +1\na", "\u0661 1\na", "\u00b2 1\na a"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                top_k_request_ids(text)


class SmallestFirstTests(unittest.TestCase):
    def test_empty(self):
        box = SmallestFirst()
        self.assertEqual(len(box), 0)
        self.assertRaises(IndexError, box.pop)
        self.assertRaises(IndexError, box.peek)

    def test_random_against_sorted_list(self):
        rng = random.Random(3)
        box, model = SmallestFirst(), []
        for _ in range(4000):
            if model and rng.random() < 0.45:
                model.sort()
                self.assertEqual(box.peek(), model[0])
                self.assertEqual(box.pop(), model.pop(0))
            else:
                item = rng.randint(0, 40)
                box.push(item)
                model.append(item)
            self.assertEqual(len(box), len(model))
        self.assertEqual([box.pop() for _ in range(len(model))], sorted(model))


class LiveTests(Checks):
    def test_small_trace(self):
        live = LiveTopK(2)
        self.assertEqual(live.top_k(), [])
        live.add("a")
        self.assertEqual(live.top_k(), ["a"])
        for value in "bb":
            live.add(value)
        self.assertEqual(live.top_k(), ["b", "a"])
        for value in "ccc":
            live.add(value)
        self.assertEqual(live.top_k(), ["c", "b"])

    def test_every_prefix(self):
        rng = random.Random(5)
        for k in (1, 2, 3, 20):
            for top in (1, 3, 9):
                live, seen = LiveTopK(k), []
                for _ in range(150):
                    value = rng.randint(0, top)
                    live.add(value)
                    seen.append(value)
                    self.assert_top(seen, k, live.top_k(), ordered=True)

    def test_changing_the_answer_does_not_change_the_state(self):
        live = LiveTopK(3)
        live.add(1)
        live.top_k().append(99)
        self.assertEqual(live.top_k(), [1])

    def test_many_ties_and_many_queries(self):
        live = LiveTopK(3)
        for value in range(60_000):
            live.add(value)
        for value in range(59_999):  # only 59_999 keeps count 1
            live.add(value)
            self.assertEqual(len(live.top_k()), 3)
        live.add(59_999)
        live.add(59_999)
        self.assertEqual(live.top_k()[0], 59_999)

    def test_bad_k(self):
        for k in (0, -2, True, 1.5):
            self.assertRaises(ValueError, LiveTopK, k)


class RecentTests(Checks):
    def test_old_values_leave(self):
        recent = RecentTopK(1, 3)
        for value in "aab":
            recent.add(value)
        self.assertEqual(recent.top_k(), ["a"])
        recent.add("b")  # now a b b
        self.assertEqual(recent.top_k(), ["b"])

    def test_size_one(self):
        recent = RecentTopK(5, 1)
        for value in (1, 1, 2, 3, 3):
            recent.add(value)
            self.assertEqual(recent.top_k(), [value])

    def test_every_step(self):
        rng = random.Random(8)
        for size in (1, 2, 5, 17):
            for k in (1, 3, 30):
                recent, seen = RecentTopK(k, size), []
                for _ in range(200):
                    value = rng.randint(0, 6)
                    recent.add(value)
                    seen.append(value)
                    self.assert_top(seen[-size:], k, recent.top_k(), ordered=True)

    def test_bad_arguments(self):
        for k, size in [(0, 1), (1, 0), (1, -1), (-1, 1)]:
            self.assertRaises(ValueError, RecentTopK, k, size)


class BoundedTests(unittest.TestCase):
    def test_evicted_value_returns_with_honest_bounds(self):
        bounded = BoundedTopK(1, 1)
        for value in "aab":
            bounded.add(value)
        self.assertEqual(bounded.top_k(), [("b", 1, 3)])
        bounded.add("a")  # a really occurred 3 times, but only 1 is certain now
        self.assertEqual(bounded.top_k(), [("a", 1, 4)])

    def test_exact_while_everything_fits(self):
        bounded = BoundedTopK(2, 4)
        for value in "abacbad":
            bounded.add(value)
        self.assertEqual(bounded.top_k(), [("a", 3, 3), ("b", 2, 2)])

    def test_hand_trace_when_full(self):
        bounded = BoundedTopK(2, 2)
        for value in "aabc":  # c takes over the counter of b, which stands at 1
            bounded.add(value)
        self.assertCountEqual(bounded.top_k(), [("a", 2, 2), ("c", 1, 2)])

    def test_bounds_hold_on_random_streams(self):
        rng = random.Random(21)
        for capacity in (1, 2, 5, 12):
            bounded, truth = BoundedTopK(capacity, capacity), Counter()
            for step in range(1, 1500):
                value = min(int(rng.expovariate(0.15)), 60)
                bounded.add(value)
                truth[value] += 1
                rows = bounded.top_k()
                self.assertLessEqual(len(rows), capacity)
                highs = [high for _, _, high in rows]
                self.assertEqual(highs, sorted(highs, reverse=True))
                self.assertEqual(sum(highs), step)
                for value, low, high in rows:
                    self.assertTrue(low <= truth[value] <= high)
                    self.assertLessEqual((high - low) * capacity, step)
                tracked = {value for value, _, _ in rows}
                for value, count in truth.items():
                    if count * capacity > step:
                        self.assertIn(value, tracked)

    def test_bad_arguments(self):
        for k, capacity in [(0, 1), (2, 1), (1, 0), (-1, 5)]:
            self.assertRaises(ValueError, BoundedTopK, k, capacity)
        BoundedTopK(2, 2)


class EstimatorTests(unittest.TestCase):
    def test_never_below_the_truth(self):
        rng = random.Random(4)
        estimator, truth = CountEstimator(40, 3), Counter()
        for _ in range(3000):
            value = f"r{rng.randint(0, 200)}"
            estimator.add(value)
            truth[value] += 1
        for value, count in truth.items():
            self.assertGreaterEqual(estimator.estimate(value), count)

    def test_wide_table_is_close(self):
        estimator = CountEstimator(2000, 4)
        for i in range(200):
            for _ in range(i % 5 + 1):
                estimator.add(f"id{i}")
        self.assertEqual([estimator.estimate(f"id{i}") for i in range(200)],
                         [i % 5 + 1 for i in range(200)])

    def test_width_one_counts_everything(self):
        estimator = CountEstimator(1, 2)
        for value in "aab":
            estimator.add(value)
        self.assertEqual(estimator.estimate("b"), 3)

    def test_bad_arguments(self):
        for width, depth in [(0, 1), (1, 0), (-3, 2)]:
            self.assertRaises(ValueError, CountEstimator, width, depth)


if __name__ == "__main__":
    unittest.main()
