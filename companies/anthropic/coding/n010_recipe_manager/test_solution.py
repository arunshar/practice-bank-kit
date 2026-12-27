"""Tests for the recipe manager and its two practice variants."""

import random
import unittest

from solution import ChefRecipeManager, OwnedRecipeManager, RecipeManager


def ids(recipes):
    return [recipe["id"] for recipe in recipes]


def names(history):
    return [entry["name"] for entry in history]


class SlowManager:
    """Reference: one plain list of recipes, scanned on every call."""

    def __init__(self):
        self.recipes = []  # [recipe_id, [(name, ingredients), ...]]
        self.users = []

    def _find(self, recipe_id):
        for recipe in self.recipes:
            if recipe[0] == recipe_id:
                return recipe
        return None

    def _clash(self, recipe_id, name):
        return any(
            r[0] != recipe_id and r[1][-1][0].lower() == name.lower() for r in self.recipes
        )

    def add_recipe(self, recipe_id, name, ingredients):
        if self._find(recipe_id) or self._clash(recipe_id, name):
            return False
        self.recipes.append([recipe_id, [(name, list(ingredients))]])
        return True

    def update_recipe(self, recipe_id, name, ingredients):
        recipe = self._find(recipe_id)
        if recipe is None or self._clash(recipe_id, name):
            return False
        recipe[1].append((name, list(ingredients)))
        return True

    def delete_recipe(self, recipe_id):
        recipe = self._find(recipe_id)
        if recipe is None:
            return False
        self.recipes.remove(recipe)
        return True

    def get_recipe(self, recipe_id):
        recipe = self._find(recipe_id)
        if recipe is None:
            return None
        name, ingredients = recipe[1][-1]
        return {"id": recipe_id, "name": name, "ingredients": ingredients}

    def search_recipes(self, query):
        found = [r for r in self.recipes if query.lower() in r[1][-1][0].lower()]
        digits = [r for r in found if r[0].isdigit()]  # test IDs are ASCII only
        others = [r for r in found if not r[0].isdigit()]
        digits.sort(key=lambda r: (int(r[0]), r[0]))
        others.sort(key=lambda r: r[0])
        ordered = sorted(digits + others, key=lambda r: len(r[1][-1][1]))  # stable
        return [self.get_recipe(r[0]) for r in ordered]

    def get_all_recipes(self):
        return self.search_recipes("")

    def add_user(self, user_id, username):
        if user_id in self.users:
            return False
        self.users.append(user_id)
        return True

    def edit_recipe(self, user_id, recipe_id, name, ingredients):
        return user_id in self.users and self.update_recipe(recipe_id, name, ingredients)

    def get_recipe_history(self, recipe_id):
        recipe = self._find(recipe_id)
        if recipe is None:
            return None
        return [
            {"version": i + 1, "name": n, "ingredients": g}
            for i, (n, g) in enumerate(recipe[1])
        ]

    def rollback_recipe(self, user_id, recipe_id, version):
        for entry in self.get_recipe_history(recipe_id) or []:
            if entry["version"] == version:
                return self.edit_recipe(
                    user_id, recipe_id, entry["name"], entry["ingredients"]
                )
        return False


