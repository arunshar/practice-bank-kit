import random
import unittest

from solution import (
    cities_with_low_frequency_users,
    low_frequency_share_by_city,
    low_frequency_users_by_city,
    low_frequency_users_in_window,
)


def ride(ride_id, user_id, day="2026-07-10", rating=5):
    return (ride_id, day, rating, user_id)


def brute(users, rides, max_rides=1, window=None):
    """Count rides for each user by scanning the whole ride list."""
    result = {}
    for user_id, city in users:
        total = 0
        for _, day, _, rider in rides:
            if rider == user_id and (window is None or window[0] <= day <= window[1]):
                total += 1
        result[city] = result.get(city, 0) + (1 if total <= max_rides else 0)
    return sorted(result.items())


class BaseTests(unittest.TestCase):
    def test_example_one(self):
        users = [(1, "Austin"), (2, "Austin"), (3, "Austin"), (4, "Phoenix"), (5, "Phoenix")]
        rides = [
            (101, "2026-07-01", 5, 2),
            (102, "2026-07-02", 4, 3),
            (103, "2026-07-03", 3, 3),
            (104, "2026-07-04", None, 5),
            (105, "2026-07-05", 5, 5),
        ]
        self.assertEqual(
            low_frequency_users_by_city(users, rides), [("Austin", 2), ("Phoenix", 1)]
        )

    def test_example_two_keeps_zero_city(self):
        users = [(1, "Austin"), (2, "Miami")]
        rides = [ride(1, 2), ride(2, 2)]
        self.assertEqual(
            low_frequency_users_by_city(users, rides), [("Austin", 1), ("Miami", 0)]
        )

    def test_boundary_zero_one_two(self):
        users = [(1, "a"), (2, "b"), (3, "c")]
        rides = [ride(1, 2), ride(2, 3), ride(3, 3)]
        self.assertEqual(
            low_frequency_users_by_city(users, rides), [("a", 1), ("b", 1), ("c", 0)]
        )

    def test_other_thresholds(self):
        users = [(1, "a"), (2, "a"), (3, "a")]
        rides = [ride(1, 2), ride(2, 3), ride(3, 3)]
        self.assertEqual(low_frequency_users_by_city(users, rides, 0), [("a", 1)])
        self.assertEqual(low_frequency_users_by_city(users, rides, 2), [("a", 3)])

    def test_empty_inputs(self):
        self.assertEqual(low_frequency_users_by_city([], []), [])
        self.assertEqual(low_frequency_users_by_city([], [ride(1, 9)]), [])
        self.assertEqual(low_frequency_users_by_city([(1, "a")], []), [("a", 1)])

    def test_unknown_and_null_riders_are_ignored(self):
        rides = [ride(1, 99), ride(2, None), ride(3, None), ride(4, 1)]
        self.assertEqual(low_frequency_users_by_city([(1, "a")], rides), [("a", 1)])

    def test_same_day_same_rating_rides_are_separate(self):
        rides = [ride(1, 1), ride(2, 1)]
        self.assertEqual(low_frequency_users_by_city([(1, "a")], rides), [("a", 0)])

    def test_city_identity_and_order(self):
        users = [(1, "b"), (2, "B"), (3, ""), (4, "a"), (-5, "a")]
        self.assertEqual(
            low_frequency_users_by_city(users, []), [("", 1), ("B", 1), ("a", 2), ("b", 1)]
        )

    def test_bad_input(self):
        bad = [
            ([(1, "a"), (1, "b")], []),
            ([(1, "a"), (1, "a")], []),
            ([(None, "a")], []),
            ([(True, "a")], []),
            ([("1", "a")], []),
            ([(1, None)], []),
            ([(1, "a")], [ride(1, 1), ride(1, 1)]),
            ([(1, "a")], [ride(None, 1)]),
            ([(1, "a")], [ride(1, "1")]),
            ([(1, "a")], [ride(1, 1, day="2026-13-01")]),
            ([(1, "a")], [ride(1, 1, day="20260701")]),
            ([(1, "a")], [ride(1, 1, day=None)]),
        ]
        for users, rides in bad:
            with self.subTest(users=users, rides=rides):
                with self.assertRaises(ValueError):
                    low_frequency_users_by_city(users, rides)

    def test_bad_max_rides(self):
        for value in (-1, 1.5, True, None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    low_frequency_users_by_city([(1, "a")], [], value)


class VariantTests(unittest.TestCase):
    def test_hide_empty_cities(self):
        users = [(1, "Austin"), (2, "Miami")]
        rides = [ride(1, 2), ride(2, 2)]
        self.assertEqual(cities_with_low_frequency_users(users, rides), [("Austin", 1)])
        self.assertEqual(cities_with_low_frequency_users([(2, "Miami")], rides), [])

    def test_window_ends_are_inside(self):
        users = [(1, "a"), (2, "b"), (3, "c")]
        rides = [
            ride(1, 1, "2026-07-01"),
            ride(2, 1, "2026-07-31"),
            ride(3, 2, "2026-06-30"),
            ride(4, 2, "2026-08-01"),
            ride(5, 2, "2026-07-15"),
        ]
        self.assertEqual(
            low_frequency_users_in_window(users, rides, "2026-07-01", "2026-07-31"),
            [("a", 0), ("b", 1), ("c", 1)],
        )

    def test_one_day_window(self):
        rides = [ride(1, 1, "2026-07-01"), ride(2, 1, "2026-07-01")]
        got = low_frequency_users_in_window([(1, "a")], rides, "2026-07-01", "2026-07-01")
        self.assertEqual(got, [("a", 0)])

    def test_bad_window(self):
        for start, end in (("2026-07-02", "2026-07-01"), ("July", "2026-07-01"),
                           ("2026-07-01", "2026-7-2")):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    low_frequency_users_in_window([], [], start, end)

    def test_share(self):
        users = [(1, "a"), (2, "a"), (3, "a"), (4, "a"), (5, "b")]
        rides = [ride(1, 2), ride(2, 3), ride(3, 3), ride(4, 5), ride(5, 5)]
        self.assertEqual(
            low_frequency_share_by_city(users, rides),
            [("a", 3, 4, 0.75), ("b", 0, 1, 0.0)],
        )


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(60)
        days = ["2026-06-30", "2026-07-01", "2026-07-15", "2026-07-31", "2026-08-01"]
        for _ in range(250):
            ids = rng.sample(range(-5, 20), rng.randint(0, 8))
            users = [(i, rng.choice("abc")) for i in ids]
            riders = ids + [None, 100]
            rides = [
                ride(n, rng.choice(riders), rng.choice(days), rng.choice([None, 1, 5]))
                for n in range(rng.randint(0, 20))
            ]
            k = rng.randint(0, 3)
            start, end = sorted(rng.choices(days, k=2))
            want = brute(users, rides, k)
            self.assertEqual(low_frequency_users_by_city(users, rides, k), want)
            self.assertEqual(
                cities_with_low_frequency_users(users, rides, k),
                [row for row in want if row[1] > 0],
            )
            self.assertEqual(
                low_frequency_users_in_window(users, rides, start, end, k),
                brute(users, rides, k, (start, end)),
            )
            shares = low_frequency_share_by_city(users, rides, k)
            self.assertEqual([row[:2] for row in shares], want)
            for city, low, total, share in shares:
                self.assertEqual(total, sum(1 for _, c in users if c == city))
                self.assertAlmostEqual(share, low / total)


class AdversarialTests(unittest.TestCase):
    def test_huge_threshold_counts_everyone(self):
        rides = [ride(1, 1), ride(2, 1)]
        self.assertEqual(low_frequency_users_by_city([(1, "a")], rides, 2 ** 70), [("a", 1)])

    def test_id_outside_64_bits_is_bad_input(self):
        for users, rides in (([(2 ** 63, "a")], []), ([(1, "a")], [ride(1, -(2 ** 63) - 1)])):
            with self.subTest(users=users), self.assertRaises(ValueError):
                low_frequency_users_by_city(users, rides)

    def test_one_shot_iterables(self):
        rides = (ride(n, 1) for n in (1, 2))
        got = low_frequency_users_by_city(iter([(1, "a"), (2, "a")]), rides)
        self.assertEqual(got, [("a", 1)])


if __name__ == "__main__":
    unittest.main()
