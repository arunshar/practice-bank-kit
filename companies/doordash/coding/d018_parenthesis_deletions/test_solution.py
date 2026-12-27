"""Tests for d018. Run with: practicebank test d018 --target solution"""

import itertools
import random
import unittest

from solution import (
    min_deletions,
    min_deletions_mixed,
    positions_to_delete,
    remove_positions,
)

PAIRS = {")": "(", "]": "[", "}": "{"}


def is_valid(text):
    """Check validity directly, for any of the three bracket kinds."""
    stack = []
    for char in text:
        if char in PAIRS:
            if not stack or stack.pop() != PAIRS[char]:
                return False
        else:
            stack.append(char)
    return not stack


def smallest_sets(text):
    """Return every smallest set of positions, by trying sizes 0, 1, 2, ..."""
    for size in range(len(text) + 1):
        found = [
            chosen
            for chosen in itertools.combinations(range(len(text)), size)
            if is_valid([c for i, c in enumerate(text) if i not in chosen])
        ]
        if found:
            return found
    raise AssertionError("deleting everything leaves a valid string")


def positions_by_two_scans(text):
    """Find the positions with one forward and one backward counter."""
    result = []
    waiting = 0
    for i, char in enumerate(text):
        if char == "(":
            waiting += 1
        elif waiting:
            waiting -= 1
        else:
            result.append(i)
    waiting = 0
    for i in range(len(text) - 1, -1, -1):
        if text[i] == ")":
            waiting += 1
        elif waiting:
            waiting -= 1
        else:
            result.append(i)
    return sorted(result)


def all_strings(alphabet, longest):
    for length in range(longest + 1):
        for chars in itertools.product(alphabet, repeat=length):
            yield "".join(chars)


class CountTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(min_deletions(")("), 2)
        self.assertEqual(min_deletions(")(()())("), 2)
        self.assertEqual(min_deletions(")()"), 1)

    def test_own_examples(self):
        self.assertEqual(min_deletions(""), 0)
        self.assertEqual(min_deletions("(())"), 0)
        self.assertEqual(min_deletions("((("), 3)

    def test_edges(self):
        cases = {"(": 1, ")": 1, "()": 0, "()()": 0, ")))": 3, "))((": 4, "())(()": 2}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(min_deletions(text), expected)

    def test_bad_characters(self):
        for text in ["(a)", " ", "()\n", "[]", "\uff08\uff09"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                min_deletions(text)

    def test_every_short_string(self):
        for text in all_strings("()", 8):
            self.assertEqual(min_deletions(text), len(smallest_sets(text)[0]), text)

    def test_large_inputs(self):
        n = 200_000
        self.assertEqual(min_deletions("(" * n + ")" * n), 0)
        self.assertEqual(min_deletions(")" * n + "(" * n), 2 * n)


class PositionTests(unittest.TestCase):
    def test_source_strings(self):
        # The source gives only the counts. The positions here are forced.
        self.assertEqual(positions_to_delete(")("), [0, 1])
        self.assertEqual(positions_to_delete(")()"), [0])

    def test_ends_go_when_middle_is_valid(self):
        self.assertEqual(positions_to_delete(")(()())("), [0, 7])

    def test_nothing_to_delete(self):
        for text in ["", "()", "(())()"]:
            self.assertEqual(positions_to_delete(text), [])

    def test_tie_rule_examples(self):
        self.assertEqual(positions_to_delete("())"), [2])
        self.assertEqual(positions_to_delete("(()"), [0])

    def test_bad_characters(self):
        for text in ["(a)", " ", "[]"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                positions_to_delete(text)

    def test_every_short_string(self):
        for text in all_strings("()", 8):
            result = positions_to_delete(text)
            choices = smallest_sets(text)
            self.assertIn(tuple(result), choices, text)
            opens = [tuple(i for i in s if text[i] == "(") for s in choices]
            closes = [tuple(i for i in s if text[i] == ")") for s in choices]
            # Every smallest set deletes the same number of each character.
            self.assertEqual(len({len(s) for s in opens}), 1, text)
            self.assertEqual(len({len(s) for s in closes}), 1, text)
            # Tie rule: the earliest opens and the latest closes.
            self.assertEqual(tuple(i for i in result if text[i] == "("), min(opens))
            self.assertEqual(tuple(i for i in result if text[i] == ")"), max(closes))

    def test_deep_nesting_with_stray_ends(self):
        n = 100_000
        text = ")" + "(" * n + ")" * n + "("
        self.assertEqual(positions_to_delete(text), [0, 2 * n + 1])

    def test_random_longer_strings(self):
        rng = random.Random(18)
        for _ in range(400):
            text = "".join(rng.choice("()") for _ in range(rng.randint(0, 200)))
            result = positions_to_delete(text)
            self.assertEqual(result, positions_by_two_scans(text))
            self.assertEqual(len(result), min_deletions(text))
            self.assertTrue(is_valid(remove_positions(text, result)))


class RemoveTests(unittest.TestCase):
    def test_removes_in_any_order(self):
        self.assertEqual(remove_positions(")(()())(", [7, 0]), "(()())")
        self.assertEqual(remove_positions("abc", []), "abc")
        self.assertEqual(remove_positions("abc", [2]), "ab")

    def test_bad_positions(self):
        for positions in [[-1], [3], [1, 1]]:
            with self.subTest(positions=positions), self.assertRaises(ValueError):
                remove_positions("abc", positions)
        with self.assertRaises(ValueError):
            remove_positions("", [0])


class MixedTests(unittest.TestCase):
    def test_examples(self):
        cases = {"([)]": 2, "(]": 2, "([}])": 1, "([)": 1, "([)])": 1, "": 0, "{[()]}()": 0, "}{": 2}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(min_deletions_mixed(text), expected)

    def test_same_start_needs_different_deletions(self):
        self.assertEqual(smallest_sets("([)"), [(1,)])
        self.assertEqual(smallest_sets("([)])"), [(2,)])

    def test_bad_characters(self):
        for text in ["<>", "(x)", " "]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                min_deletions_mixed(text)

    def test_longest_nested_and_all_openers(self):
        nested = "([{" * 20 + "}])" * 20
        self.assertEqual(min_deletions_mixed(nested), 0)
        self.assertEqual(min_deletions_mixed("(" + nested), 1)
        self.assertEqual(min_deletions_mixed("([{" * 20), 60)

    def test_crossing_and_same_kind_choices(self):
        # Keeping the outer pair costs 2, and dropping it costs more.
        self.assertEqual(min_deletions_mixed("(][)"), 2)
        # The opener must pair with the last closer, not with the first.
        self.assertEqual(min_deletions_mixed("([{)]})"), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(1818)
        for _ in range(300):
            text = "".join(rng.choice("()[]{}") for _ in range(rng.randint(0, 9)))
            self.assertEqual(min_deletions_mixed(text), len(smallest_sets(text)[0]), text)

    def test_agrees_with_one_kind(self):
        rng = random.Random(81)
        for _ in range(40):
            text = "".join(rng.choice("()") for _ in range(rng.randint(0, 40)))
            self.assertEqual(min_deletions_mixed(text), min_deletions(text), text)


if __name__ == "__main__":
    unittest.main()
