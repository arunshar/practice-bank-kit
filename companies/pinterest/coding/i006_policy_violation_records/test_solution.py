import random
import unittest

from solution import (
    ManyQueryViolationLog,
    PostViolationLog,
    ViolationLog,
    count_unique_pins_for_ranges,
)

PIN_RECORDS = [
    (101, "spam", "2026-03-01"),
    (101, "spam", "2026-03-01"),
    (102, "spam", "2026-03-02"),
    (101, "copyright", "2026-03-02"),
    (103, "copyright", "2026-03-05"),
    (101, "spam", "2026-03-05"),
]
POST_RECORDS = [
    [1, "spam", 10],
    [1, "spam", 10],
    [2, "spam", 10],
    [1, "hate", 12],
    [2, "spam", 15],
    [3, "hate", 15],
]
BAD_DATES = [
    "2026-3-01", "2026/03/01", "20260301", "2026-02-30", "2026-13-01", "",
    "2026-W10-1", "2026-03-01 ", "\u0662026-03-01", None, 20260301,
]


def brute_total(rows, low, high):
    found = []
    for item, _, when in rows:
        if low <= when <= high and item not in found:
            found.append(item)
    return len(found)


def brute_per_policy(rows, low, high):
    result = {}
    for policy in {row[1] for row in rows}:
        count = brute_total([r for r in rows if r[1] == policy], low, high)
        if count:
            result[policy] = count
    return result


