import random
import unittest
from itertools import combinations, combinations_with_replacement

from solution import cheapest_order, cheapest_order_with_counts

MENU = [
    (500, ["burger"]),
    (300, ["fries"]),
    (200, ["cola"]),
    (700, ["burger", "fries"]),
    (850, ["burger", "fries", "cola"]),
    (450, ["fries", "cola", "salad"]),
]


def brute_force(menu, wanted):
    """Try every set of bundles and apply the tie-break rule directly."""
    need = set(wanted)
    answers = []
    for size in range(len(menu) + 1):
        for picks in combinations(range(len(menu)), size):
            got = {food for i in picks for food in menu[i][1]}
            if need <= got:
                answers.append((sum(menu[i][0] for i in picks), size, list(picks)))
    if not answers:
        return None
    total, _, picks = min(answers)
    return total, picks


def brute_force_counts(menu, wanted_counts):
    """Each bought bundle must add a portion, so the portion sum bounds the size."""
    answers = []
    for size in range(sum(wanted_counts.values()) + 1):
        for picks in combinations_with_replacement(range(len(menu)), size):
            got = [food for i in picks for food in menu[i][1]]
            if all(got.count(food) >= n for food, n in wanted_counts.items()):
                answers.append((sum(menu[i][0] for i in picks), size, list(picks)))
    if not answers:
        return None
    total, _, picks = min(answers)
    return total, picks


class ExampleTests(unittest.TestCase):
    def test_example_1_combo_beats_singles(self):
        self.assertEqual(cheapest_order(MENU, ["burger", "fries", "cola"]), (850, [4]))

    def test_example_2_two_bundles(self):
        wanted = ["burger", "fries", "cola", "salad"]
        self.assertEqual(cheapest_order(MENU, wanted), (950, [0, 5]))

    def test_example_3_food_not_sold(self):
        self.assertIsNone(cheapest_order(MENU, ["burger", "soup"]))

    def test_example_4_overlap(self):
        menu = [(600, ["soup", "bread"]), (650, ["bread", "tea"]), (800, ["tea"])]
        self.assertEqual(cheapest_order(menu, ["soup", "bread", "tea"]), (1250, [0, 1]))


class BaseTests(unittest.TestCase):
    def test_best_price_per_food_is_a_trap(self):
        menu = [(300, ["a", "b", "c"]), (210, ["a", "b"]), (210, ["c", "d"])]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c", "d"]), (420, [1, 2]))

    def test_empty_wish_list_and_empty_menu(self):
        self.assertEqual(cheapest_order(MENU, []), (0, []))
        self.assertEqual(cheapest_order([], []), (0, []))
        self.assertIsNone(cheapest_order([], ["cola"]))

    def test_accepts_a_set(self):
        self.assertEqual(cheapest_order(MENU, {"burger", "fries"}), (700, [3]))

    def test_repeated_names_count_once(self):
        menu = [(100, ["cola", "cola"])]
        self.assertEqual(cheapest_order(menu, ["cola", "cola"]), (100, [0]))

    def test_names_are_exact(self):
        self.assertIsNone(cheapest_order([(100, ["Cola"])], ["cola"]))

    def test_unwanted_foods_are_harmless(self):
        menu = [(300, ["tea"]), (200, ["tea", "cake"])]
        self.assertEqual(cheapest_order(menu, ["tea"]), (200, [1]))

    def test_tie_prefers_fewer_bundles(self):
        menu = [(100, ["a"]), (100, ["b"]), (200, ["a", "b"])]
        self.assertEqual(cheapest_order(menu, ["a", "b"]), (200, [2]))

    def test_tie_prefers_first_position_list(self):
        menu = [(100, ["a"]), (100, ["a", "b"]), (100, ["c"]), (100, ["b", "c"])]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c"]), (200, [0, 3]))

    def test_same_bundle_twice_on_menu(self):
        menu = [(100, ["a"]), (100, ["a"]), (90, ["b"]), (80, ["b"])]
        self.assertEqual(cheapest_order(menu, ["a", "b"]), (180, [0, 3]))

    def test_free_and_empty_bundles(self):
        menu = [(0, []), (0, ["x"]), (0, ["a"]), (5, ["a", "b"]), (5, ["b"])]
        self.assertEqual(cheapest_order(menu, ["a", "b"]), (5, [3]))

    def test_cheaper_total_with_more_bundles_wins(self):
        # The bundle count only breaks ties, so three bundles beat one here.
        menu = [(31, ["a", "b", "c"]), (10, ["a"]), (10, ["b"]), (10, ["c"])]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c"]), (30, [1, 2, 3]))

    def test_all_free_menu_uses_no_useless_bundle(self):
        menu = [(0, ["a"]), (0, ["b"]), (0, ["a", "c"]), (0, ["b", "c"])]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c"]), (0, [0, 3]))

    def test_long_wish_list_on_a_short_menu(self):
        foods = [f"f{i}" for i in range(2000)]
        menu = [(5, foods[:1200]), (5, foods[800:]), (11, foods)]
        self.assertEqual(cheapest_order(menu, foods), (10, [0, 1]))

    def test_input_is_not_changed(self):
        menu = [(100, ["a", "b"]), (50, ["b"])]
        wanted = ["b"]
        cheapest_order(menu, wanted)
        self.assertEqual(menu, [(100, ["a", "b"]), (50, ["b"])])
        self.assertEqual(wanted, ["b"])

    def test_bad_input(self):
        bad_calls = [
            ([(-1, ["a"])], ["a"]),
            ([(1.5, ["a"])], ["a"]),
            ([(True, ["a"])], ["a"]),
            ([(1, "tea")], ["t"]),
            ([(1, [""])], ["a"]),
            ([(1, [7])], ["a"]),
            ([(1, ["a"])], "a"),
            ([(1, ["a"])], [""]),
            ([(1, ["a"])], [None]),
            ([(-1, ["a"])], []),
        ]
        for menu, wanted in bad_calls:
            with self.subTest(menu=menu, wanted=wanted):
                with self.assertRaises(ValueError):
                    cheapest_order(menu, wanted)

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(1500):
            names = "abcdef"[: rng.randint(1, 6)]
            menu = [
                (rng.randint(0, 6), rng.sample(names + "xy", rng.randint(0, 3)))
                for _ in range(rng.randint(0, 7))
            ]
            wanted = rng.sample(names, rng.randint(0, len(names)))
            self.assertEqual(
                cheapest_order(menu, wanted), brute_force(menu, wanted), (menu, wanted)
            )

    def test_stated_limits(self):
        # Each single food costs 10. Every other bundle costs at least 11 a food.
        rng = random.Random(11)
        foods = [f"food{i}" for i in range(12)]
        menu = [(10, [food]) for food in foods]
        while len(menu) < 300:
            group = rng.sample(foods, rng.randint(2, 6))
            menu.append((11 * len(group), group))
        self.assertEqual(cheapest_order(menu, foods), (120, list(range(12))))


class CountTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            cheapest_order_with_counts(MENU, {"burger": 2, "fries": 1}), (1200, [0, 3])
        )
        self.assertEqual(cheapest_order_with_counts(MENU, {"cola": 3}), (600, [2, 2, 2]))

    def test_repeated_name_is_another_portion(self):
        menu = [(100, ["egg"]), (150, ["egg", "egg"])]
        self.assertEqual(cheapest_order_with_counts(menu, {"egg": 2}), (150, [1]))
        self.assertEqual(cheapest_order_with_counts(menu, {"egg": 3}), (250, [0, 1]))

    def test_extra_portions_are_allowed(self):
        self.assertEqual(
            cheapest_order_with_counts([(90, ["egg"] * 6)], {"egg": 7}), (180, [0, 0])
        )

    def test_nothing_needed_and_not_sold(self):
        self.assertEqual(cheapest_order_with_counts(MENU, {}), (0, []))
        self.assertEqual(cheapest_order_with_counts(MENU, {"soup": 0}), (0, []))
        self.assertIsNone(cheapest_order_with_counts(MENU, {"soup": 1, "cola": 1}))

    def test_bad_input(self):
        for counts in ({"a": -1}, {"a": 1.0}, {"a": True}, {"": 1}, {3: 1}):
            with self.subTest(counts=counts):
                with self.assertRaises(ValueError):
                    cheapest_order_with_counts([(1, ["a"])], counts)
        with self.assertRaises(ValueError):
            cheapest_order_with_counts([(-1, ["a"])], {"a": 1})

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(500):
            menu = [
                (rng.randint(0, 6), rng.choices("abcx", k=rng.randint(0, 3)))
                for _ in range(rng.randint(0, 4))
            ]
            counts = {food: rng.randint(0, 2) for food in "abc"}
            self.assertEqual(
                cheapest_order_with_counts(menu, counts),
                brute_force_counts(menu, counts),
                (menu, counts),
            )

    def test_one_portion_each_matches_base(self):
        rng = random.Random(13)
        for _ in range(300):
            menu = [
                (rng.randint(0, 9), rng.sample("abcde", rng.randint(1, 3)))
                for _ in range(rng.randint(1, 8))
            ]
            self.assertEqual(
                cheapest_order_with_counts(menu, dict.fromkeys("abcd", 1)),
                cheapest_order(menu, "a b c d".split()),
            )


if __name__ == "__main__":
    unittest.main()
