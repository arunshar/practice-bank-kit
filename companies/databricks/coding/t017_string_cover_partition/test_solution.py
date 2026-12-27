import random
import unittest

from solution import (
    SourceIndex,
    counts_after_each_target_deletion,
    fewest_ranges,
    fewest_ranges_small,
    fewest_ranges_with_literals,
    ranges_after_source_deletion,
    ranges_after_target_deletion,
)


def spell(source, pieces):
    """Join the pieces. Check that each range is a real, non-empty range."""
    parts = []
    for piece in pieces:
        if isinstance(piece, str):
            parts.append(piece)
            continue
        start, end = piece
        if not 0 <= start <= end < len(source):
            raise AssertionError(f"bad range {piece} for {source!r}")
        parts.append(source[start:end + 1])
    return "".join(parts)


def all_splits(text):
    """Every way to cut text into non-empty pieces."""
    if not text:
        return [[]]
    return [
        [text[:end]] + rest
        for end in range(1, len(text) + 1)
        for rest in all_splits(text[end:])
    ]


def brute_force(source, target, literals=False):
    """Try every split, then apply both tie rules. Return None if none works."""
    substrings = {
        source[start:end]
        for start in range(len(source))
        for end in range(start + 1, len(source) + 1)
    }

    def allowed(piece):
        if piece in substrings:
            return True
        return literals and len(piece) == 1 and piece not in source

    valid = [s for s in all_splits(target) if all(map(allowed, s))]
    if not valid:
        return None
    best = min(valid, key=lambda s: (len(s), [-len(p) for p in s]))
    return [
        (source.index(p), source.index(p) + len(p) - 1) if p in source else p
        for p in best
    ]


def random_text(rng, letters, low, high):
    return "".join(rng.choices(letters, k=rng.randint(low, high)))


BOTH = (fewest_ranges, fewest_ranges_small)

CASES = [
    # source, target, ranges
    ("sabcd", "abcdbcd", [(1, 4), (2, 4)]),  # Strings from the source.
    ("abcdbcd", "sabcd", None),  # The page's own order of the strings.
    ("abc", "abc", [(0, 2)]),
    ("abc", "b", [(1, 1)]),
    ("abc", "cba", [(2, 2), (1, 1), (0, 0)]),
    ("abc", "ac", [(0, 0), (2, 2)]),
    ("a", "aaa", [(0, 0), (0, 0), (0, 0)]),
    ("aa", "aaaaa", [(0, 1), (0, 1), (0, 0)]),
    ("abcab", "ab", [(0, 1)]),
    ("xbcabc", "bc", [(1, 2)]),
    ("abc", "abcx", None),
    ("abc", "abxc", None),
]


