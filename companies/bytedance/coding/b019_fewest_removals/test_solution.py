"""Tests for b019. The reference answers come from a search over all subsets."""
import random
import unittest

from solution import (
    fewest_removals,
    fewest_removals_closed,
    fewest_removals_longest_rest,
    fewest_removals_sorted_by_start,
    fewest_removals_with_capacity,
    intervals_to_remove,
    longest_total_length,
    solve,
)

LIST_FUNCTIONS = {
    "fewest_removals": fewest_removals,
    "fewest_removals_closed": fewest_removals_closed,
    "intervals_to_remove": intervals_to_remove,
    "longest_total_length": longest_total_length,
    "fewest_removals_longest_rest": fewest_removals_longest_rest,
    "fewest_removals_sorted_by_start": fewest_removals_sorted_by_start,
    "fewest_removals_with_capacity": lambda items: fewest_removals_with_capacity(items, 1),
}


def overlaps(a, b, closed=False):
    """Apply the overlap definition directly to two intervals."""
    low, high = max(a[0], b[0]), min(a[1], b[1])
    return low <= high if closed else low < high


def valid_subsets(intervals, closed=False):
    """Yield (count, total length) for every subset without an overlap."""
    n = len(intervals)
    for mask in range(1 << n):
        chosen = [intervals[i] for i in range(n) if mask >> i & 1]
        if all(
            not overlaps(chosen[i], chosen[j], closed)
            for i in range(len(chosen))
            for j in range(i)
        ):
            yield len(chosen), sum(end - start for start, end in chosen)


def brute_capacity(intervals, capacity):
    """Fewest deletions when at most `capacity` intervals cover any unit cell."""
    n = len(intervals)
    best = 0
    for mask in range(1 << n):
        chosen = [intervals[i] for i in range(n) if mask >> i & 1]
        cells = {}
        for start, end in chosen:
            for cell in range(start, end):
                cells[cell] = cells.get(cell, 0) + 1
        if max(cells.values(), default=0) <= capacity:
            best = max(best, len(chosen))
    return n - best


