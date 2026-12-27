"""Tests for b034. The reference answers come from trying every multiset of stickers."""
import random
import unittest
from collections import Counter
from itertools import combinations, combinations_with_replacement, product

from solution import (
    cheapest_stickers,
    fewest_stickers,
    fewest_stickers_alt,
    fewest_stickers_limited,
    sticker_plan,
    useful_stickers,
)

BASE_FUNCTIONS = {
    "fewest_stickers": fewest_stickers,
    "fewest_stickers_alt": fewest_stickers_alt,
}

# Each function as a call on (stickers, target), with neutral extra arguments.
ALL_FUNCTIONS = {
    **BASE_FUNCTIONS,
    "fewest_stickers_limited": lambda s, t: fewest_stickers_limited(s, [1] * len(s), t),
    "cheapest_stickers": lambda s, t: cheapest_stickers(s, [1] * len(s), t),
    "sticker_plan": sticker_plan,
    "useful_stickers": useful_stickers,
}


def builds(chosen, target):
    """Apply the definition: the pooled letters must cover the target, with repeats."""
    pool = Counter("".join(chosen))
    return all(pool[ch] >= count for ch, count in Counter(target).items())


def brute_fewest(stickers, target):
    """Try every multiset. A buildable target needs at most one sticker per letter."""
    for size in range(len(target) + 1):
        for chosen in combinations_with_replacement(stickers, size):
            if builds(chosen, target):
                return size
    return -1


def brute_amounts(stickers, limits, prices, target):
    """Lowest total price over every choice of 0..limits[i] copies of type i."""
    costs = [
        sum(n * price for n, price in zip(amounts, prices))
        for amounts in product(*(range(limit + 1) for limit in limits))
        if builds([s * n for s, n in zip(stickers, amounts)], target)
    ]
    return min(costs, default=-1)


def random_case(rng, max_types=4, max_target=6):
    """Return random stickers (some empty, some with a useless letter) and a target."""
    letters = "abcd"[: rng.randint(1, 4)]
    stickers = [
        "".join(rng.choice(letters + "z") for _ in range(rng.randint(0, 4)))
        for _ in range(rng.randint(0, max_types))
    ]
    target = "".join(rng.choice(letters) for _ in range(rng.randint(0, max_target)))
    return stickers, target


class BaseQuestion(unittest.TestCase):
    def check(self, stickers, target, expected):
        for name, function in BASE_FUNCTIONS.items():
            with self.subTest(function=name, stickers=stickers, target=target):
                self.assertEqual(function(stickers, target), expected)

    def test_question_examples(self):
        self.check(["let", "tree", "tile"], "letter", 2)
        self.check(["banana"], "nab", 1)
        self.check(["ab"], "aaab", 3)
        self.check(["cat", "dog"], "cow", -1)
        self.check(["abde", "abc", "def"], "abcdef", 2)
        self.check(["xyz", "", "ab"], "ba", 1)
        self.check(["abc"], "", 0)

    def test_no_stickers(self):
        self.check([], "", 0)
        self.check([], "a", -1)
        self.check([""], "a", -1)

    def test_one_letter_repeated(self):
        self.check(["aa"], "aaaa", 2)
        self.check(["aa"], "aaaaa", 3)
        self.check(["aa", "aaa"], "aaaaaaa", 3)

    def test_letter_missing_from_all_stickers(self):
        self.check(["abc", "abd"], "abcde", -1)

    def test_duplicate_sticker_types(self):
        self.check(["ab", "ab", "ba"], "abab", 2)

    def test_characters_match_exactly(self):
        self.check(["A"], "a", -1)
        self.check(["a-1", "\u00e9 "], "1\u00e9-", 2)

    def test_non_ascii_digits_and_combining_marks(self):
        # An ASCII one and an Arabic-Indic one are different characters.
        self.check(["1"], "\u0661", -1)
        self.check(["1\u0661", "\u0661"], "\u06611\u0661", 2)
        # The one-character form of an accented letter does not supply the two-character form.
        self.check(["\u00e9"], "e\u0301", -1)
        self.check(["e", "\u0301e"], "e\u0301e", 2)

    def test_every_small_input(self):
        """Every set of up to three types over short words, for every short target."""
        words = ["", "a", "b", "aa", "ab", "bb", "aab", "abb"]
        targets = ["".join(t) for n in range(5) for t in product("ab", repeat=n)]
        for count in range(4):
            for stickers in combinations(words, count):
                for target in targets:
                    self.check(list(stickers), target, brute_fewest(stickers, target))

    def test_largest_holder_of_a_letter_can_be_wrong(self):
        # "abcd" is the largest sticker that holds "a", yet it leads to three stickers.
        self.check(["abcd", "ae", "bcdf"], "abcdef", 2)

    def test_matches_brute_force(self):
        rng = random.Random(34)
        for _ in range(600):
            stickers, target = random_case(rng)
            self.check(stickers, target, brute_fewest(stickers, target))

    def test_longer_targets_agree(self):
        rng = random.Random(691)
        for _ in range(25):
            stickers = ["".join(rng.choices("abcdefgh", k=4)) for _ in range(6)]
            target = "".join(rng.choices("abcdefgh", k=10))
            self.assertEqual(
                fewest_stickers(stickers, target), fewest_stickers_alt(stickers, target)
            )

    def test_fifteen_distinct_letters_and_fifty_types(self):
        rng = random.Random(15)
        letters = "abcdefghijklmno"
        stickers = ["".join(rng.sample(letters, 4)) for _ in range(47)]
        # These three stickers hold five letters each, and no other holds more than four.
        stickers += ["aeimo", "bfjnk", "cdghl"]
        self.assertEqual(fewest_stickers(stickers, letters), 3)

    def test_long_target_needs_no_recursion(self):
        self.assertEqual(fewest_stickers(["a"], "a" * 3000), 3000)
        self.assertEqual(sticker_plan(["a"], "a" * 3000), [0] * 3000)
        self.assertEqual(cheapest_stickers(["a"], [2], "a" * 3000), 6000)


