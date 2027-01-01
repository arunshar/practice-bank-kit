"""Tests for b081. They import only from the module named solution."""

import itertools
import random
import unittest

from solution import (
    allValidStrings,
    can_be_valid_multi_type,
    can_be_valid_stream,
    can_be_valid_two_stacks,
    checkValidString,
    count_assignments,
    iter_valid_strings,
    list_valid_strings_backtracking,
    shortest_valid_string,
)

# The source gives no input and output pairs. Its notes name "(*))" as a good test.
EXAMPLES = [
    ("", True),
    ("()", True),
    ("*", True),
    ("(*)", True),
    ("(*))", True),
    ("(", False),
    (")", False),
    ("*(", False),
    (")*", False),
    ("*)(", False),
    ("(*(", False),
    ("((*)", True),
    ("**((", False),
    ("((**", True),
    ("())*", False),
]

LISTINGS = [
    ("", [""]),
    ("*", [""]),
    ("()", ["()"]),
    ("(*)", ["()"]),
    ("**", ["", "()"]),
    ("(*))", ["(())"]),
    ("(*)*", ["(())", "()"]),
    ("(**", ["()"]),
    ("***", ["", "()"]),
    ("****", ["", "(())", "()", "()()"]),
    ("*()*", ["(())", "()"]),
    ("*(", []),
    (")(", []),
]

BAD_TEXTS = ["a", "( )", "[*]", "()\n", "\uff08\uff09", "\uff0a", "))x"]


def is_plain_valid(text, pairs=None):
    """Check a string without stars by the definition, with a stack."""
    pairs = pairs or {"(": ")"}
    needed = []
    for char in text:
        if char in pairs:
            needed.append(pairs[char])
        elif not needed or needed.pop() != char:
            return False
    return not needed


def brute_assignments(text, choices=("", "(", ")"), pairs=None):
    """Try every choice for every star and return all valid results."""
    options = [choices if char == "*" else (char,) for char in text]
    results = ("".join(parts) for parts in itertools.product(*options))
    return [result for result in results if is_plain_valid(result, pairs)]


class TestReportedForm(unittest.TestCase):
    def test_keyword_name_and_types(self):
        self.assertIs(checkValidString(s="(*))"), True)
        self.assertEqual(allValidStrings(s="(*))"), ["(())"])
        self.assertIsInstance(allValidStrings(s="**"), list)

    def test_the_five_kinds_of_cases_that_the_source_suggests(self):
        # Empty, only stars, balanced, deeply unbalanced, mixed.
        cases = [("", [""]), ("**", ["", "()"]), ("(())()", ["(())()"]),
                 ("(((((((*", []), ("(*)(*", ["()()"])]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertIs(checkValidString(text), bool(expected))
                listed = allValidStrings(text)
                self.assertEqual(listed, expected)
                self.assertTrue(all(map(is_plain_valid, listed)))

    def test_equal_strings_are_reported_once(self):
        for text in ("***", "(***)", "*" * 7):
            listed = allValidStrings(text)
            self.assertEqual(len(listed), len(set(listed)))
            self.assertLess(len(listed), count_assignments(text))


class TestDecision(unittest.TestCase):
    def test_examples(self):
        for text, expected in EXAMPLES:
            with self.subTest(text=text):
                self.assertIs(checkValidString(text), expected)
                self.assertIs(can_be_valid_two_stacks(text), expected)

    def test_every_short_string(self):
        for size in range(8):
            for chars in itertools.product("()*", repeat=size):
                text = "".join(chars)
                expected = bool(brute_assignments(text))
                self.assertIs(checkValidString(text), expected, text)
                self.assertIs(can_be_valid_two_stacks(text), expected, text)

    def test_two_methods_agree_on_long_random_text(self):
        rng = random.Random(81)
        seen = set()
        for _ in range(500):
            size = rng.randint(20, 80)
            text = "".join(rng.choices("()*", weights=(4, 4, 2), k=size))
            answer = checkValidString(text)
            seen |= {answer}
            self.assertIs(can_be_valid_two_stacks(text), answer, text)
        self.assertEqual(seen, {True, False})

    def test_large_inputs(self):
        half = 50_000
        for text, expected in [
            ("(" * half + ")" * half, True),
            ("(" * half + "*" * half, True),
            ("*" * half + "(" * half, False),
            ("*" * half + ")" * half, True),
            ("*" * half + ")" * (half + 1), False),
            ("(" * (half + 1) + "*" * half, False),
        ]:
            self.assertIs(checkValidString(text), expected)
            self.assertIs(can_be_valid_two_stacks(text), expected)

    def test_bad_characters(self):
        functions = [
            checkValidString,
            can_be_valid_two_stacks,
            allValidStrings,
            list_valid_strings_backtracking,
            iter_valid_strings,  # it must raise at the call itself
            shortest_valid_string,
            count_assignments,
        ]
        for function in functions:
            for text in BAD_TEXTS:
                with self.subTest(function=function.__name__, text=text):
                    with self.assertRaises(ValueError):
                        function(text)


