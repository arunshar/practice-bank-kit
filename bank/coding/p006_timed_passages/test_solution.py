import random
import unittest

from solution import earliest_arrival

NETWORK = [
    (0, 1, 4, [(0, 3), (10, 20)]),
    (1, 2, 2, [(5, 15), (14, 16)]),
    (0, 2, 30, [(0, 100)]),
]


def oracle(n, passages, source, target, start):
    """Simulate every minute and track the set of camps a sled can occupy."""
    if source == target:
        return start
    horizon = max([start] + [c for p in passages for _, c in p[3]])
    present = [set() for _ in range(horizon + 1)]
    present[start].add(source)
    for minute in range(start, horizon + 1):
        if minute > start:
            present[minute] |= present[minute - 1]
        changed = True
        while changed:  # Repeat for crossings that take zero minutes.
            changed = False
            for u, v, duration, windows in passages:
                if u not in present[minute]:
                    continue
                end = minute + duration
                if any(o <= minute and end <= c for o, c in windows):
                    if v not in present[end]:
                        present[end].add(v)
                        changed = True
        if target in present[minute]:
            return minute
    return None


class EarliestArrivalTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(earliest_arrival(3, NETWORK, 0, 2, 0), 16)
        self.assertEqual(earliest_arrival(3, NETWORK, 0, 2, 17), 47)
        self.assertIsNone(earliest_arrival(3, NETWORK, 0, 2, 80))

    def test_source_is_target(self):
        self.assertEqual(earliest_arrival(1, [], 0, 0, 7), 7)

    def test_no_windows(self):
        self.assertIsNone(earliest_arrival(2, [(0, 1, 1, [])], 0, 1, 0))

    def test_passages_are_one_way(self):
        self.assertIsNone(earliest_arrival(2, [(1, 0, 1, [(0, 9)])], 0, 1, 0))

    def test_exact_fit_and_one_minute_late(self):
        passages = [(0, 1, 5, [(10, 15)])]
        self.assertEqual(earliest_arrival(2, passages, 0, 1, 10), 15)
        self.assertIsNone(earliest_arrival(2, passages, 0, 1, 11))

    def test_touching_windows_do_not_join(self):
        passages = [(0, 1, 6, [(0, 5), (5, 10), (20, 30)])]
        self.assertEqual(earliest_arrival(2, passages, 0, 1, 0), 26)

    def test_long_window_hides_a_short_one(self):
        # The later short window must not hide the long window around it.
        passages = [(0, 1, 2, [(50, 52), (0, 100)])]
        self.assertEqual(earliest_arrival(2, passages, 0, 1, 60), 62)

    def test_zero_duration(self):
        passages = [(0, 1, 0, [(4, 4)]), (1, 2, 0, [(4, 4)])]
        self.assertEqual(earliest_arrival(3, passages, 0, 2, 1), 4)
        self.assertIsNone(earliest_arrival(3, passages, 0, 2, 5))

    def test_parallel_passages_and_loop(self):
        passages = [
            (0, 0, 1, [(0, 50)]),
            (0, 1, 1, [(30, 40)]),
            (0, 1, 9, [(0, 40)]),
        ]
        self.assertEqual(earliest_arrival(2, passages, 0, 1, 0), 9)
        self.assertEqual(earliest_arrival(2, passages, 0, 1, 29), 31)

    def test_random_against_minute_simulation(self):
        rng = random.Random(6006)
        reached = 0
        for _ in range(500):
            n = rng.randint(1, 5)
            passages = []
            for _ in range(rng.randint(0, 9)):
                windows = []
                for _ in range(rng.randint(0, 4)):
                    opened = rng.randint(0, 25)
                    windows.append((opened, opened + rng.randint(0, 9)))
                passages.append(
                    (rng.randrange(n), rng.randrange(n), rng.randint(0, 6), windows)
                )
            args = (n, passages, rng.randrange(n), rng.randrange(n), rng.randint(0, 12))
            expected = oracle(*args)
            reached += expected is not None
            self.assertEqual(earliest_arrival(*args), expected, args)
        self.assertGreater(reached, 100)
        self.assertLess(reached, 400)

    def test_long_chain(self):
        n = 5000
        passages = [
            (i, i + 1, 1, [(10 * k, 10 * k + 1) for k in range(i, i + 5)])
            for i in range(n - 1)
        ]
        # The sled departs camp i at minute 10 * i.
        self.assertEqual(
            earliest_arrival(n, passages, 0, n - 1, 0), 10 * (n - 2) + 1
        )


if __name__ == "__main__":
    unittest.main()