class InputRules(unittest.TestCase):
    def test_rejects_wrong_types(self):
        for name, function in ALL_FUNCTIONS.items():
            for stickers, target in (("abc", "a"), (["a", 5], "a"), ([None], ""), (["a"], None)):
                with self.subTest(function=name, stickers=stickers, target=target):
                    with self.assertRaises(ValueError):
                        function(stickers, target)

    def test_rejects_bad_amounts(self):
        for name, function in (
            ("fewest_stickers_limited", fewest_stickers_limited),
            ("cheapest_stickers", cheapest_stickers),
        ):
            for amounts in ([1], [1, 2, 3], [1, -1], [1, 1.5], [1, True], [1, "1"]):
                with self.subTest(function=name, amounts=amounts):
                    with self.assertRaises(ValueError):
                        function(["a", "b"], amounts, "ab")

    def test_input_is_not_changed(self):
        for name, function in ALL_FUNCTIONS.items():
            with self.subTest(function=name):
                stickers = ["tree", "let", "tile"]
                function(stickers, "letter")
                self.assertEqual(stickers, ["tree", "let", "tile"])


class LimitedCopies(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fewest_stickers_limited(["ab", "a"], [1, 2], "aaab"), 3)
        self.assertEqual(fewest_stickers_limited(["ab", "a"], [1, 1], "aaab"), -1)
        self.assertEqual(fewest_stickers_limited(["abc", "ab", "c"], [0, 1, 1], "abc"), 2)

    def test_edges(self):
        self.assertEqual(fewest_stickers_limited([], [], ""), 0)
        self.assertEqual(fewest_stickers_limited([], [], "a"), -1)
        self.assertEqual(fewest_stickers_limited(["a"], [0], ""), 0)
        self.assertEqual(fewest_stickers_limited(["aa"], [3], "aaaaa"), 3)
        self.assertEqual(fewest_stickers_limited(["aa"], [2], "aaaaa"), -1)
        self.assertEqual(fewest_stickers_limited(["a"], [10**12], "aaa"), 3)

    def test_matches_brute_force(self):
        rng = random.Random(1)
        for _ in range(400):
            stickers, target = random_case(rng)
            copies = [rng.randint(0, 3) for _ in stickers]
            with self.subTest(stickers=stickers, copies=copies, target=target):
                expected = brute_amounts(stickers, copies, [1] * len(stickers), target)
                self.assertEqual(fewest_stickers_limited(stickers, copies, target), expected)

    def test_dominated_type_can_still_be_needed(self):
        stickers = ["aab", "ab"]
        self.assertEqual(useful_stickers(stickers, "aabb"), [0])
        self.assertEqual(fewest_stickers_limited(stickers, [1, 1], "aabb"), 2)
        self.assertEqual(fewest_stickers_limited(["aab"], [1], "aabb"), -1)


