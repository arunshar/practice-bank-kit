"""Tests for m057. Brute-force checkers live in this file."""

import itertools
import random
import time
import unittest

from solution import (
    Street,
    last_step_with_exact_run,
    longest_run_after_each_build,
    longest_run_bounds_after_each_build,
)

BAD_INTS = [True, False, 1.0, "1", None]


def runs_of(houses):
    """Return every maximal run as (first, last), by sorting the houses."""
    runs = []
    for p in sorted(houses):
        if runs and runs[-1][1] == p - 1:
            runs[-1] = (runs[-1][0], p)
        else:
            runs.append((p, p))
    return runs


def slow_lengths(positions):
    houses, out = set(), []
    for p in positions:
        houses.add(p)
        out.append(max(b - a + 1 for a, b in runs_of(houses)))
    return out


def slow_bounds(positions):
    houses, out = set(), []
    for p in positions:
        houses.add(p)
        out.append(min(runs_of(houses), key=lambda r: (r[0] - r[1], r[0])))
    return out


def slow_last_step(order, length):
    answer = -1
    for step in range(1, len(order) + 1):
        if any(b - a + 1 == length for a, b in runs_of(order[:step])):
            answer = step
    return answer


class LengthTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([2, 1, 3], [1, 2, 3]),
            ([1, 3, 2], [1, 1, 3]),
            ([5, 9, 6, 8, 7], [1, 1, 2, 2, 5]),
            ([4, 4, 5, 4], [1, 1, 2, 2]),
            ([0, -1, 1], [1, 2, 3]),
            ([10, 20, 30], [1, 1, 1]),
            ([], []),
        ]
        for positions, expected in cases:
            with self.subTest(positions=positions):
                self.assertEqual(
                    longest_run_after_each_build(positions), expected
                )

    def test_gap_of_one_lot_does_not_touch(self):
        self.assertEqual(longest_run_after_each_build([3, 5]), [1, 1])

    def test_repeat_inside_a_run_then_growth(self):
        # The middle of a run is rebuilt before both ends grow.
        self.assertEqual(
            longest_run_after_each_build([1, 2, 3, 2, 2, 4, 0]),
            [1, 2, 3, 3, 3, 4, 5],
        )

    def test_shorter_run_does_not_lower_the_answer(self):
        self.assertEqual(
            longest_run_after_each_build([1, 2, 3, 10, 11]), [1, 2, 3, 3, 3]
        )

    def test_huge_positions(self):
        big = 10**18
        self.assertEqual(
            longest_run_after_each_build([big, -big, big + 1]), [1, 1, 2]
        )

    def test_bad_values(self):
        for bad in BAD_INTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_after_each_build([1, bad])

    def test_generator_is_read_once(self):
        self.assertEqual(
            longest_run_after_each_build(p for p in [1, 3, 2]), [1, 1, 3]
        )
        self.assertEqual(
            longest_run_bounds_after_each_build(p for p in [1, 3, 2]),
            [(1, 1), (1, 1), (1, 3)],
        )

    def test_digit_strings_are_refused(self):
        for bad in ("7", "\u0667", b"7"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_after_each_build([bad])

    def test_every_order_of_a_short_street_with_a_repeat(self):
        for order in itertools.permutations([-2, -1, 0, 1, 2, 4]):
            positions = [*order, order[0], 3]
            self.assertEqual(
                longest_run_after_each_build(positions), slow_lengths(positions)
            )

    def test_input_is_not_changed(self):
        positions = [3, 1, 2, 2]
        longest_run_after_each_build(positions)
        longest_run_bounds_after_each_build(positions)
        self.assertEqual(positions, [3, 1, 2, 2])

    def test_random_against_brute_force(self):
        rng = random.Random(57)
        for _ in range(600):
            span = rng.randint(1, 14)
            positions = [
                rng.randint(-span, span) for _ in range(rng.randint(0, 25))
            ]
            self.assertEqual(
                longest_run_after_each_build(positions),
                slow_lengths(positions),
                positions,
            )

    def test_large_input_is_fast(self):
        n = 100_000
        start = time.perf_counter()
        self.assertEqual(
            longest_run_after_each_build(range(n)), list(range(1, n + 1))
        )
        shuffled = list(range(n))
        random.Random(5).shuffle(shuffled)
        self.assertEqual(longest_run_after_each_build(shuffled)[-1], n)
        self.assertLess(time.perf_counter() - start, 3)


class BoundsTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            longest_run_bounds_after_each_build([8, 2, 9, 1]),
            [(8, 8), (2, 2), (8, 9), (1, 2)],
        )

    def test_tie_keeps_smaller_first(self):
        self.assertEqual(
            longest_run_bounds_after_each_build([2, 8]), [(2, 2), (2, 2)]
        )

    def test_empty_and_negative(self):
        self.assertEqual(longest_run_bounds_after_each_build([]), [])
        self.assertEqual(
            longest_run_bounds_after_each_build([-1, 0, 0]),
            [(-1, -1), (-1, 0), (-1, 0)],
        )

    def test_bad_values(self):
        for bad in BAD_INTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_bounds_after_each_build([bad])

    def test_random_against_brute_force(self):
        rng = random.Random(58)
        for _ in range(600):
            positions = [
                rng.randint(-9, 9) for _ in range(rng.randint(0, 22))
            ]
            self.assertEqual(
                longest_run_bounds_after_each_build(positions),
                slow_bounds(positions),
                positions,
            )


