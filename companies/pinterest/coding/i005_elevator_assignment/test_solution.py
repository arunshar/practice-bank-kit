"""Tests for i005. Run: practicebank test i005 --target solution"""

import random
import unittest

from solution import (
    ElevatorDispatcher,
    last_server_overlapping,
    last_server_sequential,
    last_server_timed,
    nearest_elevator,
)


# ---------------------------------------------------------------------------
# Slow reference code. It moves every car one floor at a time.
# ---------------------------------------------------------------------------

def slow_nearest(cars, floor, direction):
    """Walk each car step by step and rank the ones that reach the floor."""
    reached = []
    for index, (car_floor, state) in enumerate(cars):
        if state == "idle":
            reached.append((abs(car_floor - floor), index))
        elif state == direction:
            step = 1 if state == "up" else -1
            for distance in range(200):
                if car_floor + step * distance == floor:
                    reached.append((distance, index))
    return min(reached)[1] if reached else -1


class SlowCar:
    """Knows its riders and its direction, and decides again on every floor."""

    def __init__(self, floor, end):
        self.floor = floor
        self.sign = (end > floor) - (end < floor)
        self.waiting = []  # (pickup, destination) of assigned riders
        self.aboard = [end] if end != floor else []
        self.settle()

    def settle(self):
        """Do everything that happens on the current floor."""
        for _ in range(3):
            self.aboard = [d for d in self.aboard if d != self.floor]
            for rider in list(self.waiting):
                pickup, destination = rider
                # A rider without a destination of their own is done at the pickup.
                if pickup == self.floor and (destination - pickup) * self.sign >= 0:
                    self.waiting.remove(rider)
                    if destination != pickup:
                        self.aboard.append(destination)
            stops = self.aboard + [pickup for pickup, _ in self.waiting]
            if any((stop - self.floor) * self.sign > 0 for stop in stops):
                return
            left = self.aboard + [d if p == self.floor else p for p, d in self.waiting]
            if not left:
                self.sign = 0
                return
            self.sign = 1 if left[0] > self.floor else -1

    def step(self):
        self.floor += self.sign
        self.settle()

    def add(self, pickup, destination):
        self.waiting.append((pickup, destination))
        self.settle()

    def view(self):
        return self.floor, {1: "up", -1: "down", 0: "idle"}[self.sign]


def slow_last(cars, requests, wait):
    """requests holds (pickup, direction, destination, time)."""
    fleet = [SlowCar(floor, end) for floor, end in cars]
    line, now = [], 0
    pending = list(enumerate(requests))
    while pending or line:
        while pending and pending[0][1][3] == now:
            line.append(pending.pop(0))
        lost = []
        for number, (pickup, direction, destination, _) in line:
            chosen = slow_nearest([car.view() for car in fleet], pickup, direction)
            if chosen >= 0:
                fleet[chosen].add(pickup, destination)
                if number == len(requests) - 1:
                    return chosen
            else:
                lost.append((number, requests[number]))
        line = lost if wait else []
        for car in fleet:
            car.step()
        now += 1
    return -1


# ---------------------------------------------------------------------------

