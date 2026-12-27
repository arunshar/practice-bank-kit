"""Exhaustive ride sequences for small train timetables."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def oracle_earliest(trains, source, dest, start, transfer):
    if source == dest:
        return start
    best = None
    n = len(trains)

    def walk(station, time, used):
        nonlocal best
        if best is not None and time >= best and station != dest:
            return
        if station == dest:
            best = time if best is None else min(best, time)
            return
        ready = start if station == source else time + transfer
        for i, (u, v, dep, arr) in enumerate(trains):
            if used & (1 << i) or u != station or dep < ready:
                continue
            walk(v, arr, used | (1 << i))

    walk(source, start, 0)
    return best


class TrainsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        stations = ["A", "B", "C", "D"]
        while checked < 500:
            n = rng.randint(0, 6)
            trains = []
            for _ in range(n):
                u, v = rng.choice(stations), rng.choice(stations)
                dep = rng.randint(0, 8)
                trains.append((u, v, dep, dep + rng.randint(0, 4)))
            source = rng.choice(stations)
            dest = rng.choice(stations)
            start = rng.randint(0, 4)
            transfer = rng.choice((0, 1))
            got = solution.earliest_arrival(trains, source, dest, start, transfer)
            want = oracle_earliest(trains, source, dest, start, transfer)
            if got != want:
                self.fail(f"earliest seed {SEED} {(trains, source, dest, start, transfer)} got {got} want {want}")
            reach = solution.can_reach(trains, source, dest, start, transfer)
            if reach != (want is not None):
                self.fail(f"can_reach seed {SEED} {(trains, source, dest)}")
            checked += 2


if __name__ == "__main__":
    unittest.main()
