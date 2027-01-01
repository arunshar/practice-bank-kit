import random
import unittest
from itertools import combinations, combinations_with_replacement

from solution import MOST_FOODS, cheapest_order, cheapest_order_any_tie, cheapest_order_with_counts

MENU = [
    (["burger"], 500),
    (["fries"], 300),
    (["cola"], 200),
    (["burger", "fries"], 700),
    (["burger", "fries", "cola"], 850),
    (["fries", "cola", "salad"], 450),
]


def brute_force(menu, wanted):
    """Try every set of bundles and apply the tie-break rule directly."""
    need = set(wanted)
    answers = []
    for size in range(len(menu) + 1):
        for picks in combinations(range(len(menu)), size):
            got = {food for i in picks for food in menu[i][0]}
            if need <= got:
                answers.append((sum(menu[i][1] for i in picks), size, list(picks)))
    if not answers:
        return None
    total, _, picks = min(answers)
    return total, picks


def brute_force_counts(menu, wanted_counts, each_once=False):
    """Each bought bundle must add a portion, so the portion sum bounds the size."""
    answers = []
    choose = combinations if each_once else combinations_with_replacement
    for size in range(sum(wanted_counts.values()) + 1):
        for picks in choose(range(len(menu)), size):
            got = [food for i in picks for food in menu[i][0]]
            if all(got.count(food) >= n for food, n in wanted_counts.items()):
                answers.append((sum(menu[i][1] for i in picks), size, list(picks)))
    if not answers:
        return None
    total, _, picks = min(answers)
    return total, picks


class ReportedExampleTests(unittest.TestCase):
    def test_example_1_from_the_source(self):
        menu = [(["a", "b", "c"], 5), (["d", "e"], 2), (["a", "c"], 1)]
        for solve in (cheapest_order, cheapest_order_any_tie):
            self.assertEqual(solve(menu, ["a", "c", "d"]), (3, [1, 2]))

    def test_example_2_input_from_the_source(self):
        menu = [(["burger"], 50), (["fries"], 30), (["burger", "wings"], 70)]
        for solve in (cheapest_order, cheapest_order_any_tie):
            self.assertEqual(solve(menu, ["wings", "fries"]), (100, [1, 2]))


class ExampleTests(unittest.TestCase):
    def test_example_3_combo_beats_singles(self):
        self.assertEqual(cheapest_order(MENU, ["burger", "fries", "cola"]), (850, [4]))

    def test_example_4_two_bundles(self):
        wanted = ["burger", "fries", "cola", "salad"]
        self.assertEqual(cheapest_order(MENU, wanted), (950, [0, 5]))

    def test_example_5_food_not_sold(self):
        self.assertIsNone(cheapest_order(MENU, ["burger", "soup"]))

    def test_example_6_overlap(self):
        menu = [(["soup", "bread"], 600), (["bread", "tea"], 650), (["tea"], 800)]
        self.assertEqual(cheapest_order(menu, ["soup", "bread", "tea"]), (1250, [0, 1]))


