import random
import time
import unittest
from collections import Counter
from itertools import permutations

from solution import (
    NO_ARRANGEMENT,
    can_rearrange,
    min_insertions,
    rearrange,
    rearrange_left_to_right,
    rearrange_smallest,
    rearrange_with_gap,
)


def gap_ok(text, gap, ignore_case=False):
    """Check every pair of positions that is closer than gap."""
    s = [c.casefold() for c in text] if ignore_case else list(text)
    return all(
        s[i] != s[j]
        for i in range(len(s))
        for j in range(i + 1, min(len(s), i + gap))
    )


def brute_all(text, gap=2, ignore_case=False):
    """Every valid arrangement, in sorted order."""
    orders = {"".join(p) for p in permutations(text)}
    return sorted(o for o in orders if gap_ok(o, gap, ignore_case))


class Base(unittest.TestCase):
    def check(self, source, result, possible, gap=2, ignore_case=False):
        if possible:
            self.assertEqual(Counter(result), Counter(source))
            self.assertTrue(gap_ok(result, gap, ignore_case), (source, result))
        else:
            self.assertEqual(result, NO_ARRANGEMENT, source)


class TestRearrange(Base):
    METHODS = (rearrange, rearrange_left_to_right, rearrange_smallest)

    def test_examples(self):
        cases = [("aabbcc", True), ("aaabb", True), ("aaab", False),
                 ("z", True), ("aA", True)]
        for text, possible in cases:
            self.assertEqual(can_rearrange(text), possible)
            for method in self.METHODS:
                with self.subTest(text=text, method=method.__name__):
                    self.check(text, method(text), possible)

    def test_failure_marker_is_empty_string(self):
        self.assertEqual(NO_ARRANGEMENT, "")

    def test_empty_input_is_possible(self):
        self.assertTrue(can_rearrange(""))
        for method in self.METHODS:
            self.assertEqual(method(""), "")

    def test_exact_limit_for_odd_and_even_lengths(self):
        for text, possible in [("aa", False), ("ab", True), ("aab", True),
                               ("aabb", True), ("aaabc", True),
                               ("aaabbc", True), ("aaaabc", False),
                               ("bcaaa", True), ("bbbaaa", True)]:
            self.assertEqual(can_rearrange(text), possible, text)
            for method in self.METHODS:
                self.check(text, method(text), possible)

    def test_any_characters(self):
        for text in ["  !!11", "\u00e9\u00e9\u4e2d\u4e2d", "\n\n\t",
                     "\U0001f600\U0001f600x"]:
            for method in self.METHODS:
                self.check(text, method(text), True)

    def test_not_a_string(self):
        for bad in (None, 12, ["a", "b"], b"ab"):
            for function in self.METHODS + (can_rearrange, min_insertions):
                with self.assertRaises(TypeError):
                    function(bad)
            with self.assertRaises(TypeError):
                rearrange_with_gap(bad, 2)

    def test_random_against_brute_force(self):
        rng = random.Random(63)
        for _ in range(500):
            text = "".join(rng.choice("abcA"[:rng.randint(1, 4)])
                           for _ in range(rng.randint(0, 7)))
            valid = brute_all(text)
            self.assertEqual(can_rearrange(text), bool(valid), text)
            self.check(text, rearrange(text), bool(valid))
            self.check(text, rearrange_left_to_right(text), bool(valid))
            self.assertEqual(rearrange_smallest(text),
                             valid[0] if valid else NO_ARRANGEMENT, text)

    def test_large_inputs(self):
        start = time.perf_counter()
        for text in ["a" * 50_000 + "b" * 49_999,
                     "a" * 40_000 + "bcdef" * 12_000,
                     "".join(chr(0x4E00 + i % 5000) for i in range(100_000))]:
            self.check(text, rearrange(text), True)
            self.check(text, rearrange_left_to_right(text), True)
            self.check(text, rearrange_with_gap(text, 2), True)
        self.assertEqual(rearrange("a" * 50_001 + "b" * 49_999), "")
        self.assertLess(time.perf_counter() - start, 6)


class TestIgnoreCase(Base):
    def test_examples(self):
        self.assertFalse(can_rearrange("aA", ignore_case=True))
        self.assertEqual(rearrange("aA", ignore_case=True), NO_ARRANGEMENT)
        self.check("aAb", rearrange("aAb", ignore_case=True), True,
                   ignore_case=True)

    def test_random_against_brute_force(self):
        rng = random.Random(64)
        for _ in range(300):
            text = "".join(rng.choice("aAbBc") for _ in range(rng.randint(0, 6)))
            possible = bool(brute_all(text, ignore_case=True))
            self.assertEqual(can_rearrange(text, ignore_case=True), possible)
            self.check(text, rearrange(text, ignore_case=True), possible,
                       ignore_case=True)


