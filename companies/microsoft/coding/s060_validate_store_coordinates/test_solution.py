"""Tests for s060. Fake geocoders record every call that they receive."""

import itertools
import math
import random
import unittest

from solution import (
    GeocodeError,
    StoreRow,
    distance_m,
    normalize_address,
    validate_csv,
    validate_low_memory,
    validate_rows,
    validate_rows_in_batches,
    validate_with_budget,
    validate_with_retries,
)


def simple_key(address):
    """Clean an address made of ASCII words, without any comma."""
    return " ".join(address.lower().split())


class FakeGeocoder:
    """Answer from a dict keyed by simple_key, and record every call."""

    def __init__(self, places):
        self.places = places
        self.calls = []

    def __call__(self, address):
        self.calls.append(address)
        return self.places.get(simple_key(address))

    def many(self, addresses):
        self.calls.append(list(addresses))
        return [self.places.get(simple_key(a)) for a in addresses]


def vector_distance(a, b):
    """Great-circle distance from 3D unit vectors, independent of the solution."""

    def unit(p):
        lat, lon = math.radians(p[0]), math.radians(p[1])
        return (
            math.cos(lat) * math.cos(lon),
            math.cos(lat) * math.sin(lon),
            math.sin(lat),
        )

    u, v = unit(a), unit(b)
    cross = (
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    )
    dot = sum(x * y for x, y in zip(u, v))
    return 6_371_000.0 * math.atan2(math.hypot(*cross), dot)


def brute_statuses(rows, places, tolerance):
    """Look up every single row on its own."""
    out = []
    for row in rows:
        lat, lon = row.latitude, row.longitude
        if lat is None or abs(lat) > 90 or abs(lon) > 180 or not row.address.strip():
            out.append("bad_row")
            continue
        truth = places.get(simple_key(row.address))
        if truth is None:
            out.append("not_found")
        elif vector_distance((lat, lon), truth) <= tolerance:
            out.append("match")
        else:
            out.append("mismatch")
    return out


def random_case(rng):
    names = [f"{n} oak st" for n in range(1, rng.randint(2, 9))]
    places = {
        name: (rng.uniform(-89, 89), rng.uniform(-179, 179))
        for name in names
        if rng.random() < 0.8
    }
    rows = []
    for i in range(rng.randint(0, 40)):
        name = rng.choice(names)
        lat, lon = places.get(name, (10.0, 10.0))
        lat += rng.choice([0, 0.0003, 0.0007, 0.002, -0.5])
        lon += rng.choice([0, 0.0004, -0.001])
        if rng.random() < 0.1:
            lat = rng.choice([None, 90.5, -91.0])
        address = rng.choice([name, name.upper(), "  " + name.replace(" ", "   ")])
        if rng.random() < 0.05:
            address = "  "
        rows.append(StoreRow(f"S{i}", address, lat, lon))
    return rows, places


def usable_counts(rows):
    """Count the usable rows of each address, in order of first appearance."""
    counts = {}
    for row, status in zip(rows, brute_statuses(rows, {}, 1)):
        if status != "bad_row":
            key = simple_key(row.address)
            counts[key] = counts.get(key, 0) + 1
    return counts


HOME = (40.0, -75.0)


class TestExamples(unittest.TestCase):
    def test_example_1(self):
        calls = []

        def geocode(address):
            calls.append(address)
            return (40.0003, -75.0) if address.startswith("1 ") else None

        rows = [
            StoreRow("S1", "1 Main St, Springfield", 40.0, -75.0),
            StoreRow("S2", "1  MAIN ST , springfield", 40.0002, -75.0),
            StoreRow("S3", "1 Main St, Springfield", 40.01, -75.0),
            StoreRow("S4", "9 Lake Rd, Dover", 39.1, -75.5),
            StoreRow("S5", "9 lake rd, dover", 39.2, -75.5),
            StoreRow("S6", "5 Hill Ave, Reno", 95.0, -119.8),
        ]
        self.assertEqual(
            list(validate_rows(rows, geocode)),
            [
                ("S1", "match"),
                ("S2", "match"),
                ("S3", "mismatch"),
                ("S4", "not_found"),
                ("S5", "not_found"),
                ("S6", "bad_row"),
            ],
        )
        self.assertEqual(calls, ["1 Main St, Springfield", "9 Lake Rd, Dover"])

    def test_example_2_across_the_180_meridian(self):
        rows = [StoreRow("S1", "1 Date Line", 0.0, 179.9999)]
        got = list(validate_rows(rows, lambda a: (0.0, -179.9999)))
        self.assertEqual(got, [("S1", "match")])