class BaseTests(unittest.TestCase):
    def test_best_price_per_food_is_a_trap(self):
        menu = [(["a", "b", "c"], 300), (["a", "b"], 210), (["c", "d"], 210)]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c", "d"]), (420, [1, 2]))

    def test_empty_wish_list_and_empty_menu(self):
        self.assertEqual(cheapest_order(MENU, []), (0, []))
        self.assertEqual(cheapest_order([], []), (0, []))
        self.assertIsNone(cheapest_order([], ["cola"]))

    def test_accepts_a_set(self):
        self.assertEqual(cheapest_order(MENU, {"burger", "fries"}), (700, [3]))

    def test_repeated_names_count_once(self):
        menu = [(["cola", "cola"], 100)]
        self.assertEqual(cheapest_order(menu, ["cola", "cola"]), (100, [0]))

    def test_names_are_exact(self):
        self.assertIsNone(cheapest_order([(["Cola"], 100)], ["cola"]))

    def test_unwanted_foods_are_harmless(self):
        menu = [(["tea"], 300), (["tea", "cake"], 200)]
        self.assertEqual(cheapest_order(menu, ["tea"]), (200, [1]))

    def test_tie_prefers_fewer_bundles(self):
        menu = [(["a"], 100), (["b"], 100), (["a", "b"], 200)]
        self.assertEqual(cheapest_order(menu, ["a", "b"]), (200, [2]))

    def test_tie_prefers_first_position_list(self):
        menu = [(["a"], 100), (["a", "b"], 100), (["c"], 100), (["b", "c"], 100)]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c"]), (200, [0, 3]))

    def test_same_bundle_twice_on_menu(self):
        menu = [(["a"], 100), (["a"], 100), (["b"], 90), (["b"], 80)]
        self.assertEqual(cheapest_order(menu, ["a", "b"]), (180, [0, 3]))

    def test_free_and_empty_bundles(self):
        menu = [([], 0), (["x"], 0), (["a"], 0), (["a", "b"], 5), (["b"], 5)]
        self.assertEqual(cheapest_order(menu, ["a", "b"]), (5, [3]))

    def test_cheaper_total_with_more_bundles_wins(self):
        # The bundle count only breaks ties, so three bundles beat one here.
        menu = [(["a", "b", "c"], 31), (["a"], 10), (["b"], 10), (["c"], 10)]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c"]), (30, [1, 2, 3]))

    def test_all_free_menu_uses_no_useless_bundle(self):
        menu = [(["a"], 0), (["b"], 0), (["a", "c"], 0), (["b", "c"], 0)]
        self.assertEqual(cheapest_order(menu, ["a", "b", "c"]), (0, [0, 3]))

    def test_overlapping_pairs_beat_every_larger_bundle(self):
        # The bundle with three foods has the lowest price per food, and it is a detour.
        menu = [("ab", 6), ("bc", 6), ("cd", 6), ("abc", 8), ("d", 6), ("abcd", 13)]
        menu = [(list(foods), price) for foods, price in menu]
        self.assertEqual(cheapest_order(menu, list("abcd")), (12, [0, 2]))
        self.assertEqual(cheapest_order_any_tie(menu, list("abcd")), (12, [0, 2]))

    def test_long_wish_list_on_a_short_menu(self):
        foods = [f"f{i}" for i in range(2000)]
        menu = [(foods[:1200], 5), (foods[800:], 5), (foods, 11)]
        self.assertEqual(cheapest_order(menu, foods), (10, [0, 1]))

    def test_input_is_not_changed(self):
        menu = [(["a", "b"], 100), (["b"], 50)]
        wanted = ["b"]
        cheapest_order(menu, wanted)
        self.assertEqual(menu, [(["a", "b"], 100), (["b"], 50)])
        self.assertEqual(wanted, ["b"])

    def test_bad_input(self):
        bad_calls = [
            ([(["a"], -1)], ["a"]),
            ([(["a"], 1.5)], ["a"]),
            ([(["a"], True)], ["a"]),
            ([("tea", 1)], ["t"]),
            ([([""], 1)], ["a"]),
            ([([7], 1)], ["a"]),
            ([(["a"], 1)], "a"),
            ([(["a"], 1)], [""]),
            ([(["a"], 1)], [None]),
            ([(["a"], -1)], []),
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
                (rng.sample(names + "xy", rng.randint(0, 3)), rng.randint(0, 6))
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
        menu = [([food], 10) for food in foods]
        while len(menu) < 300:
            group = rng.sample(foods, rng.randint(2, 6))
            menu.append((group, 11 * len(group)))
        self.assertEqual(cheapest_order(menu, foods), (120, list(range(12))))


class AnyTieTests(unittest.TestCase):
    def check(self, menu, wanted):
        expected = brute_force(menu, wanted)
        answer = cheapest_order_any_tie(menu, wanted)
        if expected is None:
            self.assertIsNone(answer, (menu, wanted))
            return
        total, picks = answer
        self.assertEqual(total, expected[0], (menu, wanted))
        self.assertEqual(total, sum(menu[i][1] for i in picks))
        self.assertEqual(picks, sorted(set(picks)))
        self.assertLessEqual(set(wanted), {food for i in picks for food in menu[i][0]})

    def test_edges(self):
        self.assertEqual(cheapest_order_any_tie(MENU, []), (0, []))
        self.assertEqual(cheapest_order_any_tie([], []), (0, []))
        self.assertIsNone(cheapest_order_any_tie([], ["cola"]))
        self.assertIsNone(cheapest_order_any_tie(MENU, ["burger", "soup"]))
        self.assertEqual(cheapest_order_any_tie(MENU, ["cola"] * 30), (200, [2]))

    def test_food_limit(self):
        foods = [f"food{i}" for i in range(MOST_FOODS + 1)]
        self.assertEqual(cheapest_order_any_tie([(foods, 7)], foods[:MOST_FOODS]), (7, [0]))
        with self.assertRaises(ValueError):
            cheapest_order_any_tie([(foods, 7)], foods)

    def test_bad_input(self):
        for menu, wanted in (([(["a"], -1)], []), ([("tea", 1)], ["t"]), ([(["a"], 1)], "a")):
            with self.subTest(menu=menu, wanted=wanted):
                with self.assertRaises(ValueError):
                    cheapest_order_any_tie(menu, wanted)

    def test_random_against_brute_force(self):
        rng = random.Random(14)
        for _ in range(800):
            names = "abcdef"[: rng.randint(1, 6)]
            menu = [
                (rng.choices(names + "xy", k=rng.randint(0, 3)), rng.randint(0, 6))
                for _ in range(rng.randint(0, 7))
            ]
            self.check(menu, rng.sample(names, rng.randint(0, len(names))))


class EachOnceTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            cheapest_order_with_counts(MENU, {"cola": 3}, each_once=True), (1500, [2, 4, 5])
        )
        self.assertIsNone(cheapest_order_with_counts(MENU, {"cola": 4}, each_once=True))
        self.assertEqual(
            cheapest_order_with_counts(MENU, {"burger": 2, "fries": 1}, each_once=True),
            (1200, [0, 3]),
        )

    def test_a_second_copy_must_come_from_another_bundle(self):
        # Without the rule, tea is bought twice. With it, the second tea costs a detour.
        menu = [(["tea"], 1), (["tea", "cake"], 5), (["cake"], 2)]
        counts = {"tea": 2, "cake": 1}
        self.assertEqual(cheapest_order_with_counts(menu, counts), (4, [0, 0, 2]))
        self.assertEqual(cheapest_order_with_counts(menu, counts, each_once=True), (6, [0, 1]))

    def test_equal_lines_are_separate_bundles(self):
        menu = [(["egg"], 5), (["egg"], 5)]
        self.assertEqual(cheapest_order_with_counts(menu, {"egg": 2}, each_once=True), (10, [0, 1]))

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(500):
            menu = [
                (rng.choices("abcx", k=rng.randint(0, 3)), rng.randint(0, 6))
                for _ in range(rng.randint(0, 6))
            ]
            counts = {food: rng.randint(0, 2) for food in "abc"}
            self.assertEqual(
                cheapest_order_with_counts(menu, counts, each_once=True),
                brute_force_counts(menu, counts, each_once=True),
                (menu, counts),
            )

    def test_one_portion_each_is_the_base_problem(self):
        rng = random.Random(16)
        for _ in range(300):
            menu = [
                (rng.sample("abcde", rng.randint(1, 3)), rng.randint(0, 9))
                for _ in range(rng.randint(1, 8))
            ]
            self.assertEqual(
                cheapest_order_with_counts(menu, dict.fromkeys("abcd", 1), each_once=True),
                cheapest_order(menu, list("abcd")),
            )


class CountTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            cheapest_order_with_counts(MENU, {"burger": 2, "fries": 1}), (1200, [0, 3])
        )
        self.assertEqual(cheapest_order_with_counts(MENU, {"cola": 3}), (600, [2, 2, 2]))

    def test_repeated_name_is_another_portion(self):
        menu = [(["egg"], 100), (["egg", "egg"], 150)]
        self.assertEqual(cheapest_order_with_counts(menu, {"egg": 2}), (150, [1]))
        self.assertEqual(cheapest_order_with_counts(menu, {"egg": 3}), (250, [0, 1]))

    def test_extra_portions_are_allowed(self):
        self.assertEqual(
            cheapest_order_with_counts([(["egg"] * 6, 90)], {"egg": 7}), (180, [0, 0])
        )

    def test_nothing_needed_and_not_sold(self):
        self.assertEqual(cheapest_order_with_counts(MENU, {}), (0, []))
        self.assertEqual(cheapest_order_with_counts(MENU, {"soup": 0}), (0, []))
        self.assertIsNone(cheapest_order_with_counts(MENU, {"soup": 1, "cola": 1}))

    def test_bad_input(self):
        for counts in ({"a": -1}, {"a": 1.0}, {"a": True}, {"": 1}, {3: 1}):
            with self.subTest(counts=counts):
                with self.assertRaises(ValueError):
                    cheapest_order_with_counts([(["a"], 1)], counts)
        with self.assertRaises(ValueError):
            cheapest_order_with_counts([(["a"], -1)], {"a": 1})

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(500):
            menu = [
                (rng.choices("abcx", k=rng.randint(0, 3)), rng.randint(0, 6))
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
                (rng.sample("abcde", rng.randint(1, 3)), rng.randint(0, 9))
                for _ in range(rng.randint(1, 8))
            ]
            self.assertEqual(
                cheapest_order_with_counts(menu, dict.fromkeys("abcd", 1)),
                cheapest_order(menu, "a b c d".split()),
            )


if __name__ == "__main__":
    unittest.main()
