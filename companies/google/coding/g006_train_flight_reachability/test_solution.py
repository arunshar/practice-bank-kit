import random
import time
import unittest
from typing import List, Optional, Sequence, Tuple

from solution import (
    can_reach,
    can_reach_strict,
    earliest_arrival,
    earliest_itinerary,
    min_total_wait,
    solve_json,
)

Train = Tuple[str, str, int, int]

EXAMPLE: List[Train] = [("A", "Y", 1, 20), ("A", "Y", 2, 5), ("Y", "B", 6, 9)]


def brute(
    trains: Sequence[Train], source: str, dest: str, start: int, c: int
) -> Tuple[bool, Optional[int], Optional[int]]:
    """Enumerate every itinerary (each train at most once) by DFS.

    Returns (reachable, earliest arrival, minimum total wait).
    """
    if source == dest:
        return True, start, 0
    best_arr: List[Optional[int]] = [None]
    best_wait: List[Optional[int]] = [None]

    def dfs(station: str, t: int, used: int, wait: int, first: bool) -> None:
        for i, (u, v, dep, arr) in enumerate(trains):
            if used >> i & 1 or u != station:
                continue
            if first:
                if dep < start:
                    continue
                w = wait
            else:
                if dep < t + c:
                    continue
                w = wait + dep - t
            if v == dest:
                if best_arr[0] is None or arr < best_arr[0]:
                    best_arr[0] = arr
                if best_wait[0] is None or w < best_wait[0]:
                    best_wait[0] = w
            dfs(v, arr, used | (1 << i), w, False)

    dfs(source, start, 0, 0, True)
    return best_arr[0] is not None, best_arr[0], best_wait[0]


def check_itinerary(tc: unittest.TestCase, trains, path, source, dest, start, c):
    station, t = source, None
    for i in path:
        u, v, dep, arr = trains[i]
        tc.assertEqual(u, station)
        if t is None:
            tc.assertGreaterEqual(dep, start)
        else:
            tc.assertGreaterEqual(dep, t + c)
        station, t = v, arr
    tc.assertEqual(station, dest)
    return t


class TestExamples(unittest.TestCase):
    def test_record_example(self):
        self.assertTrue(can_reach(EXAMPLE, "A", "B"))
        self.assertEqual(earliest_arrival(EXAMPLE, "A", "B"), 9)
        self.assertEqual(earliest_itinerary(EXAMPLE, "A", "B"), [1, 2])

    def test_practice_json(self):
        text = (
            '{"trains": [["A","Y",1,20],["A","Y",2,5],["Y","B",6,9]],'
            ' "source": "A", "destination": "B", "start_time": 0}'
        )
        self.assertEqual(solve_json(text), "true")

    def test_json_default_start_and_false(self):
        text = '{"trains": [["A","Y",1,20],["Y","B",6,9]], "source": "A", "destination": "B"}'
        self.assertEqual(solve_json(text), "false")

    def test_station_level_trap(self):
        # Plain graph reachability says A reaches B, but the timing forbids it.
        trains = [("A", "Y", 1, 20), ("Y", "B", 6, 9)]
        self.assertFalse(can_reach(trains, "A", "B"))

    def test_example_min_wait(self):
        self.assertEqual(min_total_wait(EXAMPLE, "A", "B"), 1)


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        self.assertFalse(can_reach([], "A", "B"))
        self.assertIsNone(earliest_arrival([], "A", "B"))
        self.assertIsNone(min_total_wait([], "A", "B"))
        self.assertIsNone(earliest_itinerary([], "A", "B"))

    def test_source_equals_destination(self):
        self.assertTrue(can_reach([], "A", "A"))
        self.assertEqual(earliest_arrival([], "A", "A", start_time=7), 7)
        self.assertEqual(earliest_itinerary(EXAMPLE, "A", "A"), [])
        self.assertEqual(min_total_wait(EXAMPLE, "A", "A"), 0)

    def test_single_train(self):
        self.assertTrue(can_reach([("A", "B", 3, 4)], "A", "B"))
        self.assertFalse(can_reach([("A", "B", 3, 4)], "B", "A"))
        self.assertFalse(can_reach([("A", "B", 3, 4)], "A", "B", start_time=4))
        self.assertTrue(can_reach([("A", "B", 3, 4)], "A", "B", start_time=3))

    def test_equal_time_transfer(self):
        trains = [("A", "Y", 0, 5), ("Y", "B", 5, 9)]
        self.assertTrue(can_reach(trains, "A", "B"))
        self.assertFalse(can_reach_strict(trains, "A", "B"))
        self.assertTrue(can_reach_strict([("A", "Y", 0, 5), ("Y", "B", 6, 9)], "A", "B"))
        self.assertEqual(min_total_wait(trains, "A", "B"), 0)

    def test_zero_duration_chain_unsorted(self):
        trains = [("C", "D", 5, 5), ("B", "C", 5, 5), ("A", "B", 5, 5)]
        self.assertEqual(earliest_arrival(trains, "A", "D"), 5)
        self.assertFalse(can_reach_strict(trains, "A", "D"))

    def test_transfer_buffer(self):
        trains = [("A", "Y", 0, 5), ("Y", "B", 7, 9)]
        self.assertTrue(can_reach(trains, "A", "B", min_transfer=2))
        self.assertFalse(can_reach(trains, "A", "B", min_transfer=3))
        self.assertEqual(min_total_wait(trains, "A", "B", min_transfer=2), 2)

    def test_duplicates_and_cycle(self):
        trains = [("A", "B", 1, 2), ("A", "B", 1, 2), ("B", "A", 2, 3), ("A", "C", 3, 4)]
        self.assertEqual(earliest_arrival(trains, "A", "C"), 4)
        self.assertEqual(min_total_wait(trains, "A", "C"), 0)

    def test_earliest_vs_min_wait_differ(self):
        # Fast path waits long. Slow path has no waiting.
        trains = [("A", "Y", 0, 1), ("Y", "B", 10, 11), ("A", "Z", 0, 15), ("Z", "B", 15, 20)]
        self.assertEqual(earliest_arrival(trains, "A", "B"), 11)
        self.assertEqual(min_total_wait(trains, "A", "B"), 0)

    def test_large_times(self):
        big = 10**9
        trains = [("A", "Y", big - 5, big - 3), ("Y", "B", big, big)]
        self.assertEqual(earliest_arrival(trains, "A", "B", start_time=big - 5), big)
        self.assertEqual(min_total_wait(trains, "A", "B", start_time=0), 3)

    def test_invalid_train(self):
        with self.assertRaises(ValueError):
            can_reach([("A", "B", 5, 4)], "A", "B")


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(6006)
        stations = ["A", "B", "C", "D"]
        for _ in range(400):
            n = rng.randint(0, 7)
            trains = []
            for _ in range(n):
                dep = rng.randint(0, 8)
                trains.append((rng.choice(stations), rng.choice(stations), dep, dep + rng.randint(0, 3)))
            src, dst = rng.choice(stations), rng.choice(stations)
            start = rng.randint(0, 4)
            c = rng.choice([0, 0, 1, 2])
            ok, arr, wait = brute(trains, src, dst, start, c)
            self.assertEqual(can_reach(trains, src, dst, start, c), ok)
            self.assertEqual(earliest_arrival(trains, src, dst, start, c), arr)
            self.assertEqual(min_total_wait(trains, src, dst, start, c), wait)
            path = earliest_itinerary(trains, src, dst, start, c)
            if ok:
                end = check_itinerary(self, trains, path, src, dst, start, c)
                if path:
                    self.assertEqual(end, arr)
            else:
                self.assertIsNone(path)


