"""Tests for m133. Run: practicebank test m133 --target solution"""
import random
import unittest

from solution import (LiveDeliveryBoard, estimate_delivery_times,
                      estimate_delivery_times_by_roads, estimate_from_text)

SOURCE_INPUT = """8
A travel 2
A pickup 101
A travel 0
A dropoff 101
B travel 1
B pickup 102
B travel 0
B dropoff 102
3
0 1 10
1 2 30
0 2 20
"""
TIMES = [(0, 1, 10), (1, 2, 30), (0, 2, 20)]


def steps(driver, *pairs):
    return [(driver, action, value) for action, value in pairs]


def brute_times(order_steps, minutes):
    """Add each drive to every held order. minutes(a, b) gives a drive's time."""
    where, held, total = {}, {}, {}
    for driver, action, value in order_steps:
        bag = held.setdefault(driver, set())
        if action == "travel":
            if driver in where and where[driver] != value:
                for order in bag:
                    total[order] += minutes(where[driver], value)
            where[driver] = value
        elif action == "pickup":
            bag.add(value)
            total[value] = 0
        else:
            bag.remove(value)
    return total


def random_log(rng, drivers, length, places):
    log, held, used = [], {d: [] for d in drivers}, 0
    ids = rng.sample(range(1000), length)              # order ids in shuffled order
    for _ in range(length):
        driver = rng.choice(drivers)
        roll = rng.random()
        if roll < 0.45:
            log.append((driver, "travel", rng.randrange(places)))
        elif roll < 0.75 or not held[driver]:
            held[driver].append(ids[used])
            log.append((driver, "pickup", ids[used]))
            used += 1
        else:
            order = held[driver].pop(rng.randrange(len(held[driver])))
            log.append((driver, "dropoff", order))
    for driver, orders in held.items():
        log.extend((driver, "dropoff", order) for order in orders)
    return log


