"""Tests for o025. They drive each policy with a small loop of their own, so the
policies are tested apart from run_simulation."""

import contextlib
import io
import random
import unittest
from collections import deque

from solution import (
    Building,
    Elevator,
    Floor,
    Person,
    World,
    do_tick_door_stop,
    do_tick_early_turn,
    do_tick_full_sweep,
    do_tick_many_cars,
    do_tick_with_seats,
    format_trace,
    run_simulation,
)

ONE_CAR = (do_tick_full_sweep, do_tick_early_turn, do_tick_with_seats, do_tick_door_stop)
EXAMPLE = {0: [("ann", 1, 3), ("bob", 3, 0)], 2: [("cy", 2, 4)]}


def make_building(num_floors, cars=((0, 1, None),)):
    """cars holds (start level, direction, capacity) triples."""
    floors = [Floor(level) for level in range(num_floors)]
    names = "ABCDEFGH"
    elevators = [
        Elevator(names[i], floors[start], direction=direction, capacity=capacity)
        for i, (start, direction, capacity) in enumerate(cars)
    ]
    return Building(elevators, floors)


def drive(do_tick, num_floors, calls, cars=((0, 1, None),), limit=5000):
    """Run a policy and check the physical rules on every tick.

    Return (path, delivered, first_ride). path[t] holds the level of each car
    at the start of tick t. delivered and first_ride map an id to a tick.
    """
    building = make_building(num_floors, cars)
    people = {p[0]: p for batch in calls.values() for p in batch}
    last_call = max(calls, default=-1)
    path, delivered, first_ride = [], {}, {}
    present = set()
    tick = 0
    while tick <= last_call or present:
        if tick > limit:
            raise AssertionError(f"no end after {limit} ticks")
        for pid, src, dst in calls.get(tick, ()):
            building.floors[src].people.append(Person(pid, src, dst))
            present.add(pid)
        levels = [car.curr_floor.level for car in building.elevators]
        path.append(tuple(levels))
        do_tick(building)

        now = []
        for car, level in zip(building.elevators, levels):
            assert abs(car.curr_floor.level - level) <= 1, "a car moved too far"
            assert car.curr_floor is building.floors[car.curr_floor.level]
            assert car.capacity is None or len(car.passengers) <= car.capacity, "too many riders"
            for person in car.passengers:
                now.append(person.id)
                if person.id not in first_ride:
                    first_ride[person.id] = tick
                    assert level == people[person.id][1], "boarded at the wrong floor"
        for floor in building.floors:
            for person in floor.people:
                assert person.src == floor.level, "a waiting person moved"
                now.append(person.id)
        assert len(now) == len(set(now)), "a person is in two places"
        assert set(now) <= present, "a person came back"
        for pid in present - set(now):
            assert people[pid][2] in levels, "dropped at the wrong floor"
            delivered[pid] = tick
        present = set(now)
        tick += 1
    return path, delivered, first_ride


def one_car_path(path):
    return [levels[0] for levels in path]


def random_calls(rng, num_floors, max_people, last_tick, allow_same=False):
    calls = {}
    for i in range(rng.randint(1, max_people)):
        src, dst = rng.randrange(num_floors), rng.randrange(num_floors)
        if src == dst and not allow_same:
            dst = (src + 1) % num_floors
        calls.setdefault(rng.randint(0, last_tick), []).append((f"p{i}", src, dst))
    return calls


def triangle_reference(num_floors, calls, start, direction):
    """Full sweep without a simulation: the level at tick t is a triangle wave."""
    top = num_floors - 1
    phase = start if direction >= 0 else 2 * top - start

    def level(tick):
        if top == 0:
            return 0
        x = (phase + tick) % (2 * top)
        return x if x <= top else 2 * top - x

    delivered = {}
    for call_tick, batch in calls.items():
        for pid, src, dst in batch:
            tick = call_tick
            while level(tick) != src:
                tick += 1
            while level(tick) != dst:
                tick += 1
            delivered[pid] = tick
    return delivered, level


