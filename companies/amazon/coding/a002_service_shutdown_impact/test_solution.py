import random
import unittest
from itertools import permutations

from solution import (
    Service,
    ServiceRegistry,
    affected_from_dependents,
    affected_services,
    affected_services_alternative,
    can_finish_courses,
    course_order,
    find_course_cycle,
    makeable_items,
    minimum_months,
)

SOURCE_PAIRS = [("A", "B"), ("C", "B"), ("D", "C")]


# ---------- brute-force helpers, all independent of the module under test ----------

def brute_affected(pairs, seeds):
    """Rescan every pair until nothing changes."""
    down = set(seeds)
    changed = True
    while changed:
        changed = False
        for consumer, dependency in pairs:
            if dependency in down and consumer not in down:
                down.add(consumer)
                changed = True
    return down - set(seeds)


def valid_order(n, prerequisites, order):
    if sorted(order) != list(range(n)):
        return False
    place = {course: i for i, course in enumerate(order)}
    return all(place[b] < place[a] for a, b in prerequisites)


def brute_can_finish(n, prerequisites):
    return any(valid_order(n, prerequisites, p) for p in permutations(range(n)))


def valid_cycle(prerequisites, cycle):
    edges = {(b, a) for a, b in prerequisites}
    return (len(cycle) > 0 and len(set(cycle)) == len(cycle)
            and all((cycle[i - 1], cycle[i]) in edges for i in range(len(cycle))))


def brute_makeable(needs, supplies):
    have, made = set(supplies), set()
    for _ in range(len(needs) + 1):
        for item, ingredients in needs.items():
            if all(i in have for i in ingredients):
                made.add(item)
                have.add(item)
    return made


def brute_months(n, prerequisites, months):
    def finish(course):
        return months[course] + max((finish(b) for a, b in prerequisites if a == course), default=0)
    return max((finish(c) for c in range(n)), default=0)


class AffectedServices(unittest.TestCase):
    both = (affected_services, affected_services_alternative)

    def check(self, pairs, seeds, expected):
        for solve in self.both:
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve(pairs, seeds), expected)

    def test_source_example(self):
        self.check(SOURCE_PAIRS, ["B"], {"A", "C", "D"})

    def test_middle_and_top_of_the_chain(self):
        self.check(SOURCE_PAIRS, ["C"], {"D"})
        self.check(SOURCE_PAIRS, ["A"], set())

    def test_empty_inputs(self):
        self.check(SOURCE_PAIRS, [], set())
        self.check([], ["B"], set())
        self.check([], [], set())

    def test_shut_down_service_that_depends_on_another_is_left_out(self):
        self.check(SOURCE_PAIRS, ["B", "C"], {"A", "D"})

    def test_duplicates(self):
        self.check(SOURCE_PAIRS * 2, ["B", "B"], {"A", "C", "D"})

    def test_diamond(self):
        pairs = [("L", "base"), ("R", "base"), ("top", "L"), ("top", "R")]
        self.check(pairs, ["base"], {"L", "R", "top"})
        self.check(pairs, ["L"], {"top"})

    def test_one_failed_dependency_out_of_two_is_enough(self):
        self.check([("X", "P"), ("X", "Q")], ["P"], {"X"})

    def test_separate_part_is_untouched_and_unknown_name_is_harmless(self):
        self.check(SOURCE_PAIRS + [("Y", "Z")], ["Z"], {"Y"})
        self.check(SOURCE_PAIRS, ["nowhere"], set())

    def test_cycle_and_self_dependency_still_finish(self):
        self.check([("A", "B"), ("B", "A"), ("C", "A")], ["A"], {"B", "C"})
        self.check([("A", "A")], ["A"], set())

    def test_every_seed_in_a_cycle_is_left_out(self):
        pairs = [("A", "B"), ("B", "C"), ("C", "A"), ("D", "A"), ("E", "D")]
        self.check(pairs, ["A", "B", "C"], {"D", "E"})
        self.check(pairs, ["E"], set())

    def test_dense_layers_with_many_shared_consumers(self):
        # Every service of a layer needs every service of the layer before it.
        pairs = [((f"{layer + 1}.{i}"), f"{layer}.{j}")
                 for layer in range(30) for i in range(20) for j in range(20)]
        expected = {f"{layer}.{i}" for layer in range(1, 31) for i in range(20)}
        self.check(pairs, ["0.0"], expected)

    def test_names_that_only_look_alike_are_different(self):
        self.check([("A", "s1"), ("B", "s\uff11"), ("C", "S1")], ["s1"], {"A"})

    def test_generators_are_accepted(self):
        for solve in self.both:
            self.assertEqual(solve((p for p in SOURCE_PAIRS), (s for s in "B")), {"A", "C", "D"})

    def test_long_chain(self):
        n = 30_000
        pairs = [(f"s{i + 1}", f"s{i}") for i in range(n)]
        self.check(pairs, ["s0"], {f"s{i}" for i in range(1, n + 1)})

    def test_bad_input(self):
        bad = [
            (SOURCE_PAIRS, "B"),
            (SOURCE_PAIRS, [""]),
            (SOURCE_PAIRS, [3]),
            ([("A",)], ["A"]),
            ([("A", "B", "C")], ["A"]),
            (["AB"], ["A"]),
            ([("", "B")], ["B"]),
            ([("A", "")], ["B"]),
            ([("A", None)], ["B"]),
        ]
        for solve in self.both:
            for pairs, seeds in bad:
                with self.subTest(solve=solve.__name__, pairs=pairs, seeds=seeds):
                    with self.assertRaises(ValueError):
                        solve(pairs, seeds)

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(600):
            names = [f"s{i}" for i in range(rng.randint(1, 8))]
            pairs = [(rng.choice(names), rng.choice(names)) for _ in range(rng.randint(0, 12))]
            seeds = rng.sample(names, rng.randint(0, len(names)))
            expected = brute_affected(pairs, seeds)
            self.assertEqual(affected_services(pairs, seeds), expected)
            self.assertEqual(affected_services_alternative(pairs, seeds), expected)
            dependents = {}
            for consumer, dependency in pairs:
                dependents.setdefault(dependency, []).append(consumer)
            self.assertEqual(affected_from_dependents(dependents, seeds), expected)
            registry = ServiceRegistry(
                Service(name, tuple(d for c, d in pairs if c == name)) for name in names)
            self.assertEqual(registry.shutdown(seeds), expected)


