import itertools
import random
import tracemalloc
import unittest
from collections.abc import Sequence

from solution import (
    RecipeStream,
    first_positions,
    match_recipes,
    match_recipes_tight_memory,
    match_recipes_tight_memory_fast,
    match_recipes_with_gaps,
    match_recipes_with_workers,
)

LINE = ["flour", "egg", "milk", "egg", "milk", "salt"]
RECIPES = [
    ["egg", "milk", "salt"],
    ["flour", "milk"],
    ["milk", "egg"],
    ["salt"],
    ["salt", "flour"],
]


def stream_answer(ingredients, recipes):
    stream = RecipeStream(recipes)
    for name in ingredients:
        stream.feed(name)
    return stream.results()


def three_workers(ingredients, recipes):
    return match_recipes_with_workers(ingredients, recipes, 3)


CONTIGUOUS = {
    "match_recipes": match_recipes,
    "stream": stream_answer,
    "tight": match_recipes_tight_memory,
    "tight_fast": match_recipes_tight_memory_fast,
    "workers": three_workers,
}


def brute_positions(ingredients, recipes):
    answer = []
    for recipe in recipes:
        starts = [
            s
            for s in range(len(ingredients) - len(recipe) + 1)
            if list(ingredients[s : s + len(recipe)]) == list(recipe)
        ]
        answer.append(starts[0] if starts else -1)
    return answer


def brute_gaps(ingredients, recipes):
    def one(recipe):
        # reach[j]: the first j names can be served by the ingredients so far
        reach = [True] + [False] * len(recipe)
        for name in ingredients:
            for j in range(len(recipe), 0, -1):
                if reach[j - 1] and recipe[j - 1] == name:
                    reach[j] = True
        return reach[-1]

    return [one(recipe) for recipe in recipes]


class CountingNames(Sequence):
    """A read-only list that counts reads and refuses slices."""

    def __init__(self, names):
        self.names = names
        self.reads = 0

    def __len__(self):
        return len(self.names)

    def __getitem__(self, index):
        if isinstance(index, slice):
            raise AssertionError("the inputs must not be sliced")
        if index < 0:
            raise AssertionError("negative index")
        self.reads += 1
        return self.names[index]


class ContiguousCase(unittest.TestCase):
    def check(self, ingredients, recipes, expected):
        for label, function in CONTIGUOUS.items():
            with self.subTest(function=label):
                self.assertEqual(function(ingredients, recipes), expected)


class ContiguousTests(ContiguousCase):
    def test_example_1(self):
        self.check(LINE, RECIPES, [True, False, True, True, False])

    def test_example_2_overlapping_start(self):
        self.check(["a", "a", "b"], [["a", "b"]], [True])
        self.check(list("aabaaabaaac"), [list("aabaaac")], [True])

    def test_example_3_order_and_whole_names(self):
        self.check(
            ["sea salt", "egg"],
            [["egg", "sea salt"], ["salt"], ["Egg"], ["egg"]],
            [False, False, False, True],
        )

    def test_whole_list_first_and_last(self):
        line = ["a", "b", "c"]
        self.check(
            line,
            [["a", "b", "c"], ["a"], ["c"], ["b", "c"], ["a", "b", "c", "d"]],
            [True, True, True, True, False],
        )

    def test_empty_inputs(self):
        self.check([], [[], ["a"]], [True, False])
        self.check(["a"], [[]], [True])
        self.check(["a"], [], [])
        self.check([], [], [])

    def test_duplicates_and_nested_recipes(self):
        self.check(
            ["x", "a", "b", "c"],
            [["b"], ["a", "b", "c"], ["b"], ["b", "c"], ["a", "b", "d"], ["c"]],
            [True, True, True, True, False, True],
        )

    def test_repeated_name_needs_enough_copies(self):
        self.check(["a", "a"], [["a", "a"], ["a", "a", "a"]], [True, False])

    def test_names_do_not_join_up(self):
        self.check(["ab", "c"], [["a", "bc"], ["ab", "c"]], [False, True])

    def test_empty_name_is_ordinary(self):
        self.check(["a", "", "b"], [["a", "b"], ["a", ""]], [False, True])

    def test_tuples_and_inputs_unchanged(self):
        line, recipes = ("a", "b"), (("b",), ("b", "a"))
        self.check(line, recipes, [True, False])
        mine = [["a", "b"], ["b"]]
        self.check(["a", "b"], mine, [True, True])
        self.assertEqual(mine, [["a", "b"], ["b"]])

    def test_random_against_brute_force(self):
        rng = random.Random(49)
        for _ in range(2500):
            names = "ab" if rng.random() < 0.6 else "abc"
            line = [rng.choice(names) for _ in range(rng.randint(0, 24))]
            recipes = []
            for _ in range(rng.randint(0, 5)):
                if line and rng.random() < 0.5:
                    low = rng.randrange(len(line))
                    recipe = line[low : low + rng.randint(1, 12)]
                    if rng.random() < 0.4:
                        recipe[rng.randrange(len(recipe))] = rng.choice(names)
                else:
                    recipe = [rng.choice(names) for _ in range(rng.randint(0, 9))]
                recipes.append(recipe)
            positions = brute_positions(line, recipes)
            self.assertEqual(first_positions(line, recipes), positions)
            self.check(line, recipes, [p >= 0 for p in positions])

    def test_every_short_two_name_input(self):
        def words(limit):
            result = [[]]
            for size in range(1, limit + 1):
                for bits in range(2**size):
                    result.append(["ab"[bits >> k & 1] for k in range(size)])
            return result

        recipes = words(6)
        for line in words(8):
            expected = [p >= 0 for p in brute_positions(line, recipes)]
            self.assertEqual(match_recipes(line, recipes), expected)
            self.assertEqual(match_recipes_tight_memory_fast(line, recipes), expected)

    def test_long_recipe_has_no_depth_limit(self):
        line = ["a"] * 5000 + ["b"]
        self.check(line, [["a"] * 4000 + ["b"]], [True])

    def test_bad_types(self):
        for label, function in CONTIGUOUS.items():
            for recipes in ("ab", ["ab"], [["a", 1]], [[None]], None, [None]):
                with self.subTest(function=label, recipes=recipes):
                    with self.assertRaises(ValueError):
                        function(["a"], recipes)
        everything_else = [
            match_recipes,
            match_recipes_tight_memory,
            match_recipes_tight_memory_fast,
            three_workers,
            first_positions,
            match_recipes_with_gaps,
        ]
        for function in everything_else:
            for line in ("ab", ["a", 2], None, {"a"}):
                with self.subTest(function=function.__name__, line=line):
                    with self.assertRaises(ValueError):
                        function(line, [["a"]])


