"""Tests for l040. They import only from the module solution."""

import random
import unittest
from itertools import product

from solution import (
    FlowerBed,
    RangeFlowerBed,
    answer_queries,
    can_place_flowers,
    solve_text,
)


def largest_true(asks):
    """Return the largest n for which asks(n) is true, and check n = 0."""
    if not asks(0):
        raise AssertionError("n = 0 must always be possible")
    n = 0
    while asks(n + 1):
        n += 1
    return n


def whole_count(bed):
    return largest_true(FlowerBed(bed).can_plant)


def range_count(prepared, start, end):
    return largest_true(lambda n: prepared.can_plant(start, end, n))


def legal_additions(bed):
    """Return every legal set of new plots, found by trying all subsets."""
    m = len(bed)
    result = []
    for choice in product((0, 1), repeat=m):
        if any(old and new for old, new in zip(bed, choice)):
            continue
        after = [old + new for old, new in zip(bed, choice)]
        if any(after[i] and after[i + 1] for i in range(m - 1)):
            continue
        result.append([i for i in range(m) if choice[i]])
    return result


def brute_capacity(additions, start, end):
    """Return the size of the largest addition that stays in the range."""
    return max(
        len(plots) for plots in additions
        if all(start <= p <= end for p in plots)
    )


def valid_beds(m):
    """Return every bed of length m without neighboring flowers."""
    return [
        list(bed) for bed in product((0, 1), repeat=m)
        if not any(bed[i] and bed[i + 1] for i in range(m - 1))
    ]


def random_bed(rng, m, density):
    bed = []
    for _ in range(m):
        blocked = bool(bed) and bed[-1] == 1
        bed.append(1 if not blocked and rng.random() < density else 0)
    return bed


BAD_BEDS = [[], [1, 1], [0, 1, 1, 0], [0, 2], [-1, 0], [0, True], [0.0], ["0"]]
BAD_COUNTS = [-1, 1.0, True, "1", None]


class TestExamples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            answer_queries([1, 0, 0, 0, 1], [0, 1, 2]), [True, True, False]
        )
        self.assertEqual(
            solve_text("5 3\n1 0 0 0 1\n0 1 2\n"), "true\ntrue\nfalse"
        )

    def test_own_examples(self):
        self.assertEqual(answer_queries([0], [0, 1, 2]), [True, True, False])
        self.assertEqual(answer_queries([0] * 5, [3, 4]), [True, False])
        self.assertEqual(answer_queries([1, 0, 0], [1, 2]), [True, False])
        self.assertEqual(answer_queries([1, 0, 0, 1], [0, 1]), [True, False])

    def test_range_examples(self):
        bed = RangeFlowerBed([1, 0, 0, 0, 0, 0, 1])
        self.assertEqual(range_count(bed, 0, 6), 2)
        self.assertEqual(range_count(bed, 2, 4), 2)
        self.assertEqual(range_count(bed, 3, 4), 1)
        self.assertEqual(range_count(bed, 1, 1), 0)


