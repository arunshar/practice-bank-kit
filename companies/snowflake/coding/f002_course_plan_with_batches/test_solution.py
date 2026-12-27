"""Tests for f002. They import only from `solution`."""
import random
import unittest
from itertools import permutations

from solution import (
    Course,
    any_prerequisite_time,
    batch_total_time,
    can_finish,
    find_cycle,
    find_order,
    minimum_time,
    run_courses,
    unit_total_time,
)

ZERO_BASED = (can_finish, find_order, find_cycle, unit_total_time)
TIMED = (batch_total_time, any_prerequisite_time, minimum_time)

SOURCE_PAIRS = [[1, 2], [3, 4]]
SOURCE_TIMES = [1, 10, 10, 1]
FIVE_PAIRS = [[3, 1], [3, 2], [4, 2], [5, 3]]
FIVE_TIMES = [1, 4, 5, 6, 2]


def swap(pairs):
    return [[b, a] for a, b in pairs]


def shift(pairs, amount):
    return [[a + amount, b + amount] for a, b in pairs]


def respects(order, n, pairs):
    if sorted(order) != list(range(n)):
        return False
    place = {course: i for i, course in enumerate(order)}
    return all(place[b] < place[a] for a, b in pairs)


def brute_feasible(n, pairs):
    return any(respects(p, n, pairs) for p in permutations(range(n)))


def is_cycle(cycle, pairs):
    """Each course comes before the next, the last before the first, with no repeats."""
    before = {(b, a) for a, b in pairs}
    if not cycle or len(set(cycle)) != len(cycle):
        return False
    return all((cycle[i], cycle[(i + 1) % len(cycle)]) in before for i in range(len(cycle)))


def brute_clock(n, pairs, times, enough):
    """Simulate one time unit after another. `enough` is all or any. None means stuck."""
    needs = {c: [b for a, b in pairs if a == c] for c in range(1, n + 1)}
    left = dict(zip(needs, times))
    done = set()
    now = 0
    while True:
        while True:  # settle everything that ends at this moment, zero lengths included
            running = [
                c for c in needs
                if c not in done and (not needs[c] or enough(b in done for b in needs[c]))
            ]
            ended = [c for c in running if left[c] == 0]
            if not ended:
                break
            done.update(ended)
        if len(done) == n:
            return now
        if not running:
            return None
        for c in running:
            left[c] -= 1
        now += 1


def brute_batches(n, pairs, times):
    """Rescan everything for each batch. Return the list of batch costs, or None if stuck."""
    done, costs = set(), []
    while len(done) < n:
        batch = [
            c for c in range(1, n + 1)
            if c not in done and all(b in done for a, b in pairs if a == c)
        ]
        if not batch:
            return None
        costs.append(max(times[c - 1] for c in batch))
        done.update(batch)
    return costs


def best_free_batches(n, pairs, times):
    """Smallest total when we may hold ready courses back for a later batch."""
    best = {frozenset(): 0}
    stack = [frozenset()]
    while stack:
        done = stack.pop()
        ready = [
            c for c in range(1, n + 1)
            if c not in done and all(b in done for a, b in pairs if a == c)
        ]
        for mask in range(1, 1 << len(ready)):
            batch = [c for i, c in enumerate(ready) if mask >> i & 1]
            after = done | set(batch)
            cost = best[done] + max(times[c - 1] for c in batch)
            if cost < best.get(after, float("inf")):
                best[after] = cost
                stack.append(after)
    return best[frozenset(range(1, n + 1))]


def random_acyclic(rng, largest_n=6):
    """Return (n, 1-based pairs [a, b] with b first), with shuffled names."""
    n = rng.randint(1, largest_n)
    names = list(range(1, n + 1))
    rng.shuffle(names)
    density = rng.random()
    pairs = [
        [names[j], names[i]]
        for i in range(n) for j in range(i + 1, n) if rng.random() < density
    ]
    rng.shuffle(pairs)
    return n, pairs


