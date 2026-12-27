"""Tests for u049. Each brute force below works from the plain definition."""

import random
import unittest

from solution import (
    ClosableRestaurantMap,
    RestaurantGrid,
    RestaurantHours,
    RestaurantMap,
)


def group_count(items, connected):
    """Count connected groups by flood fill over all pairs."""
    unseen = set(items)
    groups = 0
    while unseen:
        groups += 1
        stack = [unseen.pop()]
        while stack:
            current = stack.pop()
            near = {other for other in unseen if connected(current, other)}
            unseen -= near
            stack.extend(near)
    return groups


def stretches_meet(a, b):
    """Each item is (position, reach), and both stretches include their ends."""
    return abs(a[0] - b[0]) <= a[1] + b[1]


def sides_meet(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


class RestaurantMapTest(unittest.TestCase):
    def test_example_1(self):
        m = RestaurantMap()
        self.assertIs(m.openRestaurant(2, 1), True)
        self.assertIs(m.openRestaurant(10, 2), True)
        self.assertEqual(m.countOpenRestaurant(0, 10), 2)
        self.assertIs(m.hasOpenRestaurant(3, 9), False)
        self.assertEqual(m.countDeliveryZone(), 2)
        self.assertIs(m.openRestaurant(5, 2), True)
        self.assertEqual(m.countDeliveryZone(), 2)
        self.assertIs(m.openRestaurant(7, 1), True)
        self.assertEqual(m.countDeliveryZone(), 1)
        self.assertEqual(m.countOpenRestaurant(2, 7), 3)

    def test_example_2_touching_and_repeat(self):
        m = RestaurantMap()
        self.assertIs(m.openRestaurant(0, 1), True)
        self.assertIs(m.openRestaurant(2, 1), True)
        self.assertEqual(m.countDeliveryZone(), 1)
        self.assertIs(m.openRestaurant(5, 1), True)
        self.assertEqual(m.countDeliveryZone(), 2)
        self.assertIs(m.openRestaurant(5, 9), False)
        self.assertEqual(m.countDeliveryZone(), 2)
        self.assertEqual(m.countOpenRestaurant(5, 5), 1)

    def test_example_3_empty(self):
        m = RestaurantMap()
        self.assertEqual(m.countOpenRestaurant(-5, 5), 0)
        self.assertIs(m.hasOpenRestaurant(-5, 5), False)
        self.assertEqual(m.countDeliveryZone(), 0)

    def test_range_ends_are_included(self):
        m = RestaurantMap()
        m.openRestaurant(-4)
        m.openRestaurant(6)
        for left, right, count in [
            (-4, 6, 2), (-3, 6, 1), (-4, 5, 1), (-3, 5, 0),
            (-4, -4, 1), (6, 6, 1), (0, 0, 0), (7, 9, 0), (-9, -5, 0),
        ]:
            with self.subTest(left=left, right=right):
                self.assertEqual(m.countOpenRestaurant(left, right), count)
                self.assertIs(m.hasOpenRestaurant(left, right), count > 0)

    def test_default_reach_covers_one_point(self):
        m = RestaurantMap()
        m.openRestaurant(3)
        m.openRestaurant(4)
        self.assertEqual(m.countDeliveryZone(), 2)
        m.openRestaurant(10, 6)  # covers 4 to 16
        self.assertEqual(m.countDeliveryZone(), 2)
        m.openRestaurant(2, 1)  # covers 1 to 3
        self.assertEqual(m.countDeliveryZone(), 2)

    def test_stretch_inside_a_zone_does_not_shrink_it(self):
        m = RestaurantMap()
        m.openRestaurant(0, 10)
        m.openRestaurant(1, 1)
        self.assertEqual(m.countDeliveryZone(), 1)
        m.openRestaurant(12, 2)  # touches the far end at 10
        m.openRestaurant(-12, 2)  # touches the other end at -10
        self.assertEqual(m.countDeliveryZone(), 1)

    def test_one_opening_joins_many_zones(self):
        m = RestaurantMap()
        for position in range(0, 100, 10):
            m.openRestaurant(position, 1)
        self.assertEqual(m.countDeliveryZone(), 10)
        m.openRestaurant(45, 26)  # covers 19 to 71, so it joins 20 to 70
        self.assertEqual(m.countDeliveryZone(), 5)

    def test_zone_end_is_the_larger_of_both(self):
        m = RestaurantMap()
        m.openRestaurant(0, 10)  # covers -10 to 10
        m.openRestaurant(9, 0)  # lies inside, so the zone still ends at 10
        m.openRestaurant(10, 0)
        self.assertEqual(m.countDeliveryZone(), 1)
        m.openRestaurant(11, 0)  # one step past the end, so it stays separate
        m.openRestaurant(-11, 0)
        self.assertEqual(m.countDeliveryZone(), 3)

    def test_repeat_of_a_merged_restaurant_changes_nothing(self):
        m = RestaurantMap()
        m.openRestaurant(0, 1)
        m.openRestaurant(1, 1)
        m.openRestaurant(5, 0)
        self.assertIs(m.openRestaurant(1, 100), False)
        self.assertEqual(m.countDeliveryZone(), 2)
        self.assertEqual(m.countOpenRestaurant(-(10**30), 10**30), 3)

    def test_bad_input_changes_nothing(self):
        m = RestaurantMap()
        m.openRestaurant(1, 1)
        for args in [(True,), (1.0,), ("1",), (None,), (5, -1), (5, True), (5, 1.5)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                m.openRestaurant(*args)
        for args in [(2, 1), (0.0, 1), (0, True), (None, 1)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    m.countOpenRestaurant(*args)
                with self.assertRaises(ValueError):
                    m.hasOpenRestaurant(*args)
        self.assertEqual(m.countOpenRestaurant(-100, 100), 1)
        self.assertEqual(m.countDeliveryZone(), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(49)
        for _ in range(300):
            m = RestaurantMap()
            opened = {}
            width = rng.choice([12, 40, 90])
            for _ in range(25):
                position = rng.randint(-width, width)
                reach = rng.randint(0, 5)
                self.assertIs(m.openRestaurant(position, reach), position not in opened)
                opened.setdefault(position, reach)
                left, right = sorted(rng.randint(-width - 2, width + 2) for _ in range(2))
                expected = sum(left <= p <= right for p in opened)
                self.assertEqual(m.countOpenRestaurant(left, right), expected)
                self.assertIs(m.hasOpenRestaurant(left, right), expected > 0)
                self.assertEqual(
                    m.countDeliveryZone(), group_count(opened.items(), stretches_meet)
                )

    def test_large_input(self):
        rng = random.Random(7)
        positions = rng.sample(range(-(10**9), 10**9), 30000)
        m = RestaurantMap()
        for position in positions:
            m.openRestaurant(position, 10000)
        ordered = sorted(positions)
        zones = 1 + sum(b - a > 20000 for a, b in zip(ordered, ordered[1:]))
        self.assertEqual(m.countDeliveryZone(), zones)
        self.assertEqual(m.countOpenRestaurant(ordered[100], ordered[20000]), 19901)


class ClosableRestaurantMapTest(unittest.TestCase):
    def test_example(self):
        m = ClosableRestaurantMap(1)
        for position in (0, 2, 4):
            self.assertIs(m.openRestaurant(position), True)
        self.assertEqual(m.countDeliveryZone(), 1)
        self.assertIs(m.closeRestaurant(2), True)
        self.assertEqual(m.countDeliveryZone(), 2)
        self.assertIs(m.closeRestaurant(2), False)
        self.assertEqual(m.countOpenRestaurant(0, 4), 2)
        self.assertIs(m.hasOpenRestaurant(1, 3), False)

    def test_bad_input(self):
        for reach in (-1, True, 1.0, None):
            with self.subTest(reach=reach), self.assertRaises(ValueError):
                ClosableRestaurantMap(reach)
        m = ClosableRestaurantMap(0)
        for call in (m.openRestaurant, m.closeRestaurant):
            for value in (True, 1.0, "1"):
                with self.assertRaises(ValueError):
                    call(value)
        with self.assertRaises(ValueError):
            m.hasOpenRestaurant(2, 1)
        self.assertEqual(m.countDeliveryZone(), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(50)
        for _ in range(200):
            reach = rng.randint(0, 3)
            m = ClosableRestaurantMap(reach)
            opened = set()
            for _ in range(40):
                position = rng.randint(-15, 15)
                if rng.random() < 0.6:
                    self.assertIs(m.openRestaurant(position), position not in opened)
                    opened.add(position)
                else:
                    self.assertIs(m.closeRestaurant(position), position in opened)
                    opened.discard(position)
                left, right = sorted(rng.randint(-17, 17) for _ in range(2))
                expected = sum(left <= p <= right for p in opened)
                self.assertEqual(m.countOpenRestaurant(left, right), expected)
                self.assertIs(m.hasOpenRestaurant(left, right), expected > 0)
                zones = group_count([(p, reach) for p in opened], stretches_meet)
                self.assertEqual(m.countDeliveryZone(), zones)


class RestaurantHoursTest(unittest.TestCase):
    def test_example(self):
        h = RestaurantHours()
        self.assertIs(h.hasOpenRestaurant(540), False)
        h.openRestaurant(540, 720)
        h.openRestaurant(600, 780)
        for time, count in [(539, 0), (540, 1), (600, 2), (719, 2), (720, 1), (780, 0)]:
            with self.subTest(time=time):
                self.assertEqual(h.countOpenRestaurant(time), count)
                self.assertIs(h.hasOpenRestaurant(time), count > 0)

    def test_bad_input_changes_nothing(self):
        h = RestaurantHours()
        for args in [(5, 5), (6, 5), (True, 5), (1, 5.0), (None, 5)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                h.openRestaurant(*args)
        with self.assertRaises(ValueError):
            h.countOpenRestaurant(1.5)
        with self.assertRaises(ValueError):
            h.hasOpenRestaurant(True)
        self.assertEqual([h.countOpenRestaurant(t) for t in range(8)], [0] * 8)

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(100):
            h = RestaurantHours()
            hours = []
            for _ in range(20):
                start = rng.randint(0, 20)
                end = start + rng.randint(1, 8)
                h.openRestaurant(start, end)
                hours.append((start, end))
                for time in range(-1, 30):
                    expected = sum(s <= time < e for s, e in hours)
                    self.assertEqual(h.countOpenRestaurant(time), expected)
                    self.assertIs(h.hasOpenRestaurant(time), expected > 0)


class RestaurantGridTest(unittest.TestCase):
    def test_example(self):
        g = RestaurantGrid(2, 3)
        self.assertEqual(g.countDeliveryZone(), 0)
        self.assertIs(g.openRestaurant(0, 0), True)
        self.assertIs(g.openRestaurant(0, 2), True)
        self.assertEqual(g.countDeliveryZone(), 2)
        self.assertIs(g.openRestaurant(0, 1), True)
        self.assertIs(g.openRestaurant(0, 1), False)
        self.assertEqual(g.countDeliveryZone(), 1)
        self.assertEqual(g.countOpenRestaurant(), 3)
        self.assertIs(g.hasOpenRestaurant(0, 1), True)
        self.assertIs(g.hasOpenRestaurant(1, 1), False)

    def test_corners_and_row_ends_do_not_connect(self):
        g = RestaurantGrid(2, 2)
        g.openRestaurant(0, 1)
        g.openRestaurant(1, 0)
        self.assertEqual(g.countDeliveryZone(), 2)

    def test_bad_input(self):
        for size in [(0, 1), (1, 0), (-1, 2), (True, 2), (2, 2.0)]:
            with self.subTest(size=size), self.assertRaises(ValueError):
                RestaurantGrid(*size)
        g = RestaurantGrid(2, 3)
        for block in [(-1, 0), (0, -1), (2, 0), (0, 3), (True, 0), (0, 1.0)]:
            with self.subTest(block=block):
                with self.assertRaises(ValueError):
                    g.openRestaurant(*block)
                with self.assertRaises(ValueError):
                    g.hasOpenRestaurant(*block)
        self.assertEqual(g.countOpenRestaurant(), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(52)
        for _ in range(100):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            g = RestaurantGrid(rows, cols)
            opened = set()
            for _ in range(20):
                block = (rng.randrange(rows), rng.randrange(cols))
                self.assertIs(g.openRestaurant(*block), block not in opened)
                opened.add(block)
                self.assertEqual(g.countOpenRestaurant(), len(opened))
                self.assertEqual(g.countDeliveryZone(), group_count(opened, sides_meet))
                probe = (rng.randrange(rows), rng.randrange(cols))
                self.assertIs(g.hasOpenRestaurant(*probe), probe in opened)


if __name__ == "__main__":
    unittest.main()
