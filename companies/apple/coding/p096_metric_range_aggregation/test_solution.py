"""Tests for p096. Only the public names of solution are used."""

import random
import unittest
from fractions import Fraction

from solution import (Aggregate, MetricStore, answer_all_at_once,
                      format_aggregate, run_program)

LOW, HIGH = -(2**31), 2**31 - 1
RULES = ("all", "exact", "first", "last", "min", "max", "sum")


def brute(reports, key, start, end, rule="all"):
    """Scan every report in arrival order and summarize the values that count."""
    per_instant = {}
    for k, t, v in reports:
        if k != key or not start <= t <= end:
            continue
        have = per_instant.get(t)
        if have is None:
            per_instant[t] = [v]
        elif rule == "all":
            have.append(v)
        elif rule == "exact":
            if v not in have:
                have.append(v)
        elif rule == "last":
            have[0] = v
        elif rule == "min":
            have[0] = min(have[0], v)
        elif rule == "max":
            have[0] = max(have[0], v)
        elif rule == "sum":
            have[0] += v
    values = [v for group in per_instant.values() for v in group]
    if not values:
        return None
    return (len(values), sum(values), min(values), max(values))


def store_with(points, rule="all", key="a"):
    store = MetricStore(rule)
    for timestamp, value in points:
        store.add(key, timestamp, value)
    return store


def program(*operations):
    return "\n".join([str(len(operations)), *operations]) + "\n"


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        text = program("ADD a 1 10", "ADD a 2 20", "ADD a 3 30",
                       "AGG a 1 3", "AGG a 2 2")
        self.assertEqual(run_program(text),
                         ["3 60 10 30 20.00", "1 20 20 20 20.00"])

    def test_out_of_order_and_negative(self):
        text = program("ADD cpu 9 -4", "ADD cpu 3 7", "ADD cpu 5 -4",
                       "AGG cpu 3 5", "AGG cpu 10 20")
        self.assertEqual(run_program(text), ["2 3 -4 7 1.50", "EMPTY"])

    def test_repeated_time(self):
        text = program("ADD a 1 10", "ADD a 1 30", "AGG a 1 1")
        self.assertEqual(run_program(text), ["2 40 10 30 20.00"])


class RangeTests(unittest.TestCase):
    def setUp(self):
        self.store = store_with([(10, 1), (20, 2), (30, 4)])

    def total(self, start, end):
        result = self.store.aggregate("a", start, end)
        return None if result is None else result.total

    def test_both_ends_are_included(self):
        self.assertEqual(self.total(10, 30), 7)
        self.assertEqual(self.total(11, 30), 6)
        self.assertEqual(self.total(10, 29), 3)
        self.assertEqual(self.total(30, 30), 4)

    def test_gaps_reversed_and_unknown(self):
        self.assertIsNone(self.total(11, 19))
        self.assertIsNone(self.total(31, 99))
        self.assertIsNone(self.total(-5, 9))
        self.assertIsNone(self.total(30, 10))
        self.assertIsNone(self.store.aggregate("b", 0, 99))
        self.assertIsNone(self.store.aggregate("A", 0, 99))
        self.assertIsNone(MetricStore().aggregate("a", 0, 1))

    def test_keys_are_separate(self):
        self.store.add("b", 20, 100)
        self.assertEqual(self.store.aggregate("b", 0, 99), Aggregate(1, 100, 100, 100))
        self.assertEqual(self.total(0, 99), 7)

    def test_queries_between_adds(self):
        self.store.add("a", 15, -50)
        self.assertEqual(self.store.aggregate("a", 10, 20), Aggregate(3, -47, -50, 2))

    def test_average(self):
        self.assertAlmostEqual(self.store.aggregate("a", 0, 99).average, 7 / 3)

    def test_extreme_numbers(self):
        store = store_with([(LOW, HIGH), (HIGH, HIGH), (0, LOW), (1, HIGH)])
        self.assertEqual(store.aggregate("a", LOW, HIGH),
                         Aggregate(4, 3 * HIGH + LOW, LOW, HIGH))
        self.assertEqual(store.aggregate("a", LOW, LOW).count, 1)

    def test_sorted_arrival_does_not_recurse_too_deep(self):
        store = store_with((t, 1) for t in range(20000))
        self.assertEqual(store.aggregate("a", 1, 19998).total, 19998)
        reverse = store_with((t, 1) for t in range(20000, 0, -1))
        self.assertEqual(reverse.aggregate("a", 0, HIGH).count, 20000)


