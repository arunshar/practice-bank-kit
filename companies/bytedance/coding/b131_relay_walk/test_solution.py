import random
import unittest

from solution import fewest_steps, relays_used, walking_distance


def brute_walk(relays, target, jump=10):
    """Least walking over every choice to use or skip each relay point."""
    usable = set(relays)
    cost = [0] * (target + jump + 1)
    for p in range(target - 1, -1, -1):
        best = 1 + cost[p + 1]
        if p in usable:
            best = min(best, cost[p + jump])
        cost[p] = best
    return cost[0]


def brute_rule(relays, target, jump=10):
    """Follow the stated rule one unit at a time."""
    position, walked, used = 0, 0, []
    while position < target:
        if position in relays:
            used.append(position)
            position += jump
        else:
            position += 1
            walked += 1
    return walked, used


def brute_steps(spots, target, reach=10):
    stops = sorted({s for s in spots if 0 < s < target} | {0, target})
    best = {0: 0}
    for s in stops[1:]:
        options = [best[p] + 1 for p in best if p < s and s - p <= reach]
        if options:
            best[s] = min(options)
    return best.get(target, -1)


class WalkingDistanceTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([3, 5, 20], 30, 10),
            ([], 25, 25),
            ([4], 9, 4),
            ([0, 10], 20, 0),
            ([12], 12, 12),
            ([7], 0, 0),
        ]
        for relays, target, answer in cases:
            with self.subTest(relays=relays, target=target):
                self.assertEqual(walking_distance(relays, target), answer)

    def test_landing_exactly_on_a_relay_uses_it(self):
        self.assertEqual(walking_distance([2, 12], 22), 2)
        self.assertEqual(relays_used([2, 12], 22), [2, 12])

    def test_relay_one_before_landing_is_behind(self):
        self.assertEqual(walking_distance([2, 11], 22), 12)
        self.assertEqual(relays_used([2, 11], 22), [2])

    def test_relay_just_before_target(self):
        self.assertEqual(walking_distance([11], 12), 11)
        self.assertEqual(relays_used([11], 12), [11])

    def test_relay_at_or_past_target_is_ignored(self):
        self.assertEqual(relays_used([12, 15], 12), [])
        self.assertEqual(walking_distance([15], 12), 12)

    def test_nothing_used_after_target_is_reached(self):
        self.assertEqual(relays_used([0, 10], 10), [0])
        self.assertEqual(walking_distance([0, 10], 10), 0)

    def test_unsorted_and_repeated(self):
        self.assertEqual(walking_distance([20, 5, 3, 3, 20], 30), 10)
        self.assertEqual(relays_used([20, 5, 3, 3, 20], 30), [3, 20])

    def test_input_is_not_changed(self):
        relays = [20, 3, 5]
        walking_distance(relays, 30)
        self.assertEqual(relays, [20, 3, 5])

    def test_other_jump_length(self):
        self.assertEqual(walking_distance([1, 2, 5], 9, jump=3), 3)
        self.assertEqual(walking_distance([0, 1, 2], 3, jump=1), 0)

    def test_large_target(self):
        self.assertEqual(walking_distance([10**9 - 5], 10**9), 10**9 - 5)

    def test_invalid_input(self):
        bad = [
            ([1], -1, 10),
            ([-1], 5, 10),
            ([1.5], 5, 10),
            ([True], 5, 10),
            ([1], 5.0, 10),
            ([1], 5, 0),
            ([1], 5, -10),
        ]
        for relays, target, jump in bad:
            for function in (walking_distance, relays_used):
                with self.subTest(relays=relays, target=target, jump=jump):
                    with self.assertRaises(ValueError):
                        function(relays, target, jump)

    def test_random_against_brute_force(self):
        rng = random.Random(131)
        for _ in range(3000):
            jump = rng.choice([1, 2, 3, 10, 10, 10])
            target = rng.randint(0, 60)
            relays = [rng.randint(0, 70) for _ in range(rng.randint(0, 12))]
            walked, used = brute_rule(set(relays), target, jump)
            self.assertEqual(walking_distance(relays, target, jump), walked)
            self.assertEqual(relays_used(relays, target, jump), used)
            self.assertEqual(walked, brute_walk(relays, target, jump))


class FewestStepsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fewest_steps([7, 9, 18], 25), 3)
        self.assertEqual(fewest_steps([5, 16], 20), -1)

    def test_exact_reach_and_one_over(self):
        self.assertEqual(fewest_steps([], 10), 1)
        self.assertEqual(fewest_steps([], 11), -1)
        self.assertEqual(fewest_steps([10], 20), 2)
        self.assertEqual(fewest_steps([9], 20), -1)

    def test_zero_target(self):
        self.assertEqual(fewest_steps([], 0), 0)
        self.assertEqual(fewest_steps([3, 4], 0), 0)

    def test_spots_at_zero_past_target_and_repeated(self):
        self.assertEqual(fewest_steps([0, 0, 8, 8, 30], 15), 2)

    def test_invalid_input(self):
        for spots, target, reach in [([-2], 5, 10), ([1], -5, 10), ([1], 5, 0), (["1"], 5, 10)]:
            with self.subTest(spots=spots, target=target, reach=reach):
                with self.assertRaises(ValueError):
                    fewest_steps(spots, target, reach)

    def test_random_against_brute_force(self):
        rng = random.Random(1310)
        for _ in range(3000):
            reach = rng.choice([1, 2, 5, 10, 10])
            target = rng.randint(0, 60)
            spots = [rng.randint(0, 70) for _ in range(rng.randint(0, 25))]
            self.assertEqual(fewest_steps(spots, target, reach), brute_steps(spots, target, reach))


class AdversarialTest(unittest.TestCase):
    def test_repeats_at_each_landing_spot(self):
        relays = [20, 10, 0, 10, 10]
        self.assertEqual(relays_used(relays, 30), [0, 10, 20])
        self.assertEqual(walking_distance(relays, 30), 0)

    def test_last_position_before_target_after_a_ride(self):
        self.assertEqual(walking_distance([0, 19], 20), 9)

    def test_huge_jump_and_target(self):
        self.assertEqual(walking_distance([3], 10**18, jump=10**18), 3)

    def test_repeated_spot_on_target(self):
        self.assertEqual(fewest_steps([20, 10, 10, 20], 20), 2)


if __name__ == "__main__":
    unittest.main()
