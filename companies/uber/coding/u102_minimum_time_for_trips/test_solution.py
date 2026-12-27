import heapq
import random
import unittest

from solution import (
    minimum_time,
    minimum_time_with_ready_times,
    minimum_time_with_rest,
)


def brute(time, total, ready=None, rest=0):
    """Replay every trip finish in time order and return the total-th one."""
    ready = ready or [0] * len(time)
    queue = [(start + d, d) for d, start in zip(time, ready)]
    heapq.heapify(queue)
    finish = 0
    for _ in range(total):
        finish, d = heapq.heappop(queue)
        heapq.heappush(queue, (finish + rest + d, d))
    return finish


def finished(time, at_time):
    """Count the trips of the whole fleet that are finished by `at_time`."""
    return sum(at_time // d for d in time)


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minimum_time([1, 2, 3], 5), 3)
        self.assertEqual(minimum_time([2], 1), 2)
        self.assertEqual(minimum_time([5, 10, 10], 9), 25)

    def test_follow_up_examples(self):
        self.assertEqual(minimum_time_with_ready_times([2, 3], [0, 4], 4), 7)
        self.assertEqual(minimum_time_with_rest([2, 3], 1, 4), 7)


class EdgeTests(unittest.TestCase):
    def test_single_bus(self):
        self.assertEqual(minimum_time([7], 3), 21)

    def test_smallest_answer(self):
        self.assertEqual(minimum_time([1], 1), 1)
        self.assertEqual(minimum_time([1, 1, 1], 3), 1)

    def test_shared_finish_overshoots(self):
        self.assertEqual(minimum_time([4, 4, 4], 4), 8)

    def test_large_values(self):
        self.assertEqual(minimum_time([10**7], 10**7), 10**14)
        self.assertEqual(minimum_time([10**7] * 1000, 10**7), 10**11)

    def test_late_bus_counts_nothing_before_ready(self):
        self.assertEqual(minimum_time_with_ready_times([1, 1], [0, 100], 5), 5)

    def test_all_buses_late(self):
        self.assertEqual(minimum_time_with_ready_times([3], [10], 2), 16)

    def test_no_rest_after_last_trip(self):
        self.assertEqual(minimum_time_with_rest([5], 100, 1), 5)
        self.assertEqual(minimum_time_with_rest([5], 100, 3), 215)

    def test_fastest_buses_listed_last(self):
        self.assertEqual(minimum_time([10**7, 1, 1], 10**7), 5 * 10**6)

    def test_fastest_bus_starts_very_late(self):
        self.assertEqual(
            minimum_time_with_ready_times([1, 100], [10**12, 0], 3), 300
        )

    def test_answer_sits_on_the_upper_end(self):
        k, rest = 10**7, 10**9
        end = 3 * k + rest * (k - 1)
        self.assertEqual(minimum_time_with_rest([3], rest, k), end)
        self.assertEqual(minimum_time_with_ready_times([3], [5], k), 3 * k + 5)

    def test_input_is_not_changed(self):
        time = [3, 1, 2]
        minimum_time(time, 4)
        self.assertEqual(time, [3, 1, 2])


class InvalidInputTests(unittest.TestCase):
    def test_bad_fleet_or_count(self):
        for time, total in (
            ([], 1), ([0], 1), ([-1], 1), ([1.5], 1), ([True], 1),
            ([1], 0), ([1], -2), ([1], 2.0), ([1], True),
        ):
            with self.subTest(time=time, total=total):
                with self.assertRaises(ValueError):
                    minimum_time(time, total)
                with self.assertRaises(ValueError):
                    minimum_time_with_rest(time, 0, total)
                with self.assertRaises(ValueError):
                    minimum_time_with_ready_times(time, [0] * len(time), total)

    def test_bad_extras(self):
        with self.assertRaises(ValueError):
            minimum_time_with_rest([1], -1, 1)
        with self.assertRaises(ValueError):
            minimum_time_with_ready_times([1], [-1], 1)
        with self.assertRaises(ValueError):
            minimum_time_with_ready_times([1, 2], [0], 1)
        with self.assertRaises(ValueError):
            minimum_time_with_ready_times([1], [0, 0], 1)


class RandomTests(unittest.TestCase):
    def test_against_replay(self):
        rng = random.Random(102)
        for _ in range(1500):
            time = [rng.randint(1, 9) for _ in range(rng.randint(1, 6))]
            ready = [rng.randint(0, 12) for _ in time]
            rest = rng.randint(0, 5)
            total = rng.randint(1, 30)
            with self.subTest(time=time, ready=ready, rest=rest, total=total):
                expected = brute(time, total)
                self.assertGreaterEqual(finished(time, expected), total)
                self.assertLess(finished(time, expected - 1), total)
                self.assertEqual(minimum_time(time, total), expected)
                self.assertEqual(
                    minimum_time_with_ready_times(time, ready, total),
                    brute(time, total, ready=ready),
                )
                self.assertEqual(
                    minimum_time_with_rest(time, rest, total),
                    brute(time, total, rest=rest),
                )


if __name__ == "__main__":
    unittest.main()