class DuplicateTests(unittest.TestCase):
    def test_each_rule(self):
        reports = [(5, 3), (5, 9), (5, 3), (5, 1), (6, 2)]
        expected = {
            "all": Aggregate(5, 18, 1, 9),
            "exact": Aggregate(4, 15, 1, 9),
            "first": Aggregate(2, 5, 2, 3),
            "last": Aggregate(2, 3, 1, 2),
            "min": Aggregate(2, 3, 1, 2),
            "max": Aggregate(2, 11, 2, 9),
            "sum": Aggregate(2, 18, 2, 16),
        }
        for rule, want in expected.items():
            with self.subTest(rule=rule):
                self.assertEqual(store_with(reports, rule).aggregate("a", 0, 9), want)

    def test_replacement_lowers_the_maximum(self):
        store = store_with([(1, 5), (2, 100), (3, 7)], "last")
        store.add("a", 2, 6)
        self.assertEqual(store.aggregate("a", 1, 3), Aggregate(3, 18, 5, 7))

    def test_exact_rule_is_per_key_and_time(self):
        store = store_with([(1, 5), (2, 5)], "exact")
        store.add("b", 1, 5)
        self.assertEqual(store.aggregate("a", 0, 9).count, 2)
        self.assertEqual(store.aggregate("b", 0, 9).count, 1)


class FormatTests(unittest.TestCase):
    def line(self, total, count):
        return format_aggregate(Aggregate(count, total, 0, 0)).split()[-1]

    def test_rounding(self):
        self.assertEqual(self.line(1, 8), "0.13")
        self.assertEqual(self.line(-1, 8), "-0.13")
        self.assertEqual(self.line(1, 3), "0.33")
        self.assertEqual(self.line(2, 3), "0.67")
        self.assertEqual(self.line(199, 200), "1.00")
        self.assertEqual(self.line(-1, 1000), "0.00")
        self.assertEqual(self.line(-1, 200), "-0.01")
        self.assertEqual(self.line(-5, 4), "-1.25")
        self.assertEqual(self.line(1005, 1000), "1.01")

    def test_full_line_and_empty(self):
        self.assertEqual(format_aggregate(Aggregate(2, -3, -4, 1)), "2 -3 -4 1 -1.50")
        self.assertEqual(format_aggregate(None), "EMPTY")


