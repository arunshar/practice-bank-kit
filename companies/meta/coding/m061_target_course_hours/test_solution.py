"""Tests for m061: minimum hours to finish target courses."""

import random
import unittest
from itertools import permutations, product

from solution import (
    earliest_schedule,
    minimum_hours,
    minimum_hours_one_at_a_time,
    minimum_hours_with_completed,
)

# hours, prerequisites, targets, any number at once, one at a time
EXAMPLES = [
    ([3, 2, 4, 1, 9], [(2, 0), (2, 1), (3, 2)], [3], 8, 10),
    ([2, 3, 50], [(1, 0), (2, 0)], [1], 5, 5),
    ([1, 10, 10, 1], [(1, 0), (3, 2)], [1, 3], 11, 22),
    ([2, 3], [(1, 0)], [0, 1], 5, 5),
    ([1, 1], [(0, 1), (1, 0)], [0], -1, -1),
    ([4, 1, 1], [(1, 2), (2, 1)], [0], 4, 4),
    ([5, 6], [], [], 0, 0),
]


def brute_force(hours, pairs, targets):
    """Try every set of courses and every whole-hour start time.

    Return (any number at once, one at a time) from the definition.
    """
    n = len(hours)
    total = sum(hours)
    best_parallel = best_single = None
    for chosen in product([False, True], repeat=n):
        courses = [c for c in range(n) if chosen[c]]
        if not all(chosen[t] for t in targets):
            continue
        rules = [(c, b) for c, b in pairs if chosen[c]]
        if not all(chosen[b] for _, b in rules):
            continue
        # Some order must place every prerequisite strictly earlier.
        if not any(
            all(order.index(b) < order.index(c) for c, b in rules)
            for order in permutations(courses)
        ):
            continue
        length = sum(hours[c] for c in courses)
        if best_single is None or length < best_single:
            best_single = length
        for starts in product(range(total + 1), repeat=len(courses)):
            start = dict(zip(courses, starts))
            if all(start[c] >= start[b] + hours[b] for c, b in rules):
                end = max((start[c] + hours[c] for c in courses), default=0)
                if best_parallel is None or end < best_parallel:
                    best_parallel = end
    if best_single is None:
        return -1, -1
    return best_parallel, best_single


def by_walking_chains(hours, pairs, targets, completed=()):
    """Return the same two results by following every chain recursively."""
    needed = set()

    def longest(course, path):
        if course in completed:
            return 0
        if course in path:
            raise RecursionError
        needed.add(course)
        ends = [longest(b, path | {course}) for c, b in pairs if c == course]
        return hours[course] + max(ends, default=0)

    try:
        end = max((longest(t, frozenset()) for t in targets), default=0)
    except RecursionError:
        return -1, -1
    return end, sum(hours[c] for c in needed)


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for hours, pairs, targets, together, single in EXAMPLES:
            with self.subTest(hours=hours, pairs=pairs, targets=targets):
                self.assertEqual(minimum_hours(hours, pairs, targets), together)
                self.assertEqual(
                    minimum_hours_one_at_a_time(hours, pairs, targets), single
                )

    def test_schedule_example(self):
        hours, pairs, targets, _, _ = EXAMPLES[0]
        self.assertEqual(
            earliest_schedule(hours, pairs, targets),
            {0: (0, 3), 1: (0, 2), 2: (3, 7), 3: (7, 8)},
        )

    def test_completed_examples(self):
        hours, pairs, targets, _, _ = EXAMPLES[0]
        for completed, expected in [([2], 1), ([0], 7), ([], 8), ([3], 0)]:
            with self.subTest(completed=completed):
                self.assertEqual(
                    minimum_hours_with_completed(hours, pairs, targets, completed),
                    expected,
                )