class QuestionExamples(unittest.TestCase):
    def test_example_1_history_from_the_source(self):
        m = RecipeManager()
        self.assertTrue(m.add_user("u1", "ana"))
        self.assertTrue(m.add_recipe("r1", "Pasta", ["egg", "flour"]))
        self.assertTrue(m.edit_recipe("u1", "r1", "Spaghetti", ["egg", "flour"]))
        self.assertTrue(m.edit_recipe("u1", "r1", "Carbonara", ["egg", "pork"]))
        self.assertTrue(m.rollback_recipe("u1", "r1", 1))
        self.assertEqual(
            m.get_recipe_history("r1"),
            [
                {"version": 1, "name": "Pasta", "ingredients": ["egg", "flour"]},
                {"version": 2, "name": "Spaghetti", "ingredients": ["egg", "flour"]},
                {"version": 3, "name": "Carbonara", "ingredients": ["egg", "pork"]},
                {"version": 4, "name": "Pasta", "ingredients": ["egg", "flour"]},
            ],
        )

    def test_example_2_levels_1_and_2(self):
        m = RecipeManager()
        self.assertTrue(m.add_recipe("10", "Tomato Soup", ["tomato", "salt"]))
        self.assertFalse(m.add_recipe("10", "Salad", ["leaf"]))
        self.assertFalse(m.add_recipe("11", "TOMATO soup", ["tomato"]))
        self.assertTrue(m.add_recipe("9", "Onion Soup", ["onion", "salt"]))
        self.assertTrue(m.add_recipe("2", "Toast", ["bread"]))
        self.assertEqual(ids(m.search_recipes("SOUP")), ["9", "10"])
        self.assertEqual(ids(m.get_all_recipes()), ["2", "9", "10"])
        self.assertFalse(m.update_recipe("2", "onion soup", ["bread"]))
        self.assertTrue(m.update_recipe("2", "TOAST", ["bread", "butter", "jam"]))
        self.assertEqual(
            m.get_recipe("2"),
            {"id": "2", "name": "TOAST", "ingredients": ["bread", "butter", "jam"]},
        )
        self.assertEqual(ids(m.get_all_recipes()), ["9", "10", "2"])
        self.assertTrue(m.delete_recipe("9"))
        self.assertIsNone(m.get_recipe("9"))

    def test_example_3_blocked_rollback(self):
        m = RecipeManager()
        m.add_user("u1", "ana")
        m.add_recipe("r1", "Pasta", ["egg"])
        self.assertTrue(m.edit_recipe("u1", "r1", "Noodles", ["egg"]))
        self.assertTrue(m.add_recipe("r2", "PASTA", ["flour"]))
        self.assertFalse(m.rollback_recipe("u1", "r1", 1))
        self.assertEqual(names(m.get_recipe_history("r1")), ["Pasta", "Noodles"])
        self.assertTrue(m.delete_recipe("r2"))
        self.assertTrue(m.rollback_recipe("u1", "r1", 1))
        self.assertEqual(names(m.get_recipe_history("r1")), ["Pasta", "Noodles", "Pasta"])


