import random
import unittest
from itertools import combinations

from solution import (
    RepeatedSource,
    can_form,
    shortest_pieces,
    shortest_way,
    shortest_way_small,
)


def all_subsequences(source):
    """Every non-empty subsequence of a short source."""
    return {
        "".join(chosen)
        for size in range(1, len(source) + 1)
        for chosen in combinations(source, size)
    }


def brute_force(source, target):
    """Fewest pieces by trying every last piece for every prefix of target."""
    pieces = all_subsequences(source)
    best = [0] + [None] * len(target)
    for end in range(1, len(target) + 1):
        options = [
            best[start] + 1
            for start in range(end)
            if best[start] is not None and target[start:end] in pieces
        ]
        best[end] = min(options) if options else None
    return -1 if best[-1] is None else best[-1]


def all_shortest_splits(source, target):
    """Every split of target that uses the fewest pieces."""
    pieces = all_subsequences(source)
    splits = [[[]]]
    for end in range(1, len(target) + 1):
        splits.append([
            split + [target[start:end]]
            for start in range(end)
            if target[start:end] in pieces
            for split in splits[start]
        ])
    fewest = min((len(split) for split in splits[-1]), default=None)
    return [split for split in splits[-1] if len(split) == fewest]


CASES = [
    # source, target, answer
    ("abc", "abcbc", 2),  # From the source.
    ("abc", "acdbc", -1),  # From the source.
    ("xyz", "xzyxz", 3),
    ("abc", "abc", 1),
    ("abc", "b", 1),
    ("abc", "cba", 3),
    ("a", "aaaa", 4),
    ("aa", "aaaa", 2),
    ("aa", "aaaaa", 3),
    ("aba", "abab", 2),
    ("abc", "abcd", -1),
    ("abc", "dabc", -1),
    ("a", "b", -1),
]


class CountTests(unittest.TestCase):
    def test_known_cases(self):
        for source, target, answer in CASES:
            with self.subTest(source=source, target=target):
                self.assertEqual(shortest_way(source, target), answer)
                self.assertEqual(shortest_way_small(source, target), answer)
                self.assertEqual(can_form(source, target), answer != -1)

    def test_empty_strings(self):
        for count in (shortest_way, shortest_way_small):
            self.assertEqual(count("abc", ""), 0)
            self.assertEqual(count("", ""), 0)
            self.assertEqual(count("", "a"), -1)
        self.assertTrue(can_form("abc", ""))
        self.assertTrue(can_form("", ""))
        self.assertFalse(can_form("", "a"))

    def test_any_character_and_case_matters(self):
        for count in (shortest_way, shortest_way_small):
            self.assertEqual(count("A-é1", "é1A"), 2)
            self.assertEqual(count("abc", "A"), -1)
        self.assertTrue(can_form("A-é1", "é1A"))
        self.assertFalse(can_form("abc", "A"))

    def test_random_against_brute_force(self):
        rng = random.Random(1055)
        seen = set()
        for _ in range(2000):
            source = "".join(rng.choices("abc", k=rng.randint(1, 6)))
            target = "".join(rng.choices("abc", k=rng.randint(1, 9)))
            answer = brute_force(source, target)
            seen.add(answer)
            with self.subTest(source=source, target=target):
                self.assertEqual(shortest_way(source, target), answer)
                self.assertEqual(shortest_way_small(source, target), answer)
                self.assertEqual(can_form(source, target), answer != -1)
        self.assertIn(-1, seen)
        self.assertGreater(len(seen), 4)

    def test_long_inputs(self):
        size = 100_000
        # Every piece holds one letter, and that letter ends the source.
        self.assertEqual(
            shortest_way("a" * (size - 1) + "b", "b" * size), size
        )
        self.assertEqual(shortest_way("a" * size, "a" * size), 1)
        self.assertEqual(shortest_way("a" * size, "a" * (size - 1) + "b"), -1)

    def test_small_version_at_its_limit(self):
        self.assertEqual(
            shortest_way_small("a" * 999 + "b", "b" * 1000), 1000
        )


class PiecesTests(unittest.TestCase):
    def test_known_pieces(self):
        self.assertEqual(shortest_pieces("abc", "abcbc"), ["abc", "bc"])
        self.assertEqual(shortest_pieces("xyz", "xzyxz"), ["xz", "y", "xz"])
        self.assertIsNone(shortest_pieces("abc", "acdbc"))
        self.assertIsNone(shortest_pieces("", "a"))
        self.assertEqual(shortest_pieces("abc", ""), [])

    def test_tie_takes_longest_first_piece(self):
        # "ab" + "ab" also uses two pieces.
        self.assertEqual(shortest_pieces("aba", "abab"), ["aba", "b"])

    def test_random_against_every_split(self):
        rng = random.Random(9)
        for _ in range(500):
            source = "".join(rng.choices("abc", k=rng.randint(1, 5)))
            target = "".join(rng.choices("abc", k=rng.randint(1, 7)))
            splits = all_shortest_splits(source, target)
            expected = (
                max(splits, key=lambda split: [len(p) for p in split])
                if splits else None
            )
            with self.subTest(source=source, target=target):
                self.assertEqual(shortest_pieces(source, target), expected)


class RepeatedSourceTests(unittest.TestCase):
    def test_calls_do_not_affect_each_other(self):
        index = RepeatedSource("abc")
        targets = ["abcbc", "acdbc", "", "cba", "abcbc", "c", "a"]
        self.assertEqual(
            [index.fewest(target) for target in targets],
            [2, -1, 0, 3, 2, 1, 1],
        )

    def test_random_many_targets(self):
        rng = random.Random(77)
        for _ in range(50):
            source = "".join(rng.choices("abcd", k=rng.randint(1, 6)))
            index = RepeatedSource(source)
            for _ in range(10):
                target = "".join(rng.choices("abcd", k=rng.randint(0, 7)))
                with self.subTest(source=source, target=target):
                    self.assertEqual(
                        index.fewest(target), brute_force(source, target)
                    )


class AdversarialTests(unittest.TestCase):
    def test_letter_at_the_last_used_index_is_not_reused(self):
        for count in (shortest_way, shortest_way_small):
            self.assertEqual(count("a", "aa"), 2)
            self.assertEqual(count("ba", "aa"), 2)
            self.assertEqual(count("aab", "aaa"), 2)
            self.assertEqual(count("ab", "abab"), 2)

    def test_missing_letter_after_many_pieces(self):
        for count in (shortest_way, shortest_way_small):
            self.assertEqual(count("ab", "ba" * 50 + "c"), -1)
        self.assertIsNone(shortest_pieces("ab", "ba" * 50 + "c"))

    def test_similar_characters_are_different(self):
        # A composed letter, a letter with a combining mark, and other digits.
        for count in (shortest_way, shortest_way_small):
            self.assertEqual(count("e\u0301", "\u00e9"), -1)
            self.assertEqual(count("1", "\u0661"), -1)
            self.assertEqual(count("\U0001d7ce\0", "\0\U0001d7ce"), 2)

    def test_reversed_and_repeated_source(self):
        letters = "abcdefghijklmnopqrstuvwxyz"
        for count in (shortest_way, shortest_way_small):
            self.assertEqual(count(letters, letters[::-1]), 26)
            self.assertEqual(count(letters, letters * 30), 30)
        self.assertEqual(shortest_pieces(letters, letters * 3), [letters] * 3)

    def test_many_pieces_need_no_recursion(self):
        size = 50_000
        self.assertEqual(shortest_pieces("ab", "ba" * size),
                         ["b"] + ["ab"] * (size - 1) + ["a"])


if __name__ == "__main__":
    unittest.main()
