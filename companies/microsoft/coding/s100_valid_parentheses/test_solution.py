"""Tests for s100. They import only from the module solution."""

import itertools
import random
import unittest

from solution import (
    BracketStream,
    answer_line,
    first_problem_index,
    is_valid,
    is_valid_fixed_memory,
    is_valid_in_text,
    is_valid_round,
)

ALPHABET = "()[]{}"
PAIRS = ("()", "[]", "{}")

VALID = ["", "()", "[]", "{}", "()[]{}", "{[()]()}", "(((())))", "[({})]{}"]
INVALID = ["(", ")", "[", "]", "{", "}", "(]", "([)]", "((", "))", ")(",
           "(()", "())", "{[}", "()]", "([]", "(}", "[)", "{]"]


def reduce_pairs(s):
    """Delete adjacent matching pairs until none is left."""
    while True:
        before = s
        for pair in PAIRS:
            s = s.replace(pair, "")
        if s == before:
            return s


def brute_valid(s):
    return reduce_pairs(s) == ""


def brute_can_continue(s):
    return all(ch in "([{" for ch in reduce_pairs(s))


def brute_problem_index(s):
    for i in range(len(s)):
        if not brute_can_continue(s[: i + 1]):
            return i
    for i, ch in enumerate(s):
        if ch in "([{" and not any(
            ch + s[j] in PAIRS and brute_valid(s[i + 1 : j])
            for j in range(i + 1, len(s))
        ):
            return i
    return -1


def random_valid(rng, pairs):
    """Build a valid string by inserting pairs at random places."""
    s = ""
    for _ in range(pairs):
        cut = rng.randint(0, len(s))
        s = s[:cut] + rng.choice(PAIRS) + s[cut:]
    return s


