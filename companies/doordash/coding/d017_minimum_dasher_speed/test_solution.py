"""Tests for d017. Every brute force plays out the schedule and tries speeds from 1 upward."""
import itertools
import random
import unittest
from functools import lru_cache

from solution import (
    MAX_ONE_OWNER_ORDERS,
    minimum_speed,
    minimum_speed_handoff,
    minimum_speed_one_owner,
    minimum_speed_priority_list,
    minimum_speed_shared,
    minimum_speed_with_deadlines,
    minimum_speed_without_loss,
)

TEAM_FUNCTIONS = (
    minimum_speed_shared,
    minimum_speed_handoff,
    minimum_speed_one_owner,
    minimum_speed_priority_list,
)


def play_hours(workload, speed):
    """Work on one order hour by hour and count the hours."""
    hours = 0
    while workload > 0:
        workload -= speed
        hours += 1
    return hours


def total_hours(workloads, speed):
    """Count the hours of a long list, where playing hour by hour would be too slow."""
    return sum(w // speed + (w % speed > 0) for w in workloads)


def first_speed(workloads, works):
    """Try speeds upward. Past the largest workload no order gets shorter."""
    for speed in range(1, max(workloads, default=1) + 1):
        if works(speed):
            return speed
    return None


def brute_base(workloads, hours):
    return first_speed(workloads, lambda k: sum(play_hours(w, k) for w in workloads) <= hours)


def brute_shared(workloads, hours, dashers):
    def works(speed):
        left = list(workloads)
        for _ in range(hours):
            for _ in range(dashers):
                if left:
                    left[-1] -= speed
                    if left[-1] <= 0:
                        left.pop()
        return not left

    return first_speed(workloads, works)


def brute_handoff(workloads, hours, dashers):
    """Try every choice of distinct orders in every hour."""

    def works(speed):
        @lru_cache(maxsize=None)
        def finish(left, hours_left):
            if not left:
                return True
            if hours_left == 0:
                return False
            for chosen in itertools.combinations(range(len(left)), min(dashers, len(left))):
                after = [w - speed if i in chosen else w for i, w in enumerate(left)]
                if finish(tuple(sorted(w for w in after if w > 0)), hours_left - 1):
                    return True
            return False

        return finish(tuple(sorted(workloads)), hours)

    return first_speed(workloads, works)


def brute_one_owner(workloads, hours, dashers):
    def works(speed):
        for owners in itertools.product(range(dashers), repeat=len(workloads)):
            load = [0] * dashers
            for owner, workload in zip(owners, workloads):
                load[owner] += play_hours(workload, speed)
            if max(load) <= hours:
                return True
        return False

    return first_speed(workloads, works)


def brute_priority_list(workloads, hours, dashers):
    def works(speed):
        waiting = list(workloads)
        in_hand = [0] * dashers
        for _ in range(hours):
            for d in range(dashers):
                if in_hand[d] <= 0 and waiting:
                    in_hand[d] = waiting.pop(0)
                in_hand[d] -= speed
        return not waiting and all(w <= 0 for w in in_hand)

    return first_speed(workloads, works)


def brute_deadlines(orders):
    def works(speed):
        for sequence in itertools.permutations(orders):
            clock = 0
            for workload, deadline in sequence:
                clock += play_hours(workload, speed)
                if clock > deadline:
                    break
            else:
                return True
        return False

    return first_speed([w for w, _ in orders], works)


class BaseTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minimum_speed([5, 9, 4, 12], 7), 5)
        self.assertEqual(minimum_speed([10], 4), 3)
        self.assertEqual(minimum_speed([8, 3, 8], 3), 8)
        self.assertEqual(minimum_speed([4, 4], 100), 1)
        self.assertIsNone(minimum_speed([6, 2, 5], 2))

    def test_single_order(self):
        self.assertEqual(minimum_speed([1], 1), 1)
        self.assertEqual(minimum_speed([9], 1), 9)
        self.assertEqual(minimum_speed([9], 2), 5)
        self.assertEqual(minimum_speed([9], 8), 2)
        self.assertEqual(minimum_speed([9], 9), 1)

    def test_hours_equal_order_count(self):
        self.assertEqual(minimum_speed([2, 11, 7], 3), 11)
        self.assertEqual(minimum_speed([2, 11, 7], 4), 7)
        self.assertIsNone(minimum_speed([2, 11, 7], 2))

    def test_hours_equal_the_total_workload(self):
        self.assertEqual(minimum_speed([3, 1, 4], 8), 1)
        self.assertEqual(minimum_speed([3, 1, 4], 7), 2)

    def test_no_orders(self):
        self.assertEqual(minimum_speed([], 5), 1)

    def test_very_large_values_stay_exact(self):
        self.assertEqual(minimum_speed([2**53 + 1], 2**53), 2)
        self.assertEqual(minimum_speed([10**18 + 1], 10**9), 10**9 + 1)
        self.assertEqual(minimum_speed([10**18] * 3, 3), 10**18)
        self.assertEqual(minimum_speed([10**18, 1], 3), 5 * 10**17)

    def test_input_is_not_changed(self):
        workloads = [9, 2, 5]
        minimum_speed(workloads, 4)
        self.assertEqual(workloads, [9, 2, 5])

    def test_many_orders(self):
        rng = random.Random(5)
        workloads = [rng.randint(1, 10**9) for _ in range(20_000)]
        speed = minimum_speed(workloads, 50_000)
        self.assertLessEqual(total_hours(workloads, speed), 50_000)
        self.assertGreater(total_hours(workloads, speed - 1), 50_000)

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        for _ in range(3000):
            workloads = [rng.randint(1, 20) for _ in range(rng.randint(0, 6))]
            hours = rng.randint(1, 30)
            with self.subTest(workloads=workloads, hours=hours):
                self.assertEqual(minimum_speed(workloads, hours), brute_base(workloads, hours))


