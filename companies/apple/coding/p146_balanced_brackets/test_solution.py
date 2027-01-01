"""Tests for p146. The brute force deletes adjacent pairs until nothing changes."""
import itertools
import random
import unittest

from solution import (
    first_error,
    is_valid,
    is_valid_constant_space,
    is_valid_ignoring_text,
    is_valid_round_only,
    is_valid_stream,
    is_valid_with_pairs,
)

BRACKETS = "()[]{}"

# (text, expected). The first three come from the source. Together with the next
# five they are the examples in question.md.
CASES = [
    ("[]", True),
    ("([{}])", True),
    ("[(])", False),
    ("()[]{}", True),
    ("(]", False),
    ("((", False),
    (")(", False),
    ("", True),
    ("()", True),
    ("{[()]}", True),
    ("([)]", False),
    ("(", False),
    (")", False),
    ("]", False),
    ("(()", False),
    ("())", False),
    ("()]", False),
    ("[()](", False),
    ("{[]()}[({})]", True),
    ("((((((", False),
    ("))))", False),
]


def brute_valid(text):
    """Delete "()", "[]" and "{}" until the string stops changing."""
    while True:
        shorter = text.replace("()", "").replace("[]", "").replace("{}", "")
        if shorter == text:
            return text == ""
        text = shorter


def leftover(text):
    """Delete adjacent pairs one at a time, and keep the original indices."""
    items = list(enumerate(text))
    k = 0
    while k + 1 < len(items):
        if items[k][1] + items[k + 1][1] in ("()", "[]", "{}"):
            del items[k:k + 2]
            k = 0
        else:
            k += 1
    return items


def brute_first_error(text):
    """Find the shortest prefix that no suffix can repair, straight from the definition.

    A prefix can be repaired exactly when only opening brackets are left over."""
    for i, ch in enumerate(text):
        if ch not in BRACKETS:
            return i, "not_a_bracket"
        rest = leftover(text[:i + 1])
        if any(c in ")]}" for _, c in rest):
            return i, "unmatched_closer" if len(rest) == 1 else "wrong_type"
    rest = leftover(text)
    return (rest[0][0], "unclosed_opener") if rest else None


def random_valid(rng, pairs):
    """Build a valid string by opening or closing at random."""
    out, need = [], []
    while pairs or need:
        if pairs and (not need or rng.random() < 0.5):
            opener, closer = rng.choice(["()", "[]", "{}"])
            out.append(opener)
            need.append(closer)
            pairs -= 1
        else:
            out.append(need.pop())
    return "".join(out)


def random_text(rng, max_pairs):
    """Return a valid string, a valid string with one edit, or random brackets."""
    text = random_valid(rng, rng.randint(0, max_pairs))
    choice = rng.randrange(5)
    at = rng.randint(0, len(text))
    if choice == 0:
        return text
    if choice == 1:
        return text[:at] + rng.choice(BRACKETS) + text[at:]
    if choice == 2:
        return text[:at] + text[at + 1:]
    if choice == 3:
        return text[:at] + rng.choice(BRACKETS) + text[at + 1:]
    return "".join(rng.choice(BRACKETS) for _ in range(rng.randint(0, 2 * max_pairs)))


def random_chunks(rng, text):
    """Cut text at random places. Some chunks are empty."""
    cuts = sorted(rng.randint(0, len(text)) for _ in range(rng.randint(0, 5)))
    return [text[a:b] for a, b in zip([0] + cuts, cuts + [len(text)])]