class TightMemoryTests(unittest.TestCase):
    def test_inputs_are_not_sliced(self):
        for function in (match_recipes_tight_memory, match_recipes_tight_memory_fast):
            line = CountingNames(LINE)
            recipes = [CountingNames(recipe) for recipe in RECIPES]
            self.assertEqual(function(line, recipes), [True, False, True, True, False])

    def test_extra_memory_does_not_grow(self):
        line = ["a"] * 3000
        early = [["b"] + ["a"] * 2000]  # differs at the first name
        late = [["a"] * 2000 + ["b"]]  # differs at the last name
        cases = [
            (match_recipes_tight_memory, early),
            (match_recipes_tight_memory_fast, early),
            (match_recipes_tight_memory_fast, late),
        ]
        for function, recipes in cases:
            function(LINE, RECIPES)  # warm up
            tracemalloc.start()
            try:
                self.assertEqual(function(line, recipes), [False])
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            # A table with one entry per recipe name needs about 16 KB.
            self.assertLess(peak, 6000)

    def test_fast_version_reads_stay_linear(self):
        n, m = 4000, 2000
        half = ["a"] * (m // 2)
        cases = [
            (["a"] * n, ["a"] * m + ["b"]),
            (["a"] * n, ["b"] + ["a"] * m),
            (["a"] * n, half + ["b"] + half),
            (["a", "b"] * (n // 2), ["a", "b"] * (m // 2) + ["a", "a"]),
            (["b", "b", "a"] * (n // 3), ["a", "b"] * (m // 2)),
            ((["c"] + ["a", "b"] * 900 + ["a"]) * 3, ["b", "a"] * (m // 2)),
            ((half + ["b"]) * 4, half + ["b"] + half + ["a"]),
        ]
        for names, recipe_names in cases:
            line, recipe = CountingNames(names), CountingNames(recipe_names)
            self.assertEqual(match_recipes_tight_memory_fast(line, [recipe]), [False])
            total = len(names) + len(recipe_names)
            self.assertLessEqual(line.reads + recipe.reads, 12 * total)


class StreamTests(unittest.TestCase):
    def test_example_4(self):
        stream = RecipeStream([["egg", "milk"], ["milk"], ["milk", "egg"]])
        replies = [stream.feed(x) for x in ["egg", "milk", "egg", "milk"]]
        self.assertEqual(replies, [[], [0, 1], [2], []])
        self.assertEqual(stream.results(), [True, True, True])

    def test_results_before_and_during(self):
        stream = RecipeStream([[], ["a", "b"], ["b"]])
        self.assertEqual(stream.results(), [True, False, False])
        self.assertEqual(stream.feed("b"), [2])
        self.assertEqual(stream.results(), [True, False, True])

    def test_results_is_a_copy(self):
        stream = RecipeStream([["a"]])
        stream.results()[0] = True
        self.assertEqual(stream.results(), [False])

    def test_no_recipes(self):
        stream = RecipeStream([])
        self.assertEqual(stream.feed("a"), [])
        self.assertEqual(stream.results(), [])

    def test_duplicates_reported_together(self):
        stream = RecipeStream([["a"], ["b"], ["a"]])
        self.assertEqual(stream.feed("a"), [0, 2])
        self.assertEqual(stream.feed("a"), [])

    def test_bad_item_changes_nothing(self):
        stream = RecipeStream([["a", "b"]])
        stream.feed("a")
        for bad in (None, 3, ["b"], b"b"):
            with self.assertRaises(ValueError):
                stream.feed(bad)
        self.assertEqual(stream.feed("b"), [0])

    def test_random_first_completion_times(self):
        rng = random.Random(490)
        for _ in range(1500):
            line = [rng.choice("ab") for _ in range(rng.randint(0, 20))]
            recipes = [
                [rng.choice("ab") for _ in range(rng.randint(1, 6))]
                for _ in range(rng.randint(0, 6))
            ]
            expected = [[] for _ in line]
            for index, start in enumerate(brute_positions(line, recipes)):
                if start >= 0:
                    expected[start + len(recipes[index]) - 1].append(index)
            stream = RecipeStream(recipes)
            self.assertEqual([stream.feed(x) for x in line], expected)

    def test_many_nested_recipes(self):
        # 300 nested recipes all end at the same place on every step.
        stream = RecipeStream([["a"] * k for k in range(1, 301)])
        for step in range(100_000):
            self.assertEqual(stream.feed("a"), [step] if step < 300 else [])


class WorkerTests(unittest.TestCase):
    def test_run_that_crosses_a_border(self):
        line = list("abcdefgh")
        recipes = [list("de"), list("cdef"), list("abcdefgh"), list("fe")]
        for workers in range(1, 12):
            self.assertEqual(
                match_recipes_with_workers(line, recipes, workers),
                [True, True, True, False],
            )

    def test_random_worker_counts(self):
        rng = random.Random(4900)
        for _ in range(300):
            line = [rng.choice("abc") for _ in range(rng.randint(0, 15))]
            recipes = [
                [rng.choice("abc") for _ in range(rng.randint(0, 4))] for _ in range(4)
            ]
            expected = [p >= 0 for p in brute_positions(line, recipes)]
            workers = rng.randint(1, 8)
            self.assertEqual(
                match_recipes_with_workers(line, recipes, workers), expected
            )

    def test_bad_worker_counts(self):
        for workers in (0, -1, 1.5, True, "2", None):
            with self.assertRaises(ValueError):
                match_recipes_with_workers(["a"], [["a"]], workers)


class PositionTests(unittest.TestCase):
    def test_example_5(self):
        self.assertEqual(first_positions(LINE, RECIPES), [3, -1, 2, 5, -1])

    def test_edges(self):
        self.assertEqual(first_positions(["a", "a"], [["a"], [], ["b"]]), [0, 0, -1])
        self.assertEqual(first_positions([], [[], ["a"]]), [0, -1])
        with self.assertRaises(ValueError):
            first_positions(["a"], ["a"])


class GapTests(unittest.TestCase):
    def test_example_6(self):
        self.assertEqual(
            match_recipes_with_gaps(LINE, RECIPES), [True, True, True, True, False]
        )

    def test_edges(self):
        self.assertEqual(
            match_recipes_with_gaps(["a", "b", "a"], [["a", "a"], ["a"] * 3, [], ["b"]]),
            [True, False, True, True],
        )
        self.assertEqual(match_recipes_with_gaps([], [[], ["a"]]), [True, False])
        with self.assertRaises(ValueError):
            match_recipes_with_gaps(["a"], [["a", 5]])

    def test_no_repeated_work_on_equal_names(self):
        recipe = CountingNames(["a"] * 15)
        self.assertEqual(match_recipes_with_gaps(["a"] * 16, [recipe]), [True])
        self.assertLessEqual(recipe.reads, 100)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(2000):
            line = [rng.choice("abc") for _ in range(rng.randint(0, 12))]
            recipes = [
                [rng.choice("abc") for _ in range(rng.randint(0, 6))]
                for _ in range(rng.randint(0, 5))
            ]
            self.assertEqual(
                match_recipes_with_gaps(line, recipes), brute_gaps(line, recipes)
            )


class AdversarialTests(ContiguousCase):
    def test_fallback_lands_inside_another_recipe(self):
        self.check(
            list("abcex"),
            [list("abcd"), list("bce"), list("cex"), list("bcd"), list("x")],
            [False, True, True, False, True],
        )

    def test_periodic_recipe_after_near_misses(self):
        # Each block matches the right part of the recipe and fails on the left.
        recipe = list("abaabaabaab")
        line = (list("b") + recipe[1:]) * 3
        self.check(line, [recipe], [brute_positions(line, [recipe])[0] >= 0])
        self.check(line + recipe, [recipe], [True])

    def test_names_that_only_look_equal(self):
        line = ["caf\u00e9", "\uff11", "\U0001f95a"]
        self.check(
            line,
            [["cafe\u0301"], ["1"], ["caf\u00e9", "\uff11"], ["\U0001f95a"]],
            [False, False, True, True],
        )

    def test_every_short_three_name_recipe(self):
        rng = random.Random(4949)
        recipes = [
            list(word)
            for size in range(1, 5)
            for word in itertools.product("abc", repeat=size)
        ]
        for _ in range(40):
            line = [rng.choice("abc") for _ in range(rng.randint(0, 40))]
            positions = brute_positions(line, recipes)
            self.assertEqual(first_positions(line, recipes), positions)
            self.check(line, recipes, [p >= 0 for p in positions])


if __name__ == "__main__":
    unittest.main()
