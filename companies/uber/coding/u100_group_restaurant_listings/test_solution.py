import math
import random
import unittest

from solution import (
    StoreIndex,
    group_stores,
    haversine_meters,
    is_same_store,
    name_score,
    solve_text,
)


def listing(store_id, name, lat, lng, source="uber_eats"):
    return {"id": store_id, "source": source, "name": name, "lat": lat, "lng": lng}


# The question hands these three helpers to the candidate. Calling them here, at import time,
# also keeps them complete in a generated blank exercise.
PROVIDED = (
    name_score("Joe's Pizza", "Joes Pizza"),
    haversine_meters(0, 0, 0, 0),
    is_same_store(listing("a", "x", 0, 0), listing("b", "x", 0, 0), 80, 0),
)

SOURCE_STORES = [
    listing("ue_1", "Joe's Pizza", 37.7749, -122.4194),
    listing("dd_1", "Joes Pizza", 37.7749, -122.419173, "doordash"),
    listing("ue_2", "Joe's Pizza", 37.7749, -122.39667),
]

SOURCE_TEXT = """80 100
3
ue_1|uber_eats|Joe's Pizza|37.7749|-122.4194
dd_1|doordash|Joes Pizza|37.7749|-122.419173
ue_2|uber_eats|Joe's Pizza|37.7749|-122.39667
"""


def brute_words(name):
    cleaned = name.lower().replace("'", "")
    return set("".join(c if c.isalnum() else " " for c in cleaned).split())


def brute_distance(a, b):
    """Angle between two unit vectors, a different formula from the usual haversine."""
    def vector(s):
        p, q = math.radians(s["lat"]), math.radians(s["lng"])
        return (math.cos(p) * math.cos(q), math.cos(p) * math.sin(q), math.sin(p))
    u, v = vector(a), vector(b)
    cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    return 6_371_000 * math.atan2(math.hypot(*cross), sum(x * y for x, y in zip(u, v)))


def brute_groups(stores, threshold, limit):
    def same(a, b):
        x, y = brute_words(a["name"]), brute_words(b["name"])
        return bool(x | y) and 100 * len(x & y) / len(x | y) > threshold \
            and brute_distance(a, b) <= limit

    left = list(stores)
    groups = []
    while left:
        todo = [left.pop()]
        ids = []
        while todo:
            cur = todo.pop()
            ids.append(cur["id"])
            near = [s for s in left if same(cur, s)]
            left = [s for s in left if s not in near]
            todo.extend(near)
        groups.append(sorted(ids))
    return sorted(groups)


class HelperTests(unittest.TestCase):
    def test_name_score(self):
        self.assertEqual(name_score("Joe's Pizza", "Joes Pizza"), 100)
        self.assertEqual(name_score("JOE\u2019S  pizza!", "joes pizza"), 100)
        self.assertEqual(name_score("a b c d", "a b c d e"), 80)
        self.assertEqual(name_score("Thai Cafe", "Sushi Bar"), 0)
        self.assertEqual(name_score("", ""), 0)
        self.assertEqual(name_score("!!!", "???"), 0)
        self.assertEqual(name_score("Pizza Pizza", "pizza"), 100)

    def test_accented_and_combining_names(self):
        self.assertEqual(name_score("Cafe\u0301 Uno", "Caf\u00e9 Uno"), 100)
        delhi = "\u0926\u093f\u0932\u094d\u0932\u0940"
        self.assertEqual(name_score(delhi, delhi), 100)
        self.assertEqual(name_score(delhi, "\u0926 \u0932"), 0)

    def test_distance(self):
        self.assertEqual(haversine_meters(10, 20, 10, 20), 0)
        self.assertAlmostEqual(haversine_meters(0, 0, 1, 0), 6_371_000 * math.pi / 180, places=6)
        self.assertAlmostEqual(haversine_meters(0, 0, 0, 180), 6_371_000 * math.pi, places=3)
        self.assertLess(haversine_meters(0, 179.9999, 0, -179.9999), 25)

    def test_is_same_store_boundaries(self):
        a, b = listing("a", "a b c d", 0, 0), listing("b", "a b c d e", 0, 0.001)
        d = haversine_meters(0, 0, 0, 0.001)
        self.assertTrue(is_same_store(a, b, 79.9, d))
        self.assertFalse(is_same_store(a, b, 80, d))
        self.assertFalse(is_same_store(a, b, 79.9, math.nextafter(d, 0)))


class GroupTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(group_stores(SOURCE_STORES, 80, 100), [["dd_1", "ue_1"], ["ue_2"]])

    def test_chain_is_transitive_in_any_order(self):
        chain = [listing(k, "Joe's Pizza", 37.7749, -122.4194 + i * 0.00091)
                 for i, k in enumerate("abc")]
        self.assertGreater(haversine_meters(37.7749, -122.4194, 37.7749, chain[2]["lng"]), 100)
        for order in ([0, 1, 2], [0, 2, 1], [2, 0, 1]):
            self.assertEqual(group_stores([chain[i] for i in order], 80, 100), [["a", "b", "c"]])

    def test_exact_threshold_does_not_match(self):
        stores = [listing("a", "Golden Dragon Noodle House", 1, 1),
                  listing("b", "Golden Dragon Noodle House Express", 1, 1)]
        self.assertEqual(group_stores(stores, 80, 100), [["a"], ["b"]])
        self.assertEqual(group_stores(stores, 79, 100), [["a", "b"]])

    def test_exact_distance_matches(self):
        for lat, lng, lat2, lng2 in [(0, 0, 0, 0.001), (89.999, 0, 89.999, 180),
                                     (45, 179.999, 45, -179.999), (0, 0, 0, 180),
                                     (37.7749, -122.4194, 37.7800, -122.4100)]:
            stores = [listing("a", "x", lat, lng), listing("b", "x", lat2, lng2)]
            d = haversine_meters(lat, lng, lat2, lng2)
            self.assertEqual(group_stores(stores, 0, d), [["a", "b"]])
            self.assertEqual(group_stores(stores, 0, math.nextafter(d, 0)), [["a"], ["b"]])

    def test_zero_distance(self):
        stores = [listing("a", "x", 5, 5), listing("b", "x", 5, 5), listing("c", "x", 5, 5.000001)]
        self.assertEqual(group_stores(stores, 80, 0), [["a", "b"], ["c"]])

    def test_huge_limit_and_antipodes(self):
        stores = [listing("a", "x", 90, 0), listing("b", "x", -90, 0)]
        self.assertEqual(group_stores(stores, 80, 1e12), [["a", "b"]])

    def test_empty_and_wordless(self):
        self.assertEqual(group_stores([], 80, 100), [])
        stores = [listing("a", "", 0, 0), listing("b", "", 0, 0)]
        self.assertEqual(group_stores(stores, 0, 100), [["a"], ["b"]])

    def test_same_source_can_match_and_input_is_unchanged(self):
        stores = [listing("b", "Taco Town", 0, 0), listing("a", "taco town", 0, 0)]
        before = [dict(s) for s in stores]
        self.assertEqual(group_stores(stores, 80, 10), [["a", "b"]])
        self.assertEqual(stores, before)

    def test_bad_limits(self):
        for threshold, limit in [(-1, 10), (101, 10), (80, -1), (80, math.inf),
                                 (math.nan, 10), (True, 10), ("80", 10)]:
            with self.assertRaises(ValueError, msg=(threshold, limit)):
                group_stores([], threshold, limit)

    def test_bad_listings(self):
        good = listing("a", "x", 0, 0)
        bad = [dict(good, lat=90.1), dict(good, lat=-91), dict(good, lng=180.1),
               dict(good, lng=-181), dict(good, lat=math.nan), dict(good, lat="0"),
               dict(good, id=""), dict(good, id=7), dict(good, name=None),
               {"id": "a", "name": "x", "lat": 0}]
        for store in bad:
            with self.assertRaises(ValueError, msg=store):
                group_stores([store], 80, 10)
        with self.assertRaises(ValueError):
            group_stores([good, dict(good, lat=1)], 80, 10)

    def test_random_against_brute_force(self):
        rng = random.Random(100)
        words = ["joe's", "pizza", "taco", "house", "golden", "cafe"]
        centers = [(37.7749, -122.4194), (0.0, 0.0), (0.0, 180.0), (89.999, 0.0),
                   (-90.0, 0.0), (60.0, -179.9999)]
        for _ in range(600):
            lat0, lng0 = rng.choice(centers)
            stores = []
            for i in range(rng.randrange(0, 14)):
                lat = max(-90.0, min(90.0, lat0 + rng.uniform(-0.003, 0.003)))
                lng = lng0 + rng.uniform(-0.003, 0.003)
                if abs(lat) > 89:
                    lng = rng.uniform(-180, 180)
                lng = (lng + 180) % 360 - 180
                name = " ".join(rng.sample(words, rng.randrange(0, 4)))
                stores.append(listing(f"s{i}", name, lat, lng))
            threshold = rng.choice([0, 33, 50, 66, 80, 99, 100])
            limit = rng.choice([0, 30, 100, 250, 600])
            self.assertEqual(group_stores(stores, threshold, limit),
                             brute_groups(stores, threshold, limit),
                             (threshold, limit, stores))


