"""Tests for the ride-hailing classes. Standard library only."""

import random
import sys
import threading
import unittest

from solution import (
    BestRatedDriver,
    DistanceFare,
    DriverMap,
    DriverStatus,
    DriverView,
    MatchingPolicy,
    NearestDriver,
    Point,
    RideError,
    RideService,
    SurgeFare,
    TripEventQueue,
    TripStatus,
)

S = TripStatus
ENDED = (S.COMPLETED, S.CANCELLED, S.NO_DRIVER)


class Clock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


def build(drivers, riders=("R1", "R2"), **options):
    """drivers is a list of (id, x, y) or (id, x, y, rating). All go online."""
    options.setdefault("clock", Clock())
    service = RideService(DistanceFare(200, 100), **options)
    for rider in riders:
        service.add_rider(rider)
    for driver_id, x, y, *rating in drivers:
        service.add_driver(driver_id, *rating)
        service.go_online(driver_id, Point(x, y))
    return service


def grid_gap(a, b):
    return abs(a.x - b.x) + abs(a.y - b.y)


def run_threads(jobs):
    """Run the callables together, and return their errors. Fail on a deadlock."""
    errors = []

    def guard(job):
        try:
            job()
        except Exception as error:  # reported to the main thread
            errors.append(error)

    threads = [threading.Thread(target=guard, args=(job,), daemon=True) for job in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(8)
    if any(thread.is_alive() for thread in threads):
        raise AssertionError("deadlock")
    return errors


class Examples(unittest.TestCase):
    def test_example_1_full_trip(self):
        s = build([("D1", 300, 0), ("D2", 100, 0)])
        t = s.request_ride("R1", Point(0, 0), Point(3000, 0))
        self.assertEqual((t.trip_id, t.status, t.driver_id, t.fare_cents), ("T1", S.OFFERED, "D2", 500))
        self.assertEqual(s.driver_status("D2"), DriverStatus.RESERVED)
        self.assertEqual(s.accept("T1", "D2").status, S.ACCEPTED)
        self.assertEqual(s.driver_status("D2"), DriverStatus.ON_TRIP)
        t2 = s.request_ride("R2", Point(0, 0), Point(0, 1000))
        self.assertEqual((t2.trip_id, t2.driver_id), ("T2", "D1"))
        self.assertEqual(s.start("T1", "D2").status, S.IN_PROGRESS)
        self.assertEqual(s.complete("T1", "D2").status, S.COMPLETED)
        self.assertEqual(s.driver_status("D2"), DriverStatus.AVAILABLE)

    def test_example_2_decline_and_nobody_left(self):
        s = build([("D1", 100, 0), ("D2", 200, 0)])
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(1000, 0)).driver_id, "D1")
        self.assertEqual(s.decline("T1", "D1").driver_id, "D2")
        t = s.decline("T1", "D2")
        self.assertEqual((t.status, t.driver_id), (S.NO_DRIVER, None))
        for d in ("D1", "D2"):
            self.assertEqual(s.driver_status(d), DriverStatus.AVAILABLE)
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(1, 0)).driver_id, "D1")

    def test_example_3_publish_failures(self):
        q = TripEventQueue(max_attempts=2, retry_seconds=10)
        for trip, status in (("T1", S.REQUESTED), ("T1", S.OFFERED), ("T2", S.REQUESTED)):
            q.add(trip, status, None)
        got, broken = [], {"T1"}

        def publish(event):
            if event.trip_id in broken:
                raise ConnectionError("broker down")
            got.append(event.event_id)

        self.assertEqual(q.deliver_due(publish, 0), 1)
        self.assertEqual(got, ["E3"])
        self.assertEqual(q.deliver_due(publish, 9), 0)
        self.assertEqual(q.dead_letters(), [])
        self.assertEqual(q.deliver_due(publish, 10), 0)
        self.assertEqual([e.event_id for e in q.dead_letters()], ["E1"])
        broken.clear()
        self.assertEqual(q.deliver_due(publish, 1000), 0)
        q.replay("E1")
        self.assertEqual(q.deliver_due(publish, 1000), 2)
        self.assertEqual(got, ["E3", "E1", "E2"])
        self.assertEqual(q.pending(), 0)