class TestHelpers(unittest.TestCase):
    def test_normalize_merges_only_safe_differences(self):
        base = normalize_address("1 Main St, Springfield")
        for same in ("1 MAIN st,Springfield", " 1\tMain  St ,  springfield\n"):
            self.assertEqual(normalize_address(same), base)
        for other in ("1 Main Street, Springfield", "1 Main St Springfield",
                      "11 Main St, Springfield", "1 Main St., Springfield"):
            self.assertNotEqual(normalize_address(other), base)

    def test_normalize_unicode(self):
        self.assertEqual(normalize_address("Caf\u00e9 1"), normalize_address("CAFE\u0301 1"))
        self.assertNotEqual(normalize_address("10\u00bd Elm"), normalize_address("101\u20442 Elm"))

    def test_normalize_twice_changes_nothing(self):
        for text in ("", " , ", "A,,B", " 5 Hill , Reno ,", "STRA\u00dfE 9"):
            once = normalize_address(text)
            self.assertEqual(normalize_address(once), once)

    def test_distance_known_values(self):
        quarter = math.pi * 6_371_000.0 / 2
        self.assertEqual(distance_m(HOME, HOME), 0.0)
        self.assertAlmostEqual(distance_m((0, 0), (90, 0)), quarter, places=3)
        self.assertAlmostEqual(distance_m((0, 0), (0, 180)), 2 * quarter, places=3)
        self.assertAlmostEqual(distance_m((90, 10), (90, -120)), 0.0, places=3)
        self.assertAlmostEqual(distance_m((5, 180), (5, -180)), 0.0, places=3)
        self.assertAlmostEqual(distance_m((60, 0), (60, 0.001)), 55.597, places=2)

    def test_distance_random(self):
        rng = random.Random(60)
        for _ in range(500):
            a = (rng.uniform(-90, 90), rng.uniform(-180, 180))
            b = (rng.uniform(-90, 90), rng.uniform(-180, 180))
            self.assertAlmostEqual(distance_m(a, b), vector_distance(a, b), delta=1.0)


class TestValidateRows(unittest.TestCase):
    def test_empty(self):
        geo = FakeGeocoder({})
        self.assertEqual(list(validate_rows([], geo)), [])
        self.assertEqual(geo.calls, [])

    def test_distance_equal_to_tolerance_is_a_match(self):
        truth = (40.001, -75.0)
        gap = distance_m(HOME, truth)
        row = [StoreRow("S", "1 Elm", *HOME)]
        self.assertEqual(list(validate_rows(row, lambda a: truth, gap)), [("S", "match")])
        below = math.nextafter(gap, 0)
        self.assertEqual(list(validate_rows(row, lambda a: truth, below)), [("S", "mismatch")])

    def test_zero_tolerance(self):
        rows = [StoreRow("A", "1 Elm", *HOME), StoreRow("B", "1 Elm", 40.0001, -75.0)]
        got = list(validate_rows(rows, lambda a: HOME, 0))
        self.assertEqual(got, [("A", "match"), ("B", "mismatch")])

    def test_zero_tolerance_on_the_180_meridian(self):
        for lat in (0.0, 5.0, -66.5):
            row = [StoreRow("S", "1 Date Line", lat, 180.0)]
            got = list(validate_rows(row, lambda a: (lat, -180.0), 0))
            self.assertEqual(got, [("S", "match")])
        # One millionth of a degree is still a difference.
        row = [StoreRow("S", "1 Date Line", 5.0, 179.999999)]
        self.assertEqual(list(validate_rows(row, lambda a: (5.0, -180.0), 0)), [("S", "mismatch")])

    def test_bad_tolerance_raises_before_any_row_is_read(self):
        for bad in (-1, math.nan, math.inf, None):
            with self.assertRaises(ValueError):
                validate_rows([], lambda a: HOME, bad)

    def test_bad_rows_make_no_call(self):
        geo = FakeGeocoder({"1 elm": HOME})
        points = [(None, 0), (0, None), (math.nan, 0), (0, math.inf), (90.001, 0),
                  (-90.001, 0), (0, 180.001), (0, -180.001), ("40", 0), (True, 0)]
        rows = [StoreRow("S", "1 Elm", lat, lon) for lat, lon in points]
        rows += [StoreRow("S", a, 0.0, 0.0) for a in ("", "  ", " , ", None)]
        got = list(validate_rows(rows, geo))
        self.assertEqual(got, [("S", "bad_row")] * len(rows))
        self.assertEqual(geo.calls, [])

    def test_range_ends_and_origin_are_valid(self):
        for point in ((90, 180), (-90, -180), (0, 0)):
            got = list(validate_rows([StoreRow("S", "1 Elm", *point)], lambda a: point))
            self.assertEqual(got, [("S", "match")])

    def test_not_found_is_asked_once(self):
        geo = FakeGeocoder({})
        got = list(validate_rows([StoreRow("S", "1 Elm", *HOME)] * 5, geo))
        self.assertEqual(got, [("S", "not_found")] * 5)
        self.assertEqual(len(geo.calls), 1)

    def test_same_point_different_addresses_need_two_calls(self):
        geo = FakeGeocoder({"1 elm": HOME, "2 elm": (10.0, 10.0)})
        rows = [StoreRow("A", "1 Elm", *HOME), StoreRow("B", "2 Elm", *HOME)]
        self.assertEqual(list(validate_rows(rows, geo)), [("A", "match"), ("B", "mismatch")])
        self.assertEqual(len(geo.calls), 2)

    def test_first_usable_text_is_sent_unchanged(self):
        geo = FakeGeocoder({"1 elm": HOME})
        rows = [StoreRow("A", "1 elm", None, 0), StoreRow("B", " 1  ELM", *HOME),
                StoreRow("C", "1 Elm", *HOME)]
        list(validate_rows(rows, geo))
        self.assertEqual(geo.calls, [" 1  ELM"])

    def test_rows_are_streamed(self):
        endless = (StoreRow(str(i), "1 Elm", *HOME) for i in itertools.count())
        got = list(itertools.islice(validate_rows(endless, lambda a: HOME), 3))
        self.assertEqual(got, [("0", "match"), ("1", "match"), ("2", "match")])

    def test_broken_answer_raises(self):
        for answer in ((95.0, 0.0), (0.0, math.nan), (1.0,)):
            with self.assertRaises(ValueError):
                list(validate_rows([StoreRow("S", "1 Elm", *HOME)], lambda a: answer))

    def test_random_against_brute_force(self):
        rng = random.Random(6060)
        for _ in range(400):
            rows, places = random_case(rng)
            geo = FakeGeocoder(places)
            got = list(validate_rows(rows, geo, 100.0))
            want = brute_statuses(rows, places, 100.0)
            self.assertEqual(got, [(r.store_id, s) for r, s in zip(rows, want)])
            self.assertEqual(len(geo.calls), len(usable_counts(rows)))