class FewestRangesTests(unittest.TestCase):
    def test_known_cases(self):
        for source, target, expected in CASES:
            for solve in BOTH:
                with self.subTest(solve=solve.__name__, source=source,
                                  target=target):
                    self.assertEqual(solve(source, target), expected)

    def test_reported_output_is_valid_but_not_shortest(self):
        reported = [(1, 3), (4, 4), (2, 4)]
        self.assertEqual(spell("sabcd", reported), "abcdbcd")
        for solve in BOTH:
            shortest = solve("sabcd", "abcdbcd")
            self.assertEqual(spell("sabcd", shortest), "abcdbcd")
            self.assertEqual(len(shortest), 2)

    def test_empty_strings(self):
        for solve in BOTH:
            self.assertEqual(solve("abc", ""), [])
            self.assertEqual(solve("", ""), [])
            self.assertIsNone(solve("", "a"))

    def test_tie_takes_longest_first_piece(self):
        # "ab" + "cd" and "a" + "bcd" also use two pieces.
        for solve in BOTH:
            self.assertEqual(solve("abc_bcd", "abcd"), [(0, 2), (6, 6)])

    def test_piece_may_not_wrap_around_the_source(self):
        for solve in BOTH:
            self.assertEqual(solve("abc", "ca"), [(2, 2), (0, 0)])

    def test_any_character_and_case_matters(self):
        for solve in BOTH:
            self.assertEqual(solve("A-\u00e91", "\u00e91A"), [(2, 3), (0, 0)])
            self.assertIsNone(solve("abc", "A"))
            self.assertIsNone(solve("1", "\u0661"))

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        sizes = set()
        for _ in range(1200):
            source = random_text(rng, "abc", 0, 8)
            target = random_text(rng, "abc", 0, 8)
            expected = brute_force(source, target)
            sizes.add(None if expected is None else len(expected))
            for solve in BOTH:
                with self.subTest(solve=solve.__name__, source=source,
                                  target=target):
                    self.assertEqual(solve(source, target), expected)
        self.assertIn(None, sizes)
        self.assertGreater(len(sizes), 5)

    def test_longer_random_strings_agree(self):
        rng = random.Random(18)
        for _ in range(60):
            source = random_text(rng, "ab", 20, 60)
            target = random_text(rng, "ab", 50, 120)
            with self.subTest(source=source, target=target):
                self.assertEqual(fewest_ranges(source, target),
                                 fewest_ranges_small(source, target))

    def test_long_inputs(self):
        size = 100_000
        self.assertEqual(fewest_ranges("a" * size, "a" * size),
                         [(0, size - 1)])
        # Every piece is one letter, and it sits at the end of source.
        self.assertEqual(fewest_ranges("a" * (size - 1) + "b", "b" * size),
                         [(size - 1, size - 1)] * size)
        self.assertIsNone(fewest_ranges("a" * size, "a" * (size - 1) + "b"))


class LeftmostTests(unittest.TestCase):
    def check(self, source, target):
        for solve in BOTH:
            start = 0
            for first, last in solve(source, target):
                piece = source[first:last + 1]
                self.assertEqual(target[start:start + len(piece)], piece)
                self.assertEqual(first, source.find(piece))
                start += len(piece)
                # The tie rule asks for the longest possible piece.
                if start < len(target):
                    self.assertNotIn(piece + target[start], source)
            self.assertEqual(start, len(target))

    def test_highly_repetitive_sources(self):
        # These sources force many state splits in the index.
        older, newer = "a", "ab"
        while len(newer) < 140:
            older, newer = newer, newer + older
        rng = random.Random(22)
        for source in (newer, "a" * 60 + "b" + "a" * 60, "ab" * 60, "aab" * 40):
            for _ in range(8):
                self.check(source, random_text(rng, "ab", 1, 80))
            self.check(source, source[::-1])

    def test_many_different_and_non_bmp_characters(self):
        letters = "".join(chr(0x1F300 + i) for i in range(150))
        self.assertEqual(fewest_ranges(letters, letters[70:] + letters[:70]),
                         [(70, 149), (0, 69)])
        # An accent written as its own character is a separate character.
        self.assertEqual(fewest_ranges("e\u0301x", "xe"), [(2, 2), (0, 0)])
        self.assertIsNone(fewest_ranges("e\u0301", "\u00e9"))


