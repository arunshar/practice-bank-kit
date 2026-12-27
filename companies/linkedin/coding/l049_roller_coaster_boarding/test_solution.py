import random
import time
import unittest
from itertools import permutations

from solution import (
    RULES,
    Coaster,
    min_rides_any_order,
    riders_with_rejoin,
    simulate,
    simulate_with_arrivals,
    simulate_with_skipping,
    total_time,
)

GROUPS = [5, 3, 4, 2, 6, 1]


def main_coaster():
    return Coaster(seats_per_row=4, rows=3, ride_time=5, turnaround_time=2)


def try_to_seat(grid, size, rule, seats):
    """Seat one group on a grid of per-row used-seat counts, or return False."""
    if rule == "own_rows":
        empty = [r for r, used in enumerate(grid) if used == 0]
        chosen = []
        while size > 0:
            if not empty:
                return False
            chosen.append((empty.pop(0), min(size, seats)))
            size -= seats
        for row, count in chosen:
            grid[row] = count
        return True
    if rule == "share_rows":
        if sum(seats - used for used in grid) < size:
            return False
        for row in range(len(grid)):
            taken = min(size, seats - grid[row])
            grid[row] += taken
            size -= taken
        return True
    # same_row: the loader never goes back to a row before the last used one.
    used_rows = [r for r, used in enumerate(grid) if used]
    for row in range(used_rows[-1] if used_rows else 0, len(grid)):
        if grid[row] + size <= seats:
            grid[row] += size
            return True
    return False


def slow_rides(seats, rows, groups, rule="own_rows", skip=False):
    """Build each ride seat by seat, walking the line from the front."""
    line = list(range(len(groups)))
    rides = []
    while line:
        grid = [0] * rows
        ride = []
        for index in line:
            if try_to_seat(grid, groups[index], rule, seats):
                ride.append(index)
            elif not skip:
                break
        assert ride
        line = [index for index in line if index not in ride]
        rides.append(tuple(ride))
    return tuple(rides)


def slow_split(seats, rows, groups):
    """Move one person at a time."""
    people = [i for i, size in enumerate(groups) for _ in range(size)]
    capacity = seats * rows
    rides = []
    for k in range(0, len(people), capacity):
        rides.append(tuple(sorted(set(people[k : k + capacity]))))
    return tuple(rides)


def fewest_in_order(needs, budget):
    """Try every way to cut the line into consecutive rides."""
    n = len(needs)
    best = n
    for cuts in range(1 << max(0, n - 1)):
        loads = [0]
        for i, need in enumerate(needs):
            loads[-1] += need
            if i < n - 1 and cuts >> i & 1:
                loads.append(0)
        if max(loads) <= budget:
            best = min(best, len(loads))
    return best


class BaseTests(unittest.TestCase):
    def test_main_example(self):
        report = simulate(main_coaster(), GROUPS)
        self.assertEqual(report.rides, ((0, 1), (2, 3), (4, 5)))
        self.assertEqual(report.ride_starts, (0, 7, 14))
        self.assertEqual(report.ride_count, 3)
        self.assertEqual(report.total_time, 19)
        self.assertAlmostEqual(report.seat_utilization, 21 / 36)
        self.assertEqual(report.wait_times, (0, 0, 7, 7, 14, 14))

    def test_no_groups(self):
        for rule in RULES:
            report = simulate(main_coaster(), [], rule)
            self.assertEqual(report.rides, ())
            self.assertEqual(report.ride_starts, ())
            self.assertEqual(report.ride_count, 0)
            self.assertEqual(report.total_time, 0)
            self.assertEqual(report.seat_utilization, 0.0)
            self.assertEqual(report.wait_times, ())

    def test_single_group_that_fills_the_train(self):
        report = simulate(main_coaster(), [12])
        self.assertEqual(report.ride_count, 1)
        self.assertEqual(report.total_time, 5)
        self.assertEqual(report.seat_utilization, 1.0)

    def test_exact_row_boundary(self):
        coaster = main_coaster()
        self.assertEqual(simulate(coaster, [4, 8]).ride_count, 1)
        self.assertEqual(simulate(coaster, [5, 8]).ride_count, 2)

    def test_zero_turnaround(self):
        report = simulate(Coaster(1, 1, 3, 0), [1, 1])
        self.assertEqual(report.ride_starts, (0, 3))
        self.assertEqual(report.total_time, 6)

    def test_bad_coaster(self):
        for values in [
            (0, 3, 5, 2), (4, 0, 5, 2), (4, 3, 0, 2), (4, 3, 5, -1),
            (-4, 3, 5, 2), (4, 2.5, 5, 2), (True, 3, 5, 2), ("4", 3, 5, 2),
        ]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                Coaster(*values)

    def test_bad_groups(self):
        coaster = main_coaster()
        for bad in ([3, 0], [-1], [2.0], [True], ["2"]):
            for rule in RULES:
                with self.subTest(bad=bad, rule=rule):
                    with self.assertRaises(ValueError):
                        simulate(coaster, bad, rule)
            with self.assertRaises(ValueError):
                simulate_with_skipping(coaster, bad)
            with self.assertRaises(ValueError):
                simulate_with_arrivals(coaster, bad, [0] * len(bad))
            with self.assertRaises(ValueError):
                min_rides_any_order(coaster, bad)
            with self.assertRaises(ValueError):
                riders_with_rejoin(coaster, bad, 1)

    def test_group_that_can_never_ride(self):
        coaster = main_coaster()
        for rule in ("own_rows", "share_rows"):
            self.assertEqual(simulate(coaster, [12], rule).ride_count, 1)
            with self.assertRaises(ValueError):
                simulate(coaster, [1, 13], rule)
        self.assertEqual(simulate(coaster, [4], "same_row").ride_count, 1)
        with self.assertRaises(ValueError):
            simulate(coaster, [1, 5], "same_row")
        with self.assertRaises(ValueError):
            simulate_with_skipping(coaster, [1, 13])
        with self.assertRaises(ValueError):
            simulate_with_arrivals(coaster, [13], [0])
        with self.assertRaises(ValueError):
            min_rides_any_order(coaster, [13])
        with self.assertRaises(ValueError):
            riders_with_rejoin(coaster, [13], 0)

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            simulate(main_coaster(), [1], "vip")

    def test_input_is_not_changed(self):
        groups = list(GROUPS)
        simulate(main_coaster(), groups)
        simulate_with_skipping(main_coaster(), groups)
        self.assertEqual(groups, GROUPS)


