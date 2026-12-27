"""Tests for a021. The brute force lives here, so a blank exercise still imports."""

import itertools
import random
import unittest

from solution import (
    can_finish,
    course_order,
    courses_on_cycles,
    find_cycle,
    smallest_order,
)

ALL_FUNCTIONS = (can_finish, course_order, find_cycle, smallest_order, courses_on_cycles)

# name, num_courses, prerequisites, smallest valid order or None, courses on cycles
CASES = [
    ("one pair", 2, [[1, 0]], [0, 1], []),
    ("two courses need each other", 2, [[1, 0], [0, 1]], None, [0, 1]),
    ("diamond", 4, [[1, 0], [2, 0], [3, 1], [3, 2]], [0, 1, 2, 3], []),
    ("cycle with an entry and an exit", 5,
     [[1, 0], [2, 1], [3, 2], [1, 3], [4, 3]], None, [1, 2, 3]),
    ("no pairs", 3, [], [0, 1, 2], []),
    ("no courses", 0, [], [], []),
    ("one course", 1, [], [0], []),
    ("course needs itself", 1, [[0, 0]], None, [0]),
    ("self-need beside free courses", 3, [[1, 1]], None, [1]),
    ("repeated pair", 2, [[1, 0], [1, 0]], [0, 1], []),
    ("repeated pair, high label first", 2, [[0, 1], [0, 1], [0, 1]], [1, 0], []),
    ("larger label must come first", 3, [[0, 2]], [1, 2, 0], []),
    ("course released early goes first", 4, [[1, 0]], [0, 1, 2, 3], []),
    ("two separate cycles", 5, [[0, 1], [1, 0], [2, 3], [3, 2]], None, [0, 1, 2, 3]),
    ("bridge between two cycles", 5,
     [[1, 0], [0, 1], [2, 1], [3, 2], [4, 3], [3, 4]], None, [0, 1, 3, 4]),
    ("cycles that share a course", 3, [[1, 0], [0, 1], [2, 1], [1, 2]], None, [0, 1, 2]),
]


def brute_orders(n, pairs):
    """Yield every valid order, smallest first."""
    for order in itertools.permutations(range(n)):
        place = {course: i for i, course in enumerate(order)}
        if all(place[b] < place[a] for a, b in pairs):
            yield list(order)


def brute_on_cycles(n, pairs):
    """A course is on a cycle exactly when it can reach itself by at least one edge."""
    reach = [[False] * n for _ in range(n)]
    for a, b in pairs:
        reach[b][a] = True
    for k, i, j in itertools.product(range(n), repeat=3):
        reach[i][j] = reach[i][j] or (reach[i][k] and reach[k][j])
    return [c for c in range(n) if reach[c][c]]


