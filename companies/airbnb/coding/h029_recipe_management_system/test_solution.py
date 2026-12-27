import random
import unittest

from solution import (
    FrequentSearchRecipeManager,
    RecipeManager,
    VersionedRecipeManager,
)


class BruteForce:
    """A plain list of [number, name, ingredients, steps] rows, scanned every time."""

    def __init__(self, id_order="numeric", name_order="exact"):
        self.rows = []
        self.made = 0
        self.users = []
        self.id_order = id_order
        self.name_order = name_order

    def _row(self, recipe_id):
        for row in self.rows:
            if "recipe" + str(row[0]) == recipe_id:
                return row
        return None

    def _taken(self, name, but=None):
        return any(r is not but and r[1].casefold() == name.casefold() for r in self.rows)

    def _ids(self, rows, first_key):
        def key(row):
            tie = row[0] if self.id_order == "numeric" else "recipe" + str(row[0])
            return (first_key(row), tie)

        return ["recipe" + str(row[0]) for row in sorted(rows, key=key)]

    def add_recipe(self, name, ingredients, steps):
        if self._taken(name):
            return None
        self.made += 1
        self.rows.append([self.made, name, list(ingredients), list(steps)])
        return "recipe" + str(self.made)

    def get_recipe(self, recipe_id):
        row = self._row(recipe_id)
        return [] if row is None else [row[1], ",".join(row[2]), ",".join(row[3])]

    def update_recipe(self, recipe_id, name, ingredients, steps):
        row = self._row(recipe_id)
        if row is None or self._taken(name, row):
            return False
        row[1:] = [name, list(ingredients), list(steps)]
        return True

    def delete_recipe(self, recipe_id):
        row = self._row(recipe_id)
        if row is None:
            return False
        self.rows.remove(row)
        return True

    def search_recipes_by_ingredient(self, ingredient):
        wanted = ingredient.casefold()
        rows = [r for r in self.rows if any(i.casefold() == wanted for i in r[2])]
        return self._ids(rows, lambda r: len(r[2]))

    def list_recipes(self, sort_by):
        if sort_by == "ingredient_count":
            return self._ids(self.rows, lambda r: len(r[2]))
        if self.name_order == "exact":
            return self._ids(self.rows, lambda r: r[1])
        return self._ids(self.rows, lambda r: r[1].casefold())

    def add_user(self, user_id):
        if user_id in self.users:
            return False
        self.users.append(user_id)
        return True

    def edit_recipe(self, user_id, recipe_id, name, ingredients, steps):
        if user_id not in self.users:
            return False
        return self.update_recipe(recipe_id, name, ingredients, steps)