class LevelOne(unittest.TestCase):
    def test_missing_recipe(self):
        m = RecipeManager()
        self.assertIsNone(m.get_recipe("x"))
        self.assertIs(m.update_recipe("x", "A", []), False)
        self.assertIs(m.delete_recipe("x"), False)
        self.assertEqual(m.get_all_recipes(), [])

    def test_rename_frees_old_name_and_blocks_new_one(self):
        m = RecipeManager()
        m.add_recipe("a", "Soup", ["x"])
        self.assertTrue(m.update_recipe("a", "Stew", ["x"]))
        self.assertFalse(m.add_recipe("b", "sTEW", ["x"]))
        self.assertTrue(m.add_recipe("b", "soup", ["x"]))

    def test_failed_calls_change_nothing(self):
        m = RecipeManager()
        m.add_recipe("a", "Soup", ["x"])
        m.add_recipe("b", "Stew", ["y"])
        before = m.get_all_recipes()
        self.assertFalse(m.update_recipe("a", "STEW", ["z"]))
        self.assertFalse(m.add_recipe("c", "SOUP", ["z"]))
        self.assertFalse(m.add_recipe("a", "New", ["z"]))
        self.assertEqual(m.get_all_recipes(), before)
        self.assertIsNone(m.get_recipe_history("c"))
        self.assertTrue(m.add_recipe("c", "New", ["z"]))

    def test_deleted_id_and_name_start_again(self):
        m = RecipeManager()
        m.add_recipe("a", "Soup", ["x"])
        m.update_recipe("a", "Stew", ["x"])
        self.assertTrue(m.delete_recipe("a"))
        self.assertIsNone(m.get_recipe_history("a"))
        self.assertFalse(m.delete_recipe("a"))
        self.assertTrue(m.add_recipe("a", "STEW", ["z"]))
        self.assertEqual(
            m.get_recipe_history("a"), [{"version": 1, "name": "STEW", "ingredients": ["z"]}]
        )

    def test_caller_lists_and_results_are_separate(self):
        m = RecipeManager()
        ingredients = ["x"]
        m.add_recipe("a", "Soup", ingredients)
        ingredients.append("y")
        m.get_recipe("a")["ingredients"].append("z")
        m.get_all_recipes()[0]["ingredients"].append("z")
        m.get_recipe_history("a")[0]["ingredients"].append("z")
        self.assertEqual(m.get_recipe("a")["ingredients"], ["x"])
        self.assertEqual(m.get_recipe_history("a")[0]["ingredients"], ["x"])

    def test_spaces_and_empty_values_are_kept(self):
        m = RecipeManager()
        self.assertTrue(m.add_recipe("a", "Soup", []))
        self.assertTrue(m.add_recipe("b", "Soup ", ["x", "x"]))
        self.assertTrue(m.add_recipe("c", "", ["x"]))
        self.assertFalse(m.add_recipe("d", "", ["x"]))
        self.assertEqual(ids(m.get_all_recipes()), ["a", "c", "b"])


    def test_lower_casing_beyond_ascii(self):
        m = RecipeManager()
        self.assertTrue(m.add_recipe("a", "CR\u00caPE", []))
        self.assertFalse(m.add_recipe("b", "cr\u00eape", []))
        self.assertEqual(ids(m.search_recipes("R\u00caP")), ["a"])
        self.assertTrue(m.add_recipe("b", "Stra\u00dfe", []))  # lower() keeps the sharp s
        self.assertTrue(m.add_recipe("c", "STRASSE", []))

    def test_case_change_keeps_the_name_taken(self):
        m = RecipeManager()
        m.add_recipe("a", "Soup", [])
        self.assertTrue(m.update_recipe("a", "SOUP", []))
        self.assertFalse(m.add_recipe("b", "soup", []))
        self.assertTrue(m.delete_recipe("a"))
        self.assertTrue(m.add_recipe("b", "soup", []))


class LevelTwo(unittest.TestCase):
    def ordered(self, *recipe_ids):
        m = RecipeManager()
        for recipe_id in recipe_ids:
            self.assertTrue(m.add_recipe(recipe_id, "n" + recipe_id, ["x"]))
        return ids(m.get_all_recipes())

    def test_id_orders(self):
        self.assertEqual(self.ordered("10", "9", "100", "0"), ["0", "9", "10", "100"])
        self.assertEqual(self.ordered("r2", "r10", "r1"), ["r1", "r10", "r2"])

    def test_mixed_ids_put_digits_first(self):
        self.assertEqual(self.ordered("1a", "10", "", "9", "-1"), ["9", "10", "", "-1", "1a"])

    def test_leading_zeros(self):
        self.assertEqual(self.ordered("8", "7", "007", "07"), ["007", "07", "7", "8"])

    def test_non_ascii_digits_are_plain_text(self):
        self.assertEqual(self.ordered("\u00b2", "\u0663", "50"), ["50", "\u00b2", "\u0663"])

    def test_very_long_digit_ids(self):
        small, large = "1" + "0" * 5000, "2" + "0" * 5000
        self.assertEqual(self.ordered(large, small, "3"), ["3", small, large])

    def test_search_uses_current_name_only(self):
        m = RecipeManager()
        m.add_recipe("1", "Apple Pie", ["a", "b"])
        m.add_recipe("2", "Pineapple", ["a"])
        self.assertEqual(ids(m.search_recipes("aPPle")), ["2", "1"])
        self.assertEqual(ids(m.search_recipes("")), ["2", "1"])
        self.assertEqual(m.search_recipes("apple  pie"), [])
        m.update_recipe("1", "Tart", ["a", "b"])
        self.assertEqual(
            m.search_recipes("APPLE"), [{"id": "2", "name": "Pineapple", "ingredients": ["a"]}]
        )


