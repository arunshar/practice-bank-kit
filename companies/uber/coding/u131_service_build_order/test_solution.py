"""Tests for u131. Any valid order is accepted."""
import random
import unittest

from solution import (
    BuildPlanner,
    CycleError,
    build_order,
    build_order_or_empty,
    build_rounds,
    full_build_order,
)

DIAMOND = [(0, 1), (0, 2), (1, 3), (2, 3), (4, 3)]


def planner_order(n, pairs, target):
    return BuildPlanner(n, pairs).build_order(target)


SOLVERS = (build_order, build_order_or_empty, planner_order)


def brute_needed(pairs, starts):
    """Return starts and everything they need, by repeated scans over all pairs."""
    found = set(starts)
    while True:
        more = {b for a, b in pairs if a in found} - found
        if not more:
            return found
        found |= more


def brute_has_cycle(pairs, services):
    """A cycle exists when some service needs itself in one or more steps."""
    return any(
        s in brute_needed(pairs, [b for a, b in pairs if a == s]) for s in services
    )


def brute_rounds(pairs, needed):
    """Simulate the build. In each round, build everything whose needs are finished."""
    built, rounds = set(), []
    while built != needed:
        now = {
            s for s in needed - built if all(b in built for a, b in pairs if a == s)
        }
        rounds.append(sorted(now))
        built |= now
    return rounds


def random_pairs(rng, n, count, acyclic):
    labels = rng.sample(range(n), n)
    pairs = []
    for _ in range(count):
        i, j = rng.randrange(n), rng.randrange(n)
        if acyclic:
            if i == j:
                continue
            i, j = max(i, j), min(i, j)
        pairs.append((labels[i], labels[j]))
    return pairs


class Base(unittest.TestCase):
    def assert_valid(self, pairs, order, expected):
        self.assertIsInstance(order, list)
        self.assertEqual(len(order), len(set(order)), "a service is repeated")
        self.assertEqual(set(order), set(expected))
        place = {service: i for i, service in enumerate(order)}
        for a, b in pairs:
            if a in place:
                self.assertLess(place[b], place[a], f"{b} must come before {a}")

    def assert_cycle(self, pairs, call):
        with self.assertRaises(CycleError) as caught:
            call()
        cycle = caught.exception.cycle
        self.assertGreaterEqual(len(cycle), 2)
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(len(set(cycle)), len(cycle) - 1)
        for a, b in zip(cycle, cycle[1:]):
            self.assertIn((a, b), pairs)

    def assert_plain_value_error(self, call):
        with self.assertRaises(ValueError) as caught:
            call()
        self.assertNotIsInstance(caught.exception, CycleError)


class TargetTests(Base):
    def test_example_1(self):
        for solve in SOLVERS:
            with self.subTest(solve=solve.__name__):
                self.assertIn(solve(5, DIAMOND, 0), ([3, 1, 2, 0], [3, 2, 1, 0]))

    def test_small_cases(self):
        cases = [
            (1, [], 0, [0]),
            (3, [(0, 1), (1, 2)], 1, [2, 1]),
            (3, [(0, 1), (0, 2), (1, 2)], 0, [2, 1, 0]),
            (3, [(0, 2), (0, 1), (1, 2)], 0, [2, 1, 0]),
            (3, [(1, 2), (2, 1)], 0, [0]),
        ]
        for solve in SOLVERS:
            for n, pairs, target, expected in cases:
                with self.subTest(solve=solve.__name__, pairs=pairs, target=target):
                    self.assertEqual(solve(n, pairs, target), expected)

    def test_repeated_pairs_count_once(self):
        # Service 0 must still wait for 2, which waits for 3.
        pairs = [(0, 1), (0, 1), (0, 2), (2, 3)]
        for solve in SOLVERS:
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve(2, [(0, 1), (0, 1)], 0), [1, 0])
                self.assert_valid(pairs, solve(4, pairs, 0), {0, 1, 2, 3})

    def test_pairs_as_lists(self):
        for solve in SOLVERS:
            self.assertEqual(solve(2, [[1, 0]], 1), [0, 1])

    def test_bad_input(self):
        cases = [
            (0, [], 0),
            (-1, [], 0),
            (2.0, [], 0),
            (True, [], 0),
            (2, [], 2),
            (2, [], -1),
            (2, [], True),
            (2, [], "0"),
            (2, [(0, 2)], 1),
            (2, [(-1, 0)], 1),
            (2, [(0, -1)], 1),
            (2, [(0,)], 1),
            (2, [(0, 1, 1)], 1),
            (2, ["01"], 1),
            (2, [5], 1),
        ]
        for solve in SOLVERS + (build_rounds,):
            for n, pairs, target in cases:
                with self.subTest(solve=solve.__name__, case=(n, pairs, target)):
                    self.assert_plain_value_error(lambda: solve(n, pairs, target))

    def test_input_is_not_changed(self):
        pairs = list(DIAMOND)
        for solve in SOLVERS + (build_rounds,):
            solve(5, pairs, 0)
            self.assertEqual(pairs, DIAMOND)

    def test_long_chain(self):
        size = 30_000
        pairs = [(i, i + 1) for i in range(size - 1)]
        expected = list(range(size - 1, -1, -1))
        for solve in SOLVERS:
            self.assertEqual(solve(size, pairs, 0), expected)
        pairs.append((size - 1, 0))
        with self.assertRaises(CycleError) as caught:
            build_order(size, pairs, 0)
        self.assertEqual(len(caught.exception.cycle), size + 1)
        self.assertEqual(build_order_or_empty(size, pairs, 0), [])

    def test_shared_needs_are_not_explored_again(self):
        # Each layer has two services that need both services of the next layer. A
        # search without memory would follow 2**40 paths.
        layers = 40
        pairs = [
            (2 * i + a, 2 * i + 2 + b)
            for i in range(layers) for a in (0, 1) for b in (0, 1)
        ]
        n = 2 * layers + 2
        for solve in SOLVERS:
            self.assert_valid(pairs, solve(n, pairs, 0), set(range(n)) - {1})