class TestIsValid(unittest.TestCase):
    def test_examples_and_edges(self):
        for text, expected in CASES:
            with self.subTest(text=text):
                self.assertIs(is_valid(text), expected)

    def test_other_characters_are_invalid(self):
        for text in ("a", "(a)", "( )", " ", "()\n", "<>", "\uff08\uff09", "()\0"):
            with self.subTest(text=text):
                self.assertIs(is_valid(text), False)

    def test_longest_strings_in_the_source_limits(self):
        self.assertIs(is_valid("([" * 2_500 + "])" * 2_500), True)
        self.assertIs(is_valid("([" * 2_500 + ")]" * 2_500), False)
        self.assertIs(is_valid("{}" * 5_000), True)
        self.assertIs(is_valid("{}" * 4_999 + "{{"), False)

    def test_deep_nesting(self):
        n = 100_000
        self.assertIs(is_valid("(" * n + ")" * n), True)
        self.assertIs(is_valid("[" + "(" * n + ")" * n + "}"), False)
        self.assertIs(is_valid("(" * n + ")" * (n - 1)), False)
        self.assertIs(is_valid("(" * n + ")" * (n + 1)), False)

    def test_every_short_string(self):
        # Catalan(k) * 3^k strings with k pairs are valid: 1, 3, 18 and 135.
        for length, expected in [(0, 1), (1, 0), (2, 3), (3, 0), (4, 18), (5, 0), (6, 135)]:
            count = 0
            for chars in itertools.product(BRACKETS, repeat=length):
                text = "".join(chars)
                result = is_valid(text)
                if result != brute_valid(text):
                    self.fail(f"wrong answer for {text!r}")
                count += result
            self.assertEqual(count, expected)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        seen = {True: 0, False: 0}
        for _ in range(5000):
            text = random_text(rng, 12)
            expected = brute_valid(text)
            seen[expected] += 1
            self.assertIs(is_valid(text), expected, text)
        self.assertGreater(min(seen.values()), 500)


class TestVariants(unittest.TestCase):
    def test_round_only(self):
        for text, expected in [("", True), ("()", True), ("(())()", True), (")(", False),
                               ("(", False), (")", False), ("())(", False), ("(()", False),
                               ("[]", False), ("(a)", False)]:
            with self.subTest(text=text):
                self.assertIs(is_valid_round_only(text), expected)

    def test_round_only_every_short_string(self):
        for length in range(11):
            for chars in itertools.product("()", repeat=length):
                text = "".join(chars)
                self.assertIs(is_valid_round_only(text), brute_valid(text), text)

    def test_ignoring_text(self):
        for text, expected in [("", True), ("no brackets", True),
                               ("f(a[0]) { return; }", True), ("f(a[0)]", False),
                               ("a)", False), ("(a", False), ("x(y]z", False),
                               ("print(')')", False)]:  # a quoted bracket still counts
            with self.subTest(text=text):
                self.assertIs(is_valid_ignoring_text(text), expected)

    def test_ignoring_text_random(self):
        rng = random.Random(6)
        for _ in range(2000):
            core = random_text(rng, 8)
            noisy = "".join(ch + rng.choice(["", "a", " ", "<", "9;"]) for ch in core)
            self.assertIs(is_valid_ignoring_text(noisy), brute_valid(core), noisy)

    def test_custom_pairs(self):
        table = {"<": ">", "(": ")"}
        for text, expected in [("", True), ("<()>", True), ("<(>)", False), ("<", False),
                               (">", False), ("[]", False), ("<a>", False)]:
            with self.subTest(text=text):
                self.assertIs(is_valid_with_pairs(text, table), expected)
        self.assertIs(is_valid_with_pairs("", {}), True)
        self.assertIs(is_valid_with_pairs("()", {}), False)

    def test_custom_pairs_random(self):
        rng = random.Random(7)
        table = {"(": ")", "[": "]", "{": "}"}
        for _ in range(2000):
            text = random_text(rng, 8)
            self.assertIs(is_valid_with_pairs(text, table), brute_valid(text), text)

    def test_custom_pairs_with_deep_mixed_nesting(self):
        n = 50_000
        table = {"b": "d", "<": ">"}
        self.assertIs(is_valid_with_pairs("b<" * n + ">d" * n, table), True)
        self.assertIs(is_valid_with_pairs("b<" * n + "d>" + ">d" * (n - 1), table), False)
        self.assertIs(is_valid_with_pairs("b<" * n + ">d" * (n - 1) + ">>", table), False)

    def test_table_that_swaps_the_usual_roles(self):
        self.assertIs(is_valid_with_pairs("))((", {")": "("}), True)
        self.assertIs(is_valid_with_pairs("()", {")": "("}), False)

    def test_bad_tables_raise(self):
        for table in ({"|": "|"}, {"(": ")", "<": ")"}, {"(": ")", ")": "("},
                      {"": ")"}, {"(": ""}, {"<<": ">"}, {"<": ">>"}, {"(": None}):
            with self.subTest(table=table):
                with self.assertRaises(ValueError):
                    is_valid_with_pairs("", table)

    def test_bad_table_raises_for_every_text_length(self):
        for text in ("", "(", "()", "(()"):
            for table in ({"|": "|"}, {"(": ")", "<": ")"}, {"(": ""}, {"<<": ">"}):
                with self.subTest(text=text, table=table):
                    with self.assertRaises(ValueError):
                        is_valid_with_pairs(text, table)


