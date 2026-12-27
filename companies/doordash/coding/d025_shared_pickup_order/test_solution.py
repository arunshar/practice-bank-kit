"""Tests for d025: longest shared pickup order for two drivers."""
import random
import tracemalloc
import unittest
from itertools import combinations

from solution import (
    all_longest_shared_orders,
    longest_shared_order,
    longest_shared_order_low_memory,
    longest_shared_order_many,
    longest_shared_order_no_repeats,
    longest_shared_run,
    shared_order_length,
)

FIRST = ["Taco", "Sushi", "Pizza", "Curry", "Bagel"]
SECOND = ["Sushi", "Taco", "Curry", "Pizza", "Bagel"]
TWO_ROUTE_FUNCTIONS = (
    longest_shared_order,
    longest_shared_order_low_memory,
    longest_shared_order_no_repeats,
    shared_order_length,
    longest_shared_run,
    lambda a, b: all_longest_shared_orders(a, b, 5),
    lambda a, b: longest_shared_order_many([a, b]),
)


def follows(stops, route):
    """Say whether the stops appear in the route in this order."""
    remaining = iter(route)
    return all(stop in remaining for stop in stops)


def brute_force(routes):
    """Try position sets of routes[0], longest first and earliest first."""
    first = routes[0]
    for size in range(len(first), -1, -1):
        for chosen in combinations(range(len(first)), size):
            stops = [first[i] for i in chosen]
            if all(follows(stops, route) for route in routes[1:]):
                return stops
    raise AssertionError("the empty list follows every route")


def brute_force_all(first, second):
    size = len(brute_force([first, second]))
    found = {c for c in combinations(first, size) if follows(c, second)}
    return [list(order) for order in sorted(found)]


class BaseProblem(unittest.TestCase):
    def test_main_example(self):
        self.assertEqual(longest_shared_order(FIRST, SECOND), ["Taco", "Pizza", "Bagel"])

    def test_order_matters(self):
        self.assertEqual(longest_shared_order(["A", "B", "C"], ["C", "B", "A"]), ["A"])

    def test_repeats(self):
        self.assertEqual(
            longest_shared_order(["A", "B", "A", "C"], ["A", "A", "C", "B"]),
            ["A", "A", "C"],
        )

    def test_one_copy_matches_one_copy(self):
        self.assertEqual(longest_shared_order(["A", "A", "A"], ["A"]), ["A"])
        self.assertEqual(longest_shared_order(["A"], ["A", "A", "A"]), ["A"])

    def test_nothing_shared_and_empty(self):
        self.assertEqual(longest_shared_order(["A", "B"], ["C"]), [])
        self.assertEqual(longest_shared_order([], ["A"]), [])
        self.assertEqual(longest_shared_order(["A"], []), [])
        self.assertEqual(longest_shared_order([], []), [])

    def test_equal_routes_and_contained_route(self):
        self.assertEqual(longest_shared_order(FIRST, FIRST), FIRST)
        self.assertEqual(longest_shared_order(FIRST, ["Sushi", "Bagel"]), ["Sushi", "Bagel"])

    def test_match_at_far_ends(self):
        self.assertEqual(longest_shared_order(["A", "X"], ["Y", "A"]), ["A"])
        self.assertEqual(longest_shared_order(["X", "A"], ["A", "Y"]), ["A"])

    def test_tie_uses_the_first_route(self):
        self.assertEqual(longest_shared_order(["A", "B"], ["B", "A"]), ["A"])
        self.assertEqual(longest_shared_order(["B", "A"], ["A", "B"]), ["B"])

    def test_names_are_exact(self):
        self.assertEqual(longest_shared_order(["taco", "Taco "], ["Taco"]), [])

    def test_names_are_whole_strings(self):
        self.assertEqual(longest_shared_order(["AB", "C"], ["A", "BC"]), [])

    def test_inputs_are_not_changed_and_tuples_work(self):
        first, second = list(FIRST), list(SECOND)
        longest_shared_order(first, second)
        self.assertEqual((first, second), (FIRST, SECOND))
        self.assertEqual(
            longest_shared_order(tuple(FIRST), tuple(SECOND)), ["Taco", "Pizza", "Bagel"]
        )

    def test_long_routes(self):
        route = [f"R{i}" for i in range(1500)]
        self.assertEqual(longest_shared_order(route, route[1:]), route[1:])

    def test_random_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(1500):
            names = "ABCDEF"[: rng.randint(1, 6)]
            first = rng.choices(names, k=rng.randint(0, 8))
            second = rng.choices(names, k=rng.randint(0, 8))
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    longest_shared_order(first, second), brute_force([first, second])
                )


    def test_swapping_the_routes_keeps_the_length(self):
        rng = random.Random(31)
        for _ in range(300):
            first = rng.choices("ABCD", k=rng.randint(0, 25))
            second = rng.choices("ABCD", k=rng.randint(0, 25))
            stops = longest_shared_order(first, second)
            other = longest_shared_order(second, first)
            self.assertEqual(len(stops), len(other))
            self.assertEqual(len(stops), shared_order_length(first, second))
            self.assertTrue(follows(stops, first) and follows(stops, second))

    def test_similar_looking_names_do_not_match(self):
        self.assertEqual(longest_shared_order(["Caf\u00e9"], ["Cafe\u0301"]), [])


