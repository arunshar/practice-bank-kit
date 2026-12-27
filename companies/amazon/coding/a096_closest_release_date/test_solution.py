"""Tests for a096. Everything is imported from the public names in solution."""

import random
import unittest
from datetime import date, timedelta

from solution import (
    VersionCatalog,
    closest_version,
    closest_version_in_order,
    closest_versions,
)


def brute_force(target, versions):
    """Compare every pair of dates with the date type, and keep the best one."""
    goal = date.fromisoformat(target)
    best = None
    for text in versions:
        day = date.fromisoformat(text)
        if best is None:
            best = day
            continue
        gap, best_gap = abs((day - goal).days), abs((best - goal).days)
        if gap < best_gap or (gap == best_gap and day < best):
            best = day
    return best.isoformat()


def brute_floor(target, versions):
    """ISO dates of equal width sort in date order as plain strings."""
    return max((v for v in versions if v <= target), default=None)


BAD_DATES = [
    "", "2026-4-1", "20260401", "2026/04/01", "2026-04-01 ", "2026-04-011",
    "2026-02-30", "2025-02-29", "2026-13-01", "2026-00-10", "2026-01-00",
    "0000-01-01", "2026-W14-3", "-026-04-01", "+026-04-01", "2026-04- 1",
    "\u0662\u0660\u0662\u0666-04-01",  # Arabic-Indic digits
    None, 20260401,
]


class EveryEntryPoint(unittest.TestCase):
    """Each case runs through all four ways to ask for the closest version."""

    def check(self, target, versions, expected):
        with self.subTest(target=target, versions=versions):
            self.assertEqual(closest_version(target, versions), expected)
            self.assertEqual(closest_version(target, versions[::-1]), expected)
            self.assertEqual(closest_version_in_order(target, sorted(versions)), expected)
            self.assertEqual(closest_versions([target], versions), [expected])
            self.assertEqual(VersionCatalog(versions).closest(target), expected)

    def test_source_example(self):
        self.check("2026-04-01", ["2023-04-01", "2025-04-01", "2026-05-03"], "2026-05-03")

    def test_year_boundary_example(self):
        self.check("2026-01-01", ["2026-01-20", "2025-12-31"], "2025-12-31")

    def test_leap_day_example(self):
        self.check("2024-02-29", ["2024-03-01", "2024-02-27"], "2024-03-01")

    def test_february_length_depends_on_the_year(self):
        # 2023: 1 day each way is a tie. 2024: the leap day moves March away.
        self.check("2023-02-28", ["2023-02-27", "2023-03-01"], "2023-02-27")
        self.check("2024-02-28", ["2024-02-26", "2024-03-01"], "2024-02-26")
        self.check("2023-02-28", ["2023-02-26", "2023-03-01"], "2023-03-01")

    def test_tie_returns_the_earlier_date(self):
        self.check("2026-04-10", ["2026-04-15", "2026-04-05"], "2026-04-05")

    def test_one_day_off_a_tie(self):
        self.check("2026-04-10", ["2026-04-04", "2026-04-15"], "2026-04-15")
        self.check("2026-04-10", ["2026-04-05", "2026-04-16"], "2026-04-05")

    def test_exact_match(self):
        dates = ["2026-04-01", "2026-04-02", "2026-04-03"]
        for day in dates:
            self.check(day, dates, day)

    def test_target_outside_the_range(self):
        dates = ["2025-01-01", "2025-06-01", "2025-12-01"]
        self.check("2020-01-01", dates, "2025-01-01")
        self.check("2030-01-01", dates, "2025-12-01")

    def test_single_version(self):
        self.check("2030-01-01", ["1999-12-31"], "1999-12-31")

    def test_repeated_dates(self):
        self.check("2026-04-10", ["2026-04-15", "2026-04-05"] * 3, "2026-04-05")
        self.check("2026-04-05", ["2026-04-05"] * 4, "2026-04-05")

    def test_gap_across_centuries_uses_leap_year_rules(self):
        # 1900 has no 29 February, and 2000 has one.
        self.check("1900-02-28", ["1900-02-26", "1900-03-01"], "1900-03-01")
        self.check("2000-02-28", ["2000-02-26", "2000-03-01"], "2000-02-26")

    def test_target_beside_a_block_of_repeats(self):
        dates = ["2026-04-01"] * 3 + ["2026-04-04"] * 3
        self.check("2026-04-02", dates, "2026-04-01")
        self.check("2026-04-03", dates, "2026-04-04")

    def test_calendar_limits(self):
        self.check("0001-01-01", ["9999-12-31", "0001-01-02"], "0001-01-02")
        self.check("9999-12-31", ["9999-12-30", "0001-01-01"], "9999-12-30")