class TestListing(unittest.TestCase):
    def test_examples(self):
        for text, expected in LISTINGS:
            with self.subTest(text=text):
                self.assertEqual(allValidStrings(text), expected)
                self.assertEqual(list_valid_strings_backtracking(text), expected)

    def test_every_short_string(self):
        for size in range(7):
            for chars in itertools.product("()*", repeat=size):
                text = "".join(chars)
                expected = sorted(set(brute_assignments(text)))
                self.assertEqual(allValidStrings(text), expected, text)
                self.assertEqual(
                    list_valid_strings_backtracking(text), expected, text)

    def test_random_against_brute_force(self):
        rng = random.Random(1081)
        for _ in range(150):
            size = rng.randint(7, 14)
            stars = rng.randint(0, 6)
            chars = ["*"] * stars + rng.choices("()", k=size - stars)
            rng.shuffle(chars)
            text = "".join(chars)
            expected = sorted(set(brute_assignments(text)))
            self.assertEqual(allValidStrings(text), expected, text)
            self.assertEqual(
                list_valid_strings_backtracking(text), expected, text)

    def test_all_stars_counts_are_sums_of_catalan_numbers(self):
        # Catalan numbers 1, 1, 2, 5, 14, 42 for 0 to 5 pairs.
        for size, expected in [(0, 1), (1, 1), (2, 2), (4, 4), (6, 9),
                               (8, 23), (10, 65), (11, 65)]:
            self.assertEqual(len(allValidStrings("*" * size)), expected)

    def test_deep_input_has_no_recursion_limit(self):
        text = "(" * 3000 + "*" + ")" * 3000
        self.assertEqual(allValidStrings(text), ["(" * 3000 + ")" * 3000])

    def test_hopeless_text_is_rejected_without_a_search(self):
        # A search that enters dead branches would not finish here.
        self.assertEqual(allValidStrings("*" * 60 + "("), [])
        self.assertEqual(allValidStrings("(" + "*" * 60 + "(("), [])
        # Here the lower end of the range of balances that can still finish does the pruning.
        self.assertEqual(allValidStrings("*" * 60 + ")" * 61), [])
        self.assertEqual(list_valid_strings_backtracking("*" * 60 + ")" * 61), [])

    def test_iterator_is_lazy(self):
        # The full list for 60 stars is far too long to build.
        first = list(itertools.islice(iter_valid_strings("*" * 60), 3))
        deepest = "(" * 30 + ")" * 30
        next_one = "(" * 29 + ")" + "(" + ")" * 29
        self.assertEqual(first, ["", deepest, next_one])


class TestVariants(unittest.TestCase):
    def test_shortest_examples(self):
        for text, expected in [
            ("", ""), ("*", ""), ("(*)", "()"), ("(*", "()"), ("*)", "()"),
            ("(*))", "(())"), ("((*)", "(())"), ("**)", "()"), ("*(", None),
        ]:
            with self.subTest(text=text):
                self.assertEqual(shortest_valid_string(text), expected)

    def test_shortest_against_brute_force(self):
        for size in range(8):
            for chars in itertools.product("()*", repeat=size):
                text = "".join(chars)
                results = brute_assignments(text)
                answer = shortest_valid_string(text)
                if not results:
                    self.assertIsNone(answer, text)
                else:
                    self.assertIn(answer, results, text)
                    self.assertEqual(len(answer), min(map(len, results)), text)

    def test_count_examples(self):
        for text, expected in [("", 1), ("*", 1), ("**", 2), ("***", 4),
                               ("(*))", 1), ("*()*", 2), ("*(", 0)]:
            with self.subTest(text=text):
                self.assertEqual(count_assignments(text), expected)

    def test_count_against_brute_force(self):
        for size in range(8):
            for chars in itertools.product("()*", repeat=size):
                text = "".join(chars)
                self.assertEqual(
                    count_assignments(text), len(brute_assignments(text)), text)

    def test_multi_type_examples(self):
        for text, expected in [
            ("", True), ("*", True), ("([*)", True), ("[(*]", True),
            ("(*]", False), ("([)*]", False), ("{*[}]", False),
            ("*]*}", True), ("([)]", False), ("**", True),
            ("[*(*)*]", True), ("*([", False),
        ]:
            with self.subTest(text=text):
                self.assertIs(can_be_valid_multi_type(text), expected)

    def test_multi_type_against_brute_force(self):
        rng = random.Random(2081)
        pairs = {"(": ")", "[": "]", "{": "}"}
        choices = ("", "(", ")", "[", "]", "{", "}")
        seen = set()
        for _ in range(500):
            size = rng.randint(0, 8)
            stars = rng.randint(0, min(size, 3))
            chars = ["*"] * stars + rng.choices("()[]{}", k=size - stars)
            rng.shuffle(chars)
            text = "".join(chars)
            expected = bool(brute_assignments(text, choices, pairs))
            seen.add(expected)
            self.assertIs(can_be_valid_multi_type(text), expected, text)
        self.assertEqual(seen, {True, False})

    def test_multi_type_matches_base_on_round_text(self):
        for size in range(8):
            for chars in itertools.product("()*", repeat=size):
                text = "".join(chars)
                self.assertIs(
                    can_be_valid_multi_type(text), checkValidString(text), text)

    def test_multi_type_bad_characters(self):
        for text in ["<>", "( )", "\uff3b\uff3d"]:
            with self.assertRaises(ValueError):
                can_be_valid_multi_type(text)

    def test_stream(self):
        for text, expected in EXAMPLES:
            for cut in range(len(text) + 1):
                chunks = [text[:cut], "", text[cut:]]
                self.assertIs(can_be_valid_stream(chunks), expected, text)
            self.assertIs(can_be_valid_stream(iter(text)), expected, text)
        self.assertIs(can_be_valid_stream([]), True)

    def test_stream_bad_character_and_early_stop(self):
        with self.assertRaises(ValueError):
            can_be_valid_stream(["(", "x"])

        def chunks():
            yield "())"
            raise AssertionError("the function read past the failure")

        self.assertIs(can_be_valid_stream(chunks()), False)
        self.assertIs(can_be_valid_stream([")x"]), False)