class TestWholeBed(unittest.TestCase):
    def test_small_beds(self):
        cases = [
            ([0], 1), ([1], 0), ([0, 0], 1), ([1, 0], 0), ([0, 1], 0),
            ([0, 0, 0], 2), ([0, 1, 0], 0), ([1, 0, 1], 0), ([0, 0, 1], 1),
            ([1, 0, 0], 1), ([0, 0, 1, 0, 0], 2), ([1, 0, 0, 0, 0, 1], 1),
            ([1, 0, 0, 0, 0, 0, 1], 2),
        ]
        for bed, expected in cases:
            with self.subTest(bed=bed):
                self.assertEqual(whole_count(bed), expected)

    def test_all_short_beds_against_brute_force(self):
        for m in range(1, 10):
            for bed in valid_beds(m):
                expected = max(len(p) for p in legal_additions(bed))
                self.assertEqual(whole_count(bed), expected, bed)
                prepared = FlowerBed(bed)
                for n in range(m + 2):
                    self.assertEqual(prepared.can_plant(n), n <= expected)
                    self.assertEqual(can_place_flowers(bed, n), n <= expected)

    def test_queries_are_independent_and_keep_order(self):
        self.assertEqual(
            answer_queries([0, 0, 0], [2, 2, 3, 0, 2, 10**9]),
            [True, True, False, True, True, False],
        )
        self.assertEqual(answer_queries([0], []), [])

    def test_blocked_ends_and_huge_n(self):
        self.assertEqual(whole_count([0, 1, 0, 0, 1, 0]), 0)
        self.assertEqual(whole_count([0, 0, 1, 0, 0, 0, 1, 0, 0]), 3)
        self.assertFalse(FlowerBed([0, 0]).can_plant(10**30))

    def test_caller_list_is_safe(self):
        bed = [0, 0, 0, 0, 0]
        whole, part = FlowerBed(bed), RangeFlowerBed(bed)
        answer_queries(bed, [1])
        self.assertEqual(bed, [0, 0, 0, 0, 0])
        bed[2] = 1
        self.assertTrue(whole.can_plant(3))
        self.assertEqual(range_count(part, 0, 4), 3)

    def test_large_input(self):
        m = 200_000
        answers = answer_queries([0] * m, range(m))
        self.assertEqual(answers.count(True), m // 2 + 1)
        self.assertTrue(answers[m // 2])
        self.assertFalse(answers[m // 2 + 1])


class TestRange(unittest.TestCase):
    def check_bed(self, bed):
        additions = legal_additions(bed)
        prepared = RangeFlowerBed(bed)
        for start in range(len(bed)):
            for end in range(start, len(bed)):
                expected = brute_capacity(additions, start, end)
                where = (bed, start, end)
                self.assertEqual(range_count(prepared, start, end), expected, where)
                self.assertTrue(prepared.can_plant(start, end, expected))
                self.assertFalse(prepared.can_plant(start, end, expected + 1))

    def test_all_short_beds_against_brute_force(self):
        for m in range(1, 8):
            for bed in valid_beds(m):
                self.check_bed(bed)

    def test_random_beds_against_brute_force(self):
        rng = random.Random(40)
        for _ in range(40):
            self.check_bed(random_bed(rng, rng.randint(8, 12), rng.random() / 2))

    def test_flower_outside_the_range_still_blocks(self):
        bed = RangeFlowerBed([1, 0, 0, 0, 1])
        self.assertEqual(range_count(bed, 1, 3), 1)
        self.assertEqual(range_count(bed, 1, 1), 0)
        self.assertEqual(range_count(bed, 3, 3), 0)
        self.assertEqual(range_count(bed, 2, 2), 1)

    def test_full_range_matches_whole_bed_on_long_beds(self):
        rng = random.Random(41)
        for density in (0.0, 0.05, 0.3, 1.0):
            bed = random_bed(rng, 5_000, density)
            self.assertEqual(
                range_count(RangeFlowerBed(bed), 0, len(bed) - 1),
                whole_count(bed),
            )

    def test_large_input(self):
        m = 200_000
        bed = RangeFlowerBed([0] * m)
        for start in range(m):
            fits = (m - start + 1) // 2
            self.assertTrue(bed.can_plant(start, m - 1, fits))
            self.assertFalse(bed.can_plant(start, m - 1, fits + 1))

    def test_range_that_starts_inside_a_run_and_cuts_the_last_run(self):
        bed = RangeFlowerBed([0, 0, 0, 0, 1, 0, 0, 0, 0, 0])
        # Plots 1 and 2 hold one flower, and plots 6 and 7 hold one more.
        self.assertEqual(range_count(bed, 1, 7), 2)
        self.assertEqual(range_count(bed, 0, 8), 4)
        self.assertEqual(range_count(bed, 4, 5), 0)

    def test_bad_ranges(self):
        bed = RangeFlowerBed([0, 0, 0])
        for start, end in [(-1, 1), (0, 3), (2, 1), (-2, -1), (3, 3),
                           (0.0, 1), (0, True), (None, 1)]:
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    bed.can_plant(start, end, 0)


class TestValidation(unittest.TestCase):
    def test_bad_beds(self):
        for bed in BAD_BEDS:
            with self.subTest(bed=bed):
                with self.assertRaises(ValueError):
                    FlowerBed(bed)
                with self.assertRaises(ValueError):
                    RangeFlowerBed(bed)
                with self.assertRaises(ValueError):
                    answer_queries(bed, [0])
                with self.assertRaises(ValueError):
                    can_place_flowers(bed, 0)

    def test_bad_counts(self):
        for n in BAD_COUNTS:
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    FlowerBed([0]).can_plant(n)
                with self.assertRaises(ValueError):
                    RangeFlowerBed([0]).can_plant(0, 0, n)
                with self.assertRaises(ValueError):
                    can_place_flowers([0], n)
                with self.assertRaises(ValueError):
                    answer_queries([0], [0, n])

    def test_text_format(self):
        self.assertEqual(solve_text("1 1 0 1"), "true")
        self.assertEqual(solve_text("  2 1\n\n0 0\n2  "), "false")
        bad_texts = [
            "", "1", "0 1\n\n0", "1 0\n0\n", "2 1\n0\n1", "1 1\n0\n1 1",
            "1 1\n0\n-1", "1 1\n2\n0", "2 1\n1 1\n0", "1 1\n0\n1_0",
            "1 1\n0\n\u0661", "1 1\n0\nx",
        ]
        for text in bad_texts:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


if __name__ == "__main__":
    unittest.main()