class TestGap(Base):
    def test_examples(self):
        self.check("aabbcc", rearrange_with_gap("aabbcc", 3), True, gap=3)
        self.assertEqual(rearrange_with_gap("aabb", 3), NO_ARRANGEMENT)

    def test_edges(self):
        self.assertEqual(rearrange_with_gap("", 3), "")
        self.assertEqual(rearrange_with_gap("aaa", 1), "aaa")
        self.check("abc", rearrange_with_gap("abc", 100), True, gap=100)
        self.assertEqual(rearrange_with_gap("aab", 3), NO_ARRANGEMENT)
        self.check("aabc", rearrange_with_gap("aabc", 3), True, gap=3)

    def test_bad_gap(self):
        for bad in (0, -1, 1.5, "2", None, True):
            with self.assertRaises(ValueError):
                rearrange_with_gap("ab", bad)

    def test_random_against_brute_force(self):
        rng = random.Random(65)
        for _ in range(500):
            text = "".join(rng.choice("abcd"[:rng.randint(1, 4)])
                           for _ in range(rng.randint(0, 7)))
            gap = rng.randint(1, 5)
            self.check(text, rearrange_with_gap(text, gap),
                       bool(brute_all(text, gap)), gap=gap)

    def test_tight_longer_inputs(self):
        # Build a string that is valid by construction, then shuffle it.
        rng = random.Random(66)
        for _ in range(500):
            gap = rng.randint(2, 5)
            letters = "abcdefgh"[:rng.randint(gap, gap + 2)]
            built = []
            for _ in range(rng.randint(1, 40)):
                recent = built[-(gap - 1):]
                built.append(rng.choice([c for c in letters if c not in recent]))
            rng.shuffle(built)
            text = "".join(built)
            self.check(text, rearrange_with_gap(text, gap), True, gap=gap)


class TestSmallest(unittest.TestCase):
    def test_known_answers(self):
        for text, expected in [("aabbcc", "abacbc"), ("abbb", ""),
                               ("abb", "bab"), ("aB", "Ba"),
                               ("cbacb", "abcbc"), ("aaabb", "ababa")]:
            self.assertEqual(rearrange_smallest(text), expected)


    def test_many_distinct_characters(self):
        # Scanning the whole alphabet at every step needs minutes here.
        text = "".join(chr(0x10000 + i) for i in range(100_000))
        start = time.perf_counter()
        self.assertEqual(rearrange_smallest(text[::-1]), text)
        self.assertLess(time.perf_counter() - start, 6)

    def test_forced_character_late_in_the_string(self):
        # 'c' becomes forced only after some smaller characters are used.
        self.assertEqual(rearrange_smallest("aabccc"), "acacbc")
        self.assertEqual(rearrange_smallest("aabbcccc"), brute_all("aabbcccc")[0])

    def test_longer_random_against_simple_scan(self):
        def scan(text):
            left, out = Counter(text), ""
            for remaining in range(len(text), 0, -1):
                forced = [c for c in left if 2 * left[c] > remaining]
                free = [c for c in left if left[c] and c != out[-1:]]
                out += forced[0] if forced else min(free)
                left[out[-1]] -= 1
            return out

        rng = random.Random(68)
        for _ in range(400):
            letters = rng.choice(["abc", "aaab", "ccccab", "abcdefgh", "hhhhabcd"])
            text = "".join(rng.choices(letters, k=rng.randint(0, 40)))
            expected = scan(text) if can_rearrange(text) else NO_ARRANGEMENT
            self.assertEqual(rearrange_smallest(text), expected, text)


class TestMinInsertions(unittest.TestCase):
    def test_known_answers(self):
        for text, expected in [("", 0), ("a", 0), ("aa", 1), ("aaab", 1),
                               ("aaa", 2), ("aaabb", 0), ("aaaa", 3)]:
            self.assertEqual(min_insertions(text), expected, text)

    def test_random_result_is_enough_and_least(self):
        rng = random.Random(67)
        for _ in range(200):
            text = "".join(rng.choice("aaab") for _ in range(rng.randint(0, 5)))
            fewest = min_insertions(text)
            # New distinct characters separate at least as well as any others.
            extra = "123456"
            self.assertTrue(gap_ok(rearrange(text + extra[:fewest]), 2))
            self.assertTrue(can_rearrange(text + extra[:fewest]))
            if fewest:
                self.assertFalse(can_rearrange(text + extra[:fewest - 1]))


if __name__ == "__main__":
    unittest.main()
