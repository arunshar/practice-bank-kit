import itertools
import random
import unittest

from solution import (
    InformTimeTracker,
    arrival_times,
    find_cycle,
    max_inform_time,
    one_at_a_time_inform_time,
    slowest_chain,
    solve,
)

# Example 3 of question.md: a valid tree in which the leaves have times too.
TREE = [-1, 0, 0, 1, 1, 2]
TIMES = [3, 5, 1, 9, 9, 9]


def brute_times(n, manager, inform_time):
    """Climb from every employee. Return None for an invalid hierarchy."""
    if any(m < -1 or m >= n for m in manager) or manager.count(-1) != 1:
        return None
    result = []
    for employee in range(n):
        total, node, steps = 0, manager[employee], 0
        while node != -1:
            total += inform_time[node]
            node = manager[node]
            steps += 1
            if steps > n:
                return None
        result.append(total)
    return result


def brute_cycle(n, manager):
    """Try each label in order and see whether its own chain comes back."""
    for start in range(n):
        path, node = [start], manager[start]
        while 0 <= node < n and node != start and len(path) <= n:
            path.append(node)
            node = manager[node]
        if node == start:
            return path
    return []


def brute_one_at_a_time(n, manager, inform_time):
    def need(employee):
        rests = [need(c) for c in range(n) if manager[c] == employee]
        return min(
            max([0] + [(k + 1) * inform_time[employee] + r for k, r in enumerate(p)])
            for p in itertools.permutations(rests)
        )

    return need(manager.index(-1))


def random_tree(rng, n):
    """A valid manager list with shuffled labels."""
    labels = list(range(n))
    rng.shuffle(labels)
    manager = [-1] * n
    for i in range(1, n):
        manager[labels[i]] = labels[rng.randrange(i)]
    return manager