class Prices(unittest.TestCase):
    def test_examples(self):
        # One sticker would be enough, but three cheap ones cost less.
        self.assertEqual(cheapest_stickers(["abc", "a", "b", "c"], [10, 2, 3, 4], "abc"), 9)
        self.assertEqual(cheapest_stickers(["abc", "a", "b", "c"], [8, 2, 3, 4], "abc"), 8)

    def test_edges(self):
        self.assertEqual(cheapest_stickers(["a"], [5], ""), 0)
        self.assertEqual(cheapest_stickers(["a"], [5], "b"), -1)
        self.assertEqual(cheapest_stickers(["a"], [0], "aaa"), 0)
        self.assertEqual(cheapest_stickers(["ab", "ba"], [7, 3], "ab"), 3)
        self.assertEqual(cheapest_stickers(["ab", "ba"], [3, 7], "ab"), 3)
        # "aab" covers everything that "ab" covers, but two copies of "ab" cost less.
        self.assertEqual(cheapest_stickers(["aab", "ab"], [9, 1], "aabb"), 2)

    def test_matches_brute_force(self):
        rng = random.Random(2)
        for _ in range(300):
            stickers, target = random_case(rng, max_target=5)
            prices = [rng.randint(0, 9) for _ in stickers]
            with self.subTest(stickers=stickers, prices=prices, target=target):
                limits = [len(target)] * len(stickers)
                expected = brute_amounts(stickers, limits, prices, target)
                self.assertEqual(cheapest_stickers(stickers, prices, target), expected)


class FollowUps(unittest.TestCase):
    def test_plan_examples(self):
        self.assertEqual(sticker_plan(["let", "tree", "tile"], "letter"), [0, 1])
        self.assertEqual(sticker_plan(["x", "ab"], "aaab"), [1, 1, 1])
        self.assertEqual(sticker_plan(["a"], ""), [])
        self.assertIsNone(sticker_plan(["a"], "ab"))
        self.assertIsNone(sticker_plan([], "a"))

    def test_plan_matches_brute_force(self):
        rng = random.Random(3)
        for _ in range(300):
            stickers, target = random_case(rng)
            plan = sticker_plan(stickers, target)
            expected = brute_fewest(stickers, target)
            with self.subTest(stickers=stickers, target=target):
                if expected == -1:
                    self.assertIsNone(plan)
                else:
                    self.assertEqual(len(plan), expected)
                    self.assertEqual(plan, sorted(plan))
                    self.assertTrue(builds([stickers[i] for i in plan], target))

    def test_useful_examples(self):
        self.assertEqual(useful_stickers(["ab", "abc", "zzz", "cba", "d"], "abcd"), [1, 4])
        # A second "a" is worthless when the target has only one.
        self.assertEqual(useful_stickers(["ab", "aab"], "ab"), [0])
        self.assertEqual(useful_stickers(["ab", "aab"], "aab"), [1])
        self.assertEqual(useful_stickers(["ab", "bc"], "abc"), [0, 1])
        self.assertEqual(useful_stickers(["ab"], ""), [])
        self.assertEqual(useful_stickers([], "a"), [])

    def test_useful_types_keep_the_answer_and_are_not_redundant(self):
        rng = random.Random(4)
        for _ in range(300):
            stickers, target = random_case(rng, max_types=5)
            kept = useful_stickers(stickers, target)
            need = Counter(target)
            useful = [Counter(stickers[i]) & need for i in kept]
            with self.subTest(stickers=stickers, target=target):
                self.assertEqual(
                    brute_fewest([stickers[i] for i in kept], target),
                    brute_fewest(stickers, target),
                )
                for i, first in enumerate(useful):
                    self.assertTrue(first)
                    for j, second in enumerate(useful):
                        self.assertFalse(i != j and first <= second)


if __name__ == "__main__":
    unittest.main()