class CourseScheduleTest(unittest.TestCase):
    def assert_valid_order(self, n, pairs, order):
        self.assertIsInstance(order, list)
        self.assertEqual(sorted(order), list(range(n)))
        place = {course: i for i, course in enumerate(order)}
        for a, b in pairs:
            self.assertLess(place[b], place[a])

    def assert_valid_cycle(self, pairs, cycle):
        self.assertIsInstance(cycle, list)
        self.assertGreater(len(cycle), 0)
        self.assertEqual(len(set(cycle)), len(cycle))
        known = {tuple(pair) for pair in pairs}
        for i, course in enumerate(cycle):
            following = cycle[(i + 1) % len(cycle)]
            self.assertIn((following, course), known)

    def check_all(self, n, pairs, smallest, on_cycles):
        self.assertIs(can_finish(n, pairs), smallest is not None)
        self.assertEqual(smallest_order(n, pairs), smallest)
        self.assertEqual(courses_on_cycles(n, pairs), on_cycles)
        if smallest is None:
            self.assertIsNone(course_order(n, pairs))
            self.assert_valid_cycle(pairs, find_cycle(n, pairs))
        else:
            self.assert_valid_order(n, pairs, course_order(n, pairs))
            self.assertEqual(find_cycle(n, pairs), [])

    def test_named_cases(self):
        for name, n, pairs, smallest, on_cycles in CASES:
            with self.subTest(name):
                self.check_all(n, pairs, smallest, on_cycles)

    def test_cycle_direction_follows_prerequisites(self):
        # 0 before 1, 1 before 2, 2 before 0. The reversed list would be wrong.
        cycle = find_cycle(3, [[1, 0], [2, 1], [0, 2]])
        self.assertIn(cycle, ([0, 1, 2], [1, 2, 0], [2, 0, 1]))

    def test_cycle_leaves_out_courses_that_lead_to_it(self):
        self.assertCountEqual(
            find_cycle(5, [[1, 0], [2, 1], [3, 2], [1, 3], [4, 3]]), [1, 2, 3])

    def test_input_is_not_changed(self):
        pairs = [[1, 0], [2, 1], [0, 2]]
        for function in ALL_FUNCTIONS:
            function(3, pairs)
            self.assertEqual(pairs, [[1, 0], [2, 1], [0, 2]])

    def test_accepts_tuples_and_a_one_time_iterator(self):
        self.assertTrue(can_finish(2, ((1, 0),)))
        self.assertEqual(course_order(2, iter([(1, 0)])), [0, 1])
        self.assertEqual(courses_on_cycles(2, iter([(1, 0), (0, 1)])), [0, 1])

    def test_bad_input(self):
        bad = [
            (-1, []), (True, []), (2.0, []), ("2", []),
            (2, [[0, 2]]), (2, [[2, 0]]), (2, [[0, -1]]), (2, [[-1, 0]]),
            (0, [[0, 0]]), (2, [[True, 0]]), (2, [[1.0, 0]]), (2, ["10"]),
            (2, [[0]]), (2, [[0, 1, 1]]), (2, [5]),
        ]
        for function in ALL_FUNCTIONS:
            for n, pairs in bad:
                with self.subTest(function=function.__name__, n=n, pairs=pairs):
                    with self.assertRaises(ValueError):
                        function(n, pairs)

    def test_long_chain_and_long_cycle(self):
        n = 50_000
        chain = [[i + 1, i] for i in range(n - 1)]
        everyone = list(range(n))
        self.assertTrue(can_finish(n, chain))
        self.assertEqual(course_order(n, chain), everyone)
        self.assertEqual(smallest_order(n, chain), everyone)
        self.assertEqual(find_cycle(n, chain), [])
        self.assertEqual(courses_on_cycles(n, chain), [])

        ring = chain + [[0, n - 1]]
        self.assertFalse(can_finish(n, ring))
        self.assertEqual(len(find_cycle(n, ring)), n)
        self.assertEqual(courses_on_cycles(n, ring), everyone)

    def test_small_cycle_at_the_end_of_a_long_chain(self):
        # Only the two highest labels are on the cycle. The other courses lead to it.
        n = 30_000
        pairs = [[i + 1, i] for i in range(n - 1)] + [[n - 2, n - 1]]
        self.assertFalse(can_finish(n, pairs))
        self.assertEqual(sorted(find_cycle(n, pairs)), [n - 2, n - 1])
        self.assertEqual(courses_on_cycles(n, pairs), [n - 2, n - 1])

    def test_dense_graph_with_one_possible_order(self):
        rng = random.Random(210)
        order = list(range(60))
        rng.shuffle(order)
        pairs = [[order[j], order[i]] for j in range(60) for i in range(j)]
        rng.shuffle(pairs)
        self.assertEqual(course_order(60, pairs), order)
        self.assertEqual(smallest_order(60, pairs), order)
        self.assertEqual(find_cycle(60, pairs), [])
        self.assertEqual(courses_on_cycles(60, pairs), [])

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        finishable = 0
        for trial in range(1500):
            n = rng.randint(0, 6)
            count = rng.randint(0, 8) if n else 0
            pairs = [[rng.randrange(n), rng.randrange(n)] for _ in range(count)]
            if trial % 2:  # half of the trials have no self-needs, so more are finishable
                pairs = [pair for pair in pairs if pair[0] != pair[1]]
            smallest = next(brute_orders(n, pairs), None)
            finishable += smallest is not None
            with self.subTest(n=n, pairs=pairs):
                self.check_all(n, pairs, smallest, brute_on_cycles(n, pairs))
        # Both answers must be well represented for this test to mean anything.
        self.assertGreater(finishable, 300)
        self.assertLess(finishable, 1200)


if __name__ == "__main__":
    unittest.main()