class PinLogCases:
    """The same cases run against both classes for the pin questions."""

    log_class = None

    def setUp(self):
        self.log = self.log_class(PIN_RECORDS)

    def test_policy_examples(self):
        self.assertEqual(self.log.unique_pins_for_policy("spam"), 2)
        self.assertEqual(self.log.unique_pins_for_policy("copyright"), 2)
        self.assertEqual(self.log.unique_pins_for_policy("nudity"), 0)
        self.assertEqual(self.log.unique_pins_for_policy("Spam"), 0)

    def test_range_examples(self):
        count = self.log.unique_pins_in_range
        self.assertEqual(count("2026-03-01", "2026-03-02"), 2)
        self.assertEqual(count("2026-03-05", "2026-03-05"), 2)
        self.assertEqual(count("2026-03-03", "2026-03-04"), 0)
        self.assertEqual(count("2026-03-01", "2026-03-05"), 3)

    def test_per_policy_examples(self):
        count = self.log.unique_pins_per_policy_in_range
        self.assertEqual(count("2026-03-01", "2026-03-02"), {"spam": 2, "copyright": 1})
        self.assertEqual(count("2026-03-05", "2026-03-05"), {"spam": 1, "copyright": 1})
        self.assertEqual(count("2026-03-03", "2026-03-04"), {})

    def test_each_end_of_the_range_counts(self):
        log = self.log_class([(1, "a", "2025-12-31"), (2, "a", "2026-01-01")])
        self.assertEqual(log.unique_pins_in_range("2025-12-31", "2026-01-01"), 2)
        self.assertEqual(log.unique_pins_in_range("2025-12-31", "2025-12-31"), 1)
        self.assertEqual(log.unique_pins_in_range("2026-01-01", "2026-01-02"), 1)
        self.assertEqual(log.unique_pins_in_range("2025-12-30", "2025-12-30"), 0)
        self.assertEqual(log.unique_pins_in_range("2026-01-02", "2026-01-03"), 0)

    def test_empty_log(self):
        log = self.log_class([])
        self.assertEqual(log.unique_pins_for_policy("spam"), 0)
        self.assertEqual(log.unique_pins_in_range("2026-01-01", "2026-12-31"), 0)
        self.assertEqual(
            log.unique_pins_per_policy_in_range("2026-01-01", "2026-12-31"), {})

    def test_zero_and_negative_ids(self):
        log = self.log_class([(0, "a", "2026-01-01"), (-1, "a", "2026-01-01")])
        self.assertEqual(log.unique_pins_for_policy("a"), 2)

    def test_reversed_range(self):
        with self.assertRaises(ValueError):
            self.log.unique_pins_in_range("2026-03-02", "2026-03-01")
        with self.assertRaises(ValueError):
            self.log.unique_pins_per_policy_in_range("2026-03-02", "2026-03-01")

    def test_bad_dates(self):
        for bad in BAD_DATES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.log_class([(1, "a", bad)])
                with self.assertRaises(ValueError):
                    self.log.unique_pins_in_range(bad, "2026-03-05")
                with self.assertRaises(ValueError):
                    self.log.unique_pins_per_policy_in_range("2026-03-01", bad)

    def test_bad_records(self):
        day = "2026-01-01"
        for bad in [("1", "a", day), (True, "a", day), (1.0, "a", day),
                    (1, "", day), (1, None, day), (1, "a"), (1, "a", day, 4)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.log_class([bad])
        for bad in ["", None, 7]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.log.unique_pins_for_policy(bad)

    def test_caller_edits_and_queries_do_not_change_the_log(self):
        rows = list(PIN_RECORDS)
        log = self.log_class(rows)
        rows.append((999, "spam", "2026-03-02"))
        log.unique_pins_for_policy("unknown")
        self.assertEqual(log.unique_pins_for_policy("spam"), 2)
        self.assertEqual(log.unique_pins_in_range("2026-03-01", "2026-03-05"), 3)
        self.assertEqual(log.unique_pins_per_policy_in_range(
            "2026-03-01", "2026-03-05"), {"spam": 2, "copyright": 2})

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(250):
            rows = [(rng.randint(-2, 5), rng.choice("abc"),
                     f"2026-03-{rng.randint(1, 9):02d}")
                    for _ in range(rng.randint(0, 25))]
            log = self.log_class(rows)
            for policy in "abcd":
                self.assertEqual(
                    log.unique_pins_for_policy(policy),
                    brute_total([r for r in rows if r[1] == policy], "0", "9"))
            for _ in range(5):
                low, high = sorted(f"2026-03-{rng.randint(1, 10):02d}" for _ in "xy")
                self.assertEqual(log.unique_pins_in_range(low, high),
                                 brute_total(rows, low, high))
                self.assertEqual(log.unique_pins_per_policy_in_range(low, high),
                                 brute_per_policy(rows, low, high))


class TestViolationLog(PinLogCases, unittest.TestCase):
    log_class = ViolationLog


class TestManyQueryViolationLog(PinLogCases, unittest.TestCase):
    log_class = ManyQueryViolationLog


class TestCountUniquePinsForRanges(unittest.TestCase):
    def test_examples_keep_input_order(self):
        ranges = [("2026-03-05", "2026-03-05"), ("2026-03-01", "2026-03-02"),
                  ("2026-03-03", "2026-03-04"), ("2026-03-01", "2026-03-05"),
                  ("2026-03-01", "2026-03-02")]
        self.assertEqual(count_unique_pins_for_ranges(PIN_RECORDS, ranges),
                         [2, 2, 0, 3, 2])

    def test_empty_inputs(self):
        self.assertEqual(count_unique_pins_for_ranges(PIN_RECORDS, []), [])
        self.assertEqual(
            count_unique_pins_for_ranges([], [("2026-01-01", "2026-01-02")]), [0])

    def test_bad_ranges(self):
        for bad in [("2026-03-02", "2026-03-01"), ("2026-3-1", "2026-03-02")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_unique_pins_for_ranges(PIN_RECORDS, [bad])

    def test_random_against_brute_force(self):
        rng = random.Random(66)
        for _ in range(400):
            rows = [(rng.randint(0, 6), rng.choice("ab"),
                     f"2026-03-{rng.randint(1, 12):02d}")
                    for _ in range(rng.randint(0, 30))]
            ranges = [tuple(sorted(f"2026-03-{rng.randint(1, 13):02d}" for _ in "xy"))
                      for _ in range(rng.randint(0, 12))]
            self.assertEqual(count_unique_pins_for_ranges(rows, ranges),
                             [brute_total(rows, low, high) for low, high in ranges])


class TestPostViolationLog(unittest.TestCase):
    def setUp(self):
        self.log = PostViolationLog(POST_RECORDS)

    def test_lookup_examples(self):
        self.assertEqual(self.log.unique_posts_for_policy("spam"), 2)
        self.assertEqual(self.log.unique_posts_for_policy("hate"), 2)
        self.assertEqual(self.log.unique_posts_for_policy("other"), 0)
        self.assertEqual(self.log.policies_for_post(1), ["hate", "spam"])
        self.assertEqual(self.log.policies_for_post(2), ["spam"])
        self.assertEqual(self.log.policies_for_post(9), [])

    def test_time_examples(self):
        self.assertEqual([self.log.unique_posts_at(t) for t in (9, 10, 11, 12, 15, 16)],
                         [0, 2, 0, 1, 2, 0])
        self.assertEqual(self.log.unique_posts_in_range(11, 15), 3)
        self.assertEqual(self.log.unique_posts_in_range(10, 12), 2)
        self.assertEqual(self.log.unique_posts_in_range(13, 14), 0)

    def test_two_readings_of_the_last_query(self):
        self.assertEqual(self.log.violation_records_per_policy_in_range(10, 12),
                         {"spam": 3, "hate": 1})
        self.assertEqual(self.log.unique_posts_per_policy_in_range(10, 12),
                         {"spam": 2, "hate": 1})
        self.assertEqual(self.log.violation_records_per_policy_in_range(13, 14), {})
        self.assertEqual(self.log.unique_posts_per_policy_in_range(13, 14), {})

    def test_errors(self):
        for bad in [[[1, "a", 5], [1, "a", 4]], [["1", "a", 5]], [[1, "", 5]],
                    [[1, "a", "5"]], [[1, "a", True]], [[1, "a"]]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                PostViolationLog(bad)
        for method in (self.log.unique_posts_in_range,
                       self.log.violation_records_per_policy_in_range,
                       self.log.unique_posts_per_policy_in_range):
            with self.assertRaises(ValueError):
                method(12, 10)
            with self.assertRaises(ValueError):
                method(10, "12")
        with self.assertRaises(ValueError):
            self.log.policies_for_post("1")
        with self.assertRaises(ValueError):
            self.log.unique_posts_at(None)
        with self.assertRaises(ValueError):
            self.log.unique_posts_for_policy("")

    def test_empty_log(self):
        log = PostViolationLog([])
        self.assertEqual(log.unique_posts_at(0), 0)
        self.assertEqual(log.unique_posts_in_range(-5, 5), 0)
        self.assertEqual(log.policies_for_post(1), [])

    def test_random_against_brute_force(self):
        rng = random.Random(666)
        for _ in range(300):
            rows = sorted(([rng.randint(-1, 4), rng.choice("abc"), rng.randint(-3, 8)]
                           for _ in range(rng.randint(0, 25))), key=lambda r: r[2])
            log = PostViolationLog(rows)
            for policy in "abcd":
                self.assertEqual(
                    log.unique_posts_for_policy(policy),
                    len({r[0] for r in rows if r[1] == policy}))
            for post in range(-2, 6):
                self.assertEqual(log.policies_for_post(post),
                                 sorted({r[1] for r in rows if r[0] == post}))
            for time in range(-4, 10):
                self.assertEqual(log.unique_posts_at(time),
                                 brute_total(rows, time, time))
            low, high = sorted(rng.randint(-4, 9) for _ in "xy")
            self.assertEqual(log.unique_posts_in_range(low, high),
                             brute_total(rows, low, high))
            self.assertEqual(log.unique_posts_per_policy_in_range(low, high),
                             brute_per_policy(rows, low, high))
            hits = [r[1] for r in rows if low <= r[2] <= high]
            self.assertEqual(log.violation_records_per_policy_in_range(low, high),
                             {p: hits.count(p) for p in set(hits)})


class TestAdversarial(unittest.TestCase):
    def test_record_that_is_not_a_triple(self):
        for bad in (None, 7, {1, 2, 3}, "abc", ()):
            for build in (ViolationLog, ManyQueryViolationLog, PostViolationLog,
                          lambda rows: count_unique_pins_for_ranges(rows, [])):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    build([bad])

    def test_dates_with_other_digits_are_rejected(self):
        for bad in ("\uff12\uff10\uff12\uff16-03-01", "2026-03-0\u0661", "2026-03-0\u00b9"):
            for log_class in (ViolationLog, ManyQueryViolationLog):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    log_class([(1, "a", bad)])

    def test_one_pin_on_many_dates_counts_once(self):
        rows = [(0, "a", f"2026-03-{day:02d}") for day in range(1, 29)]
        ranges = [(f"2026-03-{low:02d}", f"2026-03-{high:02d}")
                  for low in range(1, 29) for high in range(low, 29)]
        self.assertEqual(count_unique_pins_for_ranges(rows, ranges), [1] * len(ranges))
        for log in (ViolationLog(rows), ManyQueryViolationLog(rows)):
            self.assertEqual(log.unique_pins_in_range(*ranges[5]), 1)
            self.assertEqual(log.unique_pins_per_policy_in_range(*ranges[5]), {"a": 1})

    def test_record_generators_and_other_alphabets(self):
        rows = [(-3, "\u00e9t\u00e9", "2026-01-01"), (0, "\u00e9t\u00e9", "2026-01-01")]
        for log_class in (ViolationLog, ManyQueryViolationLog):
            log = log_class(row for row in rows)
            self.assertEqual(log.unique_pins_for_policy("\u00e9t\u00e9"), 2)
            self.assertEqual(log.unique_pins_in_range("2026-01-01", "2026-01-01"), 2)


if __name__ == "__main__":
    unittest.main()
