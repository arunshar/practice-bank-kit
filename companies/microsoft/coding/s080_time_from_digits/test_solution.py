import random
import unittest
from itertools import combinations_with_replacement, product

from solution import (
    NO_TIME,
    count_valid_times,
    largest_time,
    largest_time_with_seconds,
    smallest_time,
    solve_line,
    valid_times,
)


def scan_clock(digits):
    """Brute force: walk all 1440 minutes and compare the sorted digits."""
    wanted = sorted(str(d) for d in digits)
    found = []
    for hour in range(24):
        for minute in range(60):
            text = "%02d:%02d" % (hour, minute)
            if sorted(text.replace(":", "")) == wanted:
                found.append(text)
    return found


def latest_with_seconds_by_scan(digits):
    wanted = sorted(str(d) for d in digits)
    for second in range(86399, -1, -1):
        text = "%02d%02d%02d" % (second // 3600, second // 60 % 60, second % 60)
        if sorted(text) == wanted:
            return "%s:%s:%s" % (text[:2], text[2:4], text[4:])
    return "-1"


class LargestTimeTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(largest_time([1, 2, 3, 4]), "23:41")
        self.assertEqual(largest_time([5, 5, 5, 5]), "-1")
        self.assertEqual(NO_TIME, "-1")

    def test_leading_zeros_are_kept(self):
        self.assertEqual(largest_time([0, 0, 0, 0]), "00:00")
        self.assertEqual(largest_time([9, 0, 0, 0]), "09:00")
        self.assertEqual(largest_time([0, 0, 0, 1]), "10:00")

    def test_limits_of_hour_and_minute(self):
        self.assertEqual(largest_time([9, 5, 3, 2]), "23:59")
        self.assertEqual(largest_time([2, 4, 0, 0]), "20:40")
        self.assertEqual(largest_time([2, 4, 5, 9]), "-1")
        self.assertEqual(largest_time([1, 9, 6, 0]), "19:06")
        self.assertEqual(largest_time([1, 9, 6, 6]), "-1")

    def test_best_hour_can_leave_bad_minutes(self):
        self.assertEqual(largest_time([2, 0, 6, 6]), "06:26")

    def test_input_is_not_changed(self):
        digits = [4, 1, 3, 2]
        largest_time(digits)
        self.assertEqual(digits, [4, 1, 3, 2])

    def test_accepts_a_tuple(self):
        self.assertEqual(largest_time((1, 2, 3, 4)), "23:41")


class CountAndListTests(unittest.TestCase):
    def test_all_different_digits(self):
        self.assertEqual(
            valid_times([1, 2, 3, 4]),
            ["12:34", "12:43", "13:24", "13:42", "14:23", "14:32",
             "21:34", "21:43", "23:14", "23:41"],
        )
        self.assertEqual(count_valid_times([1, 2, 3, 4]), 10)

    def test_equal_digits_do_not_repeat_a_time(self):
        self.assertEqual(valid_times([0, 0, 0, 0]), ["00:00"])
        self.assertEqual(count_valid_times([0, 0, 0, 0]), 1)
        self.assertEqual(valid_times([1, 1, 2, 2]),
                         ["11:22", "12:12", "12:21", "21:12", "21:21", "22:11"])

    def test_no_time(self):
        self.assertEqual(valid_times([5, 5, 5, 5]), [])
        self.assertEqual(count_valid_times([5, 5, 5, 5]), 0)

    def test_smallest(self):
        self.assertEqual(smallest_time([1, 2, 3, 4]), "12:34")
        self.assertEqual(smallest_time([9, 0, 0, 0]), "00:09")
        self.assertEqual(smallest_time([5, 5, 5, 5]), "-1")


class SecondsTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(largest_time_with_seconds([2, 3, 5, 9, 5, 9]), "23:59:59")
        self.assertEqual(largest_time_with_seconds([0] * 6), "00:00:00")
        self.assertEqual(largest_time_with_seconds([1, 2, 3, 4, 5, 6]), "23:56:41")
        self.assertEqual(largest_time_with_seconds([9] * 6), "-1")

    def test_random_against_scan(self):
        rng = random.Random(80)
        for _ in range(15):
            digits = [rng.choice([0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]) for _ in range(6)]
            self.assertEqual(largest_time_with_seconds(digits),
                             latest_with_seconds_by_scan(digits), digits)


class RandomTests(unittest.TestCase):
    def test_random_against_scan(self):
        rng = random.Random(1080)
        for _ in range(400):
            digits = [rng.randint(0, 9) for _ in range(4)]
            expected = scan_clock(digits)
            self.assertEqual(valid_times(digits), expected, digits)
            self.assertEqual(count_valid_times(digits), len(expected), digits)
            self.assertEqual(largest_time(digits), expected[-1] if expected else "-1")
            self.assertEqual(smallest_time(digits), expected[0] if expected else "-1")

    def test_every_time_appears_once_over_all_digit_sets(self):
        seen = []
        for a in range(10):
            for b in range(a, 10):
                for c in range(b, 10):
                    for d in range(c, 10):
                        seen.extend(valid_times([a, b, c, d]))
        self.assertEqual(len(seen), 1440)
        self.assertEqual(len(set(seen)), 1440)


class InputTests(unittest.TestCase):
    def test_line_format(self):
        self.assertEqual(solve_line("1 2 3 4"), "23:41")
        self.assertEqual(solve_line("  5 5 5 5\n"), "-1")
        self.assertEqual(solve_line("0 4 0 0"), "04:00")

    def test_bad_lines(self):
        for line in ["", "1 2 3", "1 2 3 4 5", "1 2 3 -4", "1 2 3 10",
                     "1 2 3 x", "1 2 3 \u0664", "1234"]:
            with self.assertRaises(ValueError, msg=line):
                solve_line(line)

    def test_bad_digits(self):
        for bad in [[], [1, 2, 3], [1, 2, 3, 4, 5], [1, 2, 3, -1],
                    [1, 2, 3, 10], [1, 2, 3, "4"], [1, 2, 3, 4.0], [1, 2, 3, True]]:
            for function in (largest_time, smallest_time, valid_times, count_valid_times):
                with self.assertRaises(ValueError, msg=(function.__name__, bad)):
                    function(bad)
        for bad in [[1, 2, 3, 4], [0, 0, 0, 0, 0, -1], [0, 0, 0, 0, 0, 10], [0] * 7]:
            with self.assertRaises(ValueError, msg=bad):
                largest_time_with_seconds(bad)


class AdversarialTests(unittest.TestCase):
    def test_every_ordered_input(self):
        by_digits = {}
        for hour in range(24):
            for minute in range(60):
                text = "%02d:%02d" % (hour, minute)
                by_digits.setdefault("".join(sorted(text.replace(":", ""))), []).append(text)
        for digits in product(range(10), repeat=4):
            expected = by_digits.get("".join(map(str, sorted(digits))), [])
            self.assertEqual(largest_time(digits), expected[-1] if expected else "-1", digits)
            self.assertEqual(count_valid_times(digits), len(expected), digits)

    def test_largest_count(self):
        # solution.md states that 18 is the maximum and that only 0 1 2 3 reach it.
        counts = {d: count_valid_times(d) for d in combinations_with_replacement(range(10), 4)}
        self.assertEqual(len(counts), 715)
        self.assertEqual([d for d, c in counts.items() if c >= 18], [(0, 1, 2, 3)])
        self.assertEqual(counts[0, 1, 2, 3], 18)

    def test_limits_of_every_field_with_seconds(self):
        self.assertEqual(largest_time_with_seconds([2, 4, 0, 0, 0, 0]), "20:40:00")
        self.assertEqual(largest_time_with_seconds([1, 9, 6, 0, 6, 0]), "19:06:06")
        self.assertEqual(largest_time_with_seconds([2, 4, 5, 9, 5, 9]), "-1")


if __name__ == "__main__":
    unittest.main()