class TestFollowUps(unittest.TestCase):
    def test_first_error_cases(self):
        for text, expected in [("", None), ("{[()]}", None),
                               (")(", (0, "unmatched_closer")),
                               ("())", (2, "unmatched_closer")),
                               ("([)]", (2, "wrong_type")),
                               ("((", (0, "unclosed_opener")),
                               ("()(", (2, "unclosed_opener")),
                               ("()([]{", (2, "unclosed_opener")),
                               ("(a]", (1, "not_a_bracket")),
                               ("(]a", (1, "wrong_type"))]:
            with self.subTest(text=text):
                self.assertEqual(first_error(text), expected)

    def test_first_error_random(self):
        rng = random.Random(8)
        kinds = set()
        for _ in range(3000):
            text = random_text(rng, 7)
            if rng.random() < 0.1:
                at = rng.randint(0, len(text))
                text = text[:at] + "x" + text[at:]
            expected = brute_first_error(text)
            kinds.add(expected and expected[1])
            self.assertEqual(first_error(text), expected, text)
        self.assertEqual(len(kinds), 5)  # None and all four kinds were seen

    def test_first_error_in_a_deep_string(self):
        n = 50_000
        self.assertIsNone(first_error("(" * n + ")" * n))
        self.assertEqual(first_error("[" + "(" * n + ")" * (n + 1)), (2 * n + 1, "wrong_type"))
        self.assertEqual(first_error("()" + "(" * n + ")" * (n - 1)), (2, "unclosed_opener"))
        self.assertEqual(first_error("(" * n + "\u0661"), (n, "not_a_bracket"))

    def test_stream_cases(self):
        for chunks, expected in [([], True), (["", ""], True), (["(", ")"], True),
                                 (["([", "", "])"], True), (["(["], False),
                                 (["()", ")"], False), (["(", "]"], False),
                                 (["(", "a", ")"], False)]:
            with self.subTest(chunks=chunks):
                self.assertIs(is_valid_stream(iter(chunks)), expected)

    def test_stream_stops_at_the_first_error(self):
        def chunks():
            yield "(]"
            raise AssertionError("the stream was read after the first error")

        self.assertIs(is_valid_stream(chunks()), False)

    def test_stream_random(self):
        rng = random.Random(9)
        for _ in range(2000):
            text = random_text(rng, 10)
            chunks = random_chunks(rng, text)
            self.assertIs(is_valid_stream(chunks), brute_valid(text), chunks)

    def test_constant_space_cases(self):
        for text, expected in CASES + [("(a)", False), ("a", False)]:
            with self.subTest(text=text):
                self.assertIs(is_valid_constant_space(text), expected)

    def test_constant_space_compares_the_partner_and_not_the_last_opener(self):
        self.assertIs(is_valid_constant_space("[" + "()" * 50 + "]"), True)
        self.assertIs(is_valid_constant_space("[" + "()" * 50 + ")"), False)
        self.assertIs(is_valid_constant_space("{" + "(" * 60 + ")" * 60 + "]"), False)

    def test_all_functions_agree_on_every_short_string(self):
        for length in range(6):
            for chars in itertools.product(BRACKETS, repeat=length):
                text = "".join(chars)
                answers = {is_valid(text), is_valid_constant_space(text), is_valid_stream(chars),
                           is_valid_ignoring_text("x".join(chars)), first_error(text) is None}
                if len(answers) != 1:
                    self.fail(f"the functions disagree on {text!r}")

    def test_constant_space_random(self):
        rng = random.Random(10)
        for _ in range(3000):
            text = random_text(rng, 12)
            self.assertIs(is_valid_constant_space(text), brute_valid(text), text)


if __name__ == "__main__":
    unittest.main()