class NearestTest(unittest.TestCase):
    CARS = [(1, "up"), (9, "down"), (4, "idle"), (6, "up")]

    def test_examples(self):
        self.assertEqual(nearest_elevator(self.CARS, 5, "up"), 2)
        self.assertEqual(nearest_elevator(self.CARS, 8, "down"), 1)
        self.assertEqual(nearest_elevator([(5, "up"), (2, "down")], 4, "up"), -1)
        self.assertEqual(nearest_elevator([(5, "down"), (9, "idle")], 5, "up"), 1)

    def test_car_on_the_passenger_floor(self):
        self.assertEqual(nearest_elevator([(5, "up")], 5, "up"), 0)
        self.assertEqual(nearest_elevator([(5, "down")], 5, "down"), 0)
        self.assertEqual(nearest_elevator([(5, "idle")], 5, "down"), 0)
        self.assertEqual(nearest_elevator([(5, "down")], 5, "up"), -1)
        self.assertEqual(nearest_elevator([(5, "up")], 5, "down"), -1)

    def test_passenger_behind_a_moving_car(self):
        self.assertEqual(nearest_elevator([(5, "up")], 4, "up"), -1)
        self.assertEqual(nearest_elevator([(5, "down")], 6, "down"), -1)

    def test_right_floor_but_wrong_direction(self):
        self.assertEqual(nearest_elevator([(5, "up")], 7, "down"), -1)
        self.assertEqual(nearest_elevator([(5, "down")], 3, "up"), -1)

    def test_tie_goes_to_the_lowest_index(self):
        self.assertEqual(nearest_elevator([(3, "up"), (7, "idle")], 5, "up"), 0)
        self.assertEqual(nearest_elevator([(7, "idle"), (3, "up")], 5, "up"), 0)
        self.assertEqual(nearest_elevator([(9, "idle"), (5, "idle"), (5, "up")], 5, "up"), 1)

    def test_no_cars(self):
        self.assertEqual(nearest_elevator([], 5, "up"), -1)

    def test_floors_may_be_zero_or_negative(self):
        self.assertEqual(nearest_elevator([(-3, "up"), (4, "down")], 0, "up"), 0)

    def test_bad_input(self):
        for cars, floor, direction in [
            ([(1, "UP")], 1, "up"),
            ([(1, "open")], 1, "up"),
            ([(1, "idle")], 1, "idle"),
            ([(1, "idle")], 1, ""),
            ([(1.5, "idle")], 1, "up"),
            ([(1, "idle")], "1", "up"),
            ([(1, "idle")], True, "up"),
            ([(1, "idle"), (1, "sideways")], 1, "up"),
        ]:
            with self.subTest(cars=cars, floor=floor, direction=direction):
                with self.assertRaises(ValueError):
                    nearest_elevator(cars, floor, direction)

    def test_random(self):
        rng = random.Random(5)
        for _ in range(1500):
            cars = [
                (rng.randint(-2, 9), rng.choice(["up", "down", "idle"]))
                for _ in range(rng.randint(0, 5))
            ]
            floor, direction = rng.randint(-2, 9), rng.choice(["up", "down"])
            self.assertEqual(
                nearest_elevator(cars, floor, direction), slow_nearest(cars, floor, direction)
            )


def dispatcher_last(start_floors, requests):
    dispatcher = ElevatorDispatcher(start_floors)
    answer = -1
    for floor, direction, time in requests:
        answer = dispatcher.request(floor, direction, time)
    return answer