class ValidationTests(unittest.TestCase):
    def test_bad_numbers(self):
        store = MetricStore()
        for bad in (HIGH + 1, LOW - 1, 1.0, "1", True, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    store.add("a", bad, 0)
                with self.assertRaises(ValueError):
                    store.add("a", 0, bad)
                with self.assertRaises(ValueError):
                    store.aggregate("a", bad, 0)
                with self.assertRaises(ValueError):
                    store.aggregate("a", 0, bad)
        self.assertIsNone(store.aggregate("a", LOW, HIGH))

    def test_bad_keys_and_rule(self):
        for key in ("", " ", "a b", "a\n", 3, None):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    MetricStore().add(key, 0, 0)
                with self.assertRaises(ValueError):
                    MetricStore().aggregate(key, 0, 0)
        with self.assertRaises(ValueError):
            MetricStore("newest")

    def test_bad_programs(self):
        bad = ["", "0\n", "2\nADD a 1 1\n", "1\nADD a 1 1\nADD a 2 2\n",
               "1\nPUT a 1 1\n", "1\nADD a 1\n", "1\nADD a 1 1 1\n",
               "1\nADD a +1 1\n", "1\nADD a 1_0 1\n", "1\nADD a 1 \u0663\n",
               "1\nADD a - 1\n", "\u0661\nADD a 1 1\n", "100001\n",
               "1\nADD a 2147483648 1\n"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_program(text)

    def test_trailing_blank_lines_and_windows_endings(self):
        text = "2\r\nADD a -1 -2\r\nAGG a -1 -1\r\n\r\n"
        self.assertEqual(run_program(text), ["1 -2 -2 -2 -2.00"])

    def test_largest_program(self):
        ops = [f"ADD k {i} {i % 7}" for i in range(50000)]
        ops += ["AGG k 0 49999"] * 50000
        out = run_program(program(*ops))
        self.assertEqual(len(out), 50000)
        self.assertEqual(out[0].split()[0], "50000")

    def test_batch_rejects_bad_operations(self):
        with self.assertRaises(ValueError):
            answer_all_at_once([("DEL", "a", 1, 1)])
        with self.assertRaises(ValueError):
            answer_all_at_once([("ADD", "a", HIGH + 1, 1)])


class BatchTests(unittest.TestCase):
    def test_query_sees_only_earlier_adds(self):
        answers = answer_all_at_once([
            ("AGG", "a", 0, 9), ("ADD", "a", 5, 1), ("AGG", "a", 5, 5),
            ("ADD", "a", 5, 3), ("AGG", "a", 0, 9), ("AGG", "a", 6, 4),
            ("AGG", "z", 0, 9)])
        self.assertEqual(answers, [None, Aggregate(1, 1, 1, 1),
                                   Aggregate(2, 4, 1, 3), None, None])
        self.assertEqual(answer_all_at_once([]), [])


class RandomTests(unittest.TestCase):
    def test_store_against_scan(self):
        rng = random.Random(96)
        for trial in range(700):
            rule = RULES[trial % len(RULES)]
            store, reports = MetricStore(rule), []
            span = rng.choice((3, 10, 1000))
            for _ in range(rng.randint(1, 80)):
                key = rng.choice("ab")
                if rng.random() < 0.6:
                    t, v = rng.randint(-span, span), rng.randint(-20, 20)
                    store.add(key, t, v)
                    reports.append((key, t, v))
                else:
                    start = rng.randint(-span - 2, span + 2)
                    end = rng.randint(-span - 2, span + 2)
                    if rng.random() < 0.5 and start > end:
                        start, end = end, start
                    got = store.aggregate(key, start, end)
                    self.assertEqual(got, brute(reports, key, start, end, rule),
                                     (rule, reports, key, start, end))

    def test_batch_against_scan(self):
        rng = random.Random(960)
        for _ in range(500):
            ops, expected, reports = [], [], []
            for _ in range(rng.randint(1, 50)):
                key = rng.choice("ab")
                if rng.random() < 0.6:
                    t, v = rng.randint(0, 12), rng.randint(-20, 20)
                    ops.append(("ADD", key, t, v))
                    reports.append((key, t, v))
                else:
                    start, end = rng.randint(-1, 13), rng.randint(-1, 13)
                    ops.append(("AGG", key, start, end))
                    expected.append(brute(reports, key, start, end))
            self.assertEqual(answer_all_at_once(ops), expected, ops)

    def test_rounding_against_fractions(self):
        rng = random.Random(9600)
        for _ in range(3000):
            total, count = rng.randint(-10**6, 10**6), rng.choice(
                (1, 3, 7, 8, 200, rng.randint(1, 10**5)))
            exact = abs(Fraction(total, count)) * 100
            rounded = int(exact + Fraction(1, 2))
            sign = "-" if total < 0 and rounded else ""
            want = f"{sign}{rounded // 100}.{rounded % 100:02d}"
            got = format_aggregate(Aggregate(count, total, 0, 0)).split()[-1]
            self.assertEqual(got, want, (total, count))


class AdversarialTests(unittest.TestCase):
    def test_descending_arrival_with_every_time_replaced(self):
        store = store_with([(t, 1000) for t in range(3000, 0, -1)], "min")
        for t in range(1, 3001):
            store.add("a", t, -t)
        self.assertEqual(store.aggregate("a", 1000, 2000),
                         Aggregate(1001, -1001 * 1500, -2000, -1000))

    def test_zero_is_not_a_default_minimum_or_maximum(self):
        store = store_with([(-1, -5), (0, -7), (1, -5)])
        self.assertEqual(store.aggregate("a", -1, 1), Aggregate(3, -17, -7, -5))
        self.assertEqual(run_program("2\nADD 0 0 0\nAGG 0 0 0\n"), ["1 0 0 0 0.00"])


if __name__ == "__main__":
    unittest.main()
