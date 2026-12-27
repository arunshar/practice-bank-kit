import itertools
import random
import time
import tracemalloc
import unittest
from unittest import mock

from solution import (
    AnagramStream,
    MultiAnagramStream,
    find_anagrams,
    find_disjoint_anagrams,
    find_near_anagrams,
    find_phrase_anagrams,
)


def brute_starts(target, text):
    size, want = len(target), sorted(target)
    return [i for i in range(len(text) - size + 1) if sorted(text[i:i + size]) == want]


def brute_disjoint(target, text):
    result, free = [], 0
    for start in brute_starts(target, text):
        if start >= free:
            result.append(start)
            free = start + len(target)
    return result


def brute_changes(target, run):
    """Fewest replacements, found by crossing out equal characters."""
    left = list(target)
    for char in run:
        if char in left:
            left.remove(char)
    return len(left)


def brute_near(target, text, limit):
    size = len(target)
    return [i for i in range(len(text) - size + 1)
            if brute_changes(target, text[i:i + size]) <= limit]


def brute_phrase(target, text):
    want = sorted(c.casefold() for c in target if c.isalpha())
    kept = [(i, c.casefold()) for i, c in enumerate(text) if c.isalpha()]
    result = []
    for i in range(len(kept) - len(want) + 1):
        part = kept[i:i + len(want)]
        if sorted(c for _, c in part) == want:
            result.append((part[0][0], part[-1][0]))
    return result


def brute_many(targets, text):
    unique = sorted(dict.fromkeys(targets), key=len)  # stable sort
    result = []
    for end in range(1, len(text) + 1):
        row = []
        for target in unique:
            start = end - len(target)
            if start >= 0 and sorted(text[start:end]) == sorted(target):
                row.append((start, target))
        result.append(row)
    return result


def random_text(rng, alphabet, low, high):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))


class ExampleTests(unittest.TestCase):
    def test_example_1_each_call(self):
        detector = AnagramStream("tea")
        self.assertEqual([detector.feed(c) for c in "eatateas"],
                         [None, None, 0, None, None, 3, 4, None])

    def test_examples(self):
        for target, text, expected in [
            ("tea", "eatateas", [0, 3, 4]),
            ("noon", "onnoonno", [0, 1, 2, 3, 4]),
            ("aab", "abbaa", [2]),
            ("cab", "ca", []),
        ]:
            with self.subTest(target=target):
                self.assertEqual(list(find_anagrams(target, text)), expected)