class StoreIndexTests(unittest.TestCase):
    def test_groups_change_as_listings_arrive(self):
        index = StoreIndex(80, 100)
        self.assertEqual(index.groups(), [])
        index.add(listing("a", "x", 0, 0))
        index.add(listing("c", "x", 0, 0.0016))
        self.assertEqual(index.groups(), [["a"], ["c"]])
        index.add(listing("b", "x", 0, 0.0008))
        self.assertEqual(index.groups(), [["a", "b", "c"]])

    def test_rejected_call_changes_nothing(self):
        index = StoreIndex(80, 100)
        index.add(listing("a", "x", 0, 0))
        for bad in (listing("a", "x", 0, 0), listing("b", "x", 100, 0)):
            with self.assertRaises(ValueError):
                index.add(bad)
        self.assertEqual(index.groups(), [["a"]])
        index.add(listing("b", "x", 0, 0))
        self.assertEqual(index.groups(), [["a", "b"]])


class TextTests(unittest.TestCase):
    def test_source_text(self):
        self.assertEqual(solve_text(SOURCE_TEXT), "dd_1 ue_1\nue_2")

    def test_no_listings(self):
        self.assertEqual(solve_text("80 100\n0\n"), "")

    def test_bad_text(self):
        row = "a|s|x|0|0"
        for text in ["", "80 100", "80\n0", "80 100\n1", f"80 100\n0\n{row}",
                     f"80 100\n-1\n{row}", f"80 100\n\u0661\n{row}", "80 100\n1\na|s|x|0",
                     "80 100\n1\na|s|x|y|0", "80 100\n1\na|s|x|1e1|0", "80 100\n1\na|s|x|\u0661|0",
                     "80 100\n1\n|s|x|0|0", "80 100\n1\na b|s|x|0|0", "80 nan\n0"]:
            with self.assertRaises(ValueError, msg=repr(text)):
                solve_text(text)


class AdversarialTests(unittest.TestCase):
    def test_huge_integer_limit_and_coordinate(self):
        stores = [listing("a", "x", 0, 0), listing("b", "x", 0, 90)]
        self.assertEqual(group_stores(stores, 0, 10 ** 400), [["a", "b"]])
        for bad in (listing("a", "x", 10 ** 400, 0), listing("a", "x", 0, -10 ** 400)):
            with self.assertRaises(ValueError):
                group_stores([bad], 80, 10)

    def test_long_chain_needs_no_recursion(self):
        step = 0.0005  # about 56 m at the equator
        stores = [listing(f"s{i:05d}", "x", 0, i * step) for i in range(3000)]
        random.Random(3).shuffle(stores)
        groups = group_stores(stores, 80, 60)
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0]), 3000)

    def test_pair_that_differs_along_one_axis(self):
        # On the equator near longitude 90 the whole gap lies along one axis of space.
        def at(metres):
            return math.degrees(math.acos(metres / 6_371_000))

        stores = [listing("a", "x", 0, at(99.5)), listing("b", "x", 0, at(-0.5))]
        d = haversine_meters(0, at(99.5), 0, at(-0.5))
        self.assertAlmostEqual(d, 100, places=3)
        self.assertEqual(group_stores(stores, 0, d), [["a", "b"]])

    def test_threshold_one_hundred_matches_nothing(self):
        stores = [listing("a", "x", 0, 0), listing("b", "x", 0, 0)]
        self.assertEqual(group_stores(stores, 100, 10), [["a"], ["b"]])


if __name__ == "__main__":
    unittest.main()