class MapInput(unittest.TestCase):
    def test_source_example(self):
        dependents = {"B": ["A", "C"], "C": ["D"]}
        self.assertEqual(affected_from_dependents(dependents, ["B"]), {"A", "C", "D"})
        self.assertEqual(affected_from_dependents(dependents, ["B", "C"]), {"A", "D"})

    def test_input_is_not_changed(self):
        dependents = {"B": ["A", "C"], "C": ["D"]}
        affected_from_dependents(dependents, ["B", "D", "Q"])
        self.assertEqual(dependents, {"B": ["A", "C"], "C": ["D"]})

    def test_bad_input(self):
        for dependents, seeds in [({"B": "AC"}, ["B"]), ({"": ["A"]}, ["B"]),
                                  ({"B": [""]}, ["B"]), ({"B": ["A"]}, "B")]:
            with self.subTest(dependents=dependents, seeds=seeds):
                with self.assertRaises(ValueError):
                    affected_from_dependents(dependents, seeds)


class Registry(unittest.TestCase):
    def build(self):
        # D is listed first on purpose, before the service that it needs.
        return ServiceRegistry([Service("D", ("C",)), Service("A", ("B",)),
                                Service("C", ("B",)), Service("B")])

    def test_source_example_and_repeat_calls(self):
        registry = self.build()
        self.assertEqual(registry.shutdown(["B"]), {"A", "C", "D"})
        self.assertEqual(registry.shutdown(["C"]), {"D"})
        self.assertEqual(registry.shutdown(["B"]), {"A", "C", "D"})
        self.assertEqual(registry.shutdown([]), set())

    def test_unknown_or_malformed_shutdown(self):
        for names in (["B", "nowhere"], "B", [""]):
            with self.subTest(names=names):
                with self.assertRaises(ValueError):
                    self.build().shutdown(names)

    def test_bad_services(self):
        for services in ([Service("A"), Service("A")], [Service("A", ("B",))],
                         [Service("")], [Service("A"), Service("B", "A")]):
            with self.subTest(services=services):
                with self.assertRaises(ValueError):
                    ServiceRegistry(services)


