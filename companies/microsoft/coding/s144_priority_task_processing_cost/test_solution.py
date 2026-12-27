import random
import unittest

from solution import (min_cost_any_length, min_processing_cost,
                      processing_groups, solve)


def all_plans(first, last):
    """Every way to cut first..last, each as a list of (first, last) groups."""
    plans = [[(first, last)]]
    if first < last:
        middle = first + (last - first + 2) // 2 - 1
        right = all_plans(middle + 1, last)
        for a in all_plans(first, middle):
            plans.extend(a + b for b in right)
    return plans


def plan_cost(plan, tasks, normal, priority):
    total = 0
    for first, last in plan:
        count = sum(first <= t <= last for t in tasks)
        total += priority * count * (last - first + 1) if count else normal
    return total


def brute(n, tasks, normal, priority):
    return min(plan_cost(p, tasks, normal, priority) for p in all_plans(1, n))


class Examples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_processing_cost(4, [3], 3, 2), 7)
        self.assertEqual(solve("4 1 3 2\n3\n"), "7")

    def test_my_examples(self):
        self.assertEqual(min_processing_cost(8, [], 5, 9), 5)
        self.assertEqual(min_processing_cost(4, [1, 2, 3, 4], 1, 5), 20)
        self.assertEqual(min_processing_cost(8, [1], 3, 2), 10)


class Edges(unittest.TestCase):
    def test_single_task(self):
        self.assertEqual(min_processing_cost(1, [], 7, 100), 7)
        self.assertEqual(min_processing_cost(1, [1], 1, 100), 100)

    def test_first_and_last_positions(self):
        for position in (1, 16):
            self.assertEqual(min_processing_cost(16, [position], 3, 2), 13)

    def test_boundary_between_halves(self):
        self.assertEqual(min_processing_cost(4, [2, 3], 100, 1), 4)
        self.assertEqual(processing_groups(4, [2], 1, 10),
                         [(1, 1), (2, 2), (3, 4)])
        self.assertEqual(processing_groups(4, [3], 1, 10),
                         [(1, 2), (3, 3), (4, 4)])

    def test_zero_times(self):
        self.assertEqual(min_processing_cost(8, [2, 5], 0, 4), 8)
        self.assertEqual(min_processing_cost(8, [2, 5], 9, 0), 0)

    def test_unsorted_positions_are_not_modified(self):
        tasks = [4, 1]
        self.assertEqual(min_processing_cost(4, tasks, 2, 3), 10)
        self.assertEqual(tasks, [4, 1])

    def test_large_n(self):
        n = 1 << 29  # largest power of two below 10^9
        self.assertEqual(min_processing_cost(n, [n], 3, 2), 4 + 28 * 3)

    def test_answer_above_32_bits(self):
        self.assertEqual(
            min_processing_cost(4, [1, 2, 3, 4], 1, 10**10), 4 * 10**10)

    def test_many_priority_tasks(self):
        n = 1 << 12
        self.assertEqual(
            min_processing_cost(n, list(range(1, n + 1)), 1, 2), 2 * n)


class Invalid(unittest.TestCase):
    def test_bad_arguments(self):
        bad = [
            (0, [], 1, 1), (-4, [], 1, 1), (3, [], 1, 1), (6, [1], 1, 1),
            (4, [0], 1, 1), (4, [-1], 1, 1), (4, [5], 1, 1),
            (4, [2, 2], 1, 1), (4, [], -1, 1), (4, [], 1, -1),
            (4, [1.5], 1, 1), (4.0, [], 1, 1),
        ]
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    min_processing_cost(*args)

    def test_follow_ups_validate_too(self):
        for function in (min_cost_any_length, processing_groups):
            for args in [(0, [], 1, 1), (3, [0], 1, 1), (3, [4], 1, 1),
                         (3, [1, 1], 1, 1), (3, [], -1, 1)]:
                with self.assertRaises(ValueError):
                    function(*args)


class Text(unittest.TestCase):
    def test_empty_or_missing_second_line(self):
        for text in ("8 0 5 9\n\n", "8 0 5 9\n", "8 0 5 9"):
            self.assertEqual(solve(text), "5")

    def test_windows_line_ends(self):
        self.assertEqual(solve("4 1 3 2\r\n3\r\n"), "7")

    def test_bad_text(self):
        for text in ("", "4 1 3\n3", "4 1 3 2\n", "4 1 3 2\n3 4",
                     "4 0 3 2\n3", "4 1 3 2\n-3", "4 1 3 2\n\u0663",
                     "4 1 3 2\n3\n9"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)


class FollowUps(unittest.TestCase):
    def test_odd_length(self):
        self.assertEqual(min_cost_any_length(3, [3], 3, 2), 5)
        self.assertEqual(processing_groups(3, [3], 3, 2), [(1, 2), (3, 3)])
        # The first half is the longer one: [1,2] and [3,3], not [1,1], [2,3].
        self.assertEqual(min_cost_any_length(3, [2], 1, 10), 12)
        self.assertEqual(processing_groups(3, [2], 1, 10),
                         [(1, 1), (2, 2), (3, 3)])

    def test_tie_keeps_group_whole(self):
        self.assertEqual(min_processing_cost(2, [1], 3, 3), 6)
        self.assertEqual(processing_groups(2, [1], 3, 3), [(1, 2)])


class Adversarial(unittest.TestCase):
    def test_non_ascii_digits_in_header(self):
        for text in ("\u0664 1 3 2\n3", "4 1 \uff13 2\n3", "4 1 3 -2\n3"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)

    def test_deep_tree(self):
        n = 1 << 60
        self.assertEqual(min_processing_cost(n, [1], 1, 2), 62)
        self.assertEqual(len(processing_groups(n, [1], 1, 2)), 61)

    def test_stated_limits(self):
        n = 10**9
        tasks = list(range(1, n, n // 100_000))[:100_000]
        cost = min_cost_any_length(n, tasks, 10**9, 10**9)
        plan = processing_groups(n, tasks, 10**9, 10**9)
        self.assertEqual((plan[0][0], plan[-1][1]), (1, n))
        self.assertTrue(all(a[1] + 1 == b[0] for a, b in zip(plan, plan[1:])))
        self.assertGreaterEqual(cost, len(tasks) * 10**9)

    def test_tie_above_a_cut_drops_the_groups_below(self):
        # [1,2] is cheaper cut. [1,4] costs 8 whole and 2 + 6 cut.
        self.assertEqual(min_processing_cost(4, [1, 2], 6, 1), 8)
        self.assertEqual(processing_groups(4, [1, 2], 6, 1), [(1, 4)])


class Randomized(unittest.TestCase):
    def test_against_all_plans(self):
        rng = random.Random(144)
        for _ in range(600):
            n = rng.randint(1, 16)
            tasks = rng.sample(range(1, n + 1), rng.randint(0, n))
            normal, priority = rng.randint(0, 30), rng.randint(0, 6)
            args = (n, tasks, normal, priority)
            best = brute(*args)
            self.assertEqual(min_cost_any_length(*args), best, args)
            if n & (n - 1) == 0:
                self.assertEqual(min_processing_cost(*args), best, args)
            plan = processing_groups(*args)
            self.assertIn(plan, all_plans(1, n), args)
            self.assertEqual(plan_cost(plan, *args[1:]), best, args)


if __name__ == "__main__":
    unittest.main()