class LevelsThreeAndFour(unittest.TestCase):
    def setUp(self):
        self.m = RecipeManager()
        self.m.add_user("u1", "ana")
        self.m.add_recipe("r1", "Pasta", ["egg"])

    def test_users(self):
        self.assertFalse(self.m.add_user("u1", "bo"))
        self.assertTrue(self.m.add_user("u2", "ana"))  # usernames may repeat
        self.assertTrue(self.m.add_user("U1", "cy"))  # IDs keep their case

    def test_edit_failures(self):
        self.m.add_recipe("r2", "Rice", ["rice"])
        self.assertFalse(self.m.edit_recipe("nobody", "r1", "A", []))
        self.assertFalse(self.m.edit_recipe("ana", "r1", "A", []))
        self.assertFalse(self.m.edit_recipe("u1", "r9", "A", []))
        self.assertFalse(self.m.edit_recipe("u1", "r1", "RICE", []))
        self.assertEqual(len(self.m.get_recipe_history("r1")), 1)
        self.assertIsNone(self.m.get_recipe_history("r9"))

    def test_every_success_adds_a_version(self):
        self.assertTrue(self.m.update_recipe("r1", "Pasta", ["egg"]))
        self.assertTrue(self.m.edit_recipe("u1", "r1", "PASTA", ["egg"]))
        self.assertTrue(self.m.rollback_recipe("u1", "r1", 3))
        history = self.m.get_recipe_history("r1")
        self.assertEqual([h["version"] for h in history], [1, 2, 3, 4])
        self.assertEqual(names(history), ["Pasta", "Pasta", "PASTA", "PASTA"])

    def test_rollback_bounds(self):
        self.m.edit_recipe("u1", "r1", "Noodles", ["flour"])
        for version in (0, -1, -2, 3, 10**9):
            self.assertIs(self.m.rollback_recipe("u1", "r1", version), False)
        self.assertEqual(len(self.m.get_recipe_history("r1")), 2)
        self.assertTrue(self.m.rollback_recipe("u1", "r1", 2))
        self.assertEqual(self.m.get_recipe("r1")["name"], "Noodles")

    def test_rollback_needs_user_and_recipe(self):
        self.assertFalse(self.m.rollback_recipe("nobody", "r1", 1))
        self.assertFalse(self.m.rollback_recipe("u1", "r9", 1))
        self.assertIsNone(self.m.get_recipe_history("r9"))
        self.assertEqual(len(self.m.get_recipe_history("r1")), 1)

    def test_rollback_version_type(self):
        for version in (1.0, "1", None, True):
            with self.assertRaises(ValueError):
                self.m.rollback_recipe("u1", "r1", version)
        self.assertEqual(len(self.m.get_recipe_history("r1")), 1)

    def test_rollback_moves_the_name(self):
        self.m.edit_recipe("u1", "r1", "Noodles", ["egg"])
        self.assertTrue(self.m.rollback_recipe("u1", "r1", 1))
        self.assertFalse(self.m.add_recipe("r2", "pasta", []))
        self.assertTrue(self.m.add_recipe("r2", "noodles", []))
        self.assertFalse(self.m.rollback_recipe("u1", "r1", 2))

    def test_old_name_of_another_recipe_is_free(self):
        self.m.edit_recipe("u1", "r1", "Noodles", ["egg"])
        self.m.add_recipe("r2", "Rice", [])
        self.assertTrue(self.m.edit_recipe("u1", "r2", "Pasta", []))


