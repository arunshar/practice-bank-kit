import math
import random
import unittest

from solution import Scheduler, State, Timeline, total_elapsed_time


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def uneven(a, b):
    """Integer travel time that differs by direction."""
    return max(0, b[0] - a[0]) * 2 + max(0, a[0] - b[0]) + abs(a[1] - b[1])


TRIPS = [((0, 2), (0, 5)), ((1, 5), (6, 5)), ((4, 4), (0, 0))]


def three():
    s = Scheduler(manhattan)
    for pickup, dropoff in TRIPS:
        s.submit(pickup, dropoff)
    return s


def states(s, count=3):
    return [s.state(i) for i in range(1, count + 1)]


class Examples(unittest.TestCase):
    def test_base(self):
        self.assertEqual(three().run_all(), 22)
        self.assertEqual(total_elapsed_time(TRIPS, manhattan), 22)

    def test_skip_into_ride(self):
        s = three()
        s.skip_to(3)
        self.assertEqual(states(s), [State.IN_TRANSIT, State.PENDING, State.PENDING])
        self.assertEqual(s.position, (0, 2))
        self.assertEqual(s.timeline(1), Timeline(0, 0, 2, None))
        self.assertEqual(s.timeline(2), Timeline(0, None, None, None))

    def test_cancel_waiting(self):
        s = three()
        s.skip_to(3)
        self.assertTrue(s.cancel(2))
        self.assertEqual(s.run_all(), 18)
        self.assertEqual(s.state(2), State.CANCELLED)
        self.assertEqual(s.timeline(3), Timeline(0, 5, 10, 18))

    def test_cancel_started(self):
        s = three()
        s.skip_to(3)
        self.assertFalse(s.cancel(1))
        self.assertEqual(s.run_all(), 22)
        self.assertFalse(s.cancel(1))

    def test_skip_to_dropoff_time(self):
        s = three()
        s.skip_to(5)
        self.assertEqual(states(s), [State.COMPLETED, State.PENDING, State.PENDING])
        self.assertEqual(s.position, (0, 5))
        self.assertTrue(s.cancel(2))

    def test_idle_then_submit(self):
        s = Scheduler(manhattan)
        s.skip_to(10)
        self.assertEqual(s.submit((0, 1), (0, 2)), 1)
        self.assertEqual(s.run_all(), 12)
        self.assertEqual(s.timeline(1), Timeline(10, 10, 11, 12))


class Edges(unittest.TestCase):
    def test_empty(self):
        s = Scheduler(manhattan)
        self.assertEqual(s.run_all(), 0)
        s.skip_to(7)
        self.assertEqual(s.run_all(), 7)
        self.assertEqual(total_elapsed_time([], manhattan), 0)

    def test_pickup_boundary(self):
        s = three()
        s.skip_to(1)
        self.assertEqual(s.state(1), State.PICKING_UP)
        self.assertEqual(s.position, (0, 0))
        s.skip_to(2)
        self.assertEqual(s.state(1), State.IN_TRANSIT)
        self.assertEqual(s.timeline(1).pickup_done, 2)

    def test_not_started_until_clock_moves(self):
        s = three()
        s.skip_to(0)
        self.assertEqual(s.state(1), State.PENDING)
        self.assertTrue(s.cancel(1))
        self.assertFalse(s.cancel(1))
        s.skip_to(0.5)
        self.assertEqual(s.state(2), State.PICKING_UP)

    def test_zero_length_trips(self):
        s = Scheduler(manhattan)
        s.submit((0, 0), (0, 0))
        s.submit((0, 0), (0, 0))
        s.skip_to(0)
        self.assertEqual(states(s, 2), [State.PENDING] * 2)
        self.assertEqual(s.run_all(), 0)
        self.assertEqual(states(s, 2), [State.COMPLETED] * 2)

    def test_start_position_and_direction(self):
        self.assertEqual(total_elapsed_time([((0, 0), (1, 0))], uneven, (3, 0)), 5)

    def test_floats(self):
        s = Scheduler(math.dist)
        s.submit((3.0, 4.0), (3.0, 4.5))
        self.assertAlmostEqual(s.run_all(), 5.5)

    def test_bad_ids(self):
        s = three()
        for bad in (0, -1, 4, True, 1.0, "1", None):
            for call in (s.cancel, s.state, s.timeline):
                with self.assertRaises(ValueError):
                    call(bad)
        self.assertEqual(states(s), [State.PENDING] * 3)

    def test_bad_points(self):
        s = Scheduler(manhattan)
        for bad in ((1,), (1, 2, 3), [1, 2], (1, math.nan), (True, 0), None):
            with self.assertRaises(ValueError):
                s.submit(bad, (0, 0))
            with self.assertRaises(ValueError):
                s.submit((0, 0), bad)
            with self.assertRaises(ValueError):
                Scheduler(manhattan, bad)
        self.assertEqual(s.submit((0, 0), (1, 1)), 1)

    def test_bad_timestamps(self):
        s = three()
        s.skip_to(4)
        for bad in (3, -1, math.inf, math.nan, "9", True):
            with self.assertRaises(ValueError):
                s.skip_to(bad)
        self.assertEqual(s.now, 4)

    def test_bad_travel_time_keeps_request_pending(self):
        for bad in (-1, math.nan, math.inf, None):
            def travel(a, b, bad=bad):
                return bad if b == (9, 9) else manhattan(a, b)

            s = Scheduler(travel)
            s.submit((0, 1), (0, 2))
            s.submit((0, 3), (9, 9))
            with self.assertRaises(ValueError):
                s.run_all()
            self.assertEqual(s.now, 2)
            self.assertEqual(states(s, 2), [State.COMPLETED, State.PENDING])
            self.assertTrue(s.cancel(2))
            self.assertEqual(s.run_all(), 2)

    def test_travel_time_called_at_start_of_service(self):
        calls = []

        def travel(a, b):
            calls.append((a, b))
            return manhattan(a, b)

        s = Scheduler(travel)
        s.submit((0, 1), (0, 2))
        s.submit((0, 3), (0, 4))
        self.assertEqual(calls, [])
        s.skip_to(1)
        self.assertEqual(len(calls), 2)
        s.run_all()
        self.assertEqual(len(calls), 4)

    def test_many_requests(self):
        n = 50_000
        s = Scheduler(manhattan)
        for _ in range(n):
            s.submit((0, 0), (0, 0))
        for i in range(2, n + 1, 2):
            self.assertTrue(s.cancel(i))
        self.assertEqual(s.run_all(), 0)
        self.assertEqual(s.state(n - 1), State.COMPLETED)