class ValidationTests(unittest.TestCase):
    BAD = (0, -1, 2.0, True, "3", None)

    def test_bad_workloads(self):
        for bad in self.BAD:
            with self.subTest(bad=bad):
                for call in (
                    lambda: minimum_speed([4, bad], 9),
                    lambda: minimum_speed_without_loss([4, bad], 9),
                    lambda: minimum_speed_with_deadlines([(4, 9), (bad, 9)]),
                ):
                    self.assertRaises(ValueError, call)
                for function in TEAM_FUNCTIONS:
                    self.assertRaises(ValueError, function, [4, bad], 9, 2)

    def test_bad_hours_and_dashers(self):
        for bad in self.BAD:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, minimum_speed, [4], bad)
                self.assertRaises(ValueError, minimum_speed, [], bad)
                self.assertRaises(ValueError, minimum_speed_without_loss, [4], bad)
                self.assertRaises(ValueError, minimum_speed_with_deadlines, [(4, bad)])
                for function in TEAM_FUNCTIONS:
                    self.assertRaises(ValueError, function, [4], bad, 2)
                    self.assertRaises(ValueError, function, [4], 2, bad)


class WithoutLossTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(minimum_speed_without_loss([1, 1, 10], 4), 3)
        self.assertEqual(minimum_speed([1, 1, 10], 4), 5)

    def test_edges(self):
        self.assertEqual(minimum_speed_without_loss([], 4), 1)
        self.assertEqual(minimum_speed_without_loss([1], 9), 1)
        self.assertEqual(minimum_speed_without_loss([6, 6], 4), 3)
        self.assertEqual(minimum_speed_without_loss([6, 7], 4), 4)
        self.assertEqual(minimum_speed_without_loss([2, 2, 2], 1), 6)

    def test_never_above_the_base_answer(self):
        rng = random.Random(3)
        for _ in range(500):
            workloads = [rng.randint(1, 30) for _ in range(rng.randint(1, 6))]
            hours = rng.randint(len(workloads), 40)
            speed = minimum_speed_without_loss(workloads, hours)
            self.assertGreaterEqual(speed * hours, sum(workloads))
            self.assertTrue(speed == 1 or (speed - 1) * hours < sum(workloads))
            self.assertLessEqual(speed, minimum_speed(workloads, hours))


class TeamTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minimum_speed_shared([10], 2, 2), 3)
        self.assertEqual(minimum_speed_handoff([10], 2, 2), 5)
        self.assertEqual(minimum_speed_shared([4, 4, 4], 3, 2), 2)
        self.assertEqual(minimum_speed_handoff([4, 4, 4], 3, 2), 2)
        self.assertEqual(minimum_speed_one_owner([4, 4, 4], 3, 2), 4)
        self.assertEqual(minimum_speed_priority_list([1, 1, 2], 2, 2), 2)
        self.assertEqual(minimum_speed_one_owner([1, 1, 2], 2, 2), 1)

    def test_priority_list_depends_on_the_order(self):
        self.assertEqual(minimum_speed_priority_list([2, 1, 1], 2, 2), 1)

    def test_no_orders_and_too_few_hours(self):
        for function in TEAM_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([], 1, 3), 1)
                self.assertIsNone(function([1] * 5, 2, 2))
                self.assertEqual(function([7] * 4, 2, 2), 7)

    def test_more_dashers_than_orders(self):
        self.assertEqual(minimum_speed_shared([9], 1, 10**9), 1)
        self.assertEqual(minimum_speed_handoff([9], 1, 10**9), 9)
        self.assertEqual(minimum_speed_one_owner([9], 1, 10**9), 9)
        self.assertEqual(minimum_speed_priority_list([9], 1, 10**9), 9)

    def test_one_owner_needs_an_exact_split(self):
        # At speed 1 the total fills both shifts, and longest-first placement fails.
        self.assertEqual(minimum_speed_one_owner([3, 3, 2, 2, 2], 6, 2), 1)
        # Here the total also fills both shifts, but no split into 6 and 6 exists.
        self.assertEqual(minimum_speed_one_owner([5, 5, 2], 6, 2), 2)

    def test_very_large_team_values_stay_exact(self):
        big = 10**18
        for function in TEAM_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([big, big], big, 2), 1)
        self.assertEqual(minimum_speed_shared([big, big], big - 1, 2), 2)

    def test_one_owner_size_limit(self):
        most = [3] * MAX_ONE_OWNER_ORDERS
        self.assertEqual(minimum_speed_one_owner(most, MAX_ONE_OWNER_ORDERS, 1), 3)
        self.assertRaises(ValueError, minimum_speed_one_owner, most + [3], 99, 1)

    def test_one_dasher_matches_the_base_problem(self):
        rng = random.Random(8)
        for _ in range(300):
            workloads = [rng.randint(1, 15) for _ in range(rng.randint(0, 5))]
            hours = rng.randint(1, 20)
            expected = minimum_speed(workloads, hours)
            for function in TEAM_FUNCTIONS:
                self.assertEqual(function(workloads, hours, 1), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(99)
        pairs = (
            (minimum_speed_shared, brute_shared),
            (minimum_speed_handoff, brute_handoff),
            (minimum_speed_one_owner, brute_one_owner),
            (minimum_speed_priority_list, brute_priority_list),
        )
        for _ in range(500):
            workloads = [rng.randint(1, 9) for _ in range(rng.randint(0, 5))]
            hours, dashers = rng.randint(1, 6), rng.randint(1, 3)
            answers = []
            for function, brute in pairs:
                with self.subTest(f=function.__name__, w=workloads, h=hours, d=dashers):
                    answers.append(function(workloads, hours, dashers))
                    self.assertEqual(answers[-1], brute(workloads, hours, dashers))
            if answers[0] is not None:  # Each extra rule can only raise the speed.
                self.assertEqual(answers, sorted(answers))


class DeadlineTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(minimum_speed_with_deadlines([(4, 1), (6, 4)]), 4)
        self.assertEqual(minimum_speed([4, 6], 4), 3)

    def test_edges(self):
        self.assertEqual(minimum_speed_with_deadlines([]), 1)
        self.assertEqual(minimum_speed_with_deadlines([(6, 4), (4, 1)]), 4)
        self.assertIsNone(minimum_speed_with_deadlines([(1, 1), (1, 1)]))
        self.assertEqual(minimum_speed_with_deadlines([(5, 2), (5, 2)]), 5)
        # A deadline that is met exactly is in time, and one hour less is not.
        self.assertEqual(minimum_speed_with_deadlines([(3, 3), (2, 5)]), 1)
        self.assertEqual(minimum_speed_with_deadlines([(3, 3), (2, 4)]), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(800):
            orders = [(rng.randint(1, 9), rng.randint(1, 12)) for _ in range(rng.randint(0, 4))]
            with self.subTest(orders=orders):
                self.assertEqual(minimum_speed_with_deadlines(orders), brute_deadlines(orders))


if __name__ == "__main__":
    unittest.main()