class CycleTests(Base):
    def test_cycle_that_the_target_reaches(self):
        pairs = [(0, 1), (1, 2), (2, 1)]
        self.assert_cycle(pairs, lambda: build_order(3, pairs, 0))
        self.assert_cycle(pairs, lambda: build_rounds(3, pairs, 0))
        self.assertEqual(build_order_or_empty(3, pairs, 0), [])

    def test_report_leaves_out_the_path_into_the_cycle(self):
        with self.assertRaises(CycleError) as caught:
            build_order(4, [(0, 1), (1, 2), (2, 3), (3, 2)], 0)
        self.assertEqual(caught.exception.cycle, [2, 3, 2])

    def test_self_dependency(self):
        with self.assertRaises(CycleError) as caught:
            build_order(1, [(0, 0)], 0)
        self.assertEqual(caught.exception.cycle, [0, 0])
        self.assertEqual(build_order_or_empty(1, [(0, 0)], 0), [])

    def test_cycle_that_only_points_at_the_target(self):
        # Services 1 and 2 depend on each other and on 0, and 0 does not need them.
        pairs = [(1, 2), (2, 1), (1, 0), (2, 0), (0, 3)]
        for solve in SOLVERS:
            self.assertEqual(solve(4, pairs, 0), [3, 0])
        self.assertEqual(build_rounds(4, pairs, 0), [[3], [0]])
        self.assert_cycle(pairs, lambda: full_build_order(4, pairs))

    def test_cycle_after_a_finished_branch(self):
        pairs = [(0, 3), (0, 1), (1, 3), (1, 2), (2, 3), (2, 0)]
        self.assert_cycle(pairs, lambda: build_order(4, pairs, 0))
        self.assertEqual(build_order_or_empty(4, pairs, 0), [])


class PlannerTests(Base):
    def test_queries_do_not_affect_each_other(self):
        planner = BuildPlanner(5, DIAMOND)
        for target in (0, 4, 0, 1, 3, 1):
            needed = brute_needed(DIAMOND, [target])
            self.assert_valid(DIAMOND, planner.build_order(target), needed)

    def test_planner_survives_a_cycle_query(self):
        planner = BuildPlanner(3, [(0, 1), (1, 0), (0, 2)])
        for _ in range(2):
            with self.assertRaises(CycleError):
                planner.build_order(0)
        self.assertEqual(planner.build_order(2), [2])

    def test_later_changes_to_the_pairs_have_no_effect(self):
        pairs = [[0, 1]]
        planner = BuildPlanner(3, pairs)
        pairs[0][1] = 2
        pairs.append([1, 2])
        self.assertEqual(planner.build_order(0), [1, 0])


class FullOrderTests(Base):
    def test_all_services_are_present(self):
        self.assert_valid(DIAMOND, full_build_order(5, DIAMOND), range(5))
        self.assertEqual(sorted(full_build_order(3, [])), [0, 1, 2])
        self.assertEqual(full_build_order(0, []), [])

    def test_cycle_anywhere_is_an_error(self):
        pairs = [(1, 2), (2, 1)]
        self.assert_cycle(pairs, lambda: full_build_order(3, pairs))

    def test_bad_input(self):
        self.assert_plain_value_error(lambda: full_build_order(-1, []))
        self.assert_plain_value_error(lambda: full_build_order(2, [(0, 2)]))


class RoundTests(Base):
    def test_examples(self):
        rounds = [sorted(r) for r in build_rounds(5, DIAMOND, 0)]
        self.assertEqual(rounds, [[3], [1, 2], [0]])
        self.assertEqual(build_rounds(2, [], 1), [[1]])

    def test_repeated_pairs_do_not_add_rounds(self):
        pairs = [(0, 1), (0, 1), (0, 2), (1, 2), (0, 2), (3, 0)]
        self.assertEqual(build_rounds(4, pairs, 0), [[2], [1], [0]])

    def test_direct_need_that_is_also_indirect(self):
        # Service 2 is a direct need of 0, and it must still be built before 1.
        pairs = [(0, 1), (0, 2), (1, 2)]
        self.assertEqual(build_rounds(3, pairs, 0), [[2], [1], [0]])


class RandomTests(Base):
    def test_against_brute_force(self):
        rng = random.Random(210)
        cycles = 0
        for trial in range(1500):
            n = rng.randint(1, 8)
            pairs = random_pairs(rng, n, rng.randint(0, 12), trial % 2 == 0)
            target = rng.randrange(n)
            needed = brute_needed(pairs, [target])
            if brute_has_cycle(pairs, needed):
                cycles += 1
                self.assert_cycle(pairs, lambda: build_order(n, pairs, target))
                self.assert_cycle(pairs, lambda: build_rounds(n, pairs, target))
                self.assertEqual(build_order_or_empty(n, pairs, target), [])
            else:
                for solve in SOLVERS:
                    order = solve(n, pairs, target)
                    self.assert_valid(pairs, order, needed)
                    self.assertEqual(order[-1], target)
                rounds = [sorted(r) for r in build_rounds(n, pairs, target)]
                self.assertEqual(rounds, brute_rounds(pairs, needed))
            if brute_has_cycle(pairs, range(n)):
                self.assert_cycle(pairs, lambda: full_build_order(n, pairs))
            else:
                self.assert_valid(pairs, full_build_order(n, pairs), range(n))
        self.assertGreater(cycles, 100)


if __name__ == "__main__":
    unittest.main()
