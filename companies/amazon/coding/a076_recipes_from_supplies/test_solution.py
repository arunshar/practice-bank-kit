"""Tests for a076: Find all recipes that can be made from supplies."""

import copy
import json
import random
import unittest

from solution import (
    RecipeBook,
    blocked_recipes,
    find_all_recipes,
    preparation_stages,
    solve_json_line,
)

SANDWICH = (["sandwich", "bread"], [["bread", "meat"], ["yeast", "flour"]], ["yeast", "flour", "meat"])
CAKE = (["cake", "icing"], [["flour", "icing"], ["sugar", "butter"]], ["flour", "sugar"])
STEW = (
    ["stew", "stock", "toast"],
    [["stock", "salt"], ["stew", "water"], ["bread"]],
    ["salt", "water", "bread"],
)

BAD_INPUTS = {
    "too few lists": (["a", "b"], [["x"]], ["x"]),
    "too many lists": (["a"], [["x"], ["x"]], ["x"]),
    "repeated recipe": (["a", "a"], [["x"], ["y"]], ["x"]),
    "repeated ingredient": (["a"], [["x", "x"]], ["x"]),
    "repeated supply": (["a"], [["x", "y"]], ["x", "x"]),
    "recipe is a supply": (["a"], [["x"]], ["a"]),
    "empty recipe name": ([""], [["x"]], ["x"]),
    "empty ingredient name": (["a"], [[""]], ["x"]),
    "empty supply name": (["a"], [["x"]], [""]),
    "number as a name": (["a"], [[1]], ["x"]),
    "list as a name": (["a"], [[["x"]]], ["x"]),
    "string as ingredient list": (["a"], ["xy"], ["x", "y"]),
    "string as supplies": (["a"], [["x"]], "x"),
    "string as recipes": ("a", [["x"]], ["x"]),
    "null ingredients": (["a"], None, ["x"]),
}


def slow_stages(recipes, ingredients, supplies):
    """Brute force: rescan every recipe, one full round per stage."""
    have = set(supplies)
    stages = []
    while True:
        stage = [
            name
            for name, items in zip(recipes, ingredients)
            if name not in have and all(item in have for item in items)
        ]
        if not stage:
            return stages
        stages.append(stage)
        have.update(stage)


def slow_answer(recipes, ingredients, supplies):
    made = {name for stage in slow_stages(recipes, ingredients, supplies) for name in stage}
    return [name for name in recipes if name in made]


def random_case(rng):
    recipes = [f"r{i}" for i in range(rng.randint(0, 8))]
    base = [f"s{i}" for i in range(rng.randint(1, 6))]
    rng.shuffle(recipes)
    supplies = [item for item in base if rng.random() < 0.8]
    rng.shuffle(supplies)
    pool = recipes + base
    ingredients = [
        rng.sample(pool, rng.randint(0 if rng.random() < 0.1 else 1, min(3, len(pool))))
        for _ in recipes
    ]
    return recipes, ingredients, supplies


class FindAllRecipesTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(find_all_recipes(*SANDWICH), ["sandwich", "bread"])

    def test_missing_item_blocks_a_chain(self):
        self.assertEqual(find_all_recipes(*CAKE), [])

    def test_circle_beside_a_dish_that_works(self):
        self.assertEqual(find_all_recipes(*STEW), ["toast"])

    def test_dish_that_needs_itself(self):
        self.assertEqual(find_all_recipes(["a"], [["a"]], ["x"]), [])
        self.assertEqual(find_all_recipes(["a"], [["x", "a"]], ["x"]), [])

    def test_dish_that_depends_on_a_circle(self):
        recipes = ["top", "a", "b"]
        self.assertEqual(find_all_recipes(recipes, [["a", "x"], ["b"], ["a"]], ["x"]), [])

    def test_one_item_serves_many_recipes(self):
        recipes = ["c", "b", "a", "d"]
        needs = [["x"], ["x", "c"], ["x", "c", "b"], ["c"]]
        self.assertEqual(find_all_recipes(recipes, needs, ["x"]), ["c", "b", "a", "d"])

    def test_all_but_one_item_is_not_enough(self):
        self.assertEqual(find_all_recipes(["a"], [["x", "y", "z"]], ["x", "z"]), [])

    def test_empty_lists(self):
        self.assertEqual(find_all_recipes([], [], []), [])
        self.assertEqual(find_all_recipes(["a"], [["x"]], []), [])
        self.assertEqual(find_all_recipes(["b", "a"], [["a"], []], []), ["b", "a"])

    def test_names_match_exactly(self):
        self.assertEqual(find_all_recipes(["a"], [["Flour"]], ["flour"]), [])
        self.assertEqual(find_all_recipes(["a"], [["flour "]], ["flour"]), [])

    def test_blocked_dish_is_not_an_item_for_others(self):
        # a gets one of its two items, so b must stay blocked while c is made.
        recipes = ["b", "a", "c"]
        needs = [["a", "x"], ["x", "gone"], ["x"]]
        self.assertEqual(find_all_recipes(recipes, needs, ["x"]), ["c"])

    def test_non_ascii_names(self):
        # The two spellings look the same, but they are different strings.
        self.assertEqual(find_all_recipes(["p\u00e2t\u00e9"], [["\u0661"]], ["\u0661"]), ["p\u00e2t\u00e9"])
        self.assertEqual(find_all_recipes(["a"], [["\u00e9"]], ["e\u0301"]), [])
        self.assertEqual(find_all_recipes(["a"], [["\u0661"]], ["1"]), [])

    def test_deep_chain_listed_backwards(self):
        size = 20_000
        recipes = [f"r{i}" for i in range(size, 0, -1)]
        needs = [[f"r{i - 1}"] for i in range(size, 0, -1)]
        self.assertEqual(find_all_recipes(recipes, needs, ["r0"]), recipes)

    def test_largest_stated_size(self):
        supplies = [f"s{i}" for i in range(100)]
        recipes = [f"r{i}" for i in range(100)]
        self.assertEqual(find_all_recipes(recipes, [supplies] * 100, supplies), recipes)
        self.assertEqual(find_all_recipes(recipes, [supplies] * 100, supplies[1:]), [])

    def test_tuples_work_and_inputs_do_not_change(self):
        self.assertEqual(find_all_recipes(("a",), (("x",),), ("x",)), ["a"])
        case = copy.deepcopy(SANDWICH)
        for function in (find_all_recipes, preparation_stages, blocked_recipes):
            function(*case)
            self.assertEqual(case, SANDWICH)

    def test_bad_inputs(self):
        for label, case in BAD_INPUTS.items():
            for function in (find_all_recipes, preparation_stages, blocked_recipes):
                with self.subTest(label=label, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(*case)


class JsonTest(unittest.TestCase):
    def test_source_example_text(self):
        line = (
            '{"recipes":["sandwich","bread"],"ingredients":[["bread","meat"],'
            '["yeast","flour"]],"supplies":["yeast","flour","meat"]}\n'
        )
        self.assertEqual(solve_json_line(line), '["sandwich","bread"]')

    def test_empty_answer_and_extra_key(self):
        line = '{"recipes":["a"],"ingredients":[["y"]],"supplies":["x"],"note":1}'
        self.assertEqual(solve_json_line(line), "[]")

    def test_bad_text(self):
        good = {"recipes": ["a"], "ingredients": [["x"]], "supplies": ["x"]}
        lines = ["", "not json", "[]", "null"]
        for key in good:
            lines.append(json.dumps({k: v for k, v in good.items() if k != key}))
            lines.append(json.dumps({**good, key: None}))
        for line in lines:
            with self.subTest(line=line), self.assertRaises(ValueError):
                solve_json_line(line)

    def test_deeply_nested_text(self):
        # Middle depths parse, but printing the value would overflow the stack.
        for depth in (1000, 60_000, 90_000, 1_000_000):
            nested = "[" * depth + "]" * depth
            for text in (nested, '{"recipes":["a"],"ingredients":[[' + nested + ']],"supplies":["x"]}'):
                with self.subTest(depth=depth), self.assertRaises(ValueError):
                    solve_json_line(text)


class StagesTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(preparation_stages(*SANDWICH), [["bread"], ["sandwich"]])
        self.assertEqual(preparation_stages(*CAKE), [])
        self.assertEqual(preparation_stages(*STEW), [["toast"]])

    def test_dish_waits_for_its_latest_item(self):
        recipes = ["top", "mid", "low", "side"]
        needs = [["side", "mid", "x"], ["low"], ["x"], ["x"]]
        self.assertEqual(
            preparation_stages(recipes, needs, ["x"]), [["low", "side"], ["mid"], ["top"]]
        )

    def test_order_inside_a_stage_follows_recipes(self):
        self.assertEqual(
            preparation_stages(["a", "b"], [["y"], ["x"]], ["x", "y"]), [["a", "b"]]
        )

    def test_dish_that_needs_nothing_is_in_stage_one(self):
        recipes = ["c", "b", "a"]
        self.assertEqual(
            preparation_stages(recipes, [["b"], ["x"], []], ["x"]), [["b", "a"], ["c"]]
        )
        self.assertEqual(preparation_stages([], [], []), [])


class BlockedTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(blocked_recipes(*SANDWICH), {})
        self.assertEqual(blocked_recipes(*CAKE), {"cake": ["icing"], "icing": ["butter"]})
        self.assertEqual(blocked_recipes(*STEW), {"stew": ["stock"], "stock": ["stew"]})

    def test_orders(self):
        result = blocked_recipes(["b", "a"], [["z", "x", "y"], ["b", "x"]], ["x"])
        self.assertEqual(list(result.items()), [("b", ["z", "y"]), ("a", ["b"])])


class RecipeBookTest(unittest.TestCase):
    def test_example(self):
        book = RecipeBook(*SANDWICH[:2])
        self.assertEqual(book.makeable(), [])
        self.assertEqual(book.add_supply("yeast"), [])
        self.assertEqual(book.add_supply("meat"), [])
        self.assertEqual(book.add_supply("flour"), ["sandwich", "bread"])
        self.assertEqual(book.makeable(), ["sandwich", "bread"])

    def test_repeated_and_unused_supplies(self):
        book = RecipeBook(["a"], [["x", "y"]])
        self.assertEqual(book.add_supply("x"), [])
        self.assertEqual(book.add_supply("x"), [])
        self.assertEqual(book.add_supply("unused"), [])
        self.assertEqual(book.makeable(), [])
        self.assertEqual(book.add_supply("y"), ["a"])
        self.assertEqual(book.add_supply("y"), [])

    def test_dish_that_needs_nothing(self):
        book = RecipeBook(["b", "a", "c"], [["a"], [], ["a", "x"]])
        self.assertEqual(book.makeable(), ["b", "a"])
        self.assertEqual(book.add_supply("x"), ["c"])

    def test_rejected_supply_changes_nothing(self):
        book = RecipeBook(["a", "b"], [["x"], ["a"]])
        for bad in ("a", "", None, 3, ["x"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                book.add_supply(bad)
        self.assertEqual(book.makeable(), [])
        self.assertEqual(book.add_supply("x"), ["a", "b"])

    def test_bad_recipes(self):
        for case in ((["a"], []), (["a", "a"], [["x"], ["y"]]), (["a"], [["x", "x"]]), (["a"], ["x"])):
            with self.subTest(case=case), self.assertRaises(ValueError):
                RecipeBook(*case)

    def test_later_changes_to_the_input_do_not_matter(self):
        recipes, needs = ["a"], [["x"]]
        book = RecipeBook(recipes, needs)
        recipes[0] = "changed"
        needs[0].append("y")
        self.assertEqual(book.add_supply("x"), ["a"])


class RandomTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(76)
        for _ in range(4000):
            recipes, needs, supplies = case = random_case(rng)
            with self.subTest(case=case):
                answer = slow_answer(*case)
                self.assertEqual(find_all_recipes(*case), answer)
                self.assertEqual(preparation_stages(*case), slow_stages(*case))
                have = set(answer) | set(supplies)
                self.assertEqual(
                    blocked_recipes(*case),
                    {
                        name: [item for item in items if item not in have]
                        for name, items in zip(recipes, needs)
                        if name not in answer
                    },
                )
                book = RecipeBook(recipes, needs)
                before = slow_answer(recipes, needs, [])
                self.assertEqual(book.makeable(), before)
                for count in range(1, len(supplies) + 1):
                    after = slow_answer(recipes, needs, supplies[:count])
                    fresh = [name for name in after if name not in before]
                    self.assertEqual(book.add_supply(supplies[count - 1]), fresh)
                    self.assertEqual(book.makeable(), after)
                    before = after


if __name__ == "__main__":
    unittest.main()