class Adversarial(unittest.TestCase):
    def test_one_name_repeated_on_uneven_routes(self):
        many, few = ["A"] * 900, ["A"] * 3
        for first, second in ((many, few), (few, many)):
            self.assertEqual(longest_shared_order(first, second), few)
            self.assertEqual(longest_shared_order_low_memory(first, second), few)
            self.assertEqual(longest_shared_run(first, second), few)

    def test_non_ascii_digits_are_different_names(self):
        first, second = ["1", "\u0661", "\uff11"], ["\uff11", "1", "\u0661"]
        self.assertEqual(longest_shared_order(first, second), ["1", "\u0661"])
        self.assertEqual(longest_shared_order_no_repeats(first, second), ["1", "\u0661"])


class Validation(unittest.TestCase):
    def test_invalid_routes(self):
        for bad in ("Taco", ["Taco", ""], ["Taco", 3], [None]):
            for index, function in enumerate(TWO_ROUTE_FUNCTIONS):
                with self.subTest(bad=bad, function=index):
                    with self.assertRaises(ValueError):
                        function(bad, ["Taco"])
                    with self.assertRaises(ValueError):
                        function(["Taco"], bad)


class LengthAndLowMemory(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(shared_order_length(FIRST, SECOND), 3)
        self.assertEqual(shared_order_length([], ["A"]), 0)
        self.assertEqual(shared_order_length(["A"], []), 0)
        self.assertEqual(longest_shared_order_low_memory([], ["A"]), [])
        self.assertEqual(longest_shared_order_low_memory(["A"], ["B", "A"]), ["A"])

    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(1000):
            names = "ABCDEF"[: rng.randint(1, 6)]
            first = rng.choices(names, k=rng.randint(0, 8))
            second = rng.choices(names, k=rng.randint(0, 8))
            with self.subTest(first=first, second=second):
                size = len(brute_force([first, second]))
                self.assertEqual(shared_order_length(first, second), size)
                stops = longest_shared_order_low_memory(first, second)
                self.assertEqual(len(stops), size)
                self.assertTrue(follows(stops, first) and follows(stops, second))

    def test_memory_stays_small(self):
        rng = random.Random(27)
        names = [f"R{i}" for i in range(20)]
        first, second = rng.choices(names, k=700), rng.choices(names, k=700)
        for function in (shared_order_length, longest_shared_order_low_memory):
            tracemalloc.start()
            function(first, second)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            # A full 700 by 700 table needs about 4 MB.
            self.assertLess(peak, 400_000)


    def test_low_memory_on_very_uneven_routes(self):
        rng = random.Random(32)
        for _ in range(200):
            first = rng.choices("ABC", k=rng.randint(0, 3))
            second = rng.choices("ABC", k=rng.randint(0, 40))
            for a, b in ((first, second), (second, first)):
                stops = longest_shared_order_low_memory(a, b)
                self.assertEqual(len(stops), len(longest_shared_order(a, b)))
                self.assertTrue(follows(stops, a) and follows(stops, b))


class NoRepeats(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            longest_shared_order_no_repeats(FIRST, SECOND), ["Taco", "Pizza", "Bagel"]
        )
        self.assertEqual(longest_shared_order_no_repeats([], []), [])
        self.assertEqual(longest_shared_order_no_repeats(["A"], ["B"]), [])

    def test_repeat_is_rejected(self):
        with self.assertRaises(ValueError):
            longest_shared_order_no_repeats(["A", "A"], ["A"])
        with self.assertRaises(ValueError):
            longest_shared_order_no_repeats(["A"], ["B", "B"])

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(1000):
            first = rng.sample("ABCDEFGHI", rng.randint(0, 8))
            second = rng.sample("ABCDEFGHI", rng.randint(0, 8))
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    longest_shared_order_no_repeats(first, second),
                    brute_force([first, second]),
                )

    def test_large(self):
        route = [f"R{i}" for i in range(100_000)]
        moved = route[50_000:] + route[:50_000]
        self.assertEqual(longest_shared_order_no_repeats(route, moved), route[:50_000])


