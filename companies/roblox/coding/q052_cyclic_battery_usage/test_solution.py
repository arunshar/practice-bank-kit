import random
import unittest

from solution import drain_count_and_finish_time, finish_time, full_drains


def minute_by_minute(t, capacity, recharge):
    """Brute force that advances real time one minute at a time."""
    ready = [0] * len(capacity)
    drained = []
    wall = used = index = 0
    charge = None  # minutes left in the inserted battery, None when the slot is empty
    while used < t:
        i = index % len(capacity)
        if charge is None:
            if ready[i] > wall:
                wall += 1
                continue
            charge = capacity[i]
        wall += 1
        used += 1
        charge -= 1
        if charge == 0:
            drained.append(i)
            ready[i] = wall + recharge[i]
            charge = None
            index += 1
    return drained, wall


# (t, capacity, recharge, emptied indices, finish time)
EXAMPLES = [
    (10, [3, 4, 2], [5, 6, 8], [0, 1, 2], 10),
    (10, [5], [5], [0, 0], 15),
    (4, [5], [10], [], 4),
    (6, [1, 1], [0, 5], [0, 1, 0, 1, 0, 1], 14),
    (7, [3], [0], [0, 0], 7),
]

BAD_INPUTS = [
    (0, [1], [0]),
    (-3, [1], [0]),
    (5, [], []),
    (5, [1, 2], [0]),
    (5, [1], [0, 0]),
    (5, [0], [1]),
    (5, [2, -1], [0, 0]),
    (5, [1], [-1]),
    (5, [1, 1], [0, -2]),
]


class BatteryTests(unittest.TestCase):
    def check_all(self, t, capacity, recharge, drained, end):
        self.assertEqual(full_drains(t, capacity, recharge), drained)
        self.assertEqual(finish_time(t, capacity, recharge), end)
        self.assertEqual(
            drain_count_and_finish_time(t, capacity, recharge), (len(drained), end)
        )

    def test_examples(self):
        for case in EXAMPLES:
            with self.subTest(case=case):
                self.check_all(*case)

    def test_ready_exactly_on_turn_has_no_wait(self):
        # Battery 0 empties at 2 and is ready at 5, exactly when battery 1 empties.
        self.check_all(7, [2, 3], [3, 100], [0, 1, 0], 7)

    def test_one_minute_short_of_ready_waits(self):
        self.check_all(7, [2, 3], [4, 100], [0, 1, 0], 8)

    def test_empties_exactly_at_target(self):
        self.check_all(5, [5], [9], [0], 5)
        self.check_all(1, [1], [0], [0], 1)

    def test_one_minute_short_of_empty(self):
        self.check_all(4, [2, 3], [0, 0], [0], 4)

    def test_no_wait_after_the_target(self):
        self.check_all(10, [5], [10000], [0, 0], 10010)
        self.check_all(5, [5], [10000], [0], 5)

    def test_largest_stated_limits(self):
        self.check_all(10**4, [1], [10**4], [0] * 10**4, 10**4 + (10**4 - 1) * 10**4)
        self.check_all(10**4, [10**4] * 1000, [10**4] * 1000, [0], 10**4)

    def test_inputs_are_not_changed(self):
        capacity, recharge = [3, 4], [1, 2]
        full_drains(20, capacity, recharge)
        drain_count_and_finish_time(20, capacity, recharge)
        self.assertEqual((capacity, recharge), ([3, 4], [1, 2]))

    def test_invalid_input(self):
        for function in (full_drains, finish_time, drain_count_and_finish_time):
            for case in BAD_INPUTS:
                with self.subTest(function=function.__name__, case=case):
                    with self.assertRaises(ValueError):
                        function(*case)

    def test_very_large_target(self):
        t = 10**15
        self.assertEqual(drain_count_and_finish_time(t, [5], [5]), (t // 5, 2 * t - 5))
        # One minute more is a partial use after one more wait.
        self.assertEqual(
            drain_count_and_finish_time(t + 1, [5], [5]), (t // 5, 2 * t + 1)
        )
        # No recharge time means the phone is never off.
        self.assertEqual(
            drain_count_and_finish_time(t, [2, 3], [0, 0]), (2 * (t // 5), t)
        )

    def test_long_settling_before_rounds_repeat(self):
        # Batteries 0 and 1 differ by one minute, so the waits keep changing for
        # about 10,000 rounds. Assuming the final pace too early is wrong.
        capacity, recharge = [1, 1], [9999, 10000]
        for t in (19_999, 20_000, 20_001, 20_002, 60_001, 60_002):
            with self.subTest(t=t):
                drained = full_drains(t, capacity, recharge)
                self.assertEqual(
                    drain_count_and_finish_time(t, capacity, recharge),
                    (len(drained), finish_time(t, capacity, recharge)),
                )
        # Battery 1 sets the pace after settling: one round every 10,001 minutes.
        half = 10**12
        self.assertEqual(
            drain_count_and_finish_time(2 * half, capacity, recharge),
            (2 * half, (half - 1) * 10001 + 2),
        )

    def test_target_on_a_round_boundary_with_large_t(self):
        # The last use empties battery 1, so no wait follows it.
        rounds = 10**12
        self.assertEqual(
            drain_count_and_finish_time(5 * rounds, [2, 3], [10, 1]),
            (2 * rounds, (rounds - 1) * 12 + 5),
        )
        self.assertEqual(
            drain_count_and_finish_time(5 * rounds + 1, [2, 3], [10, 1]),
            (2 * rounds, rounds * 12 + 1),
        )

    def test_random_against_brute_force(self):
        rng = random.Random(52)
        for _ in range(2500):
            n = rng.randint(1, 5)
            capacity = [rng.randint(1, 6) for _ in range(n)]
            recharge = [rng.randint(0, 25) for _ in range(n)]
            t = rng.randint(1, 150)
            drained, end = minute_by_minute(t, capacity, recharge)
            with self.subTest(t=t, capacity=capacity, recharge=recharge):
                self.check_all(t, capacity, recharge, drained, end)


if __name__ == "__main__":
    unittest.main()