class TotalTimeTests(unittest.TestCase):
    def test_both_readings(self):
        self.assertEqual(total_time(3, 5, 2), 19)
        self.assertEqual(total_time(3, 5, 2, charge_every_ride=True), 21)
        self.assertEqual(total_time(1, 5, 2), 5)
        self.assertEqual(total_time(1, 5, 2, charge_every_ride=True), 7)
        self.assertEqual(total_time(0, 5, 2), 0)
        self.assertEqual(total_time(0, 5, 2, charge_every_ride=True), 0)

    def test_bad_values(self):
        for values in [(-1, 5, 2), (1, 0, 2), (1, 5, -1)]:
            with self.assertRaises(ValueError):
                total_time(*values)


class RuleTests(unittest.TestCase):
    def test_share_rows_example(self):
        report = simulate(main_coaster(), GROUPS, "share_rows")
        self.assertEqual(report.rides, ((0, 1, 2), (3, 4, 5)))
        self.assertEqual(report.total_time, 12)
        self.assertAlmostEqual(report.seat_utilization, 21 / 24)

    def test_same_row_example(self):
        report = simulate(Coaster(4, 2, 5, 2), [3, 2, 1, 2], "same_row")
        self.assertEqual(report.rides, ((0, 1, 2), (3,)))
        self.assertAlmostEqual(report.seat_utilization, 0.5)

    def test_split_example(self):
        report = simulate(Coaster(2, 2, 5, 2), [3, 6, 1], "split")
        self.assertEqual(report.rides, ((0, 1), (1,), (1, 2)))
        self.assertEqual(report.wait_times, (0, 14, 14))
        self.assertAlmostEqual(report.seat_utilization, 10 / 12)

    def test_random_against_seat_by_seat_model(self):
        rng = random.Random(49)
        for _ in range(1500):
            seats, rows = rng.randint(1, 5), rng.randint(1, 5)
            coaster = Coaster(seats, rows, rng.randint(1, 9), rng.randint(0, 4))
            step = coaster.ride_time + coaster.turnaround_time
            for rule in RULES:
                top = seats if rule == "same_row" else seats * rows
                if rule == "split":
                    top *= 3
                groups = [rng.randint(1, top) for _ in range(rng.randint(0, 9))]
                if rule == "split":
                    expected = slow_split(seats, rows, groups)
                else:
                    expected = slow_rides(seats, rows, groups, rule)
                report = simulate(coaster, groups, rule)
                self.assertEqual(report.rides, expected)
                count = len(expected)
                self.assertEqual(report.ride_count, count)
                self.assertEqual(
                    report.total_time,
                    total_time(count, coaster.ride_time, coaster.turnaround_time),
                )
                offered = count * seats * rows
                self.assertAlmostEqual(
                    report.seat_utilization,
                    sum(groups) / offered if offered else 0.0,
                )
                waits = tuple(
                    step * max(k for k, ride in enumerate(expected) if i in ride)
                    for i in range(len(groups))
                )
                self.assertEqual(report.wait_times, waits)

    def test_fewest_rides_among_ordered_schedules(self):
        rng = random.Random(50)
        for _ in range(300):
            seats, rows = rng.randint(1, 4), rng.randint(1, 6)
            groups = [
                rng.randint(1, seats * rows) for _ in range(rng.randint(1, 8))
            ]
            needs = [-(-size // seats) for size in groups]
            report = simulate(Coaster(seats, rows, 1, 0), groups)
            self.assertEqual(report.ride_count, fewest_in_order(needs, rows))


class SkippingTests(unittest.TestCase):
    def test_example(self):
        coaster = main_coaster()
        self.assertEqual(simulate(coaster, [8, 8, 4, 4]).ride_count, 3)
        report = simulate_with_skipping(coaster, [8, 8, 4, 4])
        self.assertEqual(report.rides, ((0, 2), (1, 3)))
        self.assertEqual(report.total_time, 12)
        self.assertEqual(report.seat_utilization, 1.0)
        self.assertEqual(report.wait_times, (0, 7, 0, 7))

    def test_no_groups(self):
        self.assertEqual(simulate_with_skipping(main_coaster(), []).rides, ())

    def test_small_group_goes_back_to_the_first_ride(self):
        # Every size-3 group opens a ride, and each later 1 fills the earliest.
        report = simulate_with_skipping(Coaster(1, 4, 5, 2), [3] * 5 + [1] * 5)
        self.assertEqual(report.rides, tuple((k, k + 5) for k in range(5)))

    def test_random(self):
        rng = random.Random(51)
        for _ in range(1500):
            seats, rows = rng.randint(1, 4), rng.randint(1, 7)
            groups = [
                rng.randint(1, seats * rows) for _ in range(rng.randint(0, 12))
            ]
            coaster = Coaster(seats, rows, 3, 1)
            report = simulate_with_skipping(coaster, groups)
            self.assertEqual(
                report.rides, slow_rides(seats, rows, groups, skip=True)
            )
            # No group starts later than it does in the strict line.
            strict = simulate(coaster, groups)
            for fast, slow in zip(report.wait_times, strict.wait_times):
                self.assertLessEqual(fast, slow)


class ArrivalTests(unittest.TestCase):
    def test_example(self):
        report = simulate_with_arrivals(main_coaster(), [5, 3, 4], [0, 3, 20])
        self.assertEqual(report.rides, ((0,), (1,), (2,)))
        self.assertEqual(report.ride_starts, (0, 7, 20))
        self.assertEqual(report.total_time, 25)
        self.assertEqual(report.wait_times, (0, 4, 0))
        self.assertAlmostEqual(report.seat_utilization, 12 / 36)

    def test_arrival_exactly_at_the_start_boards(self):
        coaster = main_coaster()
        report = simulate_with_arrivals(coaster, [4, 4, 4], [0, 7, 7])
        self.assertEqual(report.rides, ((0,), (1, 2)))
        report = simulate_with_arrivals(coaster, [4, 4, 4], [0, 7, 8])
        self.assertEqual(report.rides, ((0,), (1,), (2,)))

    def test_late_first_group(self):
        report = simulate_with_arrivals(main_coaster(), [1], [9])
        self.assertEqual(report.ride_starts, (9,))
        self.assertEqual(report.total_time, 14)

    def test_bad_arrivals(self):
        for arrivals in ([0], [0, -1], [3, 2], [0, 1.5]):
            with self.assertRaises(ValueError):
                simulate_with_arrivals(main_coaster(), [1, 1], arrivals)

    def test_random_against_clock_ticks(self):
        rng = random.Random(52)
        for _ in range(500):
            seats, rows = rng.randint(1, 3), rng.randint(1, 4)
            coaster = Coaster(seats, rows, rng.randint(1, 5), rng.randint(0, 3))
            n = rng.randint(0, 8)
            groups = [rng.randint(1, seats * rows) for _ in range(n)]
            arrivals = sorted(rng.randint(0, 25) for _ in range(n))
            rides, starts, line, clock, busy_until = [], [], list(range(n)), 0, 0
            while line:
                here = [i for i in line if arrivals[i] <= clock]
                if here and clock >= busy_until:
                    ride = slow_rides(seats, rows, [groups[i] for i in here])[0]
                    ride = tuple(here[k] for k in ride)
                    rides.append(ride)
                    starts.append(clock)
                    line = [i for i in line if i not in ride]
                    busy_until = (
                        clock + coaster.ride_time + coaster.turnaround_time
                    )
                clock += 1
            report = simulate_with_arrivals(coaster, groups, arrivals)
            self.assertEqual(report.rides, tuple(rides))
            self.assertEqual(report.ride_starts, tuple(starts))
            self.assertEqual(
                report.total_time, starts[-1] + coaster.ride_time if n else 0
            )
            waits = [0] * n
            for ride, start in zip(rides, starts):
                for i in ride:
                    waits[i] = start - arrivals[i]
            self.assertEqual(report.wait_times, tuple(waits))

    def test_all_at_zero_matches_the_base(self):
        coaster = main_coaster()
        self.assertEqual(
            simulate_with_arrivals(coaster, GROUPS, [0] * 6),
            simulate(coaster, GROUPS),
        )


class AnyOrderTests(unittest.TestCase):
    def test_example(self):
        coaster = Coaster(1, 4, 5, 2)
        self.assertEqual(simulate_with_skipping(coaster, [1, 2, 3, 2]).ride_count, 3)
        self.assertEqual(min_rides_any_order(coaster, [1, 2, 3, 2]), 2)

    def test_edges(self):
        self.assertEqual(min_rides_any_order(main_coaster(), []), 0)
        self.assertEqual(min_rides_any_order(main_coaster(), [12]), 1)
        self.assertEqual(min_rides_any_order(main_coaster(), [1] * 16), 6)
        with self.assertRaises(ValueError):
            min_rides_any_order(main_coaster(), [1] * 17)

    def test_random_against_all_orders(self):
        rng = random.Random(53)
        for _ in range(120):
            seats, rows = rng.randint(1, 3), rng.randint(1, 8)
            groups = [
                rng.randint(1, seats * rows) for _ in range(rng.randint(1, 6))
            ]
            coaster = Coaster(seats, rows, 1, 0)
            expected = min(
                len(slow_rides(seats, rows, order))
                for order in set(permutations(groups))
            )
            self.assertEqual(min_rides_any_order(coaster, groups), expected)


class RejoinTests(unittest.TestCase):
    def test_example(self):
        carried = [riders_with_rejoin(main_coaster(), GROUPS, k) for k in range(5)]
        self.assertEqual(carried, [0, 8, 14, 21, 29])

    def test_group_rides_once_per_ride(self):
        self.assertEqual(riders_with_rejoin(main_coaster(), [2, 1], 10), 30)

    def test_first_ride_outside_the_cycle(self):
        # Needs 3, 1, 1, 2 on four rows: the rides start at groups 0, 2, 0, ...
        coaster = Coaster(1, 4, 1, 0)
        self.assertEqual(
            [riders_with_rejoin(coaster, [3, 1, 1, 2], k) for k in range(5)],
            [0, 4, 7, 11, 14],
        )
        # Groups 1, 2, 2, 1, 1 on three rows: the front visits 0, 2, 4, 1, 2, ...
        coaster = Coaster(1, 3, 1, 0)
        line, carried = [1, 2, 2, 1, 1], [0]
        for _ in range(30):
            count = len(slow_rides(1, 3, line)[0])
            carried.append(carried[-1] + sum(line[:count]))
            line = line[count:] + line[:count]
        for k, expected in enumerate(carried):
            self.assertEqual(
                riders_with_rejoin(coaster, [1, 2, 2, 1, 1], k), expected
            )

    def test_edges(self):
        self.assertEqual(riders_with_rejoin(main_coaster(), [], 5), 0)
        with self.assertRaises(ValueError):
            riders_with_rejoin(main_coaster(), [1], -1)

    def test_huge_limit(self):
        # Three rides carry 21 people and bring the line back to its start.
        limit = 3 * 10**15 + 1
        self.assertEqual(
            riders_with_rejoin(main_coaster(), GROUPS, limit), 21 * 10**15 + 8
        )

    def test_random_against_a_real_line(self):
        rng = random.Random(54)
        for _ in range(1000):
            seats, rows = rng.randint(1, 3), rng.randint(1, 8)
            groups = [
                rng.randint(1, seats * rows) for _ in range(rng.randint(1, 8))
            ]
            limit = rng.randint(0, 40)
            line, carried = list(groups), 0
            for _ in range(limit):
                count = len(slow_rides(seats, rows, line)[0])
                carried += sum(line[:count])
                line = line[count:] + line[:count]
            self.assertEqual(
                riders_with_rejoin(Coaster(seats, rows, 1, 0), groups, limit),
                carried,
            )


class ScaleTests(unittest.TestCase):
    def test_large_line(self):
        rng = random.Random(55)
        coaster = Coaster(4, 50, 5, 2)
        groups = [rng.randint(1, 200) for _ in range(50_000)]
        began = time.perf_counter()
        strict = simulate(coaster, groups)
        skipping = simulate_with_skipping(coaster, groups)
        riders_with_rejoin(coaster, groups, 10**12)
        self.assertLess(time.perf_counter() - began, 5)
        self.assertLessEqual(skipping.ride_count, strict.ride_count)


if __name__ == "__main__":
    unittest.main()