class EdgeCaseTests(unittest.TestCase):
    def test_no_courses(self):
        self.assertEqual(minimum_hours([], [], []), 0)
        self.assertEqual(minimum_hours_one_at_a_time([], [], []), 0)
        self.assertEqual(earliest_schedule([], [], []), {})
        self.assertEqual(minimum_hours_with_completed([], [], [], []), 0)

    def test_shared_prerequisite_counts_once(self):
        hours, pairs = [4, 1, 2], [(1, 0), (2, 0)]
        self.assertEqual(minimum_hours(hours, pairs, [1, 2]), 6)
        self.assertEqual(minimum_hours_one_at_a_time(hours, pairs, [1, 2]), 7)

    def test_repeats_count_once(self):
        hours, pairs = [2, 3], [(1, 0), (1, 0), (1, 0)]
        self.assertEqual(minimum_hours(hours, pairs, [1, 1]), 5)
        self.assertEqual(minimum_hours_one_at_a_time(hours, pairs, [1, 1]), 5)
        self.assertEqual(
            minimum_hours_with_completed(hours, pairs, [1, 1], [0, 0]), 3
        )

    def test_short_path_and_long_path_to_the_same_course(self):
        # Course 3 needs 0 directly and also through 1 and 2.
        hours, pairs = [1, 5, 5, 1], [(3, 0), (1, 0), (2, 1), (3, 2)]
        self.assertEqual(minimum_hours(hours, pairs, [3]), 12)

    def test_target_that_is_not_the_last_course(self):
        self.assertEqual(minimum_hours([2, 3, 9], [(1, 0), (2, 1)], [1]), 5)
        self.assertEqual(
            earliest_schedule([2, 3, 9], [(1, 0), (2, 1)], [1]),
            {0: (0, 2), 1: (2, 5)},
        )

    def test_zero_hours(self):
        self.assertEqual(minimum_hours([0], [], [0]), 0)
        self.assertEqual(earliest_schedule([0], [], [0]), {0: (0, 0)})
        self.assertEqual(
            earliest_schedule([4, 0, 2], [(1, 0), (2, 1)], [2]),
            {0: (0, 4), 1: (4, 4), 2: (4, 6)},
        )

    def test_circles(self):
        for hours in ([1, 1, 1], [0, 0, 0]):
            for pairs in ([(0, 0)], [(0, 1), (1, 2), (2, 1)]):
                with self.subTest(hours=hours, pairs=pairs):
                    self.assertEqual(minimum_hours(hours, pairs, [0]), -1)
                    self.assertEqual(
                        minimum_hours_one_at_a_time(hours, pairs, [0]), -1
                    )
                    self.assertIsNone(earliest_schedule(hours, pairs, [0]))

    def test_circle_after_the_target_is_ignored(self):
        # Courses 1 and 2 depend on the target, but the target needs neither.
        hours, pairs = [4, 1, 1], [(1, 0), (1, 2), (2, 1)]
        self.assertEqual(minimum_hours(hours, pairs, [0]), 4)
        self.assertEqual(minimum_hours_one_at_a_time(hours, pairs, [0]), 4)
        self.assertEqual(earliest_schedule(hours, pairs, [0]), {0: (0, 4)})

    def test_completed_course_breaks_a_circle(self):
        hours, pairs = [2, 3], [(0, 1), (1, 0)]
        self.assertEqual(minimum_hours_with_completed(hours, pairs, [0], []), -1)
        self.assertEqual(minimum_hours_with_completed(hours, pairs, [0], [1]), 2)
        self.assertEqual(minimum_hours_with_completed([2], [(0, 0)], [0], [0]), 0)

    def test_completed_prerequisite_may_still_matter_elsewhere(self):
        # Course 1 is done, but course 2 still needs course 0 directly.
        hours, pairs = [7, 3, 1], [(1, 0), (2, 1), (2, 0)]
        self.assertEqual(minimum_hours_with_completed(hours, pairs, [2], [1]), 8)

    def test_input_is_not_changed(self):
        hours, pairs, targets = [3, 2], [(1, 0)], [1]
        minimum_hours(hours, pairs, targets)
        self.assertEqual((hours, pairs, targets), ([3, 2], [(1, 0)], [1]))


class ValidationTests(unittest.TestCase):
    def assert_all_raise(self, hours, pairs, targets):
        for function in (
            minimum_hours,
            minimum_hours_one_at_a_time,
            earliest_schedule,
        ):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function(hours, pairs, targets)

    def test_bad_course_numbers(self):
        for bad in (-1, 2, "0", 1.0, True, None):
            self.assert_all_raise([1, 1], [], [bad])
            self.assert_all_raise([1, 1], [(bad, 0)], [0])
            self.assert_all_raise([1, 1], [(0, bad)], [0])
            with self.assertRaises(ValueError):
                minimum_hours_with_completed([1, 1], [], [0], [bad])

    def test_bad_hours_even_when_not_needed(self):
        for bad in (-1, 1.5, "3", False, None):
            self.assert_all_raise([1, bad], [], [0])

    def test_bad_pair(self):
        for bad in ((0,), (0, 1, 1), 5):
            self.assert_all_raise([1, 1], [bad], [0])