class Contract:
    """Tests of Levels 1 to 3. Each class below runs them on one implementation."""

    def make(self, **options):
        raise NotImplementedError

    def setUp(self):
        self.m = self.make()

    def test_examples_from_question(self):
        m = self.m
        # Example 1
        self.assertEqual(
            m.add_recipe("Pancakes", ["Flour", "Milk", "Egg"], ["Mix", "Fry"]), "recipe1"
        )
        self.assertIsNone(m.add_recipe("PANCAKES", ["Flour"], ["Mix"]))
        self.assertEqual(
            m.add_recipe("Omelette", ["egg", "Butter"], ["Beat", "Fry"]), "recipe2"
        )
        self.assertEqual(
            m.get_recipe("recipe1"), ["Pancakes", "Flour,Milk,Egg", "Mix,Fry"]
        )
        self.assertIs(m.update_recipe("recipe2", "pancakes", ["Egg"], ["Fry"]), False)
        self.assertIs(
            m.update_recipe(
                "recipe1", "pancakes", ["Flour", "Milk", "Egg"], ["Mix", "Fry"]
            ),
            True,
        )
        self.assertEqual(m.get_recipe("recipe9"), [])
        self.assertIs(m.delete_recipe("recipe9"), False)
        # Example 2
        self.assertEqual(
            m.add_recipe("Toast", ["Bread", "Butter"], ["Toast it"]), "recipe3"
        )
        self.assertEqual(m.search_recipes_by_ingredient("EGG"), ["recipe2", "recipe1"])
        self.assertEqual(
            m.search_recipes_by_ingredient("butter"), ["recipe2", "recipe3"]
        )
        self.assertEqual(m.search_recipes_by_ingredient("rice"), [])
        for sort_by in ("ingredient_count", "name", "color"):
            self.assertEqual(m.list_recipes(sort_by), ["recipe2", "recipe3", "recipe1"])
        # Example 3
        self.assertIs(m.add_user("ana"), True)
        self.assertIs(m.add_user("ana"), False)
        garlic = ("recipe3", "Garlic Toast", ["Bread", "Garlic"], ["Toast it"])
        self.assertIs(m.edit_recipe("bo", *garlic), False)
        self.assertIs(
            m.edit_recipe("ana", "recipe3", "OMELETTE", ["Bread"], ["Toast it"]), False
        )
        self.assertIs(m.edit_recipe("ana", *garlic), True)
        self.assertEqual(m.search_recipes_by_ingredient("butter"), ["recipe2"])
        self.assertEqual(m.search_recipes_by_ingredient("garlic"), ["recipe3"])

    def test_empty_store(self):
        self.assertEqual(self.m.list_recipes("name"), [])
        self.assertEqual(self.m.list_recipes("ingredient_count"), [])
        self.assertEqual(self.m.search_recipes_by_ingredient("egg"), [])
        self.assertEqual(self.m.get_recipe(""), [])

    def test_failed_add_does_not_use_a_number(self):
        self.m.add_recipe("A", [], [])
        self.assertIsNone(self.m.add_recipe("a", [], []))
        self.assertEqual(self.m.add_recipe("B", [], []), "recipe2")

    def test_deleted_id_is_not_reused_but_name_is_free(self):
        self.m.add_recipe("A", ["x"], [])
        self.assertTrue(self.m.delete_recipe("recipe1"))
        self.assertFalse(self.m.delete_recipe("recipe1"))
        self.assertEqual(self.m.get_recipe("recipe1"), [])
        self.assertEqual(self.m.search_recipes_by_ingredient("x"), [])
        self.assertFalse(self.m.update_recipe("recipe1", "A", [], []))
        self.assertEqual(self.m.add_recipe("a", [], []), "recipe2")

    def test_rename_frees_old_name_and_holds_new_name(self):
        self.m.add_recipe("A", [], [])
        self.assertTrue(self.m.update_recipe("recipe1", "B", [], []))
        self.assertIsNone(self.m.add_recipe("b", [], []))
        self.assertEqual(self.m.add_recipe("a", [], []), "recipe2")

    def test_own_name_may_change_case(self):
        self.m.add_recipe("Soup", [], [])
        self.assertTrue(self.m.update_recipe("recipe1", "SOUP", ["x"], ["y"]))
        self.assertEqual(self.m.get_recipe("recipe1"), ["SOUP", "x", "y"])
        self.assertIsNone(self.m.add_recipe("soup", [], []))

    def test_failed_update_changes_nothing(self):
        self.m.add_recipe("A", ["x"], ["s"])
        self.m.add_recipe("B", ["y"], ["t"])
        self.assertFalse(self.m.update_recipe("recipe2", "a", ["z"], ["u"]))
        self.assertEqual(self.m.get_recipe("recipe1"), ["A", "x", "s"])
        self.assertEqual(self.m.get_recipe("recipe2"), ["B", "y", "t"])
        self.assertEqual(self.m.search_recipes_by_ingredient("z"), [])
        self.assertEqual(self.m.search_recipes_by_ingredient("y"), ["recipe2"])
        self.assertIsNone(self.m.add_recipe("b", [], []))

    def test_empty_lists_commas_and_order(self):
        self.m.add_recipe("", [], [])
        self.assertEqual(self.m.get_recipe("recipe1"), ["", "", ""])
        self.assertIsNone(self.m.add_recipe("", ["x"], []))
        self.m.add_recipe("B", ["z", "a,b", "Z"], ["2", "1"])
        self.assertEqual(self.m.get_recipe("recipe2"), ["B", "z,a,b,Z", "2,1"])

    def test_caller_lists_are_not_shared(self):
        ingredients, steps = ["x"], ["s"]
        self.m.add_recipe("A", ingredients, steps)
        ingredients.append("y")
        steps.clear()
        self.assertEqual(self.m.get_recipe("recipe1"), ["A", "x", "s"])
        self.assertEqual(self.m.search_recipes_by_ingredient("y"), [])
        self.m.get_recipe("recipe1").clear()
        self.m.list_recipes("name").clear()
        self.assertEqual(self.m.list_recipes("name"), ["recipe1"])

    def test_match_is_whole_ingredient_without_trimming(self):
        self.m.add_recipe("A", ["eggplant"], [])
        self.m.add_recipe("B", ["Egg "], [])
        self.assertEqual(self.m.search_recipes_by_ingredient("egg"), [])
        self.assertEqual(self.m.search_recipes_by_ingredient("egg "), ["recipe2"])

    def test_repeated_ingredient_counts_twice_but_matches_once(self):
        self.m.add_recipe("A", ["Salt", "salt", "SALT"], [])
        self.m.add_recipe("B", ["salt", "oil"], [])
        self.assertEqual(
            self.m.search_recipes_by_ingredient("sAlt"), ["recipe2", "recipe1"]
        )
        self.assertEqual(
            self.m.list_recipes("ingredient_count"), ["recipe2", "recipe1"]
        )
        self.assertTrue(self.m.update_recipe("recipe1", "A", ["salt"], []))
        self.assertEqual(
            self.m.search_recipes_by_ingredient("salt"), ["recipe1", "recipe2"]
        )

    def test_non_ascii_case(self):
        self.m.add_recipe("Straße", ["Éclair"], [])
        self.assertIsNone(self.m.add_recipe("STRASSE", [], []))
        self.assertEqual(self.m.search_recipes_by_ingredient("éCLAIR"), ["recipe1"])

    def test_id_order_at_ten(self):
        for m, expected in (
            (self.m, ["recipe1", "recipe2", "recipe10", "recipe11"]),
            (self.make(id_order="string"), ["recipe1", "recipe10", "recipe11", "recipe2"]),
        ):
            for i in range(1, 12):
                m.add_recipe("n" + str(i), ["x"], [])
            for i in range(3, 10):
                m.delete_recipe("recipe" + str(i))
            self.assertEqual(m.list_recipes("ingredient_count"), expected)
            self.assertEqual(m.search_recipes_by_ingredient("X"), expected)

    def test_name_order_and_unknown_sort(self):
        for m, expected in (
            (self.m, ["recipe2", "recipe3", "recipe1"]),
            (self.make(name_order="ignore_case"), ["recipe1", "recipe2", "recipe3"]),
        ):
            m.add_recipe("apple", ["a", "b"], [])
            m.add_recipe("Banana", ["a"], [])
            m.add_recipe("Cherry", ["a", "b", "c"], [])
            for sort_by in ("name", "", "INGREDIENT_COUNT", "count"):
                self.assertEqual(m.list_recipes(sort_by), expected)
            self.assertEqual(
                m.list_recipes("ingredient_count"), ["recipe2", "recipe1", "recipe3"]
            )

    def test_bad_options(self):
        with self.assertRaises(ValueError):
            self.make(id_order="number")
        with self.assertRaises(ValueError):
            self.make(name_order="")

    def test_edit_failures_and_exact_user_ids(self):
        self.m.add_recipe("A", ["x"], [])
        self.assertTrue(self.m.add_user("ana"))
        self.assertTrue(self.m.add_user("Ana"))
        self.assertFalse(self.m.edit_recipe("ANA", "recipe1", "B", [], []))
        self.assertFalse(self.m.edit_recipe("ana", "recipe2", "B", [], []))
        self.assertEqual(self.m.get_recipe("recipe1"), ["A", "x", ""])
        self.assertTrue(self.m.edit_recipe("Ana", "recipe1", "a", ["y"], ["s"]))
        self.assertEqual(self.m.get_recipe("recipe1"), ["a", "y", "s"])

    def test_error_inside_an_update_changes_nothing(self):
        self.m.add_recipe("A", ["x"], ["s"])
        with self.assertRaises(AttributeError):
            self.m.update_recipe("recipe1", "B", ["y", 5], [])
        with self.assertRaises(AttributeError):
            self.m.add_recipe("C", [None], [])
        self.assertEqual(self.m.get_recipe("recipe1"), ["A", "x", "s"])
        self.assertEqual(self.m.search_recipes_by_ingredient("y"), [])
        self.assertIsNone(self.m.add_recipe("a", [], []))
        self.assertEqual(self.m.add_recipe("B", [], []), "recipe2")

    def test_similar_ids_are_missing(self):
        self.m.add_recipe("A", [], [])
        for bad in ("recipe01", "Recipe1", "recipe1 ", "recipe\u0661", "recipe0", "recipe-1", "1"):
            self.assertEqual(self.m.get_recipe(bad), [])
            self.assertIs(self.m.update_recipe(bad, "B", [], []), False)
            self.assertIs(self.m.delete_recipe(bad), False)

    def test_two_recipes_can_swap_names_through_a_third(self):
        self.m.add_recipe("A", ["x"], [])
        self.m.add_recipe("B", ["y"], [])
        self.assertFalse(self.m.update_recipe("recipe1", "b", ["x"], []))
        self.assertTrue(self.m.update_recipe("recipe1", "tmp", ["x"], []))
        self.assertTrue(self.m.update_recipe("recipe2", "a", ["y"], []))
        self.assertTrue(self.m.update_recipe("recipe1", "b", ["x"], []))
        self.assertEqual(self.m.list_recipes("name"), ["recipe2", "recipe1"])
        self.assertIsNone(self.m.add_recipe("A", [], []))
        self.assertEqual(self.m.add_recipe("TMP", [], []), "recipe3")

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        names = ["a", "A", "b", "B", "ab", "Ab", "c", "D", "d", "e", "F", "g", "H", "i",
                 "J", "k", "L", "m", "N", "o"]
        foods = ["egg", "Egg", "EGG", "milk", "Milk", "rice", "oil"]
        for trial in range(40):
            options = {
                "id_order": rng.choice(["numeric", "string"]),
                "name_order": rng.choice(["exact", "ignore_case"]),
            }
            mine, brute = self.make(**options), BruteForce(**options)
            for _ in range(150):
                rid = "recipe" + str(rng.randint(0, brute.made + 1))
                body = (
                    rng.choice(names),
                    [rng.choice(foods) for _ in range(rng.randint(0, 4))],
                    [rng.choice("xyz") for _ in range(rng.randint(0, 2))],
                )
                user = rng.choice(["u", "v", "w"])
                call = rng.choice([
                    ("add_recipe", *body),
                    ("add_recipe", *body),
                    ("update_recipe", rid, *body),
                    ("edit_recipe", user, rid, *body),
                    ("delete_recipe", rid),
                    ("get_recipe", rid),
                    ("add_user", user) if rng.random() < 0.2 else ("get_recipe", rid),
                ])
                got = getattr(mine, call[0])(*call[1:])
                want = getattr(brute, call[0])(*call[1:])
                self.assertEqual(got, want, (trial, call))
                for sort_by in ("name", "ingredient_count", "other"):
                    self.assertEqual(
                        mine.list_recipes(sort_by), brute.list_recipes(sort_by)
                    )
                food = rng.choice(foods)
                self.assertEqual(
                    mine.search_recipes_by_ingredient(food),
                    brute.search_recipes_by_ingredient(food),
                )