class BaseProblem(unittest.TestCase):
    def check(self, n, pairs, feasible):
        self.assertIs(can_finish(n, pairs), feasible)
        order, cycle = find_order(n, pairs), find_cycle(n, pairs)
        if feasible:
            self.assertTrue(respects(order, n, pairs), order)
            self.assertEqual(cycle, [])
        else:
            self.assertEqual(order, [])
            self.assertTrue(is_cycle(cycle, pairs), cycle)

    def test_source_chain(self):
        self.check(4, [[1, 0], [2, 1], [3, 2]], True)
        self.assertEqual(find_order(4, [[1, 0], [2, 1], [3, 2]]), [0, 1, 2, 3])

    def test_source_cycle(self):
        self.check(2, [[1, 0], [0, 1]], False)

    def test_direction_of_a_pair(self):
        self.assertEqual(find_order(2, [[1, 0]]), [0, 1])
        self.assertEqual(find_order(2, [[0, 1]]), [1, 0])

    def test_small_and_empty(self):
        for n in (0, 1, 5):
            self.check(n, [], True)

    def test_self_loop(self):
        self.check(1, [[0, 0]], False)
        self.check(3, [[1, 1], [2, 0]], False)
        self.assertEqual(find_cycle(3, [[1, 1], [2, 0]]), [1])

    def test_diamond_and_repeated_pairs(self):
        self.check(4, [[1, 0], [2, 0], [3, 1], [3, 2]], True)
        self.check(3, [[1, 0], [1, 0], [2, 1], [1, 0]], True)

    def test_cycle_leaves_out_courses_before_and_after_it(self):
        pairs = [[1, 0], [2, 1], [3, 2], [1, 3], [4, 3], [5, 4]]
        self.check(6, pairs, False)
        self.assertEqual(set(find_cycle(6, pairs)), {1, 2, 3})

    def test_cycle_direction(self):
        cycle = find_cycle(3, [[1, 0], [2, 1], [0, 2]])
        start = cycle.index(0)
        self.assertEqual(cycle[start:] + cycle[:start], [0, 1, 2])

    def test_two_cycles_joined_by_a_bridge(self):
        # {0, 1} comes before {3, 4}, course 2 sits between them, and 5 is behind both.
        pairs = [[0, 1], [1, 0], [2, 1], [3, 2], [3, 4], [4, 3], [5, 4]]
        self.check(6, pairs, False)
        self.assertIn(set(find_cycle(6, pairs)), ({0, 1}, {3, 4}))

    def test_random_against_permutations(self):
        rng = random.Random(207)
        seen = {True: 0, False: 0}
        for _ in range(700):
            n = rng.randint(1, 5)
            pairs = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 6))]
            feasible = brute_feasible(n, pairs)
            seen[feasible] += 1
            with self.subTest(n=n, pairs=pairs):
                self.check(n, pairs, feasible)
        self.assertGreater(min(seen.values()), 100)