class LiteralTests(unittest.TestCase):
    def test_known_cases(self):
        cases = [
            ("abcdbcd", "sabcd", ["s", (0, 3)]),  # The page's own order.
            ("abc", "xyab", ["x", "y", (0, 1)]),
            ("abc", "abxbc", [(0, 1), "x", (1, 2)]),
            ("abc", "abx", [(0, 1), "x"]),
            ("", "hi", ["h", "i"]),
            ("abc", "", []),
        ]
        for source, target, expected in cases:
            with self.subTest(source=source, target=target):
                self.assertEqual(
                    fewest_ranges_with_literals(source, target), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(500):
            source = random_text(rng, "ab", 0, 6)
            target = random_text(rng, "abx", 0, 8)
            with self.subTest(source=source, target=target):
                self.assertEqual(
                    fewest_ranges_with_literals(source, target),
                    brute_force(source, target, literals=True))


class DeletionTests(unittest.TestCase):
    def test_target_start_middle_end(self):
        # "abcdbcd" loses one character, and source stays "sabcd".
        cases = [
            (0, [(2, 4), (2, 4)]),  # "bcdbcd"
            (3, [(1, 3), (2, 4)]),  # "abcbcd"
            (4, [(1, 4), (3, 4)]),  # "abcdcd"
            (6, [(1, 4), (2, 3)]),  # "abcdbc"
        ]
        for position, expected in cases:
            with self.subTest(position=position):
                self.assertEqual(
                    ranges_after_target_deletion("sabcd", "abcdbcd", position),
                    expected)

    def test_target_deletion_can_lower_raise_or_rescue(self):
        self.assertEqual(ranges_after_target_deletion("abc", "abxc", 2),
                         [(0, 2)])
        self.assertEqual(ranges_after_target_deletion("ab", "aba", 1),
                         [(0, 0), (0, 0)])
        self.assertEqual(ranges_after_target_deletion("abc", "abc", 1),
                         [(0, 0), (2, 2)])
        self.assertIsNone(ranges_after_target_deletion("abc", "axbx", 1))

    def test_source_start_middle_end(self):
        cases = [
            (0, [(0, 3), (1, 3)]),  # "abcd"
            (2, None),  # "sacd" has no b.
            (4, None),  # "sabc" has no d.
        ]
        for position, expected in cases:
            with self.subTest(position=position):
                self.assertEqual(
                    ranges_after_source_deletion("sabcd", "abcdbcd", position),
                    expected)

    def test_source_deletion_can_lower_or_raise(self):
        # Without the x, one piece is enough. Without the first b, it takes three.
        self.assertEqual(ranges_after_source_deletion("abxc", "abc", 2),
                         [(0, 2)])
        self.assertEqual(ranges_after_source_deletion("abcb", "abc", 1),
                         [(0, 0), (2, 2), (1, 1)])

    def test_last_character(self):
        self.assertEqual(ranges_after_target_deletion("a", "a", 0), [])
        self.assertIsNone(ranges_after_source_deletion("a", "a", 0))

    def test_bad_positions(self):
        for change in (ranges_after_target_deletion,
                       ranges_after_source_deletion):
            for position in (-1, 3, 10):
                with self.subTest(change=change.__name__, position=position):
                    with self.assertRaises(ValueError):
                        change("abc", "abc", position)
            with self.assertRaises(ValueError):
                change("", "", 0)

    def test_every_target_deletion(self):
        count = counts_after_each_target_deletion
        self.assertEqual(count("sabcd", "abcdbcd"), [2, 3, 3, 2, 2, 3, 2])
        self.assertEqual(count("abc", "abxc"), [None, None, 1, None])
        self.assertEqual(count("abc", "xx"), [None, None])
        self.assertEqual(count("abc", "a"), [0])
        self.assertEqual(count("", "a"), [0])
        self.assertEqual(count("abc", ""), [])

    def test_every_target_deletion_random(self):
        rng = random.Random(20)
        for _ in range(1500):
            source = random_text(rng, "abc", 0, 9)
            target = random_text(rng, "abc", 0, 14)
            expected = []
            for i in range(len(target)):
                ranges = fewest_ranges_small(
                    source, target[:i] + target[i + 1:])
                expected.append(None if ranges is None else len(ranges))
            with self.subTest(source=source, target=target):
                self.assertEqual(
                    counts_after_each_target_deletion(source, target), expected)


class SourceIndexTests(unittest.TestCase):
    def test_calls_do_not_affect_each_other(self):
        index = SourceIndex("sabcd")
        first = index.ranges("abcdbcd")
        self.assertIsNone(index.ranges("xyz"))
        self.assertEqual(index.ranges(""), [])
        self.assertEqual(index.ranges("abcdbcd"), first)
        self.assertEqual(first, [(1, 4), (2, 4)])

    def test_contains_every_short_string(self):
        rng = random.Random(21)
        for _ in range(100):
            source = random_text(rng, "ab", 0, 10)
            index = SourceIndex(source)
            for _ in range(20):
                text = random_text(rng, "abc", 0, 5)
                with self.subTest(source=source, text=text):
                    self.assertEqual(index.contains(text), text in source)


if __name__ == "__main__":
    unittest.main()