def random_string(rng, max_len=14):
    """Return a mix of random, valid and nearly valid strings."""
    style = rng.randrange(3)
    if style == 0:
        return "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, max_len)))
    s = random_valid(rng, rng.randint(0, max_len // 2))
    if style == 2 and s:
        i = rng.randrange(len(s))
        s = s[:i] + rng.choice(ALPHABET + " ").strip() + s[i + 1 :]
    return s


class TestBase(unittest.TestCase):
    def test_first_example(self):
        self.assertIs(is_valid("()[]{}"), True)
        self.assertEqual(answer_line("()[]{}"), "true")

    def test_question_examples(self):
        for s, expected in [("{[()]()}", True), ("(]", False), ("([)]", False),
                            ("((", False), (")(", False), ("", True)]:
            with self.subTest(s=s):
                self.assertIs(is_valid(s), expected)

    def test_known_strings(self):
        for s in VALID:
            with self.subTest(s=s):
                self.assertIs(is_valid(s), True)
        for s in INVALID:
            with self.subTest(s=s):
                self.assertIs(is_valid(s), False)

    def test_all_short_strings(self):
        # A valid string of k pairs has Catalan(k) shapes and 3**k colorings.
        expected = {0: 1, 1: 0, 2: 3, 3: 0, 4: 18, 5: 0, 6: 135}
        for length, count in expected.items():
            found = 0
            for letters in itertools.product(ALPHABET, repeat=length):
                s = "".join(letters)
                result = is_valid(s)
                self.assertIs(result, brute_valid(s), s)
                found += result
            self.assertEqual(found, count)

    def test_random_against_brute_force(self):
        rng = random.Random(69)
        seen = set()
        for _ in range(4000):
            s = random_string(rng)
            seen.add(brute_valid(s))
            self.assertIs(is_valid(s), brute_valid(s), s)
        self.assertEqual(seen, {True, False})

    def test_deep_and_long_input(self):
        for half in (5000, 200000):
            self.assertIs(is_valid("(" * half + ")" * half), True)
            self.assertIs(is_valid("(" * half + ")" * (half - 1) + "]"), False)
            self.assertIs(is_valid("[]" * half), True)
            self.assertIs(is_valid("{" * half), False)

    def test_rejects_other_characters(self):
        for bad in ["a", " ", "(a)", "() ", "()\n", "<>", "\uff08\uff09", "]x", "(]x"]:
            for check in (is_valid, first_problem_index, is_valid_fixed_memory):
                with self.subTest(bad=bad, check=check.__name__):
                    with self.assertRaises(ValueError):
                        check(bad)

    def test_rejects_other_types(self):
        for bad in (None, 5, ["(", ")"], b"()"):
            for check in (is_valid, first_problem_index, is_valid_fixed_memory,
                          is_valid_in_text, is_valid_round, answer_line,
                          BracketStream().feed):
                with self.subTest(bad=bad, check=check.__name__):
                    with self.assertRaises(ValueError):
                        check(bad)

    def test_equal_counts_with_crossed_kinds_deep_inside(self):
        outer = 3000
        for middle, expected in (("[{}]", True), ("[{]}", False), ("}{", False)):
            s = "(" * outer + middle + ")" * outer
            self.assertIs(is_valid(s), expected)
            self.assertIs(first_problem_index(s) == -1, expected)

    def test_brackets_from_other_scripts(self):
        for bad in ("\uff3b\uff3d", "(\u0665)", "\u27e8\u27e9", "()\u200b"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                is_valid(bad)


class TestAnswerLine(unittest.TestCase):
    def test_line_endings(self):
        for line, expected in [("()\n", "true"), ("()\r\n", "true"), ("(]\n", "false"),
                               ("", "true"), ("\n", "true"), ("(", "false")]:
            with self.subTest(line=line):
                self.assertEqual(answer_line(line), expected)

    def test_removes_only_one_line_ending(self):
        for line in ("()\n\n", " ()\n", "() \n", "()\r"):
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    answer_line(line)


class TestFirstProblem(unittest.TestCase):
    def test_known(self):
        for s, expected in [("([)]", 2), ("()(()", 2), ("((", 0), ("([)", 2), (")", 0),
                            ("())", 2), ("(()", 0), ("()[", 2), ("", -1), ("()[]{}", -1),
                            ("([]", 0), ("[({", 0), ("()]", 2)]:
            with self.subTest(s=s):
                self.assertEqual(first_problem_index(s), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(70)
        for _ in range(2500):
            s = random_string(rng, 12)
            self.assertEqual(first_problem_index(s), brute_problem_index(s), s)

    def test_bad_closer_after_an_older_unclosed_opener(self):
        for s, expected in (("(()[)", 4), ("((]", 2), ("()((", 2), ("[](()", 2)):
            with self.subTest(s=s):
                self.assertEqual(first_problem_index(s), expected)


class TestText(unittest.TestCase):
    def test_known(self):
        for text, expected in [("f(a[0], {1: 2})", True), ("f(a[0)]", False), ("", True),
                               ("no brackets\n", True), ("a) b(", False),
                               ("x = '('", False), ("\uff08", True)]:
            with self.subTest(text=text):
                self.assertIs(is_valid_in_text(text), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(71)
        for _ in range(1500):
            s = random_string(rng)
            text = "".join(rng.choice(["", "a", " 1", "\n", "<"]) + ch for ch in s) + "z"
            self.assertIs(is_valid_in_text(text), brute_valid(s), text)


class TestRound(unittest.TestCase):
    def test_all_short_strings(self):
        for length in range(11):
            for letters in itertools.product("()", repeat=length):
                s = "".join(letters)
                self.assertIs(is_valid_round(s), brute_valid(s), s)

    def test_rejects_other_brackets(self):
        for bad in ("[]", "(]", ")[", "( )"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    is_valid_round(bad)


class TestFixedMemory(unittest.TestCase):
    def test_all_short_strings(self):
        for length in range(6):
            for letters in itertools.product(ALPHABET, repeat=length):
                s = "".join(letters)
                self.assertIs(is_valid_fixed_memory(s), brute_valid(s), s)

    def test_random_against_brute_force(self):
        rng = random.Random(72)
        for _ in range(3000):
            s = random_string(rng, 20)
            self.assertIs(is_valid_fixed_memory(s), brute_valid(s), s)


class TestStream(unittest.TestCase):
    def test_pair_split_across_chunks(self):
        stream = BracketStream()
        self.assertIs(stream.is_complete(), True)
        self.assertIs(stream.feed("(["), True)
        self.assertIs(stream.is_complete(), False)
        self.assertIs(stream.feed(""), True)
        self.assertIs(stream.feed("])"), True)
        self.assertIs(stream.is_complete(), True)

    def test_broken_text_stays_broken(self):
        stream = BracketStream()
        self.assertIs(stream.feed("(]"), False)
        self.assertIs(stream.is_complete(), False)
        for chunk in ("", ")", "()"):
            self.assertIs(stream.feed(chunk), False)
            self.assertIs(stream.is_complete(), False)

    def test_bad_chunk_changes_nothing(self):
        stream = BracketStream()
        stream.feed("(")
        with self.assertRaises(ValueError):
            stream.feed("[x")
        self.assertIs(stream.feed(")"), True)
        self.assertIs(stream.is_complete(), True)

    def test_random_against_brute_force(self):
        rng = random.Random(73)
        for _ in range(1500):
            s = random_string(rng)
            stream, done = BracketStream(), 0
            while done < len(s):
                step = rng.randint(0, 4)
                can_continue = stream.feed(s[done : done + step])
                done = min(len(s), done + step)
                self.assertIs(can_continue, brute_can_continue(s[:done]), s)
                self.assertIs(stream.is_complete(), brute_valid(s[:done]), s)


class TestDeepAdversarial(unittest.TestCase):
    def test_outermost_pair_is_wrong(self):
        depth = 100000
        s = "[" + "(" * depth + ")" * depth + "}"
        self.assertIs(is_valid(s), False)
        self.assertEqual(first_problem_index(s), 2 * depth + 1)
        self.assertEqual(first_problem_index(s[:-1]), 0)

    def test_stream_one_character_at_a_time(self):
        depth = 20000
        stream = BracketStream()
        for ch in "{" * depth + "}" * depth:
            self.assertIs(stream.feed(ch), True)
        self.assertIs(stream.is_complete(), True)
        self.assertIs(stream.feed("}"), False)
        self.assertIs(stream.is_complete(), False)

    def test_fixed_memory_checks_siblings_and_the_outer_pair(self):
        for s, expected in (("(" + "[]{}" * 40 + ")", True), ("(" + "[]{}" * 40 + "]", False),
                            ("{" * 60 + "}" * 59 + ")", False)):
            self.assertIs(is_valid_fixed_memory(s), expected)


if __name__ == "__main__":
    unittest.main()