class BaseTests(unittest.TestCase):
    def test_source_example_as_text(self):
        self.assertEqual(estimate_from_text(SOURCE_INPUT), "101 20\n102 10")

    def test_two_orders_share_a_drive(self):
        log = steps("A", ("travel", 0), ("pickup", 7), ("travel", 1), ("pickup", 3),
                    ("travel", 2), ("dropoff", 7), ("travel", 2), ("travel", 0),
                    ("dropoff", 3))
        result = estimate_delivery_times(log, TIMES)
        self.assertEqual(result, {3: 50, 7: 40})
        self.assertEqual(list(result), [3, 7])

    def test_pickup_before_first_travel(self):
        log = steps("A", ("pickup", 5), ("travel", 4), ("travel", 9), ("dropoff", 5))
        self.assertEqual(estimate_delivery_times(log, [(9, 4, 6)]), {5: 6})

    def test_location_zero_is_a_real_previous_location(self):
        log = steps("A", ("travel", 0), ("pickup", 1), ("travel", 1), ("dropoff", 1))
        self.assertEqual(estimate_delivery_times(log, TIMES), {1: 10})

    def test_order_with_no_drive_is_zero(self):
        log = steps("A", ("travel", 0), ("travel", 1), ("pickup", 0), ("dropoff", 0),
                    ("travel", 2))
        self.assertEqual(estimate_delivery_times(log, TIMES), {0: 0})

    def test_drivers_do_not_share_time(self):
        log = [("A", "travel", 0), ("B", "travel", 0), ("A", "pickup", 1),
               ("B", "pickup", 2), ("A", "travel", 1), ("B", "travel", 2),
               ("A", "dropoff", 1), ("B", "dropoff", 2)]
        self.assertEqual(estimate_delivery_times(log, TIMES), {1: 10, 2: 20})

    def test_direct_time_even_when_a_detour_is_quicker(self):
        log = steps("A", ("travel", 0), ("pickup", 1), ("travel", 2), ("dropoff", 1))
        self.assertEqual(estimate_delivery_times(log, [(0, 1, 1), (1, 2, 1), (0, 2, 50)]),
                         {1: 50})

    def test_same_location_ignores_a_self_pair(self):
        log = steps("A", ("travel", 3), ("pickup", 1), ("travel", 3), ("dropoff", 1))
        self.assertEqual(estimate_delivery_times(log, [(3, 3, 99), (3, 3, 4)]), {1: 0})
        self.assertEqual(estimate_delivery_times(log, []), {1: 0})

    def test_repeated_and_zero_pairs(self):
        log = steps("A", ("travel", 0), ("pickup", 1), ("travel", 1), ("dropoff", 1))
        self.assertEqual(estimate_delivery_times(log, [(0, 1, 4), (1, 0, 4)]), {1: 4})
        self.assertEqual(estimate_delivery_times(log, [(0, 1, 0)]), {1: 0})
        with self.assertRaises(ValueError):
            estimate_delivery_times(log, [(0, 1, 4), (1, 0, 5)])

    def test_missing_pair_matters_only_with_an_order(self):
        empty = steps("A", ("travel", 0), ("travel", 8), ("pickup", 1), ("travel", 0),
                      ("dropoff", 1), ("travel", 7))
        self.assertEqual(estimate_delivery_times(empty, [(0, 8, 3)]), {1: 3})
        unlisted = steps("A", ("travel", 0), ("travel", 8), ("pickup", 1), ("dropoff", 1))
        self.assertEqual(estimate_delivery_times(unlisted, []), {1: 0})
        needed = steps("A", ("travel", 0), ("pickup", 1), ("travel", 8), ("dropoff", 1))
        with self.assertRaises(ValueError):
            estimate_delivery_times(needed, [])

    def test_no_orders(self):
        self.assertEqual(estimate_delivery_times([], []), {})
        self.assertEqual(estimate_from_text("1\nA travel 4\n0\n"), "")

    def test_broken_logs(self):
        bad = [
            steps("A", ("pickup", 1)),
            steps("A", ("dropoff", 1)),
            steps("A", ("pickup", 1), ("pickup", 1), ("dropoff", 1)),
            steps("A", ("pickup", 1), ("dropoff", 1), ("pickup", 1), ("dropoff", 1)),
            [("A", "pickup", 1), ("B", "dropoff", 1), ("A", "dropoff", 1)],
            steps("A", ("Travel", 1)),
            steps("A", ("travel", -1)),
            steps("A", ("pickup", -1), ("dropoff", -1)),
            steps("A", ("travel", True)),
            steps("A", ("travel", 1.0)),
            steps("", ("travel", 1)),
            [(7, "travel", 1)],
        ]
        for log in bad:
            with self.subTest(log=log), self.assertRaises(ValueError):
                estimate_delivery_times(log, TIMES)

    def test_bad_travel_times(self):
        for row in [(-1, 0, 5), (0, -1, 5), (0, 1, -5), (0, 1, 1.5)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                estimate_delivery_times([], [row])

    def test_bad_text(self):
        bad = ["", "1\n0\n", "0\n1\n", "0\n0\nA travel 1\n", "0 0\n0\n",
               "1\nA travel\n0\n", "1\nA travel 1 2\n0\n", "1\nA travel -1\n0\n",
               "1\nA travel \u0662\n0\n", "1\nA travel \u00b2\n0\n", "-1\n0\n"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                estimate_from_text(text)

    def test_text_output_sorts_ids_as_numbers(self):
        text = "4\nA pickup 10\nA pickup 9\nA dropoff 10\nA dropoff 9\n0\n"
        self.assertEqual(estimate_from_text(text), "9 0\n10 0")

    def test_random_against_brute_force(self):
        rng = random.Random(133)
        for trial in range(600):
            places = rng.randint(1, 6)
            table = {(a, b): rng.randrange(20)
                     for a in range(places) for b in range(a + 1, places)}
            times = [(a, b, t) for (a, b), t in table.items()]
            log = random_log(rng, ["A", "B", "C"][:rng.randint(1, 3)],
                             rng.randint(1, 40), places)
            expected = brute_times(log, lambda a, b: table[min(a, b), max(a, b)])
            result = estimate_delivery_times(log, times)
            self.assertEqual(result, expected, (trial, log, times))
            self.assertEqual(list(result), sorted(expected))

    def test_many_held_orders(self):
        count = 33_000
        log = [("A", "travel", 0)]
        log += [("A", "pickup", i) for i in range(count)]
        log += [("A", "travel", (i + 1) % 2) for i in range(count)]
        log += [("A", "dropoff", i) for i in range(count)]
        result = estimate_delivery_times(log, [(0, 1, 2)])
        self.assertEqual(len(result), count)
        self.assertEqual(set(result.values()), {2 * count})


class AdversarialTests(unittest.TestCase):
    def test_car_empties_and_fills_again(self):
        log = steps("A", ("travel", 0), ("pickup", 1), ("travel", 1), ("dropoff", 1),
                    ("travel", 2), ("pickup", 2), ("travel", 0), ("dropoff", 2))
        self.assertEqual(estimate_delivery_times(log, TIMES), {1: 10, 2: 20})

    def test_drivers_that_differ_only_in_case(self):
        log = [("a", "travel", 0), ("A", "travel", 1), ("a", "pickup", 1),
               ("A", "travel", 2), ("a", "travel", 1), ("a", "dropoff", 1)]
        self.assertEqual(estimate_delivery_times(log, TIMES), {1: 10})

    def test_large_ids_and_totals_stay_exact(self):
        big = 10**18
        log = steps("A", ("travel", big), ("pickup", big), ("travel", 0),
                    ("travel", big), ("dropoff", big))
        self.assertEqual(estimate_delivery_times(log, [(0, big, big)]), {big: 2 * big})


class LiveBoardTests(unittest.TestCase):
    def test_readings_over_time(self):
        board = LiveDeliveryBoard(TIMES)
        board.record("A", "travel", 0)
        board.record("A", "pickup", 1)
        self.assertEqual(board.minutes_so_far(1), 0)
        board.record("A", "travel", 1)
        self.assertEqual(board.minutes_so_far(1), 10)
        board.record("A", "pickup", 2)
        board.record("A", "travel", 2)
        self.assertEqual((board.minutes_so_far(1), board.minutes_so_far(2)), (40, 30))
        self.assertEqual(board.finished(), {})
        board.record("A", "dropoff", 1)
        board.record("A", "travel", 0)
        self.assertEqual((board.minutes_so_far(1), board.minutes_so_far(2)), (40, 50))
        self.assertEqual(board.finished(), {1: 40})

    def test_finished_is_sorted(self):
        board = LiveDeliveryBoard([])
        for action in ("pickup", "dropoff"):
            for order in (9, 2, 5):
                board.record("A", action, order)
        self.assertEqual(list(board.finished()), [2, 5, 9])

    def test_unknown_order(self):
        with self.assertRaises(ValueError):
            LiveDeliveryBoard([]).minutes_so_far(1)

    def test_rejected_event_changes_nothing(self):
        board = LiveDeliveryBoard(TIMES)
        board.record("A", "travel", 0)
        board.record("A", "pickup", 1)
        for event in [("A", "travel", 7), ("B", "dropoff", 1), ("B", "pickup", 1),
                      ("A", "fly", 1)]:
            with self.assertRaises(ValueError):
                board.record(*event)
        board.record("A", "travel", 1)          # still measured from location 0
        board.record("A", "dropoff", 1)
        self.assertEqual(board.finished(), {1: 10})


class RoadTests(unittest.TestCase):
    def test_detour_is_used(self):
        log = steps("A", ("travel", 0), ("pickup", 1), ("travel", 2), ("dropoff", 1))
        roads = [(0, 1, 1), (1, 2, 1), (0, 2, 50)]
        self.assertEqual(estimate_delivery_times_by_roads(log, roads), {1: 2})

    def test_quicker_of_two_roads_and_both_directions(self):
        log = steps("A", ("travel", 1), ("pickup", 1), ("travel", 0), ("travel", 1),
                    ("dropoff", 1))
        self.assertEqual(estimate_delivery_times_by_roads(log, [(0, 1, 9), (1, 0, 4)]),
                         {1: 8})

    def test_no_route(self):
        log = steps("A", ("travel", 0), ("pickup", 1), ("travel", 3), ("dropoff", 1))
        with self.assertRaises(ValueError):
            estimate_delivery_times_by_roads(log, [(0, 1, 1), (2, 3, 1)])

    def test_open_order_and_bad_road(self):
        with self.assertRaises(ValueError):
            estimate_delivery_times_by_roads(steps("A", ("pickup", 1)), [])
        with self.assertRaises(ValueError):
            estimate_delivery_times_by_roads([], [(0, 1, -1)])

    def test_random_against_all_pairs(self):
        rng = random.Random(1330)
        for trial in range(200):
            places = rng.randint(2, 6)
            dist = [[0 if a == b else 10**9 for b in range(places)] for a in range(places)]
            roads = [(i - 1, i, rng.randrange(1, 30)) for i in range(1, places)]
            roads += [(rng.randrange(places), rng.randrange(places), rng.randrange(30))
                      for _ in range(rng.randrange(8))]
            for a, b, t in roads:
                if a != b:
                    dist[a][b] = dist[b][a] = min(dist[a][b], t)
            for k in range(places):
                for a in range(places):
                    for b in range(places):
                        dist[a][b] = min(dist[a][b], dist[a][k] + dist[k][b])
            log = random_log(rng, ["A", "B"], rng.randint(1, 30), places)
            expected = brute_times(log, lambda a, b: dist[a][b])
            self.assertEqual(estimate_delivery_times_by_roads(log, roads), expected,
                             (trial, log, roads))


if __name__ == "__main__":
    unittest.main()