class ExactRunTests(unittest.TestCase):
    def test_example(self):
        order = [3, 5, 1, 2, 4]
        expected = {1: 4, 2: -1, 3: 4, 4: -1, 5: 5}
        for length, step in expected.items():
            with self.subTest(length=length):
                self.assertEqual(last_step_with_exact_run(order, length), step)

    def test_single_lot(self):
        self.assertEqual(last_step_with_exact_run([1], 1), 1)

    def test_two_exact_runs_joined_at_once(self):
        # Runs 1-2 and 4-5 both have length 2 until lot 3 joins them.
        self.assertEqual(last_step_with_exact_run([1, 2, 4, 5, 3], 2), 4)

    def test_bad_length(self):
        for bad in [0, -1, 4] + BAD_INTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                last_step_with_exact_run([1, 2, 3], bad)

    def test_bad_order(self):
        for bad in ([0, 1], [1, 3], [1, 1], [-1, 1], [], [True, 2], [1.0, 2]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                last_step_with_exact_run(bad, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(59)
        for _ in range(300):
            order = list(range(1, rng.randint(1, 12) + 1))
            rng.shuffle(order)
            for length in range(1, len(order) + 1):
                self.assertEqual(
                    last_step_with_exact_run(order, length),
                    slow_last_step(order, length),
                    (order, length),
                )


class StreetTests(unittest.TestCase):
    def test_example(self):
        street = Street(5)
        self.assertEqual([street.build(p) for p in (1, 2, 3)], [1, 2, 3])
        self.assertEqual(street.demolish(2), 1)

    def test_repeats_and_empty_street(self):
        street = Street(3)
        self.assertEqual(street.demolish(1), 0)
        self.assertEqual(street.build(1), 1)
        self.assertEqual(street.build(1), 1)
        self.assertEqual(street.demolish(1), 0)

    def test_one_lot(self):
        street = Street(1)
        self.assertEqual(street.build(0), 1)
        self.assertEqual(street.demolish(0), 0)

    def test_bad_positions_leave_street_unchanged(self):
        street = Street(5)
        street.build(4)
        for bad in [-1, 5, 7, 8] + BAD_INTS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    street.build(bad)
                with self.assertRaises(ValueError):
                    street.demolish(bad)
        self.assertEqual(street.build(3), 2)

    def test_bad_lot_count(self):
        for bad in [0, -1] + BAD_INTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Street(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(60)
        for lot_count in list(range(1, 20)) * 4:
            street, houses = Street(lot_count), set()
            for _ in range(60):
                p = rng.randrange(lot_count)
                if rng.random() < 0.7:
                    houses.add(p)
                    got = street.build(p)
                else:
                    houses.discard(p)
                    got = street.demolish(p)
                want = max((b - a + 1 for a, b in runs_of(houses)), default=0)
                self.assertEqual(got, want, (lot_count, sorted(houses)))

    def test_large_street_is_fast(self):
        n = 20_000
        street = Street(n)
        start = time.perf_counter()
        for p in range(n):
            self.assertEqual(street.build(p), p + 1)
        for _ in range(1_000):
            self.assertEqual(street.demolish(n // 2), n // 2)
            self.assertEqual(street.build(n // 2), n)
        self.assertLess(time.perf_counter() - start, 5)


if __name__ == "__main__":
    unittest.main()