def random_intervals(rng, max_n=7, span=9):
    result = []
    for _ in range(rng.randint(0, max_n)):
        start = rng.randint(-span // 2, span // 2)
        result.append((start, start + rng.randint(1, 5)))
    return result


class BaseQuestion(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(fewest_removals([[1, 2], [2, 3], [3, 4], [1, 3]]), 1)

    def test_written_examples(self):
        cases = [
            ([[5, 9]], 0),
            ([[1, 2], [1, 2], [1, 2]], 2),
            ([[1, 100], [2, 3], [4, 5], [6, 7]], 1),
            ([[1, 4], [3, 6], [5, 8]], 1),
            ([[-5, -3], [-3, 0], [-4, -1]], 1),
        ]
        for intervals, expected in cases:
            with self.subTest(intervals=intervals):
                self.assertEqual(fewest_removals(intervals), expected)

    def test_empty(self):
        self.assertEqual(fewest_removals([]), 0)

    def test_touching_is_allowed_in_any_order(self):
        self.assertEqual(fewest_removals([[2, 3], [1, 2]]), 0)

    def test_overlap_by_one_unit(self):
        self.assertEqual(fewest_removals([[1, 3], [2, 4]]), 1)

    def test_equal_ends_and_equal_starts(self):
        self.assertEqual(fewest_removals([[1, 5], [4, 5], [2, 5]]), 2)
        self.assertEqual(fewest_removals([[1, 5], [1, 2], [1, 3]]), 2)

    def test_first_end_at_zero_or_below(self):
        # An end of 0 is falsy, so a truth test on the last end would go wrong here.
        self.assertEqual(fewest_removals([[-2, 0], [-1, 3]]), 1)

    def test_extreme_values(self):
        big = 10**9
        self.assertEqual(fewest_removals([[-big, 0], [0, big], [-big, big]]), 1)

    def test_shortest_first_would_fail(self):
        self.assertEqual(fewest_removals([[1, 5], [4, 6], [5, 9]]), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(500):
            intervals = random_intervals(rng)
            expected = len(intervals) - max(c for c, _ in valid_subsets(intervals))
            self.assertEqual(fewest_removals(intervals), expected, intervals)

    def test_largest_reported_size(self):
        n = 200_000
        chain = [(i, i + 2) for i in range(n)]  # each one overlaps only its neighbors
        random.Random(1).shuffle(chain)
        self.assertEqual(fewest_removals(chain), n // 2)


class SharedRules(unittest.TestCase):
    def test_bad_intervals_raise(self):
        bad = ([3, 3], [4, 1], [1], [1, 2, 3], [])
        for name, function in LIST_FUNCTIONS.items():
            for interval in bad:
                with self.subTest(function=name, interval=interval):
                    with self.assertRaises(ValueError):
                        function([[0, 1], interval])

    def test_input_is_unchanged(self):
        for name, function in LIST_FUNCTIONS.items():
            with self.subTest(function=name):
                intervals = [[1, 9], [2, 3], [2, 5], [4, 6]]
                function(intervals)
                self.assertEqual(intervals, [[1, 9], [2, 3], [2, 5], [4, 6]])

    def test_empty_input(self):
        self.assertEqual(fewest_removals_closed([]), 0)
        self.assertEqual(intervals_to_remove([]), [])
        self.assertEqual(longest_total_length([]), (0, 0))
        self.assertEqual(fewest_removals_longest_rest([]), (0, 0))
        self.assertEqual(fewest_removals_sorted_by_start([]), 0)
        self.assertEqual(fewest_removals_with_capacity([], 2), 0)


class TextForm(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve("4\n1 2\n2 3\n3 4\n1 3\n").strip(), "1")

    def test_spaces_blank_lines_and_negatives(self):
        self.assertEqual(solve("\n 2 \n-3  -1\n\n-2 0").strip(), "1")

    def test_zero_count(self):
        self.assertEqual(solve("0\n").strip(), "0")

    def test_bad_text_raises(self):
        bad = ["", "-1", "2\n1 2", "1\n1 2 3", "1\n1 x", "1\n1 2.5", "1\n1 +2",
               "1\n1 1_0", "1\n1 \u0663", "1\n1 \u00b2", "1\n2 2"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class LengthVariants(unittest.TestCase):
    def test_goals_disagree(self):
        intervals = [[1, 10], [1, 2], [2, 3]]
        self.assertEqual(longest_total_length(intervals), (9, 2))
        self.assertEqual(fewest_removals_longest_rest(intervals), (1, 2))

    def test_length_breaks_a_tie_on_removals(self):
        self.assertEqual(fewest_removals_longest_rest([[1, 2], [1, 5]]), (1, 4))

    def test_removals_break_a_tie_on_length(self):
        self.assertEqual(longest_total_length([[1, 4], [1, 2], [2, 4]]), (3, 1))

    def test_touching_intervals_both_count(self):
        self.assertEqual(longest_total_length([[1, 3], [3, 7]]), (6, 0))

    def test_random_against_brute_force(self):
        rng = random.Random(435)
        for _ in range(500):
            intervals = random_intervals(rng)
            n = len(intervals)
            options = list(valid_subsets(intervals))
            count, length = max(options)
            self.assertEqual(fewest_removals_longest_rest(intervals), (n - count, length))
            length, count = max((total, size) for size, total in options)
            self.assertEqual(longest_total_length(intervals), (length, n - count))


class ClosedVariant(unittest.TestCase):
    def test_touching_overlaps(self):
        self.assertEqual(fewest_removals_closed([[1, 2], [2, 3], [3, 4]]), 1)
        self.assertEqual(fewest_removals_closed([[1, 2], [3, 4]]), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(300):
            intervals = random_intervals(rng)
            best = max(c for c, _ in valid_subsets(intervals, closed=True))
            self.assertEqual(fewest_removals_closed(intervals), len(intervals) - best)


class FollowUps(unittest.TestCase):
    def test_positions_on_the_source_example(self):
        self.assertEqual(intervals_to_remove([[1, 2], [2, 3], [3, 4], [1, 3]]), [3])

    def test_positions_leave_no_overlap(self):
        # Several answers can be correct, so check the properties of the answer.
        rng = random.Random(11)
        for _ in range(300):
            intervals = random_intervals(rng)
            removed = intervals_to_remove(intervals)
            self.assertEqual(removed, sorted(set(removed)))
            self.assertTrue(all(0 <= i < len(intervals) for i in removed))
            rest = [x for i, x in enumerate(intervals) if i not in removed]
            self.assertTrue(all(
                not overlaps(rest[i], rest[j]) for i in range(len(rest)) for j in range(i)
            ))
            best = max(c for c, _ in valid_subsets(intervals))
            self.assertEqual(len(rest), best)

    def test_sorted_by_start_keeps_the_smaller_end(self):
        self.assertEqual(fewest_removals_sorted_by_start([[1, 9], [2, 3], [3, 4]]), 1)
        self.assertEqual(fewest_removals_sorted_by_start([[1, 3], [2, 9], [3, 4]]), 1)

    def test_sorted_by_start_accepts_a_generator_and_equal_starts(self):
        source = ((start, end) for start, end in [(1, 5), (1, 2), (2, 5)])
        self.assertEqual(fewest_removals_sorted_by_start(source), 1)

    def test_sorted_by_start_rejects_unsorted_input(self):
        with self.assertRaises(ValueError):
            fewest_removals_sorted_by_start([[2, 3], [1, 2]])
        # The bad start is above the first start and below the one just before it.
        with self.assertRaises(ValueError):
            fewest_removals_sorted_by_start([[1, 2], [5, 6], [3, 4]])

    def test_sorted_by_start_random(self):
        rng = random.Random(23)
        for _ in range(300):
            intervals = sorted(random_intervals(rng), key=lambda x: x[0])
            best = max(c for c, _ in valid_subsets(intervals))
            self.assertEqual(
                fewest_removals_sorted_by_start(intervals), len(intervals) - best)

    def test_capacity_examples(self):
        intervals = [[1, 5], [2, 6], [3, 7], [5, 8]]
        self.assertEqual(fewest_removals_with_capacity(intervals, 1), 2)
        self.assertEqual(fewest_removals_with_capacity(intervals, 2), 1)
        self.assertEqual(fewest_removals_with_capacity(intervals, 3), 0)

    def test_capacity_must_be_positive(self):
        for capacity in (0, -1):
            with self.subTest(capacity=capacity), self.assertRaises(ValueError):
                fewest_removals_with_capacity([[1, 2]], capacity)

    def test_capacity_random(self):
        rng = random.Random(31)
        for _ in range(300):
            intervals = random_intervals(rng)
            for capacity in (1, 2, 3):
                self.assertEqual(
                    fewest_removals_with_capacity(intervals, capacity),
                    brute_capacity(intervals, capacity),
                    (intervals, capacity),
                )

    def test_capacity_with_copies_and_more_rooms_than_intervals(self):
        copies = [[0, 1]] * 5
        for capacity, expected in ((1, 4), (2, 3), (5, 0), (99, 0)):
            with self.subTest(capacity=capacity):
                self.assertEqual(fewest_removals_with_capacity(copies, capacity), expected)

    def test_functions_agree_at_the_largest_size(self):
        """The dynamic program, the greedy scan and the one-pass scan must give one count."""
        rng = random.Random(200)
        big = 10**9
        intervals = []
        for _ in range(200_000):
            start = rng.randint(-big, big - 1)
            intervals.append((start, min(big, start + rng.randint(1, 40_000))))
        removed = fewest_removals(intervals)
        self.assertGreater(removed, 0)
        self.assertEqual(fewest_removals_longest_rest(intervals)[0], removed)
        self.assertEqual(fewest_removals_with_capacity(intervals, 1), removed)
        self.assertEqual(fewest_removals_sorted_by_start(sorted(intervals)), removed)


if __name__ == "__main__":
    unittest.main()