class Courses(unittest.TestCase):
    def test_small_cases(self):
        self.assertTrue(can_finish_courses(2, [[1, 0]]))
        self.assertFalse(can_finish_courses(2, [[1, 0], [0, 1]]))
        self.assertEqual(course_order(2, [[1, 0]]), [0, 1])
        self.assertIsNone(course_order(2, [[1, 0], [0, 1]]))

    def test_zero_courses_and_no_prerequisites(self):
        self.assertTrue(can_finish_courses(0, []))
        self.assertEqual(course_order(0, []), [])
        self.assertEqual(find_course_cycle(0, []), [])
        self.assertTrue(valid_order(3, [], course_order(3, [])))

    def test_repeated_pair_is_not_a_cycle(self):
        self.assertEqual(course_order(2, [[1, 0], [1, 0]]), [0, 1])
        self.assertEqual(find_course_cycle(2, [[1, 0], [1, 0]]), [])

    def test_self_prerequisite(self):
        self.assertFalse(can_finish_courses(2, [[1, 1]]))
        self.assertEqual(find_course_cycle(2, [[1, 1]]), [1])

    def test_cycle_leaves_out_courses_that_only_wait_for_it(self):
        # 0 -> 1 -> 2 -> 0 is the cycle. Course 3 needs 2, course 4 needs 3, and 5 is free.
        prerequisites = [[4, 3], [3, 2], [1, 0], [2, 1], [0, 2], [0, 5]]
        cycle = find_course_cycle(6, prerequisites)
        self.assertEqual(set(cycle), {0, 1, 2})
        self.assertTrue(valid_cycle(prerequisites, cycle))

    def test_two_cycles_joined_by_a_path(self):
        # 0 and 1 form a cycle, 2 waits for it, and 3 and 4 form a cycle that waits for 2.
        prerequisites = [[0, 1], [1, 0], [2, 1], [3, 2], [3, 4], [4, 3]]
        cycle = find_course_cycle(5, prerequisites)
        self.assertIn(set(cycle), ({0, 1}, {3, 4}))
        self.assertTrue(valid_cycle(prerequisites, cycle))

    def test_long_chain_and_long_cycle(self):
        n = 30_000
        chain = [[i + 1, i] for i in range(n - 1)]
        self.assertEqual(course_order(n, chain), list(range(n)))
        loop = chain + [[0, n - 1]]
        self.assertTrue(valid_cycle(loop, find_course_cycle(n, loop)))

    def test_bad_input(self):
        bad = [(-1, []), (True, []), (2.0, []), (2, [[1, -1]]), (2, [[-1, 0]]), (2, [[2, 0]]),
               (2, [[0, 2]]), (2, [[1, True]]), (2, [[1]]), (2, [[1, 0, 0]]), (0, [[0, 0]])]
        for solve in (can_finish_courses, course_order, find_course_cycle):
            for n, prerequisites in bad:
                with self.subTest(solve=solve.__name__, n=n, prerequisites=prerequisites):
                    with self.assertRaises(ValueError):
                        solve(n, prerequisites)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        seen = set()
        for _ in range(500):
            n = rng.randint(1, 5)
            prerequisites = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 6))]
            months = [rng.randint(0, 4) for _ in range(n)]
            possible = brute_can_finish(n, prerequisites)
            seen.add(possible)
            order = course_order(n, prerequisites)
            cycle = find_course_cycle(n, prerequisites)
            total = minimum_months(n, prerequisites, months)
            self.assertEqual(can_finish_courses(n, prerequisites), possible)
            if possible:
                self.assertTrue(valid_order(n, prerequisites, order))
                self.assertEqual(cycle, [])
                self.assertEqual(total, brute_months(n, prerequisites, months))
            else:
                self.assertIsNone(order)
                self.assertTrue(valid_cycle(prerequisites, cycle))
                self.assertIsNone(total)
        self.assertEqual(seen, {True, False})


class Recipes(unittest.TestCase):
    def test_chain_of_items(self):
        needs = {"sandwich": ["bread", "ham"], "bread": ["flour", "yeast"], "cake": ["flour", "egg"]}
        self.assertEqual(makeable_items(needs, ["flour", "yeast", "ham"]), {"bread", "sandwich"})

    def test_edges(self):
        self.assertEqual(makeable_items({}, ["flour"]), set())
        self.assertEqual(makeable_items({"water": [], "ice": ["water"]}, []), {"water", "ice"})
        self.assertEqual(makeable_items({"a": ["b"], "b": ["a"]}, []), set())
        self.assertEqual(makeable_items({"a": ["x", "x"]}, ["x", "x"]), {"a"})

    def test_item_that_is_also_a_supply(self):
        needs = {"bread": ["flour"], "toast": ["bread"]}
        self.assertEqual(makeable_items(needs, ["bread"]), {"toast"})
        self.assertEqual(makeable_items(needs, ["bread", "flour"]), {"bread", "toast"})

    def test_bad_input(self):
        for needs, supplies in [({"a": "xy"}, ["x"]), ({"a": ["x"]}, "x"),
                                ({"": ["x"]}, ["x"]), ({"a": [""]}, ["x"])]:
            with self.subTest(needs=needs, supplies=supplies):
                with self.assertRaises(ValueError):
                    makeable_items(needs, supplies)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        names = list("abcdefg")
        for _ in range(600):
            needs = {item: [rng.choice(names) for _ in range(rng.randint(0, 3))]
                     for item in rng.sample(names, rng.randint(0, 6))}
            supplies = rng.sample(names, rng.randint(0, 3))
            self.assertEqual(makeable_items(needs, supplies), brute_makeable(needs, supplies))


class Months(unittest.TestCase):
    def test_small_cases(self):
        # Courses 0 and 1 run together, and course 2 starts when the slower one ends.
        self.assertEqual(minimum_months(3, [[2, 0], [2, 1]], [3, 2, 5]), 8)
        self.assertEqual(minimum_months(2, [], [4, 6]), 6)
        self.assertEqual(minimum_months(0, [], []), 0)
        self.assertIsNone(minimum_months(2, [[0, 1], [1, 0]], [1, 1]))

    def test_bad_input(self):
        for n, prerequisites, months in [(2, [], [1]), (1, [], [-1]), (1, [], [1.5]),
                                         (2, [[0, -1]], [1, 1])]:
            with self.subTest(n=n, prerequisites=prerequisites, months=months):
                with self.assertRaises(ValueError):
                    minimum_months(n, prerequisites, months)


if __name__ == "__main__":
    unittest.main()