class TestCsv(unittest.TestCase):
    def test_csv_rows(self):
        lines = [
            "store_id,address,latitude,longitude\n",
            'S1,"1 Elm, Reno",40.0,-75.0\n',
            'S2,"1 ELM, reno", 4.0e1 ,-75\n',
            "S3,1 Elm, Reno,40.0,-75.0\n",  # the address comma is not quoted
            'S4,"1 Elm, Reno",40.0\n',
            'S5,"1 Elm, Reno",4_0,-75.0\n',
            'S6,"1 Elm, Reno",\u0664\u0660,-75.0\n',  # Arabic-Indic digits
            'S7,"1 Elm, Reno",nan,-75.0\n',
            'S8,"1 Elm, Reno",,-75.0\n',
            'S9,"1 Elm, Reno",1e999,-75.0\n',
        ]
        calls = []
        got = list(validate_csv(lines, lambda a: calls.append(a) or HOME))
        want = ["match", "match"] + ["bad_row"] * 7
        self.assertEqual(got, [(f"S{i}", s) for i, s in enumerate(want, 1)])
        self.assertEqual(calls, ["1 Elm, Reno"])

    def test_column_order_is_free(self):
        lines = ["longitude,note,address,store_id,latitude", "-75,x,1 Elm,S1,40"]
        self.assertEqual(list(validate_csv(lines, lambda a: HOME)), [("S1", "match")])

    def test_missing_column_raises(self):
        for lines in ([], ["store_id,address,latitude"]):
            with self.assertRaises(ValueError):
                validate_csv(lines, lambda a: HOME)