class Validation(unittest.TestCase):
    def test_empty_versions(self):
        for call in (closest_version, closest_version_in_order):
            with self.subTest(call=call.__name__), self.assertRaises(ValueError):
                call("2026-04-01", [])
        with self.assertRaises(ValueError):
            closest_versions(["2026-04-01"], [])
        with self.assertRaises(ValueError):
            closest_versions([], [])

    def test_bad_target(self):
        good = ["2026-04-01"]
        for bad in BAD_DATES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    closest_version(bad, good)
                with self.assertRaises(ValueError):
                    closest_version_in_order(bad, good)
                with self.assertRaises(ValueError):
                    closest_versions([bad], good)
                with self.assertRaises(ValueError):
                    VersionCatalog(good).closest(bad)
                with self.assertRaises(ValueError):
                    VersionCatalog(good).latest_on_or_before(bad)

    def test_bad_version(self):
        for bad in BAD_DATES:
            with self.subTest(bad=bad):
                # An exact match comes first, and the bad date still raises.
                with self.assertRaises(ValueError):
                    closest_version("2026-04-01", ["2026-04-01", bad])
                with self.assertRaises(ValueError):
                    closest_version_in_order("2026-04-01", [bad])
                with self.assertRaises(ValueError):
                    closest_versions(["2026-04-01"], ["2026-04-01", bad])
                with self.assertRaises(ValueError):
                    VersionCatalog([bad])
                with self.assertRaises(ValueError):
                    VersionCatalog().add(bad)


class ManyTargets(unittest.TestCase):
    def test_answers_follow_target_order(self):
        versions = ["2026-05-03", "2023-04-01", "2025-04-01"]
        targets = ["2026-04-01", "2000-01-01", "2025-04-02", "2026-04-01"]
        self.assertEqual(
            closest_versions(targets, versions),
            ["2026-05-03", "2023-04-01", "2025-04-01", "2026-05-03"],
        )
        self.assertEqual(versions, ["2026-05-03", "2023-04-01", "2025-04-01"])

    def test_no_targets(self):
        self.assertEqual(closest_versions([], ["2026-04-01"]), [])


class Catalog(unittest.TestCase):
    def test_empty_then_growing(self):
        catalog = VersionCatalog()
        with self.assertRaises(ValueError):
            catalog.closest("2026-04-01")
        self.assertIsNone(catalog.latest_on_or_before("2026-04-01"))
        catalog.add("2026-05-03")
        self.assertEqual(catalog.closest("2026-04-01"), "2026-05-03")
        catalog.add("2026-03-20")
        self.assertEqual(catalog.closest("2026-04-01"), "2026-03-20")
        catalog.add("2026-03-20")
        self.assertEqual(catalog.closest("2026-04-01"), "2026-03-20")

    def test_latest_on_or_before(self):
        catalog = VersionCatalog(["2026-05-03", "2023-04-01", "2025-04-01"])
        cases = [
            ("2026-04-01", "2025-04-01"),  # the closest version is later
            ("2026-05-02", "2025-04-01"),
            ("2026-05-03", "2026-05-03"),  # released on the pinned date
            ("2030-01-01", "2026-05-03"),
            ("2023-04-01", "2023-04-01"),
            ("2023-03-31", None),
        ]
        for target, expected in cases:
            with self.subTest(target=target):
                self.assertEqual(catalog.latest_on_or_before(target), expected)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(96)
        for trial in range(3000):
            start = date(rng.choice([1900, 2023, 2024, 2025]), 1, 1)
            span = rng.choice([4, 12, 70, 1500])

            def pick():
                return (start + timedelta(days=rng.randrange(span))).isoformat()

            versions = [pick() for _ in range(rng.randint(1, 9))]
            targets = [pick() for _ in range(3)]
            want = [brute_force(t, versions) for t in targets]
            ordered = sorted(versions)
            catalog = VersionCatalog()
            for version in versions:
                catalog.add(version)
            with self.subTest(trial=trial, versions=versions, targets=targets):
                self.assertEqual([closest_version(t, versions) for t in targets], want)
                self.assertEqual(
                    [closest_version_in_order(t, ordered) for t in targets], want)
                self.assertEqual(closest_versions(targets, versions), want)
                self.assertEqual([catalog.closest(t) for t in targets], want)
                self.assertEqual(
                    [catalog.latest_on_or_before(t) for t in targets],
                    [brute_floor(t, versions) for t in targets])


class ReadCount(unittest.TestCase):
    def test_ordered_input_reads_few_dates(self):
        class Counting(list):
            reads = 0

            def __getitem__(self, index):
                self.reads += 1
                return super().__getitem__(index)

            def __iter__(self):
                for index in range(len(self)):
                    yield self[index]

        first = date(1900, 1, 1)
        dates = Counting((first + timedelta(days=2 * i)).isoformat() for i in range(20000))
        # The target sits one day after index 12345, so it ties with 12346.
        target = (first + timedelta(days=2 * 12345 + 1)).isoformat()
        answer = closest_version_in_order(target, dates)
        self.assertEqual(answer, (first + timedelta(days=2 * 12345)).isoformat())
        self.assertLessEqual(dates.reads, 60)


if __name__ == "__main__":
    unittest.main()