class BaseProblem(unittest.TestCase):
    def test_source_example_1(self):
        self.assertEqual(max_inform_time(6, [2, 2, -1, 2, 2, 2], [0, 0, 1, 0, 0, 0]), 1)

    def test_source_example_2_cycle(self):
        self.assertEqual(max_inform_time(4, [1, 2, 0, -1], [0, 0, 0, 0]), -1)

    def test_example_3_leaf_time_is_left_out(self):
        self.assertEqual(max_inform_time(6, TREE, TIMES), 8)

    def test_single_employee(self):
        self.assertEqual(max_inform_time(1, [-1], [7]), 0)

    def test_all_times_zero_is_valid(self):
        self.assertEqual(max_inform_time(3, [-1, 0, 1], [0, 0, 0]), 0)

    def test_root_count(self):
        self.assertEqual(max_inform_time(3, [-1, -1, 0], [1, 1, 1]), -1)
        self.assertEqual(max_inform_time(2, [1, 0], [1, 1]), -1)

    def test_self_manager(self):
        self.assertEqual(max_inform_time(1, [0], [1]), -1)
        self.assertEqual(max_inform_time(2, [-1, 1], [1, 1]), -1)

    def test_manager_range(self):
        self.assertEqual(max_inform_time(2, [-1, 2], [1, 1]), -1)
        self.assertEqual(max_inform_time(2, [-1, -2], [1, 1]), -1)
        # -2 would index a real employee from the end of a Python list.
        self.assertEqual(max_inform_time(3, [-1, 0, -2], [1, 1, 1]), -1)
        self.assertEqual(max_inform_time(2, [1, -1], [1, 4]), 4)

    def test_people_below_a_cycle(self):
        self.assertEqual(max_inform_time(5, [-1, 2, 1, 2, 3], [1] * 5), -1)

    def test_wrong_lengths(self):
        self.assertEqual(max_inform_time(2, [-1], [1, 1]), -1)
        self.assertEqual(max_inform_time(2, [-1, 0], [1]), -1)
        self.assertEqual(max_inform_time(2, [-1, 0, 0], [1, 1, 1]), -1)

    def test_malformed_arguments(self):
        for args in (
            (0, [], []),
            (-1, [], []),
            (True, [-1], [0]),
            (2, [-1, 0], [1, -1]),
            (2, [-1, 0.0], [1, 1]),
            (2, [-1, False], [1, 1]),
            (2, [-1, None], [1, 1]),
            (2, [-1, 0], ["1", 1]),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                max_inform_time(*args)

    def test_inputs_are_not_changed(self):
        manager, times = list(TREE), list(TIMES)
        max_inform_time(6, manager, times)
        one_at_a_time_inform_time(6, manager, times)
        InformTimeTracker(6, manager, times).set_time(0, 50)
        self.assertEqual((manager, times), (TREE, TIMES))

    def test_long_chain_at_the_limit(self):
        n = 200_000
        manager = list(range(-1, n - 1))
        self.assertEqual(max_inform_time(n, manager, [10_000] * n), 1_999_990_000)

    def test_large_cycle(self):
        n = 200_000
        manager = [-1] + list(range(2, n)) + [1]
        self.assertEqual(max_inform_time(n, manager, [1] * n), -1)


    def test_root_with_the_largest_label(self):
        n = 200_000
        manager = list(range(1, n)) + [-1]  # labels grow toward the root
        self.assertEqual(max_inform_time(n, manager, [1] * n), n - 1)

    def test_valid_tree_beside_two_cycles(self):
        manager = [-1, 0, 3, 2, 5, 6, 4]
        self.assertEqual(max_inform_time(7, manager, [1] * 7), -1)
        self.assertEqual(find_cycle(7, manager), [2, 3])


class TextFormat(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(solve("6\n2 2 -1 2 2 2\n0 0 1 0 0 0\n"), "1")
        self.assertEqual(solve("4\n1 2 0 -1\n0 0 0 0\n"), "-1")

    def test_blank_and_wrong_count(self):
        self.assertEqual(solve(" \n"), "")
        self.assertEqual(solve("2\n-1 0\n1"), "-1")
        self.assertEqual(solve("2\n-1 0\n1 1 1"), "-1")

    def test_bad_tokens(self):
        for text in ("x", "1 -1 \u0661", "1 -1 1_0", "1 -1 1.0", "0", "-3"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class ArrivalAndChain(unittest.TestCase):
    def test_example_3(self):
        self.assertEqual(arrival_times(6, TREE, TIMES), [0, 3, 3, 8, 8, 4])
        self.assertEqual(slowest_chain(6, TREE, TIMES), [0, 1, 3])

    def test_ties_use_the_smallest_label(self):
        self.assertEqual(slowest_chain(3, [2, 2, -1], [0, 0, 0]), [2, 0])
        self.assertEqual(slowest_chain(1, [-1], [5]), [0])

    def test_invalid(self):
        self.assertEqual(arrival_times(4, [1, 2, 0, -1], [0] * 4), [])
        self.assertEqual(slowest_chain(4, [1, 2, 0, -1], [0] * 4), [])


class Cycle(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_cycle(4, [1, 2, 0, -1]), [0, 1, 2])
        self.assertEqual(find_cycle(6, TREE), [])

    def test_smallest_label_wins(self):
        # 0 hangs below the cycle 3 -> 4 -> 3, and 1 -> 2 -> 1 is separate.
        self.assertEqual(find_cycle(5, [3, 2, 1, 4, 3]), [1, 2])

    def test_starts_at_smallest_label(self):
        # The first walk enters the cycle at label 3.
        self.assertEqual(find_cycle(4, [3, 2, 3, 1]), [1, 2, 3])

    def test_self_and_out_of_range(self):
        self.assertEqual(find_cycle(2, [-1, 1]), [1])
        self.assertEqual(find_cycle(3, [-2, 3, 1]), [])

    def test_errors(self):
        for args in ((0, []), (2, [-1]), (1, ["0"])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                find_cycle(*args)


class OneAtATime(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(one_at_a_time_inform_time(6, TREE, TIMES), 13)
        self.assertEqual(
            one_at_a_time_inform_time(6, [2, 2, -1, 2, 2, 2], [0, 0, 1, 0, 0, 0]), 5
        )

    def test_order_matters(self):
        # Employee 3 has a long call to make, so 0 must tell 3 first.
        self.assertEqual(
            one_at_a_time_inform_time(5, [-1, 0, 0, 0, 3], [1, 0, 0, 10, 0]), 11
        )

    def test_invalid_and_single(self):
        self.assertEqual(one_at_a_time_inform_time(4, [1, 2, 0, -1], [0] * 4), -1)
        self.assertEqual(one_at_a_time_inform_time(1, [-1], [9]), 0)

    def test_long_chain(self):
        n = 50_000
        self.assertEqual(
            one_at_a_time_inform_time(n, list(range(-1, n - 1)), [2] * n), 2 * (n - 1)
        )


class Tracker(unittest.TestCase):
    def test_example(self):
        tracker = InformTimeTracker(6, TREE, TIMES)
        self.assertEqual(tracker.longest(), 8)
        tracker.set_time(2, 10)
        self.assertEqual(tracker.longest(), 13)
        tracker.set_time(5, 100)  # a leaf informs nobody
        self.assertEqual(tracker.longest(), 13)
        tracker.set_time(0, 0)
        self.assertEqual(tracker.longest(), 10)

    def test_long_chain_with_raises_and_cuts(self):
        n = 100_001  # not a power of two
        tracker = InformTimeTracker(n, list(range(-1, n - 1)), [1] * n)
        self.assertEqual(tracker.longest(), n - 1)
        tracker.set_time(0, 0)
        self.assertEqual(tracker.longest(), n - 2)
        tracker.set_time(n - 2, 50)  # only the last employee hears later
        self.assertEqual(tracker.longest(), n - 2 + 49)
        tracker.set_time(n - 1, 10**9)  # the last employee has no reports
        self.assertEqual(tracker.longest(), n - 2 + 49)

    def test_errors_change_nothing(self):
        tracker = InformTimeTracker(6, TREE, TIMES)
        for args in ((-1, 5), (6, 5), (True, 5), (0, -1), (0, 1.5)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                tracker.set_time(*args)
        self.assertEqual(tracker.longest(), 8)
        with self.assertRaises(ValueError):
            InformTimeTracker(4, [1, 2, 0, -1], [0] * 4)

    def test_single(self):
        tracker = InformTimeTracker(1, [-1], [4])
        tracker.set_time(0, 9)
        self.assertEqual(tracker.longest(), 0)


class Randomized(unittest.TestCase):
    def check(self, n, manager, times):
        expected = brute_times(n, manager, times)
        msg = f"{manager} {times}"
        self.assertEqual(find_cycle(n, manager), brute_cycle(n, manager), msg)
        if expected is None:
            self.assertEqual(max_inform_time(n, manager, times), -1, msg)
            self.assertEqual(arrival_times(n, manager, times), [], msg)
            return False
        self.assertEqual(max_inform_time(n, manager, times), max(expected), msg)
        self.assertEqual(arrival_times(n, manager, times), expected, msg)
        chain = [expected.index(max(expected))]
        while manager[chain[0]] != -1:
            chain.insert(0, manager[chain[0]])
        self.assertEqual(slowest_chain(n, manager, times), chain, msg)
        return True

    def test_against_brute_force(self):
        rng = random.Random(72)
        valid = invalid = 0
        for _ in range(4000):
            n = rng.randint(1, 8)
            style = rng.randrange(3)
            if style == 0:
                manager = [rng.randint(-1, n - 1) for _ in range(n)]
            else:
                manager = random_tree(rng, n)
                if style == 1:  # damage one entry of a valid tree
                    manager[rng.randrange(n)] = rng.randint(-2, n)
            times = [rng.randint(0, 5) for _ in range(n)]
            if self.check(n, manager, times):
                valid += 1
            else:
                invalid += 1
        self.assertGreater(valid, 1000)
        self.assertGreater(invalid, 1000)

    def test_one_at_a_time_against_all_orders(self):
        rng = random.Random(1376)
        for _ in range(600):
            n = rng.randint(1, 7)
            manager = random_tree(rng, n)
            times = [rng.randint(0, 6) for _ in range(n)]
            self.assertEqual(
                one_at_a_time_inform_time(n, manager, times),
                brute_one_at_a_time(n, manager, times),
                f"{manager} {times}",
            )

    def test_tracker_against_recomputing(self):
        rng = random.Random(207)
        for _ in range(200):
            n = rng.randint(1, 20)
            manager = random_tree(rng, n)
            times = [rng.randint(0, 9) for _ in range(n)]
            tracker = InformTimeTracker(n, manager, times)
            for _ in range(20):
                employee = rng.randrange(n)
                times[employee] = rng.randint(0, 9)
                tracker.set_time(employee, times[employee])
                self.assertEqual(
                    tracker.longest(), max(brute_times(n, manager, times))
                )


if __name__ == "__main__":
    unittest.main()