class TestVariants(unittest.TestCase):
    def test_batches_random(self):
        rng = random.Random(1)
        for _ in range(300):
            rows, places = random_case(rng)
            size = rng.randint(1, 5)
            geo = FakeGeocoder(places)
            got = validate_rows_in_batches(rows, geo.many, size)
            self.assertEqual([s for _, s in got], brute_statuses(rows, places, 100.0))
            self.assertEqual([i for i, _ in got], [r.store_id for r in rows])
            self.assertEqual(len(geo.calls), math.ceil(len(usable_counts(rows)) / size))
            self.assertTrue(all(1 <= len(batch) <= size for batch in geo.calls))

    def test_batch_with_missing_answers_raises(self):
        with self.assertRaises(ValueError):
            validate_rows_in_batches([StoreRow("S", "1 Elm", *HOME)], lambda b: [], 5)

    def test_budget_tie_goes_to_first_address(self):
        geo = FakeGeocoder({"1 elm": HOME, "2 elm": HOME, "3 elm": HOME})
        rows = [StoreRow(n, f"{n} Elm", *HOME) for n in "12332"]
        got = validate_with_budget(rows, geo, 1)
        self.assertEqual(geo.calls, ["2 Elm"])
        self.assertEqual([s for _, s in got],
                         ["unchecked", "match", "unchecked", "unchecked", "match"])

    def test_budget_random_settles_the_most_rows(self):
        rng = random.Random(2)
        for _ in range(300):
            rows, places = random_case(rng)
            budget = rng.randint(0, 6)
            geo = FakeGeocoder(places)
            got = [s for _, s in validate_with_budget(rows, geo, budget)]
            counts = usable_counts(rows)
            # Try every set of addresses that the budget can pay for.
            best = max(
                sum(group)
                for group in itertools.combinations(
                    counts.values(), min(budget, len(counts)))
            )
            self.assertEqual(sum(s not in ("bad_row", "unchecked") for s in got), best)
            self.assertLessEqual(len(geo.calls), budget)
            for mine, truth in zip(got, brute_statuses(rows, places, 100.0)):
                self.assertIn(mine, (truth, "unchecked"))
                if truth == "bad_row":
                    self.assertEqual(mine, "bad_row")

    def test_retries(self):
        failures = {"1 elm": 2, "2 elm": 3}
        calls = []

        def flaky(address):
            key = simple_key(address)
            calls.append(key)
            if failures.get(key, 0) > 0:
                failures[key] -= 1
                raise GeocodeError("busy")
            return HOME

        rows = [StoreRow("S", f"{n} Elm", *HOME) for n in "12312"]
        rows.append(StoreRow("S", "", *HOME))
        got = [s for _, s in validate_with_retries(rows, flaky, 3)]
        self.assertEqual(
            got, ["match", "unverified", "match", "match", "unverified", "bad_row"])
        self.assertEqual([calls.count(f"{n} elm") for n in "123"], [3, 3, 1])

    def test_retries_keep_not_found_and_pass_other_errors(self):
        geo = FakeGeocoder({})
        rows = [StoreRow("S", "1 Elm", *HOME)] * 2
        self.assertEqual(list(validate_with_retries(rows, geo, 4)), [("S", "not_found")] * 2)
        self.assertEqual(len(geo.calls), 1)

        def broken(address):
            raise KeyError(address)

        with self.assertRaises(KeyError):
            list(validate_with_retries(rows, broken, 4))

    def test_low_memory_random(self):
        rng = random.Random(3)
        for _ in range(100):
            rows, places = random_case(rng)
            geo = FakeGeocoder(places)
            got = sorted(validate_low_memory(iter(rows), geo, rng.randint(1, 5)))
            self.assertEqual(got, list(enumerate(brute_statuses(rows, places, 100.0))))
            self.assertEqual(len(geo.calls), len(usable_counts(rows)))

    def test_low_memory_keeps_text_and_numbers_exact(self):
        # The temporary files must return line breaks, accents, a lone
        # surrogate and every bit of the coordinates.
        truth = (40.1 + 0.2, -75.123456789012345)
        texts = ["1 Elm\nReno", "2 Caf\u00e9 \u2028 St", "3 \ud800 Rd", "\u0664 Elm"]
        calls = []
        rows = [StoreRow("S", text, *truth) for text in texts for _ in range(2)]
        got = validate_low_memory(rows, lambda a: calls.append(a) or truth, 3, 0)
        self.assertEqual(sorted(got), [(i, "match") for i in range(8)])
        self.assertEqual(sorted(calls), sorted(texts))

    def test_bad_counts_raise(self):
        for bad in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                validate_rows_in_batches([], lambda b: [], bad)
            with self.assertRaises(ValueError):
                validate_with_retries([], lambda a: None, bad)
            with self.assertRaises(ValueError):
                validate_low_memory([], lambda a: None, bad)
        with self.assertRaises(ValueError):
            validate_with_budget([], lambda a: None, -1)
        self.assertEqual(validate_with_budget([], lambda a: None, 0), [])


if __name__ == "__main__":
    unittest.main()