class TripRules(unittest.TestCase):
    def test_tie_goes_to_smaller_id(self):
        s = build([("D2", 0, 100), ("D1", 100, 0)])
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(0, 0)).driver_id, "D1")

    def test_radius_is_inclusive(self):
        s = build([("D1", 600, 0)], search_radius_m=600)
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(0, 0)).status, S.OFFERED)
        s = build([("D1", 601, 0)], search_radius_m=600)
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(0, 0)).status, S.NO_DRIVER)

    def test_one_active_trip_per_rider(self):
        s = build([("D1", 0, 0), ("D2", 0, 0)])
        s.request_ride("R1", Point(0, 0), Point(9, 0))
        with self.assertRaises(RideError):
            s.request_ride("R1", Point(0, 0), Point(9, 0))
        self.assertEqual(s.driver_status("D2"), DriverStatus.AVAILABLE)

    def test_wrong_stage_or_wrong_person(self):
        s = build([("D1", 0, 0), ("D2", 50, 0)])
        s.request_ride("R1", Point(0, 0), Point(9, 0))
        for call in (
            lambda: s.accept("T1", "D2"),
            lambda: s.decline("T1", "D2"),
            lambda: s.start("T1", "D1"),
            lambda: s.complete("T1", "D1"),
            lambda: s.cancel("T1", "R2"),
        ):
            with self.assertRaises(RideError):
                call()
        self.assertEqual(s.trip("T1").status, S.OFFERED)
        s.accept("T1", "D1")
        for call in (lambda: s.accept("T1", "D1"), lambda: s.decline("T1", "D1")):
            with self.assertRaises(RideError):
                call()
        s.start("T1", "D1")
        with self.assertRaises(RideError):
            s.cancel("T1", "R1")
        self.assertEqual(s.driver_status("D1"), DriverStatus.ON_TRIP)
        s.complete("T1", "D1")
        with self.assertRaises(RideError):
            s.cancel("T1", "R1")

    def test_cancel_frees_both(self):
        for accepted in (False, True):
            s = build([("D1", 70, 0)])
            s.request_ride("R1", Point(0, 0), Point(9000, 0))
            if accepted:
                s.accept("T1", "D1")
            self.assertEqual(s.cancel("T1", "R1").status, S.CANCELLED)
            self.assertEqual(s.request_ride("R1", Point(0, 0), Point(9, 0)).driver_id, "D1")

    def test_driver_moves_to_dropoff_and_during_trip(self):
        s = build([("D1", 0, 0)], search_radius_m=100)
        s.request_ride("R1", Point(0, 0), Point(5000, 0))
        s.accept("T1", "D1")
        s.update_location("D1", Point(2500, 0))
        self.assertEqual(s.request_ride("R2", Point(2500, 0), Point(0, 0)).status, S.NO_DRIVER)
        s.start("T1", "D1")
        s.complete("T1", "D1")
        self.assertEqual(s.request_ride("R2", Point(5100, 0), Point(0, 0)).driver_id, "D1")

    def test_driver_online_rules(self):
        s = build([("D1", 0, 0)])
        with self.assertRaises(RideError):
            s.go_online("D1", Point(0, 0))
        s.request_ride("R1", Point(0, 0), Point(9, 0))
        with self.assertRaises(RideError):
            s.go_offline("D1")
        s.cancel("T1", "R1")
        s.go_offline("D1")
        with self.assertRaises(RideError):
            s.update_location("D1", Point(1, 1))
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(9, 0)).status, S.NO_DRIVER)

    def test_offer_expiry(self):
        clock = Clock()
        s = build([("D1", 0, 0), ("D2", 9, 0)], clock=clock, offer_seconds=15)
        s.request_ride("R1", Point(0, 0), Point(9, 0))
        clock.now = 14
        self.assertEqual(s.expire_offers(), 0)
        clock.now = 15
        with self.assertRaises(RideError):
            s.accept("T1", "D1")
        self.assertEqual(s.expire_offers(), 1)
        self.assertEqual((s.trip("T1").driver_id, s.trip("T1").offered_at), ("D2", 15))
        clock.now = 29
        s.accept("T1", "D2")
        clock.now = 99
        self.assertEqual(s.expire_offers(), 0)

    def test_policies(self):
        s = build([("D1", 0, 0, 4.0), ("D2", 80, 0, 4.9), ("D3", 90, 0, 5.0)],
                  matching=BestRatedDriver(), candidate_limit=2)
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(9, 0)).driver_id, "D2")
        views = [DriverView("b", Point(5, 0), 4), DriverView("a", Point(-5, 0), 4),
                 DriverView("c", Point(1, 0), 3)]
        self.assertEqual([v.driver_id for v in NearestDriver().order(Point(0, 0), views)], ["c", "a", "b"])
        self.assertEqual([v.driver_id for v in BestRatedDriver().order(Point(0, 0), views)], ["a", "b", "c"])

    def test_failing_policy_frees_the_rider(self):
        class Broken(MatchingPolicy):
            def order(self, pickup, candidates):
                raise RuntimeError("bug")

        s = build([("D1", 0, 0)], matching=Broken())
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                s.request_ride("R1", Point(0, 0), Point(9, 0))
        self.assertEqual(s.driver_status("D1"), DriverStatus.AVAILABLE)

    def test_lazy_or_useless_policy_frees_the_rider(self):
        class Lazy(MatchingPolicy):
            def order(self, pickup, candidates):
                yield from ()
                raise RuntimeError("late bug")

        class Nothing(MatchingPolicy):
            def order(self, pickup, candidates):
                return None

        for policy, error in ((Lazy(), RuntimeError), (Nothing(), TypeError)):
            s = build([("D1", 0, 0)], matching=policy)
            for _ in range(2):  # the second call shows that the rider is free
                with self.assertRaises(error):
                    s.request_ride("R1", Point(0, 0), Point(9, 0))
            self.assertEqual(s.trip("T2").status, S.NO_DRIVER)

    def test_policy_cannot_bring_in_other_drivers(self):
        class Outsider(MatchingPolicy):
            def order(self, pickup, candidates):
                return [DriverView("D9", pickup, 5), DriverView("D2", pickup, 5), *candidates]

        # D2 is outside the radius, and D9 does not exist.
        s = build([("D1", 0, 0), ("D2", 700, 0)], matching=Outsider(), search_radius_m=600)
        self.assertEqual(s.request_ride("R1", Point(0, 0), Point(9, 0)).driver_id, "D1")
        self.assertEqual(s.decline("T1", "D1").status, S.NO_DRIVER)
        self.assertEqual(s.driver_status("D2"), DriverStatus.AVAILABLE)

    def test_fares(self):
        fare = DistanceFare(200, 150, minimum_cents=300)
        self.assertEqual([fare.fare(m) for m in (0, 666, 667, 1000, 1001)], [300, 300, 301, 350, 351])
        self.assertEqual(SurgeFare(fare, 150).fare(1001), 527)
        self.assertEqual(SurgeFare(fare, 100).fare(1001), 351)

    def test_distance_is_measured_along_the_street_grid(self):
        drivers = DriverMap()
        drivers.put("a", Point(-3, 4))
        self.assertEqual(drivers.nearest(Point(1, 1), 1, 7), ["a"])
        self.assertEqual(drivers.nearest(Point(1, 1), 1, 6), [])

    def test_bad_input(self):
        s = build([("D1", 0, 0)])
        p = Point(0, 0)
        for call in (
            lambda: Point(1.5, 0),
            lambda: Point(True, 0),
            lambda: s.add_rider(" "),
            lambda: s.add_rider("R1"),
            lambda: s.add_driver("D1"),
            lambda: s.add_driver("D9", 5.1),
            lambda: s.add_driver("D9", float("nan")),
            lambda: s.go_online("D9", p),
            lambda: s.update_location("D1", (0, 0)),
            lambda: s.request_ride("R9", p, p),
            lambda: s.request_ride("R1", p, None),
            lambda: s.trip("T0"),
            lambda: s.trip("T-1"),
            lambda: s.accept("T1", "D1"),
            lambda: DistanceFare(-1, 0),
            lambda: DistanceFare(0, 0).fare(-1),
            lambda: SurgeFare(DistanceFare(0, 0), 99),
            lambda: TripEventQueue(max_attempts=0),
            lambda: TripEventQueue(retry_seconds=-1),
            lambda: TripEventQueue(retry_seconds=float("nan")),
            lambda: TripEventQueue(retry_seconds="1"),
            lambda: RideService(DistanceFare(0, 0), offer_seconds=float("nan")),
            lambda: s.trip(["T1"]),
            lambda: s.driver_status(["D1"]),
            lambda: s.request_ride(["R1"], p, p),
            lambda: TripEventQueue().replay("E1"),
            lambda: DriverMap().nearest(p, 0, 5),
            lambda: DriverMap().nearest(p, 1, -1),
            lambda: RideService(DistanceFare(0, 0), search_radius_m=-1),
            lambda: RideService(DistanceFare(0, 0), offer_seconds=0),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(s.request_ride("R1", p, p).trip_id, "T1")

    def test_retry_delay_doubles(self):
        q = TripEventQueue(max_attempts=4, retry_seconds=10)
        q.add("T1", S.REQUESTED, None)
        tries = []

        def publish(event):
            tries.append(now)
            raise ConnectionError

        for now in range(100):
            q.deliver_due(publish, now)
        self.assertEqual(tries, [0, 10, 30, 70])
        self.assertEqual(q.pending(), 1)


    def test_many_failures_do_not_overflow_the_delay(self):
        q = TripEventQueue(max_attempts=1200, retry_seconds=0.0)
        q.add("T1", S.REQUESTED, None)

        def publish(event):
            raise ConnectionError

        for _ in range(1199):
            q.deliver_due(publish, 0)
        self.assertEqual(q.dead_letters(), [])
        q.deliver_due(publish, 0)
        self.assertEqual([e.event_id for e in q.dead_letters()], ["E1"])


class AgainstBruteForce(unittest.TestCase):
    def test_driver_map(self):
        rng = random.Random(50)
        for case in range(60):
            drivers, truth = DriverMap(), {}
            span = rng.choice([400, 3000, 12000])
            for _ in range(rng.choice([3, 40, 400])):
                name = f"D{rng.randrange(300)}"
                if rng.random() < 0.15:
                    drivers.remove(name)
                    truth.pop(name, None)
                else:
                    where = Point(rng.randint(-span, span), rng.randint(-span, span))
                    drivers.put(name, where)
                    truth[name] = where
            for _ in range(20):
                p = Point(rng.randint(-span, span), rng.randint(-span, span))
                limit, radius = rng.randint(1, 8), rng.choice([0, 499, 500, 501, 2000, 50000])
                skip = {name for name in truth if rng.random() < 0.2}
                want = sorted((abs(w.x - p.x) + abs(w.y - p.y), n) for n, w in truth.items() if n not in skip)
                want = [n for gap, n in want if gap <= radius][:limit]
                self.assertEqual(drivers.nearest(p, limit, radius, skip), want)

    def test_whole_service(self):
        """Random calls against a small model that scans every driver."""
        rng = random.Random(7)
        for _ in range(25):
            names = [f"D{i}" for i in range(6)]
            riders = [f"R{i}" for i in range(5)]
            s = build([], riders, search_radius_m=900, candidate_limit=2)
            for n in names:
                s.add_driver(n)
            where, busy, trips = {}, {}, {}  # online positions, driver -> trip, trip -> state

            def point():
                return Point(rng.randint(-700, 700), rng.randint(-700, 700))

            def match(tid):
                t = trips[tid]
                free = sorted((grid_gap(where[d], t["from"]), d) for d in where
                              if d not in busy and d not in t["refused"])
                free = [d for gap, d in free if gap <= 900]
                t["driver"] = free[0] if free else None
                t["status"] = S.OFFERED if free else S.NO_DRIVER
                if free:
                    busy[free[0]] = tid

            def attempt(legal, call):
                if legal:
                    return call()
                with self.assertRaises(RideError):
                    call()

            for _ in range(150):
                d, r = rng.choice(names), rng.choice(riders)
                tid = rng.choice(list(trips)) if trips else None
                t = trips.get(tid)
                if t and t["driver"] and rng.random() < 0.7:
                    d = t["driver"]
                op = rng.choice(["online", "offline", "move", "request", "request",
                                 "accept", "decline", "start", "complete", "cancel"])
                p = point()
                if op == "online":
                    legal = d not in where
                    attempt(legal, lambda: s.go_online(d, p))
                    if legal:
                        where[d] = p
                elif op == "offline":
                    legal = d in where and d not in busy
                    attempt(legal, lambda: s.go_offline(d))
                    if legal:
                        del where[d]
                elif op == "move":
                    legal = d in where
                    attempt(legal, lambda: s.update_location(d, p))
                    if legal:
                        where[d] = p
                elif op == "request":
                    legal = all(x["rider"] != r or x["status"] in ENDED for x in trips.values())
                    end = point()
                    attempt(legal, lambda: s.request_ride(r, p, end))
                    if legal:
                        tid = f"T{len(trips) + 1}"
                        trips[tid] = {"rider": r, "from": p, "to": end, "refused": set()}
                        match(tid)
                elif t is None:
                    continue
                elif op == "cancel":
                    legal = t["status"] in (S.OFFERED, S.ACCEPTED)
                    attempt(legal, lambda: s.cancel(tid, t["rider"]))
                    if legal:
                        t["status"] = S.CANCELLED
                        del busy[t["driver"]]
                else:
                    need, then = {"accept": (S.OFFERED, S.ACCEPTED), "decline": (S.OFFERED, None),
                                  "start": (S.ACCEPTED, S.IN_PROGRESS),
                                  "complete": (S.IN_PROGRESS, S.COMPLETED)}[op]
                    legal = t["status"] is need and t["driver"] == d
                    attempt(legal, lambda: getattr(s, op)(tid, d))
                    if legal:
                        t["status"] = then
                        if op == "decline":
                            t["refused"].add(d)
                            del busy[d]
                            match(tid)
                        elif op == "complete":
                            del busy[d]
                            where[d] = t["to"]
                for key, want in trips.items():
                    got = s.trip(key)
                    self.assertEqual((got.status, got.driver_id), (want["status"], want["driver"]))
                for n in names:
                    held = trips[busy[n]]["status"] if n in busy else None
                    want = (DriverStatus.OFFLINE if n not in where else DriverStatus.AVAILABLE if held is None
                            else DriverStatus.RESERVED if held is S.OFFERED else DriverStatus.ON_TRIP)
                    self.assertEqual(s.driver_status(n), want)


class Threads(unittest.TestCase):
    def setUp(self):
        self.addCleanup(sys.setswitchinterval, sys.getswitchinterval())
        sys.setswitchinterval(1e-6)

    def test_two_riders_see_the_same_last_driver(self):
        """Both searches finish before either request may reserve the driver."""
        gate = threading.Barrier(2, timeout=5)

        class Meet(MatchingPolicy):
            def order(self, pickup, candidates):
                gate.wait()
                return list(candidates)

        s = build([("D1", 0, 0)], matching=Meet())
        got = []
        errors = run_threads([lambda r=r: got.append(s.request_ride(r, Point(0, 0), Point(9, 0)))
                              for r in ("R1", "R2")])
        self.assertEqual(errors, [])
        self.assertEqual(sorted(t.status.value for t in got), ["no_driver", "offered"])

    def test_loser_of_a_race_gets_the_next_driver(self):
        """Both requests see only D1 at first. The loser must search again and find D2."""
        gate = threading.Barrier(2, timeout=5)

        class MeetOnD1(MatchingPolicy):
            def order(self, pickup, candidates):
                if candidates[0].driver_id == "D1":
                    gate.wait()
                return list(candidates)

        s = build([("D1", 0, 0), ("D2", 9, 0)], matching=MeetOnD1(), candidate_limit=1)
        got = []
        errors = run_threads([lambda r=r: got.append(s.request_ride(r, Point(0, 0), Point(9, 0)))
                              for r in ("R1", "R2")])
        self.assertEqual(errors, [])
        self.assertEqual(sorted(t.driver_id for t in got), ["D1", "D2"])

    def test_one_rider_requests_twice(self):
        for _ in range(30):
            s = build([("D1", 0, 0), ("D2", 0, 0)])
            errors = run_threads([lambda: s.request_ride("R1", Point(0, 0), Point(9, 0))] * 4)
            self.assertEqual([type(e) for e in errors], [RideError] * 3)

    def test_accept_against_cancel(self):
        for _ in range(60):
            s = build([("D1", 0, 0)])
            s.request_ride("R1", Point(0, 0), Point(9, 0))
            run_threads([lambda: s.accept("T1", "D1"), lambda: s.cancel("T1", "R1")])
            self.assertEqual(s.trip("T1").status, S.CANCELLED)
            self.assertEqual(s.driver_status("D1"), DriverStatus.AVAILABLE)

    def test_stress_log_never_shows_a_driver_twice(self):
        queue = TripEventQueue()
        s = build([(f"D{i}", i, 0) for i in range(3)], [f"R{i}" for i in range(8)], events=queue)

        def ride(rider, seed):
            rng = random.Random(seed)
            for _ in range(60):
                t = s.request_ride(rider, Point(0, 0), Point(rng.randint(0, 99), 0))
                if t.status is S.OFFERED and rng.random() < 0.3:
                    t = s.decline(t.trip_id, t.driver_id)
                if t.status is not S.OFFERED:
                    continue
                if rng.random() < 0.3:
                    s.cancel(t.trip_id, rider)
                    continue
                s.accept(t.trip_id, t.driver_id)
                s.start(t.trip_id, t.driver_id)
                s.update_location(t.driver_id, Point(rng.randint(0, 99), 0))
                s.complete(t.trip_id, t.driver_id)

        self.assertEqual(run_threads([lambda i=i: ride(f"R{i}", i) for i in range(8)]), [])
        log = []
        queue.deliver_due(log.append, 0)
        log.sort(key=lambda e: int(e.event_id[1:]))
        holder, held = {}, {}  # driver -> trip, trip -> driver
        for e in log:
            if e.status is S.OFFERED:
                self.assertNotIn(e.driver_id, holder)
                holder[e.driver_id], held[e.trip_id] = e.trip_id, e.driver_id
            elif e.status is S.REQUESTED or e.status in ENDED:
                holder.pop(held.pop(e.trip_id, None), None)
        self.assertEqual((holder, held), ({}, {}))
        for i in range(3):
            self.assertEqual(s.driver_status(f"D{i}"), DriverStatus.AVAILABLE)


if __name__ == "__main__":
    unittest.main()