def naive_reference(num_floors, calls, start, direction, capacity, pick_side, doors):
    """A plain simulation on tuples for the policies that turn early.

    It looks for work floor by floor, outward from the car.
    """
    capacity = 10**9 if capacity is None else capacity
    level, line, riding, delivered, path = start, [], [], {}, []
    last_call, tick = max(calls), 0
    while tick <= last_call or line or riding:
        line += calls.get(tick, [])
        path.append(level)
        leaving = [p for p in riding + line if p[2] == level and (p in riding or p[1] == level)]
        for p in leaving:
            delivered[p[0]] = tick
        riding = [p for p in riding if p not in leaving]
        line = [p for p in line if p not in leaving]
        acted = bool(leaving)

        def board(ok):
            nonlocal line, acted
            for p in list(line):
                if p[1] == level and len(riding) < capacity and ok(p):
                    riding.append(p)
                    line.remove(p)
                    acted = True

        if not pick_side:
            board(lambda p: True)
        free = len(riding) < capacity

        def stop_at(f):
            return any(p[2] == f for p in riding) or (free and any(p[1] == f for p in line))

        def side_has_work(d):
            if free and any(p[1] == level and (p[2] - level) * d > 0 for p in line):
                return True
            f = level + d
            while 0 <= f < num_floors:
                if stop_at(f):
                    return True
                f += d
            return False

        if direction:
            if not side_has_work(direction):
                direction = -direction if side_has_work(-direction) else 0
        else:
            here = [p for p in line if p[1] == level] if free else []
            if here:
                direction = 1 if here[0][2] > level else -1
            else:
                for gap in range(1, num_floors):
                    if stop_at(level + gap):
                        direction = 1
                    elif stop_at(level - gap):
                        direction = -1
                    if direction:
                        break
        if pick_side:
            board(lambda p: (p[2] - level) * direction > 0)
        if not (doors and acted):
            level += direction
        tick += 1
    return delivered, path


def fewest_moves(num_floors, people, start):
    """Brute force: the fewest moves that deliver everyone, with no seat limit."""
    full = (1 << len(people)) - 1

    def settle(level, boarded, done):
        for i, (_, src, dst) in enumerate(people):
            if src == level:
                boarded |= 1 << i
            if boarded >> i & 1 and dst == level:
                done |= 1 << i
        return level, boarded, done

    first = settle(start, 0, 0)
    queue, seen = deque([(first, 0)]), {first}
    while queue:
        (level, boarded, done), moves = queue.popleft()
        if done == full:
            return moves
        for nxt in (level - 1, level + 1):
            if 0 <= nxt < num_floors:
                state = settle(nxt, boarded, done)
                if state not in seen:
                    seen.add(state)
                    queue.append((state, moves + 1))
    raise AssertionError("unreachable")


class TestFullSweep(unittest.TestCase):
    def test_example_1(self):
        path, delivered, rides = drive(do_tick_full_sweep, 6, EXAMPLE)
        self.assertEqual(one_car_path(path), [0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 0])
        self.assertEqual(delivered, {"ann": 3, "cy": 4, "bob": 10})
        self.assertEqual(rides, {"ann": 1, "cy": 2, "bob": 3})

    def test_keeps_moving_when_nobody_calls(self):
        path, _, _ = drive(do_tick_full_sweep, 3, {6: [("a", 0, 1)]})
        self.assertEqual(one_car_path(path), [0, 1, 2, 1, 0, 1, 2, 1, 0, 1])

    def test_starts_down_or_idle(self):
        path, _, _ = drive(do_tick_full_sweep, 4, {0: [("a", 1, 0)]}, cars=((2, -1, None),))
        self.assertEqual(one_car_path(path), [2, 1, 0])
        path, _, _ = drive(do_tick_full_sweep, 4, {0: [("a", 1, 0)]}, cars=((2, 0, None),))
        self.assertEqual(one_car_path(path), [2, 3, 2, 1, 0])

    def test_wrong_direction_at_an_end_floor(self):
        path, _, _ = drive(do_tick_full_sweep, 3, {0: [("a", 0, 1)]}, cars=((0, -1, None),))
        self.assertEqual(one_car_path(path), [0, 1])
        path, _, _ = drive(do_tick_full_sweep, 3, {0: [("a", 2, 1)]}, cars=((2, 1, None),))
        self.assertEqual(one_car_path(path), [2, 1])

    def test_random_against_triangle_wave(self):
        rng = random.Random(25)
        for _ in range(500):
            n = rng.randint(1, 7)
            calls = random_calls(rng, n, 7, 12, allow_same=True)
            start, direction = rng.randrange(n), rng.choice((1, -1))
            path, delivered, _ = drive(do_tick_full_sweep, n, calls, ((start, direction, None),))
            expected, level = triangle_reference(n, calls, start, direction)
            self.assertEqual(delivered, expected)
            self.assertEqual(one_car_path(path), [level(t) for t in range(len(path))])


