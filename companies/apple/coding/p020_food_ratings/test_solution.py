import json
import random
import unittest

from solution import FoodCatalog, FoodRatings, MAX_RATING, MIN_RATING, run_json, run_operations

FOODS = ["kimchi", "miso", "sushi", "moussaka", "ramen", "bulgogi"]
CUISINES = ["korean", "japanese", "japanese", "greek", "japanese", "korean"]
RATINGS = [9, 12, 8, 15, 14, 7]


def scan_ranking(info, cuisine):
    """Brute force: sort every food of the cuisine. info maps food -> (cuisine, rating)."""
    rows = [(-rating, food) for food, (kind, rating) in info.items() if kind == cuisine]
    return [food for _, food in sorted(rows)]


class SharedBehavior:
    """Rules that both classes must follow. Subclasses set `make`."""

    make = None

    def test_source_example(self):
        s = self.make(FOODS, CUISINES, RATINGS)
        self.assertEqual(s.highestRated("korean"), "kimchi")
        self.assertEqual(s.highestRated("japanese"), "ramen")
        self.assertIsNone(s.changeRating("sushi", 16))
        self.assertEqual(s.highestRated("japanese"), "sushi")
        s.changeRating("ramen", 16)
        self.assertEqual(s.highestRated("japanese"), "ramen")

    def test_tie_at_start_ignores_input_order(self):
        for foods in (["b", "a", "c"], ["c", "b", "a"], ["a", "b", "c"]):
            self.assertEqual(self.make(foods, ["x"] * 3, [5, 5, 5]).highestRated("x"), "a")

    def test_prefix_is_smaller_in_a_tie(self):
        s = self.make(["piee", "pie", "pies"], ["x"] * 3, [4, 4, 4])
        self.assertEqual(s.highestRated("x"), "pie")

    def test_lowering_the_best(self):
        s = self.make(["a", "b", "c"], ["x"] * 3, [9, 8, 7])
        s.changeRating("a", 1)
        self.assertEqual(s.highestRated("x"), "b")
        s.changeRating("b", 2)
        self.assertEqual(s.highestRated("x"), "c")

    def test_many_old_ratings_above_the_answer(self):
        s = self.make(["a", "b"], ["x", "x"], [100, 50])
        for rating in range(99, 9, -1):
            s.changeRating("a", rating)
        self.assertEqual(s.highestRated("x"), "b")

    def test_rating_returns_to_an_earlier_value(self):
        s = self.make(["a", "b"], ["x", "x"], [5, 6])
        s.changeRating("a", 9)
        s.changeRating("a", 5)
        self.assertEqual(s.highestRated("x"), "b")
        s.changeRating("a", 9)
        self.assertEqual(s.highestRated("x"), "a")

    def test_same_rating_is_a_no_op(self):
        s = self.make(["a", "b"], ["x", "x"], [5, 6])
        s.changeRating("b", 6)
        self.assertEqual(s.highestRated("x"), "b")

    def test_single_food_cuisine(self):
        s = self.make(["a"], ["x"], [5])
        for rating in (1, 9, 3):
            s.changeRating("a", rating)
            self.assertEqual(s.highestRated("x"), "a")

    def test_cuisines_are_independent(self):
        s = self.make(["a", "b"], ["x", "y"], [5, 6])
        s.changeRating("b", 100)
        self.assertEqual(s.highestRated("x"), "a")
        self.assertEqual(s.highestRated("y"), "b")

    def test_food_and_cuisine_may_share_a_name(self):
        self.assertEqual(self.make(["x", "a"], ["x", "x"], [5, 4]).highestRated("x"), "x")

    def test_query_is_repeatable(self):
        s = self.make(FOODS, CUISINES, RATINGS)
        self.assertEqual([s.highestRated("japanese") for _ in range(3)], ["ramen"] * 3)

    def test_rating_limits(self):
        s = self.make(["a", "b"], ["x", "x"], [MIN_RATING, MAX_RATING])
        self.assertEqual(s.highestRated("x"), "b")
        s.changeRating("a", MAX_RATING)
        self.assertEqual(s.highestRated("x"), "a")
        s.changeRating("a", MIN_RATING)
        self.assertEqual(s.highestRated("x"), "b")

    def test_bad_construction(self):
        bad = [
            (["a", "a"], ["x", "y"], [1, 2]),
            (["a"], ["x", "y"], [1]),
            (["a", "b"], ["x", "x"], [1]),
            (["a"], [], [1]),
            ([""], ["x"], [1]),
            (["a"], [""], [1]),
            ([3], ["x"], [1]),
            (["a"], ["x"], [0]),
            (["a"], ["x"], [-1]),
            (["a"], ["x"], [MAX_RATING + 1]),
            (["a"], ["x"], [True]),
            (["a"], ["x"], [2.5]),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.make(*args)

    def test_bad_call_changes_nothing(self):
        s = self.make(["a", "b"], ["x", "x"], [5, 4])
        for food, rating in (("z", 5), ("", 5), ("b", 0), ("b", MAX_RATING + 1), ("b", True), ("b", "9")):
            with self.subTest(food=food, rating=rating), self.assertRaises(ValueError):
                s.changeRating(food, rating)
        for cuisine in ("z", "", None):
            with self.subTest(cuisine=cuisine), self.assertRaises(ValueError):
                s.highestRated(cuisine)
        self.assertEqual(s.highestRated("x"), "a")

    def test_old_entry_tied_with_the_answer(self):
        # The old rating of "a" equals the best current rating, and "a" sorts first.
        s = self.make(["a", "b", "c"], ["x"] * 3, [7, 7, 6])
        s.changeRating("a", 6)
        self.assertEqual(s.highestRated("x"), "b")
        s.changeRating("b", 5)
        self.assertEqual(s.highestRated("x"), "a")

    def test_names_outside_plain_letters(self):
        s = self.make(["\u0661", "1", "z"], ["x"] * 3, [5, 5, 5])
        self.assertEqual(s.highestRated("x"), "1")
        s.changeRating("1", 4)
        self.assertEqual(s.highestRated("x"), "z")

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            self.make([], [], []).highestRated("x")

    def test_inputs_are_not_changed(self):
        foods, cuisines, ratings = FOODS[:], CUISINES[:], RATINGS[:]
        self.make(foods, cuisines, ratings).changeRating("miso", 50)
        self.assertEqual((foods, cuisines, ratings), (FOODS, CUISINES, RATINGS))

    def test_random_against_scan(self):
        rng = random.Random(2353)
        for _ in range(250):
            n = rng.randint(1, 8)
            foods = rng.sample(["a", "aa", "ab", "b", "ba", "bb", "c", "ca", "cb", "d"], n)
            cuisines = [rng.choice("xyz") for _ in foods]
            ratings = [rng.randint(1, 5) for _ in foods]
            s = self.make(foods, cuisines, ratings)
            info = {f: (c, r) for f, c, r in zip(foods, cuisines, ratings)}
            for _ in range(60):
                if rng.random() < 0.6:
                    food, rating = rng.choice(foods), rng.randint(1, 5)
                    s.changeRating(food, rating)
                    info[food] = (info[food][0], rating)
                else:
                    cuisine = rng.choice(cuisines)
                    self.assertEqual(s.highestRated(cuisine), scan_ranking(info, cuisine)[0])

    def test_largest_input(self):
        n = 20_000
        foods = [f"f{i:05d}" for i in range(n)]
        order = list(range(n))
        random.Random(7).shuffle(order)
        s = self.make(foods, ["x"] * n, [rank + 2 for rank in order])
        best_first = [food for _, food in sorted(zip(order, foods), reverse=True)]
        for expected in best_first[:10_000]:  # 20,000 operations in total
            self.assertEqual(s.highestRated("x"), expected)
            s.changeRating(expected, 1)


class FoodRatingsTest(SharedBehavior, unittest.TestCase):
    make = FoodRatings


class FoodCatalogTest(SharedBehavior, unittest.TestCase):
    make = FoodCatalog

    def test_top_rated_order_and_large_k(self):
        s = FoodCatalog(["d", "c", "b", "a"], ["x"] * 4, [5, 9, 5, 1])
        self.assertEqual(s.topRated("x", 1), ["c"])
        self.assertEqual(s.topRated("x", 3), ["c", "b", "d"])
        self.assertEqual(s.topRated("x", 4), ["c", "b", "d", "a"])
        self.assertEqual(s.topRated("x", 99), ["c", "b", "d", "a"])
        self.assertEqual(s.highestRated("x"), "c")

    def test_top_rated_lists_a_food_once(self):
        s = FoodCatalog(["a", "b", "c"], ["x"] * 3, [5, 4, 3])
        s.changeRating("a", 9)
        s.changeRating("a", 5)
        self.assertEqual(s.topRated("x", 3), ["a", "b", "c"])

    def test_top_rated_bad_k(self):
        s = FoodCatalog(["a"], ["x"], [5])
        for k in (0, -1, True, 1.0, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                s.topRated("x", k)
        with self.assertRaises(ValueError):
            s.topRated("y", 1)

    def test_add_and_remove(self):
        s = FoodCatalog()
        s.addFood("b", "x", 5)
        s.addFood("a", "x", 5)
        self.assertEqual(s.highestRated("x"), "a")
        s.removeFood("a")
        self.assertEqual(s.highestRated("x"), "b")
        s.removeFood("b")
        for call in (lambda: s.highestRated("x"), lambda: s.removeFood("b"), lambda: s.changeRating("b", 3)):
            with self.assertRaises(ValueError):
                call()
        s.addFood("b", "x", 2)
        self.assertEqual(s.highestRated("x"), "b")

    def test_add_existing_food_changes_nothing(self):
        s = FoodCatalog(["a", "b"], ["x", "x"], [5, 6])
        with self.assertRaises(ValueError):
            s.addFood("a", "y", 9)
        self.assertEqual(s.topRated("x", 9), ["b", "a"])
        with self.assertRaises(ValueError):
            s.highestRated("y")

    def test_food_moves_to_another_cuisine_with_the_same_rating(self):
        s = FoodCatalog(["a", "b", "c"], ["x"] * 3, [9, 5, 4])
        s.removeFood("a")
        s.addFood("a", "y", 9)
        self.assertEqual(s.topRated("x", 9), ["b", "c"])
        self.assertEqual(s.topRated("y", 9), ["a"])

    def test_record_count_without_queries(self):
        s = FoodCatalog(["a", "b", "c"], ["x", "x", "y"], [1, 1, 1])
        for i in range(500):
            s.changeRating("abc"[i % 3], 2 + i)
            self.assertLessEqual(s.recordCount(), 6)
        s.removeFood("a")
        self.assertLessEqual(s.recordCount(), 4)
        s.removeFood("b")
        self.assertLessEqual(s.recordCount(), 2)
        s.removeFood("c")
        self.assertEqual(s.recordCount(), 0)

    def test_record_count_after_repeated_ratings_and_removals(self):
        others = [f"b{i}" for i in range(9)]
        s = FoodCatalog(["a", *others], ["x"] * 10, [5] * 10)
        for _ in range(5):  # the rating of "a" returns to 5 many times
            s.changeRating("a", 4)
            s.changeRating("a", 5)
        for left, food in zip(range(9, 0, -1), others):
            s.removeFood(food)
            self.assertLessEqual(s.recordCount(), 2 * left)
        self.assertEqual(s.topRated("x", 9), ["a"])

    def test_random_menu_against_scan(self):
        rng = random.Random(20)
        names = ["a", "aa", "ab", "b", "ba", "bb", "c"]
        for _ in range(200):
            s, info = FoodCatalog(), {}
            for _ in range(80):
                food, cuisine, rating = rng.choice(names), rng.choice("xy"), rng.randint(1, 4)
                roll = rng.random()
                if food not in info:
                    s.addFood(food, cuisine, rating)
                    info[food] = (cuisine, rating)
                elif roll < 0.25:
                    s.removeFood(food)
                    del info[food]
                elif roll < 0.7:
                    s.changeRating(food, rating)
                    info[food] = (info[food][0], rating)
                ranking = scan_ranking(info, cuisine)
                if ranking and rng.random() < 0.5:
                    k = rng.randint(1, 8)
                    self.assertEqual(s.topRated(cuisine, k), ranking[:k])
                    self.assertEqual(s.highestRated(cuisine), ranking[0])
                self.assertLessEqual(s.recordCount(), 2 * len(info))


class RunnerTest(unittest.TestCase):
    OPERATIONS = [
        ["highestRated", "korean"],
        ["highestRated", "japanese"],
        ["changeRating", "sushi", 16],
        ["highestRated", "japanese"],
        ["changeRating", "ramen", 16],
        ["highestRated", "japanese"],
    ]
    EXPECTED = ["kimchi", "ramen", "sushi", "ramen"]

    def case(self, **changes):
        base = {"foods": FOODS, "cuisines": CUISINES, "ratings": RATINGS, "operations": self.OPERATIONS}
        return json.dumps({**base, **changes})

    def test_source_example(self):
        self.assertEqual(run_operations(FOODS, CUISINES, RATINGS, self.OPERATIONS), self.EXPECTED)
        self.assertEqual(json.loads(run_json(self.case())), self.EXPECTED)

    def test_updates_print_nothing(self):
        self.assertEqual(json.loads(run_json(self.case(operations=[["changeRating", "miso", 3]]))), [])
        self.assertEqual(json.loads(run_json(self.case(operations=[]))), [])

    def test_bad_operations(self):
        for op in (["highestRated"], ["highestRated", "korean", 1], ["changeRating", "miso"],
                   ["delete", "miso"], [], "highestRated", None):
            with self.subTest(op=op), self.assertRaises(ValueError):
                run_operations(FOODS, CUISINES, RATINGS, [op])

    def test_bad_json(self):
        for text in ("", "{", "[]", "{}", self.case(foods="abc"), self.case(operations=None), "[" * 200_000,
                     self.case(ratings=[9, 12, 8, 15, 14, "\u0667"])):
            with self.subTest(text=text[:40]), self.assertRaises(ValueError):
                run_json(text)


if __name__ == "__main__":
    unittest.main()
