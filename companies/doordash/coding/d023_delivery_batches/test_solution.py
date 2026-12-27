"""Tests for d023: fewest batches under a capacity and a time window."""
import random
import unittest

from solution import (
    MAX_ANY_GROUP_ITEMS,
    LiveBatcher,
    batch_sized_in_order,
    batch_timepoints,
    count_batches,
    count_sized_batches,
    plan_dispatches,
)

ODD = [1, 3, 5, 7, 9]


def fewest_groups(items, is_valid):
    """Try every way to split items into groups. Subsets of valid groups are valid."""
    best = len(items)

    def place(position, groups):
        nonlocal best
        if position == len(items):
            best = min(best, len(groups))
            return
        for group in groups:
            group.append(items[position])
            if is_valid(group):
                place(position + 1, groups)
            group.pop()
        groups.append([items[position]])
        place(position + 1, groups)
        groups.pop()

    place(0, [])
    return best


def fewest_runs(items, is_valid):
    """Try every way to cut a list into runs of neighbors."""
    best = len(items)
    for cuts in range(1 << max(0, len(items) - 1)):
        runs = [[items[0]]] if items else []
        for i in range(1, len(items)):
            if cuts >> (i - 1) & 1:
                runs.append([])
            runs[-1].append(items[i])
        if all(is_valid(run) for run in runs):
            best = min(best, len(runs))
    return best


def sized_valid(capacity, window):
    def check(group):
        times = [t for t, _ in group]
        return sum(s for _, s in group) <= capacity and max(times) - min(times) <= window

    return check


class BaseTests(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            (ODD, 3, 4, [[1, 3, 5], [7, 9]]),
            (ODD, 2, 4, [[1, 3], [5, 7], [9]]),
            (ODD, 3, 3, [[1, 3], [5, 7], [9]]),
            ([5, 1, 3], 3, 4, [[1, 3, 5]]),
            ([2, 2, 2], 2, 0, [[2, 2], [2]]),
            ([], 3, 4, []),
        ]
        for times, capacity, window, expected in cases:
            with self.subTest(times=times, capacity=capacity, window=window):
                self.assertEqual(batch_timepoints(times, capacity, window), expected)
                self.assertEqual(count_batches(times, capacity, window), len(expected))

    def test_gap_of_exactly_window_is_allowed(self):
        self.assertEqual(count_batches([0, 4], 2, 4), 1)
        self.assertEqual(count_batches([0, 5], 2, 4), 2)

    def test_window_counts_from_the_first_item(self):
        self.assertEqual(count_batches([0, 3, 6], 3, 3), 2)

    def test_exact_capacity(self):
        self.assertEqual(count_batches([1, 1, 1], 3, 5), 1)
        self.assertEqual(count_batches([1, 1, 1, 1], 3, 5), 2)
        self.assertEqual(count_batches([1, 1, 1], 1, 5), 3)

    def test_zero_window(self):
        self.assertEqual(count_batches([1, 2, 1, 2], 9, 0), 2)

    def test_negative_times(self):
        self.assertEqual(batch_timepoints([1, -3, -1], 3, 2), [[-3, -1], [1]])

    def test_window_not_tied_to_clock_buckets(self):
        self.assertEqual(count_batches([1, 2], 2, 1), 1)

    def test_simple_lower_bounds_can_both_be_too_small(self):
        self.assertEqual(count_batches([0, 0, 0, 10], 2, 1), 3)

    def test_input_is_not_changed(self):
        times = [5, 1, 3]
        batch_timepoints(times, 2, 2)
        self.assertEqual(times, [5, 1, 3])

    def test_bad_values(self):
        bad = [
            ([1], 0, 1), ([1], -1, 1), ([1], 1, -1), ([], 0, 1), ([], 1, -1),
            ([1.5], 1, 1), ([True], 1, 1), (["1"], 1, 1), ([1], True, 1),
            ([1], 2.0, 1), ([1], 1, 1.0), ([1], 1, False),
        ]
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    batch_timepoints(*args)
                with self.assertRaises(ValueError):
                    count_batches(*args)

    def test_random_against_all_groupings(self):
        rng = random.Random(23)
        for _ in range(400):
            times = [rng.randint(-4, 8) for _ in range(rng.randint(0, 7))]
            capacity, window = rng.randint(1, 4), rng.randint(0, 6)
            batches = batch_timepoints(times, capacity, window)
            self.assertEqual([t for b in batches for t in b], sorted(times))
            for batch in batches:
                self.assertTrue(1 <= len(batch) <= capacity)
                self.assertLessEqual(batch[-1] - batch[0], window)
            expected = fewest_groups(
                times, lambda g: len(g) <= capacity and max(g) - min(g) <= window
            )
            self.assertEqual(len(batches), expected)

    def test_large_input(self):
        self.assertEqual(count_batches(range(200_000), 7, 9), 28_572)
        self.assertEqual(count_batches(range(200_000), 50, 9), 20_000)


