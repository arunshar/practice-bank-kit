import random
import unittest

from solution import (
    clockwise_delivery_time,
    min_delivery_time,
    total_query_distance,
)

TIMES = [3, 2, 4, 6]


def walk(times, start, end, step):
    """Move one edge at a time in one direction and add up the edge times."""
    m, hub, cost = len(times), start - 1, 0
    while hub != end - 1:
        # The edge clockwise of hub h is times[h]. The one behind it is h - 1.
        cost += times[hub] if step == 1 else times[(hub - 1) % m]
        hub = (hub + step) % m
    return cost


def brute_leg(times, a, b):
    return min(walk(times, a, b, 1), walk(times, a, b, -1))


class TestMinDelivery(unittest.TestCase):
    def test_examples(self):
        for times, hubs, expected in [
            (TIMES, [3, 4, 2], 15),
            (TIMES, [4, 1], 12),
            (TIMES, [3, 3], 5),
            ([5, 2], [2, 1], 4),
            (TIMES, [], 0),
        ]:
            with self.subTest(times=times, hubs=hubs):
                self.assertEqual(min_delivery_time(times, hubs), expected)

    def test_first_stop_is_the_start(self):
        self.assertEqual(min_delivery_time(TIMES, [1, 1]), 0)

    def test_wrap_from_last_hub(self):
        self.assertEqual(min_delivery_time([10, 10, 10, 1], [4]), 1)
        self.assertEqual(min_delivery_time([10, 10, 10, 1], [4, 1, 2]), 12)

    def test_fewer_hops_can_cost_more(self):
        self.assertEqual(min_delivery_time([100, 1, 1, 1, 1], [2]), 4)

    def test_tie_between_directions(self):
        self.assertEqual(min_delivery_time([1, 1, 1, 1], [3, 1]), 4)

    def test_zero_times(self):
        self.assertEqual(min_delivery_time([0, 0, 0], [2, 3, 1]), 0)
        self.assertEqual(min_delivery_time([0, 7, 7], [2, 3]), 7)

    def test_inputs_are_not_changed(self):
        times, hubs = TIMES[:], [3, 4, 2]
        min_delivery_time(times, hubs)
        self.assertEqual((times, hubs), (TIMES, [3, 4, 2]))

    def test_large_input(self):
        m = 100_000
        far = m // 2 + 1  # exactly half a loop from hub 1
        hubs = [far, 1] * 50_000
        self.assertEqual(
            min_delivery_time([10**9] * m, hubs), 100_000 * (m // 2) * 10**9
        )


class TestClockwise(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(clockwise_delivery_time(TIMES, [3, 4, 2]), 18)
        self.assertEqual(clockwise_delivery_time(TIMES, [4, 1]), 15)
        self.assertEqual(clockwise_delivery_time([5, 2], [2, 1]), 7)

    def test_repeat_costs_zero(self):
        self.assertEqual(clockwise_delivery_time(TIMES, [1, 3, 3]), 5)

    def test_empty(self):
        self.assertEqual(clockwise_delivery_time(TIMES, []), 0)

    def test_zero_edge_between_different_hubs(self):
        # Hub 1 to hub 2 is free. Going back clockwise costs the other edges.
        self.assertEqual(clockwise_delivery_time([0, 4, 5], [2, 1]), 9)


    def test_total_above_the_signed_64_bit_limit(self):
        # Each leg goes back by one hub, so it crosses every edge but one.
        m = 100_000
        total = clockwise_delivery_time([10**9] * m, range(m, 0, -1))
        self.assertEqual(total, m * (m - 1) * 10**9)
        self.assertGreater(total, 2**63 - 1)


class TestTwoHubs(unittest.TestCase):
    def test_every_small_ring_of_two(self):
        # The two edges are separate, so the cheaper one serves both directions.
        for first in range(4):
            for second in range(4):
                times = [first, second]
                with self.subTest(times=times):
                    best = min(first, second)
                    self.assertEqual(min_delivery_time(times, [2, 1, 1, 2]), 3 * best)
                    self.assertEqual(
                        clockwise_delivery_time(times, [2, 1, 1, 2]), 2 * first + second
                    )


class TestQueries(unittest.TestCase):
    def test_example(self):
        self.assertEqual(total_query_distance(TIMES, [(1, 3), (4, 2), (2, 2)]), 11)

    def test_pairs_are_independent(self):
        self.assertEqual(total_query_distance(TIMES, [(1, 2), (1, 2)]), 6)

    def test_generator_and_empty(self):
        self.assertEqual(total_query_distance(TIMES, ((a, 1) for a in (2, 4))), 9)
        self.assertEqual(total_query_distance(TIMES, []), 0)


class TestSingleLegs(unittest.TestCase):
    def test_every_pair_on_a_hand_checked_ring(self):
        clockwise = [[0, 3, 5, 9], [12, 0, 2, 6], [10, 13, 0, 4], [6, 9, 11, 0]]
        shortest = [[0, 3, 5, 6], [3, 0, 2, 6], [5, 2, 0, 4], [6, 6, 4, 0]]
        for a in range(1, 5):
            for b in range(1, 5):
                with self.subTest(a=a, b=b):
                    self.assertEqual(total_query_distance(TIMES, [(a, b)]), shortest[a - 1][b - 1])
                    # The route starts at hub 1, so take off the leg from hub 1 to a.
                    leg = clockwise_delivery_time(TIMES, [a, b]) - clockwise_delivery_time(TIMES, [a])
                    self.assertEqual(leg, clockwise[a - 1][b - 1])


class TestValidation(unittest.TestCase):
    def test_bad_ring(self):
        for times in ([], [5], [1, -1], [1, 2.5], [1, True], [1, "2"]):
            with self.subTest(times=times), self.assertRaises(ValueError):
                min_delivery_time(times, [])

    def test_bad_labels(self):
        for label in (0, -1, 5, 1.0, True, "2", None):
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    min_delivery_time(TIMES, [2, label])
                with self.assertRaises(ValueError):
                    clockwise_delivery_time(TIMES, [label])
                with self.assertRaises(ValueError):
                    total_query_distance(TIMES, [(label, 1)])
                with self.assertRaises(ValueError):
                    total_query_distance(TIMES, [(1, label)])


class TestRandomAgainstBruteForce(unittest.TestCase):
    def test_random(self):
        rng = random.Random(4004)
        for _ in range(1500):
            m = rng.randint(2, 9)
            times = [rng.randint(0, 8) for _ in range(m)]
            hubs = [rng.randint(1, m) for _ in range(rng.randint(0, 8))]
            legs = list(zip([1] + hubs, hubs))
            shortest = sum(brute_leg(times, a, b) for a, b in legs)
            clockwise = sum(walk(times, a, b, 1) for a, b in legs)
            pairs = [(rng.randint(1, m), rng.randint(1, m)) for _ in range(5)]
            with self.subTest(times=times, hubs=hubs, pairs=pairs):
                self.assertEqual(min_delivery_time(times, hubs), shortest)
                self.assertEqual(clockwise_delivery_time(times, hubs), clockwise)
                self.assertEqual(
                    total_query_distance(times, pairs),
                    sum(brute_leg(times, a, b) for a, b in pairs),
                )


if __name__ == "__main__":
    unittest.main()