class RandomTests(unittest.TestCase):
    def check_schedule(self, hours, pairs, targets, expected):
        schedule = earliest_schedule(hours, pairs, targets)
        if expected == -1:
            self.assertIsNone(schedule)
            return
        for course, (start, finish) in schedule.items():
            before = {b for c, b in pairs if c == course}
            self.assertEqual(finish - start, hours[course])
            self.assertEqual(start, max((schedule[b][1] for b in before), default=0))
        self.assertEqual(max((f for _, f in schedule.values()), default=0), expected)

    def test_against_the_definition(self):
        rng = random.Random(61)
        for _ in range(250):
            n = rng.randint(1, 4)
            hours = [rng.randint(0, 2) for _ in range(n)]
            pairs = [
                (rng.randrange(n), rng.randrange(n))
                for _ in range(rng.randint(0, 4))
            ]
            targets = rng.sample(range(n), rng.randint(0, n))
            expected = brute_force(hours, pairs, targets)
            with self.subTest(hours=hours, pairs=pairs, targets=targets):
                self.assertEqual(minimum_hours(hours, pairs, targets), expected[0])
                self.assertEqual(
                    minimum_hours_one_at_a_time(hours, pairs, targets), expected[1]
                )

    def test_against_every_chain(self):
        rng = random.Random(1061)
        for trial in range(1500):
            n = rng.randint(1, 9)
            hours = [rng.randint(0, 9) for _ in range(n)]
            label = rng.sample(range(n), n)
            pairs = []
            for _ in range(rng.randint(0, 14)):
                a, b = rng.randrange(n), rng.randrange(n)
                if trial % 4:  # Three trials in four have no circle.
                    if a == b:
                        continue
                    a, b = max(a, b), min(a, b)
                pairs.append((label[a], label[b]))
            targets = rng.sample(range(n), rng.randint(0, min(n, 3)))
            completed = rng.sample(range(n), rng.randint(0, min(n, 2)))
            expected = by_walking_chains(hours, pairs, targets)
            with self.subTest(hours=hours, pairs=pairs, targets=targets):
                self.assertEqual(minimum_hours(hours, pairs, targets), expected[0])
                self.assertEqual(
                    minimum_hours_one_at_a_time(hours, pairs, targets), expected[1]
                )
                self.check_schedule(hours, pairs, targets, expected[0])
                self.assertEqual(
                    minimum_hours_with_completed(hours, pairs, targets, completed),
                    by_walking_chains(hours, pairs, targets, completed)[0],
                )


class LargeInputTests(unittest.TestCase):
    def test_long_chain(self):
        n = 200_000
        pairs = [(c, c - 1) for c in range(1, n)]
        self.assertEqual(minimum_hours([1] * n, pairs, [n - 1]), n)

    def test_many_paths(self):
        # Each layer of two courses needs both courses of the layer before.
        layers = 2_000
        pairs = [
            (2 * layer + i, 2 * layer - 2 + j)
            for layer in range(1, layers)
            for i in range(2)
            for j in range(2)
        ]
        hours = [1, 2] * layers
        self.assertEqual(minimum_hours(hours, pairs, [2 * layers - 2]), 2 * layers - 1)
        self.assertEqual(
            minimum_hours_one_at_a_time(hours, pairs, [2 * layers - 2]),
            3 * layers - 2,
        )


class AdversarialTests(unittest.TestCase):
    N = 200_000

    def test_every_function_handles_a_full_length_chain(self):
        n = self.N
        pairs = [(c, c - 1) for c in range(1, n)]
        self.assertEqual(minimum_hours_one_at_a_time([1] * n, pairs, [n - 1]), n)
        schedule = earliest_schedule([1] * n, pairs, [n - 1])
        self.assertEqual(len(schedule), n)
        self.assertEqual(schedule[n - 1], (n - 1, n))
        half = n // 2
        self.assertEqual(
            minimum_hours_with_completed([1] * n, pairs, [n - 1], [half]),
            n - 1 - half,
        )

    def test_circle_at_the_far_end_of_a_long_chain(self):
        n = self.N
        pairs = [(c, c - 1) for c in range(1, n)] + [(0, 1)]
        self.assertEqual(minimum_hours([1] * n, pairs, [n - 1]), -1)
        self.assertIsNone(earliest_schedule([0] * n, pairs, [n - 1]))
        self.assertEqual(
            minimum_hours_with_completed([1] * n, pairs, [n - 1], [1]), n - 2
        )

    def test_slowest_prerequisite_wins_in_any_input_order(self):
        for order in permutations([(3, 0), (3, 1), (3, 2)]):
            for hours in permutations([1, 5, 9]):
                with self.subTest(order=order, hours=hours):
                    self.assertEqual(
                        minimum_hours([*hours, 2], list(order), [3]), 11
                    )

    def test_many_courses_share_one_prerequisite(self):
        n = 50_000
        pairs = [(c, 0) for c in range(1, n)]
        self.assertEqual(minimum_hours([7] + [1] * (n - 1), pairs, range(n)), 8)


if __name__ == "__main__":
    unittest.main()
