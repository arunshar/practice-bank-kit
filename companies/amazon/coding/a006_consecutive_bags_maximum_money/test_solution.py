import random
import unittest

from solution import (
    calculate_maximum_consecutive_sum,
    max_window_total,
    max_window_total_with_overlaps,
)

SOURCE = [[1, 4, 2], [6, 6, 5], [7, 7, 7], [9, 10, 1]]
ALL_FUNCTIONS = (
    calculate_maximum_consecutive_sum,
    max_window_total,
    max_window_total_with_overlaps,
)


def brute_force(k, segments):
    """Fill every bag and add up every window that can touch a segment."""
    bags = {}
    for start, end, money in segments:
        for position in range(start, end + 1):
            bags[position] = bags.get(position, 0) + money
    if not bags:
        return 0
    return max(
        sum(bags.get(p, 0) for p in range(left, left + k))
        for left in range(min(bags) - k, max(bags) + 2)
    )


def random_disjoint(rng):
    segments = []
    position = rng.randint(1, 4)
    for _ in range(rng.randint(1, 6)):
        end = position + rng.randint(0, 4)
        segments.append([position, end, rng.randint(1, 9)])
        position = end + 1 + rng.choice([0, 0, 1, 2, 5])
    rng.shuffle(segments)
    return segments


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(5, SOURCE), 16)

    def test_example_two(self):
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(3, [[1, 2, 10], [3, 5, 1]]), 21)

    def test_example_three_modulus_is_applied_last(self):
        segments = [[1, 1001, 1_000_000], [5000, 6000, 999_000]]
        self.assertEqual(max_window_total(1001, segments), 1_001_000_000)
        self.assertEqual(calculate_maximum_consecutive_sum(1001, segments), 999_993)

    def test_single_run_from_the_compressed_array_summary(self):
        self.assertEqual(max_window_total(1, [[1, 3, 4]]), 4)
        self.assertEqual(max_window_total(2, [[1, 3, 4]]), 8)
        self.assertEqual(max_window_total(3, [[1, 3, 4]]), 12)
        self.assertEqual(max_window_total(4, [[1, 3, 4]]), 12)


class EdgeTests(unittest.TestCase):
    def test_window_of_one(self):
        self.assertEqual(max_window_total(1, SOURCE), 7)

    def test_window_longer_than_everything(self):
        self.assertEqual(max_window_total(10**9, SOURCE), 22)

    def test_window_inside_one_segment(self):
        self.assertEqual(max_window_total(3, [[10, 100, 7]]), 21)

    def test_gap_exactly_as_long_as_needed(self):
        segments = [[1, 1, 5], [4, 4, 6]]
        self.assertEqual(max_window_total(3, segments), 6)
        self.assertEqual(max_window_total(4, segments), 11)

    def test_touching_segments_are_valid(self):
        self.assertEqual(max_window_total(3, [[1, 4, 2], [5, 6, 9]]), 20)

    def test_any_order_and_input_unchanged(self):
        segments = [[9, 10, 1], [7, 7, 7], [1, 4, 2], [6, 6, 5]]
        copy = [list(segment) for segment in segments]
        for function in ALL_FUNCTIONS:
            self.assertEqual(function(5, segments), 16)
        self.assertEqual(segments, copy)

    def test_large_best_window_that_finishes_with_a_segment(self):
        # Positions 1500 to 2500 hold 501 bags of 999999 and 500 bags of 10^6.
        segments = [[1, 2000, 999_999], [2001, 2500, 1_000_000]]
        self.assertEqual(max_window_total(1001, segments), 1_000_999_499)
        self.assertEqual(calculate_maximum_consecutive_sum(1001, segments), 999_492)

    def test_no_segments(self):
        for function in ALL_FUNCTIONS:
            self.assertEqual(function(3, []), 0)

    def test_zero_money(self):
        for function in ALL_FUNCTIONS:
            self.assertEqual(function(3, [[1, 5, 0]]), 0)
            self.assertEqual(function(3, [[1, 5, 0], [6, 6, 4]]), 4)

    def test_largest_coordinates(self):
        segments = [[1, 10**9, 10**6]]
        self.assertEqual(max_window_total(10**9, segments), 10**15)
        self.assertEqual(max_window_total_with_overlaps(10**9, segments), 10**15)
        self.assertEqual(
            calculate_maximum_consecutive_sum(10**9, segments),
            10**15 % (10**9 + 7),
        )

    def test_best_window_reaches_before_the_first_position(self):
        # The window that finishes at position 2 would start at position -2.
        self.assertEqual(max_window_total(5, [[1, 2, 9], [7, 7, 1]]), 18)
        self.assertEqual(max_window_total(5, [[2, 2, 9], [7, 7, 1]]), 9)
        self.assertEqual(max_window_total(6, [[2, 2, 9], [7, 7, 1]]), 10)

    def test_gap_edges_far_apart(self):
        far = 10**9
        segments = [[1, 1, 3], [far, far, 4]]
        self.assertEqual(max_window_total(far - 1, segments), 4)
        self.assertEqual(max_window_total(far, segments), 7)

    def test_total_equal_to_the_modulus(self):
        # 10^9 + 7 = 1000 * 1000000 + 1 * 7
        segments = [[1, 1000, 10**6], [1001, 1001, 7]]
        self.assertEqual(max_window_total(1001, segments), 10**9 + 7)
        self.assertEqual(calculate_maximum_consecutive_sum(1001, segments), 0)