class RandomAgainstReference(unittest.TestCase):
    def test_random_calls(self):
        rng = random.Random(10)
        recipe_ids = ["1", "2", "10", "02", "a", "b1", "b10"]
        users = ["u1", "u2", "u3"]
        pool = ["Pie", "pie", "PIE", "Apple", "apple Pie", "Soup", "sOUP", "Stew"]
        for _ in range(150):
            fast, slow = RecipeManager(), SlowManager()
            for _ in range(60):
                rid, uid = rng.choice(recipe_ids), rng.choice(users)
                name = rng.choice(pool)
                items = [rng.choice("xyz") for _ in range(rng.randint(0, 3))]
                method, args = rng.choice(
                    [
                        ("add_recipe", (rid, name, items)),
                        ("add_recipe", (rid, name, items)),
                        ("update_recipe", (rid, name, items)),
                        ("delete_recipe", (rid,)),
                        ("add_user", (uid, "someone")),
                        ("edit_recipe", (uid, rid, name, items)),
                        ("edit_recipe", (uid, rid, name, items)),
                        ("rollback_recipe", (uid, rid, rng.randint(-1, 6))),
                        ("rollback_recipe", (uid, rid, rng.randint(1, 3))),
                    ]
                )
                self.assertEqual(
                    getattr(fast, method)(*args), getattr(slow, method)(*args), (method, args)
                )
                query = rng.choice(["", "p", "PIE", "sou", "zzz"])
                self.assertEqual(fast.search_recipes(query), slow.search_recipes(query))
                self.assertEqual(fast.get_all_recipes(), slow.get_all_recipes())
                for each in recipe_ids:
                    self.assertEqual(fast.get_recipe(each), slow.get_recipe(each))
                    self.assertEqual(
                        fast.get_recipe_history(each), slow.get_recipe_history(each)
                    )


class OwnedVariant(unittest.TestCase):
    def setUp(self):
        self.m = OwnedRecipeManager()
        for user in ("ana", "bo", "cy"):
            self.m.add_user(user, user)
        self.assertTrue(self.m.add_owned_recipe("ana", "r1", "Pasta", ["egg"]))

    def test_example_4(self):
        m = self.m
        self.assertFalse(m.edit_recipe("bo", "r1", "Rice", []))
        self.assertTrue(m.grant_edit("ana", "r1", "bo"))
        self.assertTrue(m.edit_recipe("bo", "r1", "Rice", []))
        self.assertFalse(m.grant_edit("bo", "r1", "cy"))
        self.assertTrue(m.revoke_edit("ana", "r1", "bo"))
        self.assertFalse(m.rollback_recipe("bo", "r1", 1))
        self.assertTrue(m.rollback_recipe("ana", "r1", 1))
        self.assertEqual(names(m.get_recipe_history("r1")), ["Pasta", "Rice", "Pasta"])

    def test_add_owned_failures(self):
        self.assertFalse(self.m.add_owned_recipe("nobody", "r2", "Rice", []))
        self.assertIsNone(self.m.get_recipe("r2"))
        self.assertFalse(self.m.add_owned_recipe("bo", "r1", "Rice", []))
        self.assertFalse(self.m.add_owned_recipe("bo", "r2", "PASTA", []))
        self.assertFalse(self.m.edit_recipe("bo", "r1", "Rice", []))  # ana still owns r1

    def test_grant_and_revoke_failures(self):
        m = self.m
        self.assertFalse(m.grant_edit("ana", "r9", "bo"))
        self.assertFalse(m.grant_edit("ana", "r1", "nobody"))
        self.assertFalse(m.grant_edit("ana", "r1", "ana"))
        self.assertTrue(m.grant_edit("ana", "r1", "bo"))
        self.assertFalse(m.grant_edit("ana", "r1", "bo"))
        self.assertFalse(m.revoke_edit("bo", "r1", "bo"))
        self.assertFalse(m.revoke_edit("ana", "r1", "cy"))
        self.assertFalse(m.revoke_edit("ana", "r9", "bo"))

    def test_recipe_without_owner_is_open(self):
        self.m.add_recipe("r2", "Rice", [])
        self.assertTrue(self.m.edit_recipe("cy", "r2", "Fried Rice", []))
        self.assertFalse(self.m.edit_recipe("nobody", "r2", "Rice", []))
        self.assertFalse(self.m.grant_edit("cy", "r2", "bo"))

    def test_delete_clears_permissions(self):
        self.m.grant_edit("ana", "r1", "bo")
        self.assertTrue(self.m.delete_recipe("r1"))
        self.assertFalse(self.m.delete_recipe("r1"))
        self.assertTrue(self.m.add_owned_recipe("cy", "r1", "Pasta", []))
        self.assertFalse(self.m.edit_recipe("ana", "r1", "Rice", []))
        self.assertFalse(self.m.edit_recipe("bo", "r1", "Rice", []))
        self.m.delete_recipe("r1")
        self.assertTrue(self.m.add_recipe("r1", "Pasta", []))  # now it has no owner
        self.assertTrue(self.m.edit_recipe("bo", "r1", "Rice", []))
        self.assertFalse(self.m.grant_edit("cy", "r1", "bo"))