class Adversarial(unittest.TestCase):
    def test_cancel_all_then_submit_again(self):
        s = three()
        for i in (3, 1, 2):
            self.assertTrue(s.cancel(i))
        self.assertEqual(s.run_all(), 0)
        self.assertEqual(s.position, (0, 0))
        self.assertEqual(s.submit((0, 1), (0, 2)), 4)
        self.assertEqual(s.run_all(), 2)

    def test_duplicates_and_negative_and_huge_coordinates(self):
        far = 10**400
        trip = ((-far, 0), (far, 0))
        self.assertEqual(total_elapsed_time([trip, trip], manhattan, (-far, 0)), 6 * far)

    def test_one_skip_over_many_zero_length_trips(self):
        s = Scheduler(manhattan)
        for _ in range(20000):
            s.submit((0, 0), (0, 0))
        s.skip_to(1)
        self.assertEqual(s.state(20000), State.COMPLETED)
        self.assertEqual(s.now, 1)

    def test_repeated_skip_to_same_time_changes_nothing(self):
        s = three()
        s.skip_to(5)
        s.skip_to(5)
        self.assertEqual(states(s), [State.COMPLETED, State.PENDING, State.PENDING])
        self.assertEqual(s.run_all(), 22)


class Ticking:
    """Brute force: move the clock one time unit at a time (integers only)."""

    def __init__(self, travel, start):
        self.travel, self.position = travel, start
        self.now = 0
        self.rows = []
        self.queue = []
        self.current = None

    def submit(self, pickup, dropoff):
        self.rows.append({"p": pickup, "d": dropoff, "state": State.PENDING,
                          "t": [self.now, None, None, None]})
        self.queue.append(len(self.rows))
        return len(self.rows)

    def cancel(self, i):
        if i not in self.queue:
            return False
        self.queue.remove(i)
        self.rows[i - 1]["state"] = State.CANCELLED
        return True

    def settle(self):
        """Finish every leg that has no time left."""
        row = self.rows[self.current - 1]
        if row["state"] is State.PICKING_UP and row["left"][0] == 0:
            row["state"], row["t"][2] = State.IN_TRANSIT, self.now
            self.position = row["p"]
        if row["state"] is State.IN_TRANSIT and row["left"][1] == 0:
            row["state"], row["t"][3] = State.COMPLETED, self.now
            self.position = row["d"]
            self.current = None

    def tick(self):
        """Start whatever can start now, then let one unit pass."""
        while self.current is None and self.queue:
            self.current = self.queue.pop(0)
            row = self.rows[self.current - 1]
            row["state"], row["t"][1] = State.PICKING_UP, self.now
            row["left"] = [self.travel(self.position, row["p"]),
                           self.travel(row["p"], row["d"])]
            self.settle()
        self.now += 1
        if self.current is not None:
            row = self.rows[self.current - 1]
            row["left"][0 if row["state"] is State.PICKING_UP else 1] -= 1
            self.settle()

    def skip_to(self, target):
        while self.now < target:
            self.tick()

    def run_all(self):
        while self.current is not None or self.queue:
            if self.current is None:
                # Zero-length trips must not cost a time unit.
                i = self.queue[0]
                row = self.rows[i - 1]
                if (self.travel(self.position, row["p"]) == 0
                        and self.travel(row["p"], row["d"]) == 0):
                    self.queue.pop(0)
                    row["state"] = State.COMPLETED
                    row["t"][1:] = [self.now] * 3
                    self.position = row["d"]
                    continue
            self.tick()
        return self.now


class Randomized(unittest.TestCase):
    def test_against_ticking_simulation(self):
        rng = random.Random(57)
        for _ in range(1500):
            travel = rng.choice((manhattan, uneven))
            side = rng.choice((1, 3))

            def point():
                return (rng.randint(0, side), rng.randint(0, side))

            start = point()
            fast, slow = Scheduler(travel, start), Ticking(travel, start)
            for _ in range(rng.randint(1, 25)):
                op = rng.choice(("submit", "submit", "cancel", "skip", "skip", "run"))
                if op == "submit":
                    a, b = point(), point()
                    self.assertEqual(fast.submit(a, b), slow.submit(a, b))
                elif op == "cancel" and slow.rows:
                    i = rng.randint(1, len(slow.rows))
                    self.assertEqual(fast.cancel(i), slow.cancel(i))
                elif op == "skip":
                    target = slow.now + rng.choice((0, 1, 2, 5, 30))
                    fast.skip_to(target)
                    slow.skip_to(target)
                elif op == "run":
                    self.assertEqual(fast.run_all(), slow.run_all())
                self.assertEqual(fast.now, slow.now)
                self.assertEqual(fast.position, slow.position)
                for i, row in enumerate(slow.rows, 1):
                    self.assertEqual(fast.state(i), row["state"])
                    self.assertEqual(fast.timeline(i), Timeline(*row["t"]))


if __name__ == "__main__":
    unittest.main()