class TestScale(unittest.TestCase):
    def test_long_chain(self):
        n = 50000
        trains = [(f"S{i}", f"S{i + 1}", 2 * i, 2 * i + 1) for i in range(n)]
        random.Random(1).shuffle(trains)
        t0 = time.time()
        self.assertEqual(earliest_arrival(trains, "S0", f"S{n}"), 2 * n - 1)
        self.assertEqual(min_total_wait(trains, "S0", f"S{n}"), n - 1)
        self.assertLess(time.time() - t0, 5.0)


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review: boundaries, ties and the 200000 limit."""

    def test_strict_rule_still_boards_at_start_time(self):
        trains = [("A", "B", 3, 4), ("B", "C", 4, 6)]
        self.assertTrue(can_reach_strict(trains[:1], "A", "B", start_time=3))
        self.assertFalse(can_reach_strict(trains, "A", "C", start_time=3))
        self.assertTrue(can_reach(trains, "A", "C", start_time=3))
        self.assertFalse(can_reach(trains, "A", "B", start_time=4))

    def test_zero_duration_scrambled_min_wait(self):
        trains = [("C", "D", 5, 5), ("B", "C", 5, 5), ("A", "B", 5, 5)]
        self.assertEqual(earliest_arrival(trains, "A", "D"), 5)
        self.assertEqual(min_total_wait(trains, "A", "D"), 0)
        self.assertEqual(earliest_itinerary(trains, "A", "D"), [2, 1, 0])

    def test_unknown_stations_json(self):
        self.assertEqual(solve_json('{"trains": [], "source": "Q", "destination": "Q"}'), "true")
        self.assertEqual(solve_json('{"trains": [], "source": "Q", "destination": "R"}'), "false")

    def test_max_size_input(self):
        n = 200_000
        trains = [(f"S{i}", f"S{i + 1}", 2 * i, 2 * i + 1) for i in range(n)]
        trains.reverse()  # unsorted schedule
        self.assertEqual(earliest_arrival(trains, "S0", f"S{n}"), 2 * n - 1)
        self.assertEqual(min_total_wait(trains, "S0", f"S{n}"), n - 1)


if __name__ == "__main__":
    unittest.main()