class ChefVariant(unittest.TestCase):
    def build(self, order="count"):
        m = ChefRecipeManager(order)
        m.create_recipe("r1", "kim", "Pasta")
        m.create_recipe("r2", "lee", "Rice")
        m.create_recipe("r3", "kim", "Soup")
        return m

    def test_example_5(self):
        for order, best in (("count", "kim"), ("average", "lee")):
            m = self.build(order)
            self.assertIsNone(m.get_most_rated_chef())
            self.assertTrue(m.rate_recipe("u1", "r1", 4))
            self.assertTrue(m.rate_recipe("u2", "r1", 3))
            self.assertTrue(m.rate_recipe("u1", "r2", 5))
            self.assertEqual(m.get_recipe_rate("r1"), 3.5)
            self.assertIsNone(m.get_recipe_rate("r3"))
            self.assertEqual(m.get_most_rated_chef(), best)
            self.assertEqual(m.order_meal("u1", "r2"), "order1")
            self.assertIsNone(m.order_meal("u1", "r9"))
            self.assertEqual(m.order_meal("u1", "r1"), "order2")
            self.assertEqual(m.get_user_orders("u1"), ["r2", "r1"])

    def test_missing_and_invalid(self):
        m = self.build()
        self.assertFalse(m.create_recipe("r1", "lee", "Other"))
        self.assertFalse(m.rate_recipe("u1", "r9", 3))
        self.assertIsNone(m.get_recipe_rate("r9"))
        self.assertEqual(m.get_user_orders("u1"), [])
        for rating in (0, 6, -1, 2.5, True, "3"):
            with self.assertRaises(ValueError):
                m.rate_recipe("u1", "r1", rating)
        self.assertEqual(m.rank_chefs(), [])
        with self.assertRaises(ValueError):
            ChefRecipeManager("name")

    def test_ties_use_second_measure_then_id(self):
        m = self.build()
        m.rate_recipe("u1", "r1", 3)
        m.rate_recipe("u1", "r2", 3)
        self.assertEqual(m.rank_chefs(), ["kim", "lee"])
        m.rate_recipe("u1", "r2", 4)  # replaces the 3, so the count stays 1
        self.assertEqual(m.rank_chefs(), ["lee", "kim"])

    def test_random_ranking(self):
        rng = random.Random(11)
        for _ in range(100):
            order = rng.choice(["count", "average"])
            m = ChefRecipeManager(order)
            chef_of = {str(i): rng.choice("abc") for i in range(5)}
            for recipe_id, chef in chef_of.items():
                m.create_recipe(recipe_id, chef, "n")
            latest = {}
            for _ in range(rng.randint(0, 12)):
                user, recipe_id = rng.choice("xyz"), rng.choice(list(chef_of))
                rating = rng.randint(1, 5)
                m.rate_recipe(user, recipe_id, rating)
                latest[user, recipe_id] = rating
            rows = []
            for chef in set(chef_of.values()):
                got = [v for (_, r), v in latest.items() if chef_of[r] == chef]
                if got:
                    count, average = len(got), sum(got) / len(got)
                    first = (count, average) if order == "count" else (average, count)
                    rows.append((-first[0], -first[1], chef))
            self.assertEqual(m.rank_chefs(), [row[2] for row in sorted(rows)])


if __name__ == "__main__":
    unittest.main()