class TimedTest(unittest.TestCase):
    """Variants 1 and 4 share their rules, so every case runs on both."""

    def check(self, start_floors, requests, expected):
        self.assertEqual(last_server_timed(start_floors, requests), expected)
        self.assertEqual(dispatcher_last(start_floors, requests), expected)

    def test_examples(self):
        requests = [(5, "up", 0), (8, "up", 2), (9, "down", 7)]
        self.check([1, 10], requests[:1], 0)
        self.check([1, 10], requests[:2], 1)
        self.check([1, 10], requests, 1)
        self.check([1, 20], [(5, "up", 0), (7, "up", 10)], 0)
        self.check([3], [(9, "up", 0), (5, "down", 1)], -1)

    def test_car_is_idle_at_the_second_it_arrives(self):
        self.check([3], [(9, "up", 0), (5, "down", 5)], -1)
        self.check([3], [(9, "up", 0), (5, "down", 6)], 0)

    def test_state_on_the_way_to_a_pickup_is_the_way_the_car_moves(self):
        # The car goes down to fetch a passenger who wants to go up.
        self.check([9], [(2, "up", 0), (5, "down", 1)], 0)
        self.check([9], [(2, "up", 0), (5, "up", 1)], -1)

    def test_longer_trip(self):
        # The second request moves the last stop from 5 to 9 (arrival at 8).
        first = [(5, "up", 0), (9, "up", 2)]
        self.check([1], first + [(3, "up", 7)], -1)
        self.check([1], first + [(3, "up", 8)], 0)

    def test_request_inside_a_trip_does_not_shorten_it(self):
        first = [(9, "up", 0), (5, "up", 1)]
        self.check([1], first + [(2, "up", 7)], -1)
        self.check([1], first + [(2, "up", 8)], 0)

    def test_lost_request_changes_nothing(self):
        self.check([3], [(9, "up", 0), (5, "down", 1), (1, "up", 6)], 0)

    def test_same_second(self):
        # Car 0 has left with direction up, so it may not take the second one.
        self.check([1, 8], [(3, "up", 4), (2, "down", 4)], 1)

    def test_request_on_the_floor_of_an_idle_car(self):
        self.check([4], [(4, "up", 0), (1, "down", 0)], 0)

    def test_ties(self):
        self.check([7, 3, 3], [(5, "up", 0)], 0)
        self.check([9, 3, 3], [(5, "up", 0)], 1)
        self.check([1, 1, 1], [(5, "up", 0), (6, "up", 0)], 0)

    def test_empty(self):
        self.check([], [(1, "up", 0)], -1)
        self.check([1, 2], [], -1)

    def test_bad_input(self):
        for floors, requests in [
            ([1], [(2, "idle", 0)]),
            ([1], [(2, "up", -1)]),
            ([1], [(2, "up", 5), (3, "up", 4)]),
            ([1], [(2, "up", 0.5)]),
            ([1], [(None, "up", 0)]),
            (["1"], [(2, "up", 0)]),
            ([1], [("\uff12", "up", 0)]),  # a non-ASCII digit
            ([1], [(2, "up", True)]),
        ]:
            with self.subTest(floors=floors, requests=requests):
                with self.assertRaises(ValueError):
                    last_server_timed(floors, requests)
                with self.assertRaises(ValueError):
                    dispatcher_last(floors, requests)

    def test_bad_request_leaves_the_dispatcher_unchanged(self):
        dispatcher = ElevatorDispatcher([1, 10])
        self.assertEqual(dispatcher.request(5, "up", 0), 0)
        for bad in [(5, "left", 50), (5.5, "up", 50), (5, "up", -1)]:
            with self.assertRaises(ValueError):
                dispatcher.request(*bad)
        self.assertEqual(dispatcher.request(8, "up", 2), 1)

    def test_random(self):
        rng = random.Random(17)
        served = 0
        for _ in range(1200):
            floors = [rng.randint(1, 12) for _ in range(rng.randint(1, 4))]
            time, requests = 0, []
            for _ in range(rng.randint(1, 9)):
                time += rng.choice([0, 0, 1, 2, 3, 7])
                requests.append((rng.randint(1, 12), rng.choice(["up", "down"]), time))
            slow_cars = [(floor, floor) for floor in floors]
            slow_requests = [(f, d, f, t) for f, d, t in requests]
            expected = slow_last(slow_cars, slow_requests, wait=False)
            served += expected >= 0
            self.check(floors, requests, expected)
        self.assertGreater(served, 600)  # the cases are not all lost requests

    def test_dispatcher_with_negative_floors_and_shared_floors(self):
        rng = random.Random(37)
        for _ in range(400):
            floors = [rng.randint(-4, 4) for _ in range(rng.randint(1, 6))]
            dispatcher = ElevatorDispatcher(floors)
            time, requests = 0, []
            for _ in range(rng.randint(1, 10)):
                time += rng.choice([0, 0, 1, 2, 5])
                requests.append((rng.randint(-4, 4), rng.choice(["up", "down"]), time))
                self.assertEqual(
                    dispatcher.request(*requests[-1]), last_server_timed(floors, requests)
                )

    def test_very_late_request(self):
        # The jump covers two arrivals, and one trip was made longer on the way.
        requests = [(5, "up", 0), (9, "up", 2), (-3, "down", 2), (9, "down", 10 ** 15)]
        self.check([1, 0], requests, 0)

    def test_dispatcher_agrees_on_a_larger_fleet(self):
        rng = random.Random(23)
        floors = [rng.randint(1, 300) for _ in range(150)]
        dispatcher = ElevatorDispatcher(floors)
        time, requests, answers = 0, [], []
        for _ in range(250):
            time += rng.randint(0, 3)
            requests.append((rng.randint(1, 300), rng.choice(["up", "down"]), time))
            answers.append(dispatcher.request(*requests[-1]))
        for size in range(10, 251, 10):
            self.assertEqual(last_server_timed(floors, requests[:size]), answers[size - 1])


class SequentialTest(unittest.TestCase):
    def test_examples(self):
        calls = [(1, 6), (2, 9), (8, 3)]
        self.assertEqual(last_server_sequential(2, calls[:1]), 0)
        self.assertEqual(last_server_sequential(2, calls[:2]), 1)
        self.assertEqual(last_server_sequential(2, calls), 1)
        self.assertEqual(last_server_sequential(3, [(1, 6), (4, 2), (5, 1)]), 0)

    def test_edges(self):
        self.assertEqual(last_server_sequential(0, [(1, 2)]), -1)
        self.assertEqual(last_server_sequential(3, []), -1)
        # Car 0 stands on 7 and cars 1 and 2 on 1, so floor 4 is a tie.
        self.assertEqual(last_server_sequential(3, [(1, 7), (4, 5)]), 0)

    def test_bad_input(self):
        for n, calls in [
            (-1, []), (1.0, []), (1, [(0, 2)]), (1, [(2, 0)]), (1, [(-1, 2)]), (1, [(3, 3)]),
        ]:
            with self.subTest(n=n, calls=calls):
                with self.assertRaises(ValueError):
                    last_server_sequential(n, calls)

    def test_random_against_widely_spaced_calls(self):
        # Calls that are far apart in time never overlap.
        rng = random.Random(29)
        for _ in range(300):
            n = rng.randint(1, 4)
            calls = [tuple(rng.sample(range(1, 10), 2)) for _ in range(rng.randint(1, 7))]
            timed = [
                (a, "up" if b > a else "down", b, 40 * number)
                for number, (a, b) in enumerate(calls)
            ]
            expected = slow_last([(1, 1)] * n, timed, wait=False)
            self.assertEqual(last_server_sequential(n, calls), expected)