class OverlapTests(unittest.TestCase):
    def test_shared_position_is_rejected_by_the_base_functions(self):
        for segments in ([[1, 4, 2], [4, 6, 3]], [[1, 9, 2], [3, 4, 1]], [[2, 2, 1], [2, 2, 1]]):
            for function in (calculate_maximum_consecutive_sum, max_window_total):
                with self.subTest(segments=segments, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(2, segments)

    def test_shared_positions_add_up(self):
        # Money by position: 2 2 2 5 3 3
        segments = [[1, 4, 2], [4, 6, 3]]
        self.assertEqual(max_window_total_with_overlaps(1, segments), 5)
        self.assertEqual(max_window_total_with_overlaps(2, segments), 8)
        self.assertEqual(max_window_total_with_overlaps(3, segments), 11)

    def test_nested_and_identical_segments(self):
        self.assertEqual(max_window_total_with_overlaps(2, [[1, 9, 2], [3, 4, 1]]), 6)
        self.assertEqual(max_window_total_with_overlaps(2, [[2, 2, 1], [2, 2, 1]]), 2)


class ValidationTests(unittest.TestCase):
    def test_invalid_k(self):
        for function in ALL_FUNCTIONS:
            for k in (0, -1, 1.5, "2", True):
                with self.subTest(function=function.__name__, k=k):
                    with self.assertRaises(ValueError):
                        function(k, [[1, 2, 3]])

    def test_invalid_segments(self):
        bad = ([0, 2, 1], [-3, 2, 1], [5, 4, 1], [1, 2, -1], [1, 2], [1, 2, 3, 4], [1, 2.0, 3])
        for function in ALL_FUNCTIONS:
            for segment in bad:
                with self.subTest(function=function.__name__, segment=segment):
                    with self.assertRaises(ValueError):
                        function(2, [segment])


class RandomTests(unittest.TestCase):
    def test_disjoint_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(1500):
            segments = random_disjoint(rng)
            k = rng.randint(1, 20)
            expected = brute_force(k, segments)
            self.assertEqual(max_window_total(k, segments), expected, (k, segments))
            self.assertEqual(calculate_maximum_consecutive_sum(k, segments), expected)
            self.assertEqual(max_window_total_with_overlaps(k, segments), expected)

    def test_overlaps_against_brute_force(self):
        rng = random.Random(60)
        for _ in range(1500):
            segments = []
            for _ in range(rng.randint(1, 6)):
                start = rng.randint(1, 15)
                segments.append([start, start + rng.randint(0, 7), rng.randint(1, 9)])
            k = rng.randint(1, 20)
            self.assertEqual(
                max_window_total_with_overlaps(k, segments),
                brute_force(k, segments),
                (k, segments),
            )

    def test_full_size_sparse_input(self):
        # Segment i covers 5000 * i + 1 to 5000 * i + 1000 with money 3.
        segments = [[5000 * i + 1, 5000 * i + 1000, 3] for i in range(200_000)]
        # 10,000 positions reach exactly two full segments.
        self.assertEqual(max_window_total(10_000, segments), 6000)
        self.assertEqual(max_window_total(10_001, segments), 6003)


if __name__ == "__main__":
    unittest.main()