class AllOrders(unittest.TestCase):
    def test_main_example(self):
        self.assertEqual(
            all_longest_shared_orders(FIRST, SECOND, 10),
            [
                ["Sushi", "Curry", "Bagel"],
                ["Sushi", "Pizza", "Bagel"],
                ["Taco", "Curry", "Bagel"],
                ["Taco", "Pizza", "Bagel"],
            ],
        )

    def test_limit(self):
        self.assertEqual(
            all_longest_shared_orders(FIRST, SECOND, 1), [["Sushi", "Curry", "Bagel"]]
        )

    def test_nothing_shared(self):
        self.assertEqual(all_longest_shared_orders(["A"], ["B"], 3), [[]])
        self.assertEqual(all_longest_shared_orders([], [], 3), [[]])

    def test_same_names_count_once(self):
        self.assertEqual(all_longest_shared_orders(["A", "A"], ["A"], 9), [["A"]])

    def test_bad_limit(self):
        for limit in (0, -1, 1.0, True, "2"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                all_longest_shared_orders(["A"], ["A"], limit)

    def test_huge_number_of_answers(self):
        first, second = [], []
        for i in range(40):  # Each pair doubles the number of answers.
            first += [f"{i:02}a", f"{i:02}b"]
            second += [f"{i:02}b", f"{i:02}a"]
        orders = all_longest_shared_orders(first, second, 2)
        start = [f"{i:02}a" for i in range(39)]
        self.assertEqual(orders, [start + ["39a"], start + ["39b"]])

    def test_deep_answer(self):
        route = [f"R{i:04}" for i in range(1100)]
        # Every shared name is checked at each step, so keep the names few.
        same = ["A"] * 1100
        self.assertEqual(all_longest_shared_orders(same, same, 2), [same])
        self.assertEqual(all_longest_shared_orders(route, route[:3], 2), [route[:3]])

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(800):
            names = "ABCDE"[: rng.randint(1, 5)]
            first = rng.choices(names, k=rng.randint(0, 7))
            second = rng.choices(names, k=rng.randint(0, 7))
            limit = rng.choice([1, 2, 3, 1000])
            with self.subTest(first=first, second=second, limit=limit):
                self.assertEqual(
                    all_longest_shared_orders(first, second, limit),
                    brute_force_all(first, second)[:limit],
                )


class ManyDrivers(unittest.TestCase):
    def test_examples(self):
        third = ["Bagel", "Sushi", "Curry", "Taco", "Pizza"]
        self.assertEqual(
            longest_shared_order_many([FIRST, SECOND, third]), ["Taco", "Pizza"]
        )
        self.assertEqual(longest_shared_order_many([FIRST]), FIRST)
        self.assertEqual(longest_shared_order_many([FIRST, []]), [])
        self.assertEqual(longest_shared_order_many([["A"], ["A"], ["B"]]), [])

    def test_bad_input(self):
        for bad in ([], "AB", [["A"], ["A", "A"]], [["A"], ["A"], "A"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_shared_order_many(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(800):
            routes = [
                rng.sample("ABCDEFGH", rng.randint(4, 8)) for _ in range(rng.randint(1, 4))
            ]
            with self.subTest(routes=routes):
                self.assertEqual(longest_shared_order_many(routes), brute_force(routes))


def brute_force_run(first, second):
    """Try every slice of `first`, longest first and earliest first."""
    for size in range(len(first), 0, -1):
        for start in range(len(first) - size + 1):
            part = first[start:start + size]
            if any(second[j:j + size] == part for j in range(len(second) - size + 1)):
                return part
    return []


class NothingSkipped(unittest.TestCase):
    def test_example(self):
        second = ["Sushi", "Pizza", "Taco", "Curry", "Bagel"]
        self.assertEqual(longest_shared_run(FIRST, second), ["Sushi", "Pizza"])
        self.assertEqual(longest_shared_run(FIRST, SECOND), ["Taco"])

    def test_edges(self):
        self.assertEqual(longest_shared_run([], []), [])
        self.assertEqual(longest_shared_run(["A"], []), [])
        self.assertEqual(longest_shared_run(["A"], ["B"]), [])
        self.assertEqual(longest_shared_run(FIRST, FIRST), FIRST)
        self.assertEqual(longest_shared_run(("A", "B"), ("B",)), ["B"])

    def test_run_at_each_end(self):
        self.assertEqual(longest_shared_run(["X", "Y", "A", "B"], ["A", "B", "Z"]), ["A", "B"])
        self.assertEqual(longest_shared_run(["A", "B", "Z"], ["X", "Y", "A", "B"]), ["A", "B"])

    def test_tie_uses_the_first_route(self):
        first, second = ["A", "B", "X", "C", "D"], ["C", "D", "Y", "A", "B"]
        self.assertEqual(longest_shared_run(first, second), ["A", "B"])
        self.assertEqual(longest_shared_run(second, first), ["C", "D"])

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(1500):
            names = "ABCD"[: rng.randint(1, 4)]
            first = rng.choices(names, k=rng.randint(0, 10))
            second = rng.choices(names, k=rng.randint(0, 10))
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    longest_shared_run(first, second), brute_force_run(first, second)
                )


if __name__ == "__main__":
    unittest.main()