class LiveTests(unittest.TestCase):
    def test_full_batch_closes_at_once(self):
        live = LiveBatcher(2, 10)
        self.assertIsNone(live.add(1))
        self.assertEqual(live.add(2), [1, 2])
        self.assertIsNone(live.flush())

    def test_capacity_one(self):
        live = LiveBatcher(1, 10)
        self.assertEqual(live.add(1), [1])
        self.assertEqual(live.add(1), [1])

    def test_expired_batch_closes_on_next_arrival(self):
        live = LiveBatcher(3, 4)
        self.assertIsNone(live.add(1))
        self.assertIsNone(live.add(5))
        self.assertEqual(live.add(6), [1, 5])
        self.assertEqual(live.flush(), [6])

    def test_advance_closes_only_after_the_window(self):
        live = LiveBatcher(3, 4)
        self.assertIsNone(live.advance(0))
        live.add(1)
        self.assertIsNone(live.advance(5))
        self.assertEqual(live.advance(6), [1])
        self.assertIsNone(live.advance(20))

    def test_time_cannot_go_back(self):
        live = LiveBatcher(3, 4)
        live.add(5)
        for call in (live.add, live.advance):
            with self.assertRaises(ValueError):
                call(4)
        live.advance(7)
        with self.assertRaises(ValueError):
            live.add(6)
        self.assertIsNone(live.add(7))
        self.assertEqual(live.flush(), [5, 7])
        with self.assertRaises(ValueError):
            live.add(6)
        self.assertIsNone(live.add(8))

    def test_bad_values(self):
        for args in [(0, 1), (1, -1), (True, 1), (1, 0.5)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                LiveBatcher(*args)
        live = LiveBatcher(2, 2)
        live.add(1)
        for value in (True, 1.5, None):
            with self.assertRaises(ValueError):
                live.add(value)
            with self.assertRaises(ValueError):
                live.advance(value)
        self.assertEqual(live.flush(), [1])

    def test_random_matches_the_offline_count(self):
        rng = random.Random(24)
        for _ in range(300):
            times = sorted(rng.randint(0, 20) for _ in range(rng.randint(0, 15)))
            capacity, window = rng.randint(1, 4), rng.randint(0, 6)
            live = LiveBatcher(capacity, window)
            closed = [live.add(t) for t in times] + [live.flush()]
            closed = [batch for batch in closed if batch is not None]
            self.assertEqual([t for b in closed for t in b], times)
            for batch in closed:
                self.assertLessEqual(len(batch), capacity)
                self.assertLessEqual(batch[-1] - batch[0], window)
            self.assertEqual(len(closed), count_batches(times, capacity, window))


    def test_random_matches_the_offline_batches_with_clock_reports(self):
        rng = random.Random(28)
        for _ in range(300):
            times = sorted(rng.randint(-10, 10) for _ in range(rng.randint(0, 15)))
            capacity, window = rng.randint(1, 4), rng.randint(0, 6)
            live = LiveBatcher(capacity, window)
            closed = []
            for t in times:
                # A clock report just before an arrival must not change the batches.
                if rng.random() < 0.5:
                    closed.append(live.advance(t))
                closed.append(live.add(t))
            closed.append(live.flush())
            self.assertEqual(
                [batch for batch in closed if batch is not None],
                batch_timepoints(times, capacity, window),
            )


class SizedTests(unittest.TestCase):
    ITEMS = [(0, 3), (0, 3), (0, 2), (0, 2)]

    def test_question_example(self):
        self.assertEqual(
            batch_sized_in_order(self.ITEMS, 5, 0),
            [[(0, 3)], [(0, 3), (0, 2)], [(0, 2)]],
        )
        self.assertEqual(count_sized_batches(self.ITEMS, 5, 0), 2)

    def test_empty(self):
        self.assertEqual(batch_sized_in_order([], 5, 0), [])
        self.assertEqual(count_sized_batches([], 5, 0), 0)

    def test_window_edge(self):
        for last, expected in [(4, 1), (5, 2)]:
            items = [(last, 1), (0, 1)]
            self.assertEqual(len(batch_sized_in_order(items, 2, 4)), expected)
            self.assertEqual(count_sized_batches(items, 2, 4), expected)

    def test_equal_times_keep_input_order(self):
        self.assertEqual(
            batch_sized_in_order([(1, 1), (0, 4), (0, 2)], 9, 0),
            [[(0, 4), (0, 2)], [(1, 1)]],
        )

    def test_bad_values(self):
        for function in (batch_sized_in_order, count_sized_batches):
            for args in [
                ([(0, 0)], 5, 0), ([(0, -1)], 5, 0), ([(0, 6)], 5, 0),
                ([(0, True)], 5, 0), ([(0.5, 1)], 5, 0), ([], 0, 0), ([], 1, -1),
            ]:
                with self.subTest(function=function, args=args):
                    with self.assertRaises(ValueError):
                        function(*args)
            with self.subTest(function=function):
                self.assertTrue(function([(0, 5)], 5, 0))

    def test_item_limit(self):
        items = [(0, 1)] * MAX_ANY_GROUP_ITEMS
        self.assertEqual(count_sized_batches(items, MAX_ANY_GROUP_ITEMS, 0), 1)
        with self.assertRaises(ValueError):
            count_sized_batches(items + [(0, 1)], 5, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(250):
            capacity, window = rng.randint(1, 7), rng.randint(0, 5)
            items = [
                (rng.randint(0, 8), rng.randint(1, capacity))
                for _ in range(rng.randint(0, 7))
            ]
            valid = sized_valid(capacity, window)
            in_order = sorted(items, key=lambda item: item[0])
            batches = batch_sized_in_order(items, capacity, window)
            self.assertEqual([i for b in batches for i in b], in_order)
            self.assertTrue(all(valid(batch) for batch in batches))
            self.assertEqual(len(batches), fewest_runs(in_order, valid))
            self.assertEqual(
                count_sized_batches(items, capacity, window), fewest_groups(items, valid)
            )


class DispatchTests(unittest.TestCase):
    def check_plan(self, orders, capacity, plan):
        served = sorted(index for _, group in plan for index in group)
        self.assertEqual(served, list(range(len(orders))))
        times = [time for time, _ in plan]
        self.assertEqual(times, sorted(times))
        for time, group in plan:
            self.assertTrue(1 <= len(group) <= capacity)
            for index in group:
                self.assertTrue(orders[index][0] <= time <= orders[index][1])

    def test_question_example(self):
        orders = [(0, 10), (1, 2), (2, 6), (9, 12)]
        plan = plan_dispatches(orders, 2)
        self.check_plan(orders, 2, plan)
        self.assertEqual(len(plan), 2)

    def test_empty(self):
        self.assertEqual(plan_dispatches([], 2), [])

    def test_touching_ends_can_share(self):
        self.assertEqual(len(plan_dispatches([(0, 3), (3, 5)], 2)), 1)
        self.assertEqual(len(plan_dispatches([(0, 3), (4, 5)], 2)), 2)

    def test_same_moment_can_hold_two_dispatches(self):
        orders = [(1, 1)] * 3
        plan = plan_dispatches(orders, 2)
        self.check_plan(orders, 2, plan)
        self.assertEqual(len(plan), 2)

    def test_bad_values(self):
        for args in [([], 0), ([(3, 2)], 1), ([(0, 1.5)], 1), ([(True, 2)], 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                plan_dispatches(*args)

    def test_random_against_all_groupings(self):
        rng = random.Random(26)
        for _ in range(400):
            orders = []
            for _ in range(rng.randint(0, 7)):
                ready = rng.randint(0, 9)
                orders.append((ready, ready + rng.randint(0, 6)))
            capacity = rng.randint(1, 4)
            plan = plan_dispatches(orders, capacity)
            self.check_plan(orders, capacity, plan)
            expected = fewest_groups(
                orders,
                lambda g: len(g) <= capacity
                and max(r for r, _ in g) <= min(d for _, d in g),
            )
            self.assertEqual(len(plan), expected)

    def test_negative_times_and_late_urgent_order(self):
        # The order that becomes ready last has the earliest deadline.
        orders = [(-9, 5), (-8, 4), (-3, -2), (-2, 9)]
        plan = plan_dispatches(orders, 2)
        self.check_plan(orders, 2, plan)
        self.assertEqual(len(plan), 2)
        self.assertEqual(plan[0], (-2, [2, 1]))

    def test_equal_length_ranges_match_the_base_problem(self):
        rng = random.Random(27)
        for _ in range(100):
            times = [rng.randint(0, 40) for _ in range(rng.randint(0, 25))]
            capacity, window = rng.randint(1, 4), rng.randint(0, 8)
            orders = [(t, t + window) for t in times]
            self.assertEqual(
                len(plan_dispatches(orders, capacity)),
                count_batches(times, capacity, window),
            )


if __name__ == "__main__":
    unittest.main()