class TestEarlyTurn(unittest.TestCase):
    def test_example_2(self):
        path, delivered, _ = drive(do_tick_early_turn, 6, EXAMPLE)
        self.assertEqual(one_car_path(path), [0, 1, 2, 3, 4, 3, 2, 1, 0])
        self.assertEqual(delivered, {"ann": 3, "cy": 4, "bob": 8})

    def test_waits_in_place_without_work(self):
        path, delivered, _ = drive(do_tick_early_turn, 5, {0: [("a", 0, 2)], 5: [("b", 3, 4)]})
        self.assertEqual(one_car_path(path), [0, 1, 2, 2, 2, 2, 3, 4])
        self.assertEqual(delivered, {"a": 2, "b": 7})

    def test_idle_car_goes_to_the_nearest_call_and_a_tie_goes_up(self):
        idle = ((3, 0, None),)
        near = {0: [("a", 6, 5), ("b", 1, 2)]}
        self.assertEqual(one_car_path(drive(do_tick_early_turn, 7, near, idle)[0])[1], 2)
        tie = {0: [("a", 1, 2), ("b", 5, 4)]}
        self.assertEqual(one_car_path(drive(do_tick_early_turn, 7, tie, idle)[0])[1], 4)

    def test_takes_a_call_ahead_that_wants_to_go_back(self):
        path, _, _ = drive(do_tick_early_turn, 6, {0: [("a", 0, 1), ("b", 4, 2)]})
        self.assertEqual(one_car_path(path), [0, 1, 2, 3, 4, 3, 2])

    def test_never_needs_more_ticks_than_full_sweep_when_all_calls_come_first(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(2, 8)
            calls = random_calls(rng, n, 6, 0)
            cars = ((rng.randrange(n), rng.choice((1, -1)), None),)
            _, early, _ = drive(do_tick_early_turn, n, calls, cars)
            _, full, _ = drive(do_tick_full_sweep, n, calls, cars)
            for pid in full:
                self.assertLessEqual(early[pid], full[pid])

    def test_against_the_fewest_moves(self):
        rng = random.Random(8)
        for _ in range(300):
            n = rng.randint(2, 7)
            calls = random_calls(rng, n, 5, 0)
            start = rng.randrange(n)
            _, delivered, _ = drive(do_tick_early_turn, n, calls, ((start, rng.choice((1, -1)), None),))
            moves, best = max(delivered.values()), fewest_moves(n, calls[0], start)
            self.assertLessEqual(best, moves)
            self.assertLessEqual(moves, 3 * best)

    def test_policy_can_be_far_from_the_best_plan(self):
        people = [("a", 0, 10), ("b", 10, 9)]
        _, delivered, _ = drive(do_tick_early_turn, 11, {0: people}, ((1, 1, None),))
        self.assertEqual(max(delivered.values()), 29)
        self.assertEqual(fewest_moves(11, people, 1), 12)

    def test_tick_bound_after_the_last_call(self):
        rng = random.Random(9)
        for do_tick in (do_tick_full_sweep, do_tick_early_turn, do_tick_with_seats):
            for _ in range(200):
                n = rng.randint(2, 7)
                calls = random_calls(rng, n, 6, 10)
                _, delivered, _ = drive(do_tick, n, calls, ((rng.randrange(n), 1, None),))
                self.assertLessEqual(max(delivered.values()), max(calls) + 3 * (n - 1))


class TestSeats(unittest.TestCase):
    def test_example_3(self):
        calls = {0: [("ann", 0, 3), ("bob", 0, 2), ("cy", 1, 3)]}
        path, delivered, _ = drive(do_tick_with_seats, 4, calls, ((0, 1, 1),))
        self.assertEqual(one_car_path(path), [0, 1, 2, 3, 2, 1, 0, 1, 2, 1, 2, 3])
        self.assertEqual(delivered, {"ann": 3, "bob": 8, "cy": 11})

    def test_boards_only_people_who_go_its_way(self):
        _, delivered, rides = drive(do_tick_with_seats, 6, EXAMPLE)
        self.assertEqual(rides, {"ann": 1, "cy": 2, "bob": 5})
        self.assertEqual(delivered, {"ann": 3, "cy": 4, "bob": 8})

    def test_turns_for_the_person_at_the_turning_floor(self):
        path, _, rides = drive(do_tick_with_seats, 5, {0: [("a", 0, 2), ("b", 2, 1)]})
        self.assertEqual(one_car_path(path), [0, 1, 2, 1])
        self.assertEqual(rides["b"], 2)

    def test_idle_car_follows_the_front_of_the_line(self):
        line = {0: [("a", 2, 0), ("b", 2, 4)]}
        _, delivered, _ = drive(do_tick_with_seats, 5, line, ((2, 0, None),))
        self.assertEqual(delivered, {"a": 2, "b": 6})

    def test_seat_freed_on_a_floor_is_used_on_that_floor(self):
        calls = {0: [("a", 0, 1), ("b", 1, 2)]}
        _, delivered, _ = drive(do_tick_with_seats, 3, calls, ((0, 1, 1),))
        self.assertEqual(delivered, {"a": 1, "b": 2})

    def test_line_order_and_a_person_who_is_passed_over(self):
        calls = {0: [("v", 1, 2)] + [(f"q{i}", 0, 2) for i in range(5)]}
        _, delivered, _ = drive(do_tick_with_seats, 3, calls, ((0, 1, 1),))
        order = sorted(delivered, key=delivered.get)
        self.assertEqual(order, ["q0", "q1", "q2", "q3", "q4", "v"])

    def test_matches_early_turn_without_a_limit_when_all_calls_come_first(self):
        rng = random.Random(10)
        for _ in range(200):
            n = rng.randint(2, 7)
            calls = random_calls(rng, n, 6, 0)
            cars = ((rng.randrange(n), rng.choice((1, -1)), None),)
            self.assertEqual(
                drive(do_tick_with_seats, n, calls, cars)[:2],
                drive(do_tick_early_turn, n, calls, cars)[:2],
            )


class TestAdversarial(unittest.TestCase):
    def test_every_small_world_meets_the_finish_bound(self):
        # Two people, every pair of trips, every start and direction, on 4 floors.
        n = 4
        trips = [(s, d) for s in range(n) for d in range(n) if s != d]
        for do_tick in (do_tick_full_sweep, do_tick_early_turn, do_tick_with_seats):
            for first in trips:
                for second in trips:
                    for late in (0, 1):
                        calls = {0: [("a", *first)]}
                        calls.setdefault(late, []).append(("b", *second))
                        for start in range(n):
                            for direction in (1, 0, -1):
                                _, done, _ = drive(do_tick, n, calls, ((start, direction, None),))
                                self.assertLessEqual(max(done.values()), late + 3 * (n - 1))

    def test_a_person_can_board_only_on_the_third_trip(self):
        # The car on level 1 goes up, and "a" waits behind it and also goes up.
        calls = {0: [("a", 0, 3), ("b", 3, 2)]}
        _, _, rides = drive(do_tick_with_seats, 4, calls, ((1, 1, None),))
        self.assertEqual(rides, {"b": 2, "a": 5})

    def test_full_car_passes_waiting_people_and_comes_back(self):
        calls = {0: [("a", 0, 3), ("b", 1, 0), ("c", 1, 2)]}
        for do_tick in (do_tick_early_turn, do_tick_with_seats):
            _, delivered, rides = drive(do_tick, 4, calls, ((0, 1, 1),))
            self.assertEqual(delivered["a"], 3)
            self.assertGreater(min(rides["b"], rides["c"]), 3)


class TestDoorStop(unittest.TestCase):
    def test_example_5(self):
        path, delivered, _ = drive(do_tick_door_stop, 6, EXAMPLE)
        self.assertEqual(one_car_path(path), [0, 1, 1, 2, 2, 3, 3, 4, 4, 3, 3, 2, 1, 0])
        self.assertEqual(delivered, {"ann": 5, "cy": 7, "bob": 13})

    def test_leaving_and_boarding_share_one_tick(self):
        path, _, _ = drive(do_tick_door_stop, 3, {0: [("a", 0, 1), ("b", 1, 2)]})
        self.assertEqual(one_car_path(path), [0, 0, 1, 1, 2])


class TestAgainstNaiveReference(unittest.TestCase):
    def test_random(self):
        rng = random.Random(2025)
        policies = (
            (do_tick_early_turn, False, False),
            (do_tick_with_seats, True, False),
            (do_tick_door_stop, True, True),
        )
        for round_number in range(1500):
            do_tick, pick_side, doors = policies[round_number % 3]
            n = rng.randint(1, 7)
            calls = random_calls(rng, n, 8, 15, allow_same=True)
            start, direction = rng.randrange(n), rng.choice((1, -1, 0))
            capacity = rng.choice((None, 1, 2, 3))
            path, delivered, _ = drive(do_tick, n, calls, ((start, direction, capacity),))
            expected = naive_reference(n, calls, start, direction, capacity, pick_side, doors)
            self.assertEqual((delivered, one_car_path(path)), expected, (n, calls, start, direction))


class TestManyCars(unittest.TestCase):
    def test_example_4(self):
        calls = {0: [("ann", 1, 4), ("bob", 8, 2)], 1: [("cy", 6, 9)]}
        path, delivered, _ = drive(do_tick_many_cars, 10, calls, ((0, 1, None), (9, 1, None)))
        self.assertEqual([levels[0] for levels in path], list(range(10)))
        self.assertEqual([levels[1] for levels in path], [9, 8, 7, 6, 5, 4, 3, 2, 2, 2])
        self.assertEqual(delivered, {"ann": 4, "bob": 7, "cy": 9})

    def test_a_car_does_not_take_a_call_of_another_car(self):
        # Car A passes level 1 at tick 1, but "b" was given to car B at tick 0.
        calls = {0: [("a", 0, 3), ("b", 2, 3)]}
        path, _, _ = drive(do_tick_many_cars, 4, calls, ((0, 1, None), (3, 0, None)))
        self.assertEqual(path, [(0, 3), (1, 2), (2, 3), (3, 3)])

    def test_tie_goes_to_the_car_with_less_work_then_to_the_first_car(self):
        cars = ((2, 0, None), (2, 0, None))
        path, _, _ = drive(do_tick_many_cars, 5, {0: [("a", 3, 4)]}, cars)
        self.assertEqual(path[1], (3, 2))
        # Calls are handed out from the lowest floor up, so "b" goes to car A first.
        path, _, _ = drive(do_tick_many_cars, 5, {0: [("a", 3, 4), ("b", 1, 0)]}, cars)
        self.assertEqual(path[1], (1, 3))

    def test_estimate_counts_the_way_to_the_turn(self):
        # At tick 1 car A is on level 3 and is committed to level 9, so the idle
        # car B is quicker for the call behind A, although A is nearer.
        calls = {0: [("a", 2, 9)], 1: [("b", 2, 0)]}
        path, delivered, _ = drive(do_tick_many_cars, 10, calls, ((2, 1, None), (7, 0, None)))
        self.assertEqual([levels[1] for levels in path[:4]], [7, 7, 6, 5])
        self.assertEqual(delivered["b"], 8)

    def test_estimate_counts_both_turns(self):
        # Car A is on level 3 at tick 1 and goes up to 5 and then down to 0.
        # The upward call on level 1 costs 2 + 5 + 1 = 8 ticks with A.
        calls = {0: [("a", 2, 5), ("c", 4, 0)], 1: [("b", 1, 2)]}
        cars = ((2, 1, None), (9, 0, None))  # a tie at 8 ticks goes to idle B
        path, _, _ = drive(do_tick_many_cars, 11, calls, cars)
        self.assertEqual([levels[1] for levels in path[:3]], [9, 9, 8])
        cars = ((2, 1, None), (10, 0, None))  # B needs 9 ticks, so A gets the call
        path, _, _ = drive(do_tick_many_cars, 11, calls, cars)
        self.assertEqual([levels[1] for levels in path[:3]], [10, 10, 10])

    def test_a_call_on_the_way_costs_only_the_distance(self):
        # Car A reaches level 2 at tick 1, when "b" calls there and goes the same way.
        calls = {0: [("a", 1, 9)], 1: [("b", 2, 5)]}
        path, _, _ = drive(do_tick_many_cars, 10, calls, ((1, 1, None), (3, 0, None)))
        self.assertEqual({levels[1] for levels in path}, {3})
        # A call to the caller's own floor counts as on the way too.
        calls = {0: [("a", 1, 9)], 1: [("b", 4, 4)]}
        path, _, _ = drive(do_tick_many_cars, 10, calls, ((1, 1, None), (7, 0, None)))
        self.assertEqual({levels[1] for levels in path}, {7})

    def test_one_car_behaves_like_variant_2(self):
        rng = random.Random(12)
        for _ in range(300):
            n = rng.randint(1, 7)
            calls = random_calls(rng, n, 8, 12, allow_same=True)
            cars = ((rng.randrange(n), rng.choice((1, 0, -1)), rng.choice((None, 1, 2))),)
            self.assertEqual(
                drive(do_tick_many_cars, n, calls, cars), drive(do_tick_with_seats, n, calls, cars)
            )

    def test_random_worlds_finish(self):
        rng = random.Random(13)
        for _ in range(400):
            n = rng.randint(1, 9)
            calls = random_calls(rng, n, 12, 15, allow_same=True)
            cars = tuple(
                (rng.randrange(n), rng.choice((1, 0, -1)), rng.choice((None, 1, 2)))
                for _ in range(rng.randint(1, 4))
            )
            _, delivered, _ = drive(do_tick_many_cars, n, calls, cars)
            self.assertEqual(len(delivered), sum(map(len, calls.values())))


class TestSharedEdges(unittest.TestCase):
    def test_same_source_and_destination(self):
        for do_tick in ONE_CAR + (do_tick_many_cars,):
            _, delivered, rides = drive(do_tick, 4, {0: [("a", 0, 0), ("b", 2, 2)]})
            self.assertEqual(delivered, {"a": 0, "b": 3 if do_tick is do_tick_door_stop else 2})
            self.assertEqual(rides, {})

    def test_one_floor(self):
        for do_tick in ONE_CAR + (do_tick_many_cars,):
            path, delivered, _ = drive(do_tick, 1, {0: [("a", 0, 0)], 2: [("b", 0, 0)]})
            self.assertEqual(one_car_path(path), [0, 0, 0])
            self.assertEqual(delivered, {"a": 0, "b": 2})

    def test_several_riders_leave_together(self):
        calls = {0: [(f"p{i}", 0, 2) for i in range(5)]}
        for do_tick in ONE_CAR[:3]:
            _, delivered, _ = drive(do_tick, 4, calls)
            self.assertEqual(set(delivered.values()), {2})


class TestLoop(unittest.TestCase):
    def world(self, calls, num_floors=6, cars=((0, 1, None),), tick=0):
        people = {t: [Person(*p) for p in batch] for t, batch in calls.items()}
        return World(make_building(num_floors, cars), people, tick)

    def test_runs_until_everyone_arrived(self):
        world = self.world(EXAMPLE)
        self.assertIs(run_simulation(world, do_tick_early_turn, max_ticks=9), world)
        self.assertEqual(world.tick, 9)
        self.assertEqual(world.building.elevator.curr_floor.level, 0)
        world = self.world(EXAMPLE)
        run_simulation(world, do_tick_full_sweep)
        self.assertEqual(world.tick, 11)

    def test_waits_for_the_last_call(self):
        world = run_simulation(self.world({0: [], 4: []}), do_tick_early_turn)
        self.assertEqual(world.tick, 5)

    def test_empty_schedule_runs_one_tick(self):
        self.assertEqual(run_simulation(self.world({}), do_tick_early_turn).tick, 1)

    def test_a_policy_that_does_nothing_is_stopped(self):
        with self.assertRaises(RuntimeError):
            run_simulation(self.world(EXAMPLE), lambda building: None, max_ticks=50)
        with self.assertRaises(RuntimeError):
            run_simulation(self.world(EXAMPLE), do_tick_early_turn, max_ticks=8)

    def test_debug_prints_one_line_per_tick(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            run_simulation(self.world(EXAMPLE), do_tick_early_turn, debug=True)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 9)
        self.assertEqual(lines[3], "t=3 A F3 ↑[ann(1->3),cy(2->4)]")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            run_simulation(self.world(EXAMPLE), do_tick_early_turn)
        self.assertEqual(out.getvalue(), "")

    def test_bad_worlds(self):
        bad_calls = (
            {0: [("a", -1, 2)]},
            {0: [("a", 2, -1)]},
            {0: [("a", 6, 2)]},
            {0: [("a", 2, 6)]},
            {0: [("a", 1.0, 2)]},
            {-1: [("a", 1, 2)]},
            {0: [("a", 1, 2)], 1: [("a", 2, 3)]},
        )
        for calls in bad_calls:
            with self.subTest(calls=calls), self.assertRaises(ValueError):
                run_simulation(self.world(calls), do_tick_early_turn, max_ticks=100)
        for car in ((0, 2, None), (0, 1, 0), (0, 1, -1)):
            with self.subTest(car=car), self.assertRaises(ValueError):
                run_simulation(self.world(EXAMPLE, cars=(car,)), do_tick_early_turn, max_ticks=100)
        with self.assertRaises(ValueError):
            run_simulation(self.world(EXAMPLE, tick=1), do_tick_early_turn, max_ticks=100)

    def test_bad_buildings(self):
        floors = [Floor(0), Floor(1)]
        for building in (
            Building([], floors),
            Building([Elevator("A", floors[0])], []),
            Building([Elevator("A", Floor(0))], floors),
            Building([Elevator("A", floors[0])], [floors[0], Floor(2)]),
        ):
            with self.assertRaises(ValueError):
                run_simulation(World(building, {}), do_tick_early_turn, max_ticks=5)


class TestModels(unittest.TestCase):
    def test_strings(self):
        person = Person("ann", 1, 3)
        self.assertEqual(str(person), "ann(1->3)")
        car = Elevator("A", Floor(0))
        self.assertEqual(str(car), "↑[]")
        car.direction, car.passengers = -1, [person, Person("bob", 3, 0)]
        self.assertEqual(str(car), "↓[ann(1->3),bob(3->0)]")
        car.direction = 0
        self.assertEqual(str(car), "↔[ann(1->3),bob(3->0)]")
        car.direction = 2
        with self.assertRaises(ValueError):
            str(car)

    def test_building(self):
        building = make_building(3, ((1, 1, None), (2, -1, None)))
        self.assertEqual(building.num_floors, 3)
        self.assertIs(building.elevator, building.elevators[0])
        self.assertEqual(format_trace(7, building), "t=7 A F1 ↑[] | B F2 ↓[]")

    def test_lists_are_not_shared(self):
        first, second = Floor(0), Floor(1)
        first.people.append(Person("a", 0, 1))
        self.assertEqual(second.people, [])


if __name__ == "__main__":
    unittest.main()