class TestRecipeManager(Contract, unittest.TestCase):
    def make(self, **options):
        return RecipeManager(**options)


class TestFrequentSearchRecipeManager(Contract, unittest.TestCase):
    def make(self, **options):
        return FrequentSearchRecipeManager(**options)


class TestVersionedRecipeManager(Contract, unittest.TestCase):
    def make(self, **options):
        return VersionedRecipeManager(**options)

    def test_history_and_restore(self):
        m = self.m
        m.add_user("ana")
        m.add_recipe("A", ["x"], ["s"])
        m.update_recipe("recipe1", "B", ["y"], ["t"])
        m.edit_recipe("ana", "recipe1", "C", ["z"], [])
        self.assertEqual(m.version_count("recipe1"), 3)
        self.assertEqual(m.get_version("recipe1", 1), ["A", "x", "s"])
        self.assertEqual(m.get_version("recipe1", 3), ["C", "z", ""])
        self.assertEqual(m.get_version("recipe1", 4), [])
        self.assertTrue(m.restore_version("ana", "recipe1", 1))
        self.assertEqual(m.get_recipe("recipe1"), ["A", "x", "s"])
        self.assertEqual(m.version_count("recipe1"), 4)
        self.assertEqual(m.get_version("recipe1", 3), ["C", "z", ""])
        self.assertEqual(m.search_recipes_by_ingredient("x"), ["recipe1"])

    def test_failed_calls_make_no_version(self):
        m = self.m
        m.add_user("ana")
        m.add_recipe("A", [], [])
        m.update_recipe("recipe1", "B", [], [])
        m.add_recipe("a", [], [])  # takes the name that version 1 had
        self.assertFalse(m.restore_version("ana", "recipe1", 1))
        self.assertFalse(m.restore_version("bo", "recipe1", 2))
        self.assertFalse(m.restore_version("ana", "recipe1", 3))
        self.assertFalse(m.restore_version("ana", "recipe9", 1))
        self.assertFalse(m.update_recipe("recipe1", "A", [], []))
        self.assertEqual(m.version_count("recipe1"), 2)
        self.assertEqual(m.get_recipe("recipe1"), ["B", "", ""])

    def test_delete_drops_history(self):
        self.m.add_user("ana")
        self.m.add_recipe("A", [], [])
        self.m.delete_recipe("recipe1")
        self.assertEqual(self.m.version_count("recipe1"), 0)
        self.assertEqual(self.m.get_version("recipe1", 1), [])
        self.assertFalse(self.m.restore_version("ana", "recipe1", 1))

    def test_bad_version_numbers(self):
        self.m.add_user("ana")
        self.m.add_recipe("A", [], [])
        for version in (0, -1, True, 1.0, "1"):
            with self.assertRaises(ValueError):
                self.m.get_version("recipe1", version)
            with self.assertRaises(ValueError):
                self.m.restore_version("ana", "recipe1", version)


if __name__ == "__main__":
    unittest.main()