class TimedForms(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(batch_total_time(4, SOURCE_PAIRS, SOURCE_TIMES), 20)
        self.assertEqual(minimum_time(4, swap(SOURCE_PAIRS), SOURCE_TIMES), 11)

    def test_five_courses_separate_the_three_rules(self):
        self.assertEqual(batch_total_time(5, FIVE_PAIRS, FIVE_TIMES), 12)
        self.assertEqual(minimum_time(5, swap(FIVE_PAIRS), FIVE_TIMES), 11)
        self.assertEqual(any_prerequisite_time(5, FIVE_PAIRS, FIVE_TIMES), 10)

    def test_unit_examples(self):
        self.assertEqual(unit_total_time(4, [[1, 0], [2, 1], [3, 2]]), 4)
        self.assertEqual(unit_total_time(4, [[1, 0], [2, 0], [3, 1], [3, 2]]), 3)
        self.assertEqual(unit_total_time(3, [[2, 0]]), 2)
        self.assertEqual(unit_total_time(3, []), 1)

    def test_no_courses(self):
        self.assertEqual(unit_total_time(0, []), 0)
        for function in TIMED:
            self.assertEqual(function(0, [], []), 0)

    def test_independent_courses_take_the_longest_duration(self):
        for function in TIMED:
            self.assertEqual(function(3, [], [4, 7, 2]), 7)

    def test_chain_takes_the_sum(self):
        chain = [[2, 1], [3, 2]]
        self.assertEqual(batch_total_time(3, chain, [4, 7, 2]), 13)
        self.assertEqual(any_prerequisite_time(3, chain, [4, 7, 2]), 13)
        self.assertEqual(minimum_time(3, swap(chain), [4, 7, 2]), 13)

    def test_direction_changes_the_batches(self):
        # Course 2 first: batches {2, 3} and {1}. Course 1 first: batches {1, 3} and {2}.
        self.assertEqual(batch_total_time(3, [[1, 2]], [5, 1, 4]), 9)
        self.assertEqual(batch_total_time(3, [[2, 1]], [5, 1, 4]), 6)

    def test_direction_changes_the_any_rule(self):
        # Course 3 needs 1 and 2 here, and the reverse reading makes it come first.
        self.assertEqual(any_prerequisite_time(3, [[3, 1], [3, 2]], [2, 5, 4]), 6)
        self.assertEqual(any_prerequisite_time(3, [[1, 3], [2, 3]], [2, 5, 4]), 9)

    def test_direction_does_not_change_the_longest_chain(self):
        # Reversing every pair keeps every chain, so these two totals cannot show a mistake.
        rng = random.Random(5)
        for _ in range(200):
            n, pairs = random_acyclic(rng, 8)
            times = [rng.randint(0, 9) for _ in range(n)]
            self.assertEqual(minimum_time(n, pairs, times), minimum_time(n, swap(pairs), times))
            zero = shift(pairs, -1)
            self.assertEqual(unit_total_time(n, zero), unit_total_time(n, swap(zero)))

    def test_zero_durations(self):
        self.assertEqual(batch_total_time(3, [[2, 1], [3, 2]], [0, 0, 0]), 0)
        self.assertEqual(batch_total_time(3, [[2, 1], [3, 2]], [2, 0, 3]), 5)
        self.assertEqual(any_prerequisite_time(3, [[3, 1], [3, 2]], [0, 5, 1]), 5)
        self.assertEqual(minimum_time(3, [[1, 3], [2, 3]], [0, 5, 0]), 5)

    def test_last_course_out_is_not_the_last_to_finish(self):
        self.assertEqual(minimum_time(3, [[1, 2]], [1, 1, 9]), 9)
        self.assertEqual(any_prerequisite_time(3, [[2, 1]], [1, 1, 9]), 9)
        self.assertEqual(batch_total_time(3, [[2, 1]], [1, 1, 9]), 10)

    def test_repeated_pairs(self):
        self.assertEqual(unit_total_time(2, [[1, 0], [1, 0]]), 2)
        self.assertEqual(batch_total_time(4, SOURCE_PAIRS * 2, SOURCE_TIMES), 20)
        self.assertEqual(any_prerequisite_time(5, FIVE_PAIRS * 2, FIVE_TIMES), 10)
        self.assertEqual(minimum_time(5, swap(FIVE_PAIRS) * 2, FIVE_TIMES), 11)

    def test_cycles_are_rejected_when_all_prerequisites_count(self):
        for pairs in ([[1, 1]], [[1, 2], [2, 1]], [[2, 1], [2, 3], [3, 2]]):
            with self.subTest(pairs=pairs):
                with self.assertRaises(ValueError):
                    unit_total_time(3, shift(pairs, -1))
                for function in (batch_total_time, minimum_time):
                    with self.assertRaises(ValueError):
                        function(3, pairs, [1, 1, 1])

    def test_any_rule_accepts_a_cycle_that_has_a_way_in(self):
        self.assertEqual(any_prerequisite_time(3, [[2, 1], [2, 3], [3, 2]], [2, 3, 4]), 9)
        self.assertEqual(any_prerequisite_time(2, [[2, 1], [2, 2]], [2, 3]), 5)
        for pairs in ([[1, 1]], [[2, 3], [3, 2]]):
            with self.assertRaises(ValueError):
                any_prerequisite_time(3, pairs, [1, 1, 1])

    def test_batch_rule_is_not_a_minimum(self):
        # Holding courses back gives batches {4}, {2, 3}, {1} with cost 1 + 10 + 1.
        self.assertEqual(best_free_batches(4, SOURCE_PAIRS, SOURCE_TIMES), 12)
        self.assertEqual(batch_total_time(4, SOURCE_PAIRS, SOURCE_TIMES), 20)

    def test_random_against_simulation(self):
        rng = random.Random(2050)
        different = 0
        for _ in range(1200):
            n, pairs = random_acyclic(rng)
            times = [rng.randint(0, 5) for _ in range(n)]
            with self.subTest(n=n, pairs=pairs, times=times):
                batches = brute_batches(n, pairs, times)
                every = brute_clock(n, pairs, times, all)
                either = brute_clock(n, pairs, times, any)
                self.assertEqual(unit_total_time(n, shift(pairs, -1)), len(batches))
                self.assertEqual(batch_total_time(n, pairs, times), sum(batches))
                self.assertEqual(minimum_time(n, swap(pairs), times), every)
                self.assertEqual(any_prerequisite_time(n, pairs, times), either)
                different += sum(batches) > every > either
        self.assertGreater(different, 20)

    def test_random_graphs_with_cycles(self):
        rng = random.Random(11)
        outcomes = set()
        for _ in range(600):
            n = rng.randint(1, 5)
            pairs = [[rng.randint(1, n), rng.randint(1, n)] for _ in range(rng.randint(0, 6))]
            times = [rng.randint(0, 4) for _ in range(n)]
            for name, function, given, expected in (
                ("batch", batch_total_time, pairs, brute_batches(n, pairs, times)),
                ("all", minimum_time, swap(pairs), brute_clock(n, pairs, times, all)),
                ("any", any_prerequisite_time, pairs, brute_clock(n, pairs, times, any)),
            ):
                outcomes.add((name, expected is None))
                with self.subTest(name=name, n=n, pairs=pairs, times=times):
                    if expected is None:
                        with self.assertRaises(ValueError):
                            function(n, given, times)
                    else:
                        answer = sum(expected) if name == "batch" else expected
                        self.assertEqual(function(n, given, times), answer)
        self.assertEqual(len(outcomes), 6)

    def test_equal_durations_make_batches_free(self):
        rng = random.Random(3)
        for _ in range(200):
            n, pairs = random_acyclic(rng, 8)
            length = rng.randint(0, 4)
            times = [length] * n
            total = batch_total_time(n, pairs, times)
            self.assertEqual(total, minimum_time(n, swap(pairs), times))
            self.assertEqual(total, length * unit_total_time(n, shift(pairs, -1)))


class InputRules(unittest.TestCase):
    def test_bad_zero_based_input(self):
        bad = [
            (2, [[-1, 0]]), (2, [[0, -1]]), (2, [[2, 0]]), (2, [[0, 2]]), (0, [[0, 0]]),
            (-1, []), (2.0, []), (True, []), (2, [[1]]), (2, [[1, 0, 1]]), (2, [5]),
            (2, [["1", 0]]), (2, [[True, 0]]), (2, [[1.0, 0]]), (2, [[None, 0]]),
        ]
        for function in ZERO_BASED:
            for n, pairs in bad:
                with self.subTest(function=function.__name__, n=n, pairs=pairs):
                    with self.assertRaises(ValueError):
                        function(n, pairs)

    def test_bad_one_based_input(self):
        bad = [
            (2, [[0, 1]], [1, 1]), (2, [[1, 0]], [1, 1]), (2, [[3, 1]], [1, 1]),
            (2, [[1, 3]], [1, 1]), (2, [[-1, 1]], [1, 1]), (2, [[1]], [1, 1]),
            (-1, [], []), (2, [], [1]), (2, [], [1, 1, 1]), (2, [], [1, -1]),
            (2, [], [1, 1.5]), (2, [], [1, True]), (2, [], [1, "1"]),
        ]
        for function in TIMED:
            for n, pairs, times in bad:
                with self.subTest(function=function.__name__, n=n, pairs=pairs, times=times):
                    with self.assertRaises(ValueError):
                        function(n, pairs, times)

    def test_the_last_label_is_allowed(self):
        self.assertTrue(can_finish(2, [[1, 0]]))
        for function in TIMED:
            self.assertEqual(function(2, [[2, 1]], [1, 1]), 2)

    def test_input_is_not_changed(self):
        pairs, times = [[2, 1], [3, 2]], [1, 2, 3]
        for function in TIMED:
            function(3, pairs, times)
        for function in ZERO_BASED:
            function(4, pairs)
        self.assertEqual((pairs, times), ([[2, 1], [3, 2]], [1, 2, 3]))


class LargeInput(unittest.TestCase):
    def test_long_chain(self):
        n = 50_000
        chain = [[i + 1, i] for i in range(n - 1)]
        self.assertEqual(find_order(n, chain), list(range(n)))
        self.assertEqual(unit_total_time(n, chain), n)
        self.assertEqual(len(find_cycle(n, [*chain, [0, n - 1]])), n)
        ones = shift(chain, 1)
        self.assertEqual(batch_total_time(n, ones, [2] * n), 2 * n)
        self.assertEqual(any_prerequisite_time(n, ones, [2] * n), 2 * n)
        self.assertEqual(minimum_time(n, swap(ones), [2] * n), 2 * n)

    def test_every_possible_pair(self):
        n = 1000
        pairs = [[a, b] for a in range(n) for b in range(a)]
        self.assertEqual(find_order(n, pairs), list(range(n)))
        self.assertEqual(any_prerequisite_time(n, shift(pairs, 1), [3] * n), 6)


class CourseObjects(unittest.TestCase):
    COURSES = [Course("db", ["algo"]), Course("algo", ["intro"]), Course("intro"),
               Course("math")]

    def test_no_failures(self):
        log = run_courses(self.COURSES, lambda course: False)
        self.assertEqual(log, ["intro", "math", "algo", "db"])

    def test_failed_course_goes_behind_the_waiting_ones(self):
        left = {"intro": 1, "algo": 2}

        def did_fail(course):
            left[course.course_id] = left.get(course.course_id, 0) - 1
            return left[course.course_id] >= 0

        log = run_courses(self.COURSES, did_fail)
        self.assertEqual(log, ["intro", "math", "intro", "algo", "algo", "algo", "db"])

    def test_attempt_limit(self):
        calls = []

        def did_fail(course):
            calls.append(course.course_id)
            return len(calls) < 3

        self.assertEqual(run_courses([Course("a")], did_fail, 3), ["a", "a", "a"])
        calls.clear()
        with self.assertRaises(RuntimeError):
            run_courses([Course("a"), Course("b", ["a"])], did_fail, 2)
        self.assertEqual(calls, ["a", "a"])

    def test_bad_plans_fail_before_anything_runs(self):
        calls = []
        plans = [
            [Course("z"), Course("a", ["b"]), Course("b", ["a"])],
            [Course("z"), Course("a", ["a"])],
            [Course("z"), Course("a", ["missing"])],
            [Course("z"), Course("z")],
        ]
        for plan in plans:
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                run_courses(plan, calls.append)
        for limit in (0, -1, 1.0, True):
            with self.assertRaises(ValueError):
                run_courses([Course("z")], calls.append, limit)
        self.assertEqual(calls, [])

    def test_empty_plan_and_repeated_previous_course(self):
        self.assertEqual(run_courses([], lambda course: True), [])
        plan = [Course(2, [1, 1]), Course(1)]
        self.assertEqual(run_courses(plan, lambda course: False), [1, 2])

    def test_falsy_ids(self):
        plan = [Course("", [0]), Course(0, [()]), Course(())]
        self.assertEqual(run_courses(plan, lambda course: False), [(), 0, ""])

    def test_random_runs(self):
        rng = random.Random(8)
        for _ in range(300):
            n, pairs = random_acyclic(rng)
            plan = [Course(c, [b for a, b in pairs if a == c]) for c in range(1, n + 1)]
            passed, calls = set(), []

            def did_fail(course):
                self.assertTrue(set(course.prev_courses) <= passed)
                self.assertNotIn(course.course_id, passed)
                calls.append(course.course_id)
                if rng.random() < 0.3:
                    return True
                passed.add(course.course_id)
                return False

            self.assertEqual(run_courses(plan, did_fail, 1000), calls)
            self.assertEqual(len(passed), n)


if __name__ == "__main__":
    unittest.main()