class BaseTests(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(list(find_anagrams("a", "")), [])
        self.assertEqual(list(find_anagrams("a", "aba")), [0, 2])
        self.assertEqual(list(find_anagrams("ab", "ab")), [0])
        self.assertEqual(list(find_anagrams("aa", "aaaa")), [0, 1, 2])

    def test_character_outside_target_splits_matches(self):
        self.assertEqual(list(find_anagrams("abc", "abxcab")), [3])

    def test_exact_matching(self):
        self.assertEqual(list(find_anagrams("Ab", "abbA")), [2])
        self.assertEqual(list(find_anagrams("a b", "ab ba")), [0, 2])

    def test_any_alphabet(self):
        self.assertEqual(list(find_anagrams("né1", "1én٣né")), [0])
        self.assertEqual(list(find_anagrams("🙂a", "a🙂a")), [0, 1])

    def test_bad_targets_fail_at_the_call(self):
        for bad in ("", None, 5, ["a"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    AnagramStream(bad)
                for function in (find_anagrams, find_disjoint_anagrams, find_phrase_anagrams):
                    with self.assertRaises(ValueError):
                        function(bad, "abc")
                with self.assertRaises(ValueError):
                    find_near_anagrams(bad, "abc", 1)

    def test_bad_character_changes_nothing(self):
        detector = AnagramStream("ab")
        self.assertIsNone(detector.feed("a"))
        for bad in ("", "ab", None, 1, b"a"):
            with self.assertRaises(ValueError):
                detector.feed(bad)
        self.assertEqual(detector.feed("b"), 0)

    def test_bad_stream_items(self):
        for run in (find_anagrams("ab", ["a", "bb"]),
                    find_disjoint_anagrams("ab", ["a", "bb"]),
                    find_near_anagrams("ab", ["a", "bb"], 0),
                    find_phrase_anagrams("ab", ["a", "bb"])):
            with self.assertRaises(ValueError):
                list(run)

    def test_detectors_are_independent(self):
        first, second = AnagramStream("ab"), AnagramStream("ab")
        first.feed("a")
        self.assertIsNone(second.feed("b"))
        self.assertEqual(first.feed("b"), 0)

    def test_reports_before_reading_more(self):
        makers = [
            (lambda s: find_anagrams("tea", s), 0),
            (lambda s: find_disjoint_anagrams("tea", s), 0),
            (lambda s: find_near_anagrams("tea", s, 0), 0),
            (lambda s: find_phrase_anagrams("tea", s), (0, 2)),
        ]
        for make, expected in makers:
            read = []

            def long_stream():  # bounded, so a wrong solution cannot hang
                for char in itertools.islice(itertools.cycle("eat"), 1000):
                    read.append(char)
                    yield char

            results = make(long_stream())
            self.assertEqual(read, [])
            self.assertEqual(next(results, None), expected)
            self.assertEqual(len(read), 3)

    def test_long_target_is_fast(self):
        size = 20_000
        target = "ab" * (size // 2)
        started = time.perf_counter()
        found = sum(1 for _ in find_anagrams(target, "ab" * 50_000))
        self.assertEqual(found, 100_000 - size + 1)
        self.assertLess(time.perf_counter() - started, 4)

    def test_memory_does_not_grow_with_the_stream(self):
        single, many = AnagramStream("abc"), MultiAnagramStream(["abc", "de"])
        tracemalloc.start()
        try:
            for number in range(60_000):  # nearly all characters are distinct
                char = chr(0x4E00 + number % 20_000)
                single.feed(char)
                many.feed(char)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 200_000)

    def test_random_against_brute_force(self):
        rng = random.Random(105)
        for _ in range(1500):
            target = random_text(rng, "abc", 1, 5)
            text = random_text(rng, "abcd", 0, 25)
            self.assertEqual(list(find_anagrams(target, text)),
                             brute_starts(target, text), (target, text))


class ChunkTests(unittest.TestCase):
    def test_crossing_and_empty_chunks(self):
        detector = AnagramStream("tea")
        self.assertEqual([detector.feed_text(c) for c in ["ea", "", "tat", "eas"]],
                         [[], [], [0], [3, 4]])

    def test_mixes_with_feed(self):
        detector = AnagramStream("ab")
        self.assertIsNone(detector.feed("a"))
        self.assertEqual(detector.feed_text("ba"), [0, 1])

    def test_bad_chunk(self):
        for bad in (None, 3, ["a"], b"ab"):
            with self.assertRaises(ValueError):
                AnagramStream("ab").feed_text(bad)

    def test_random_cuts(self):
        rng = random.Random(1)
        for _ in range(300):
            target, text = random_text(rng, "ab", 1, 4), random_text(rng, "abc", 0, 30)
            detector, got, at = AnagramStream(target), [], 0
            while at < len(text):
                step = rng.randint(0, 6)
                got += detector.feed_text(text[at:at + step])
                at += step
            self.assertEqual(got, brute_starts(target, text))


class DisjointTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(list(find_disjoint_anagrams("tea", "eatateas")), [0, 3])
        self.assertEqual(list(find_disjoint_anagrams("aa", "aaaaa")), [0, 2])
        self.assertEqual(list(find_disjoint_anagrams("ab", "abab")), [0, 2])
        self.assertEqual(list(find_disjoint_anagrams("ab", "")), [])

    def test_random(self):
        rng = random.Random(2)
        for _ in range(600):
            target, text = random_text(rng, "ab", 1, 4), random_text(rng, "abc", 0, 25)
            self.assertEqual(list(find_disjoint_anagrams(target, text)),
                             brute_disjoint(target, text), (target, text))


class NearTests(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(list(find_near_anagrams("tea", "texaz", 0)), [])
        self.assertEqual(list(find_near_anagrams("tea", "texaz", 1)), [0, 1])
        self.assertEqual(list(find_near_anagrams("tea", "texaz", 2)), [0, 1, 2])

    def test_large_limit_needs_a_full_run(self):
        self.assertEqual(list(find_near_anagrams("abc", "xyzw", 99)), [0, 1])
        self.assertEqual(list(find_near_anagrams("abc", "ab", 99)), [])

    def test_bad_limit(self):
        for bad in (-1, 1.0, None, True, "1"):
            with self.assertRaises(ValueError):
                find_near_anagrams("ab", "ab", bad)

    def test_random(self):
        rng = random.Random(3)
        for _ in range(800):
            target, text = random_text(rng, "abc", 1, 5), random_text(rng, "abcd", 0, 20)
            limit = rng.randint(0, 6)
            self.assertEqual(list(find_near_anagrams(target, text, limit)),
                             brute_near(target, text, limit), (target, text, limit))


class PhraseTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            list(find_phrase_anagrams("Dormitory", "My dirty room, again.")), [(3, 12)])
        self.assertEqual(list(find_phrase_anagrams("a-b", "..B  a7b")), [(2, 5), (5, 7)])

    def test_casefold(self):
        self.assertEqual(list(find_phrase_anagrams("ΣÉ", "éςσ")), [(0, 1)])

    def test_target_without_letters(self):
        with self.assertRaises(ValueError):
            find_phrase_anagrams("12 !", "abc")

    def test_random(self):
        rng = random.Random(4)
        for _ in range(600):
            target = "a" + random_text(rng, "aBb -", 0, 5)
            text = random_text(rng, "aAbB -", 0, 25)
            self.assertEqual(list(find_phrase_anagrams(target, text)),
                             brute_phrase(target, text), (target, text))


class MultiTests(unittest.TestCase):
    def test_example(self):
        detector = MultiAnagramStream(["tea", "at", "tab"])
        self.assertEqual([detector.feed(c) for c in "eatb"],
                         [[], [], [(1, "at"), (0, "tea")], [(1, "tab")]])

    def test_order_and_repeats(self):
        detector = MultiAnagramStream(["tea", "eat", "tea", "ate"])
        self.assertEqual([detector.feed(c) for c in "tea"][-1],
                         [(0, "tea"), (0, "eat"), (0, "ate")])

    def test_bad_targets(self):
        for bad in ("tea", [], ["a", ""], ["a", None]):
            with self.assertRaises(ValueError):
                MultiAnagramStream(bad)

    def test_bad_character_changes_nothing(self):
        detector = MultiAnagramStream(["ab"])
        detector.feed("a")
        for bad in ("", "ab", None):
            with self.assertRaises(ValueError):
                detector.feed(bad)
        self.assertEqual(detector.feed("b"), [(0, "ab")])

    def test_correct_even_when_random_values_are_equal(self):
        # Harmless for a solution that draws no random values.
        targets, text = ["ab", "ac", "cab"], "acbbcaab"
        with mock.patch("random.getrandbits", return_value=1):
            detector = MultiAnagramStream(targets)
            got = [detector.feed(c) for c in text]
        self.assertEqual(got, brute_many(targets, text))

    def test_random(self):
        rng = random.Random(5)
        for _ in range(500):
            targets = [random_text(rng, "abc", 1, 5) for _ in range(rng.randint(1, 6))]
            text = random_text(rng, "abcd", 0, 25)
            detector = MultiAnagramStream(targets)
            self.assertEqual([detector.feed(c) for c in text],
                             brute_many(targets, text), (targets, text))


class AdversarialTests(unittest.TestCase):
    def test_surplus_of_one_letter_drains_slowly(self):
        # The window holds extra copies of a, and only some departures open a gap.
        for target, text in [("aabb", "aaaabbbbaabab"), ("aab", "aaaaabaaab"), ("abc", "aaabbbcccabc")]:
            with self.subTest(target=target):
                self.assertEqual(list(find_anagrams(target, text)), brute_starts(target, text))
                self.assertEqual(MultiAnagramStream([target]).feed(text[0]), [])

    def test_combining_marks_are_separate_characters(self):
        self.assertEqual(list(find_anagrams("\u00e9", "e\u0301")), [])
        self.assertEqual(list(find_anagrams("e\u0301", "\u0301e\u0301")), [0, 1])

    def test_case_folding_keeps_one_letter_per_position(self):
        # The folded form of sharp s is two letters long, but it still fills one position.
        self.assertEqual(list(find_phrase_anagrams("\u00df", "ss")), [])
        self.assertEqual(list(find_phrase_anagrams("\u00df", "1\u1e9e")), [(1, 1)])
        self.assertEqual(list(find_phrase_anagrams("a", "\u0663\u00b2A")), [(2, 2)])

    def test_many_lengths_share_one_stream(self):
        rng = random.Random(6)
        targets = ["ab" * k for k in range(1, 12)] + ["b" * k + "a" for k in range(1, 12)] + ["a"]
        text = random_text(rng, "ab", 300, 300)
        detector = MultiAnagramStream(targets)
        self.assertEqual([detector.feed(c) for c in text], brute_many(targets, text))

    def test_bad_chunk_leaves_the_stream_as_it_was(self):
        detector = AnagramStream("ab")
        self.assertEqual(detector.feed_text("a"), [])
        with self.assertRaises(ValueError):
            detector.feed_text(["b"])
        self.assertEqual(detector.feed_text("b"), [0])


if __name__ == "__main__":
    unittest.main()