class OverlappingTest(unittest.TestCase):
    CARS = [(10, 10), (3, 8)]
    CALLS = [(2, 7, 0), (5, 1, 4), (3, 6, 12)]

    def test_examples(self):
        self.assertEqual(last_server_overlapping(self.CARS, self.CALLS[:1]), 0)
        self.assertEqual(last_server_overlapping(self.CARS, self.CALLS[:2]), 0)
        self.assertEqual(last_server_overlapping(self.CARS, self.CALLS), 1)
        self.assertEqual(last_server_overlapping([(5, 9)], [(2, 4, 1)]), -1)
        self.assertEqual(last_server_overlapping([(5, 9)], [(2, 4, 1)], wait=True), 0)

    def test_car_turns_at_the_second_it_reaches_the_pickup(self):
        # The car leaves 6, picks up on 2 at time 4 and then rises to 7.
        first = [(2, 7, 0)]
        self.assertEqual(last_server_overlapping([(6, 6)], first + [(2, 5, 3)]), -1)
        self.assertEqual(last_server_overlapping([(6, 6)], first + [(2, 5, 4)]), 0)
        self.assertEqual(last_server_overlapping([(6, 6)], first + [(2, 1, 4)]), -1)
        self.assertEqual(last_server_overlapping([(6, 6)], first + [(2, 1, 8)]), -1)
        self.assertEqual(last_server_overlapping([(6, 6)], first + [(2, 1, 9)]), 0)

    def test_oldest_waiting_call_goes_first(self):
        # Car 0 is free at 4 and takes the older call, although car 1 is free at 6.
        cars, calls = [(5, 9), (14, 20)], [(2, 4, 1), (8, 1, 2)]
        self.assertEqual(last_server_overlapping(cars, calls[:1], wait=True), 0)
        # From time 4 car 0 falls from 9 to 2, so it passes 8 and also takes that call.
        self.assertEqual(last_server_overlapping(cars, calls, wait=True), 0)
        # Here the older call sends car 0 down, so the newer one must wait for car 1.
        self.assertEqual(last_server_overlapping(cars, [(4, 6, 3)], wait=True), 0)
        self.assertEqual(last_server_overlapping(cars, [(2, 4, 1), (4, 6, 3)], wait=True), 1)

    def test_empty_and_no_cars(self):
        self.assertEqual(last_server_overlapping([], [(1, 2, 0)], wait=True), -1)
        self.assertEqual(last_server_overlapping([], [(1, 2, 0)]), -1)
        self.assertEqual(last_server_overlapping([(1, 1)], [], wait=True), -1)

    def test_bad_input(self):
        for cars, calls in [
            ([(1, 1)], [(2, 2, 0)]),
            ([(1, 1)], [(2, 3, -1)]),
            ([(1, 1)], [(2, 3, 2), (2, 3, 1)]),
            ([(1, None)], []),
            ([(1, 1)], [(2, "3", 0)]),
        ]:
            with self.subTest(cars=cars, calls=calls):
                with self.assertRaises(ValueError):
                    last_server_overlapping(cars, calls)

    def test_random(self):
        rng = random.Random(31)
        for _ in range(1500):
            cars = [(rng.randint(1, 9), rng.randint(1, 9)) for _ in range(rng.randint(1, 3))]
            time, calls = 0, []
            for _ in range(rng.randint(1, 7)):
                time += rng.choice([0, 1, 1, 2, 5, 9])
                calls.append((*rng.sample(range(1, 10), 2), time))
            slow_calls = [(a, "up" if b > a else "down", b, t) for a, b, t in calls]
            for wait in (False, True):
                with self.subTest(cars=cars, calls=calls, wait=wait):
                    self.assertEqual(
                        last_server_overlapping(cars, calls, wait=wait),
                        slow_last(cars, slow_calls, wait),
                    )


if __name__ == "__main__":
    unittest.main()