class TestAdversarial(unittest.TestCase):
    def test_long_random_text_against_a_set_of_balances(self):
        # The oracle keeps every reachable balance, so it does not assume a gap-free range.
        moves = {"(": (1,), ")": (-1,), "*": (-1, 0, 1)}
        rng = random.Random(8181)
        for _ in range(2000):
            text = "".join(rng.choices("()*", weights=(3, 3, 2), k=rng.randint(0, 40)))
            balances = {0}
            for char in text:
                balances = {b + m for b in balances for m in moves[char] if b + m >= 0}
            expected = 0 in balances
            self.assertIs(checkValidString(text), expected, text)
            self.assertIs(can_be_valid_stream([text]), expected, text)
            self.assertIs(can_be_valid_two_stacks(text), expected, text)
            shortest = shortest_valid_string(text)
            self.assertIs(shortest is not None, expected, text)
            if shortest is not None:
                self.assertTrue(is_plain_valid(shortest), text)

    def test_twenty_stars_match_the_numbers_in_the_solution_text(self):
        self.assertEqual(count_assignments("*" * 20), 50_852_019)
        self.assertEqual(sum(1 for _ in iter_valid_strings("*" * 20)), 23_714)

    def test_star_between_two_failures(self):
        # The bracket totals can balance here, but the order makes it impossible.
        for text in (")*(", "())*(", "*)*((", "()*)(*("):
            self.assertIs(checkValidString(text), False, text)
            self.assertIs(can_be_valid_two_stacks(text), False, text)
            self.assertEqual(allValidStrings(text), [], text)
            self.assertIsNone(shortest_valid_string(text), text)
            self.assertEqual(count_assignments(text), 0, text)

    def test_digits_of_any_script_are_rejected(self):
        for text in ("1", "\uff11", "\u0661", "(\u00b2)"):
            with self.assertRaises(ValueError):
                checkValidString(text)
            with self.assertRaises(ValueError):
                can_be_valid_multi_type(text)


class TestReview(unittest.TestCase):
    def test_reading_from_the_right_with_swapped_brackets(self):
        # Reversing a text and swapping its brackets keeps every answer. A scan that treats the
        # two ends differently would fail here.
        swap = str.maketrans("()", ")(")
        rng = random.Random(8182)
        for _ in range(600):
            text = "".join(rng.choices("()*", weights=(3, 3, 2), k=rng.randint(0, 16)))
            mirror = text[::-1].translate(swap)
            self.assertIs(checkValidString(mirror), checkValidString(text), text)
            self.assertIs(can_be_valid_two_stacks(mirror), checkValidString(text), text)
            self.assertEqual(count_assignments(mirror), count_assignments(text), text)
            listed = sorted(item[::-1].translate(swap) for item in allValidStrings(mirror))
            self.assertEqual(allValidStrings(text), listed, text)

    def test_wildcards_that_must_take_all_three_meanings(self):
        # The first wildcard must open, the last one must close, and the middle one can do nothing.
        text = "*)(*)(*"
        self.assertIs(checkValidString(text), True)
        self.assertEqual(shortest_valid_string(text), "()()()")
        self.assertEqual(count_assignments(text), len(brute_assignments(text)))
        self.assertEqual(allValidStrings(text), sorted(set(brute_assignments(text))))
        # One more bracket on either side breaks the text, because no wildcard stands beyond it.
        for broken in (")" + text, text + "("):
            self.assertIs(checkValidString(broken), False)
            self.assertIs(can_be_valid_multi_type(broken), False)
            self.assertEqual(allValidStrings(broken), [])


if __name__ == "__main__":
    unittest.main()
