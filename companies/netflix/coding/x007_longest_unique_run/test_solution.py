"""Tests for x007. Run: practicebank test x007 --target solution"""
import random
import unittest

from solution import (
    LongestUniqueStream,
    answer_for_input,
    longest_at_most_k_copies,
    longest_unique_block,
    longest_unique_block_alt,
    longest_unique_length,
    longest_unique_length_small_ids,
)

LENGTH_LIMIT = 200_000

# (items, best length, first best block)
SOURCE_NAME_EXAMPLES = [
    (["A", "B", "C", "A", "D"], 4, ["B", "C", "A", "D"]),
    (["A"] * 6, 1, ["A"]),
    ([], 0, []),
    (list("ABCDEFG"), 7, list("ABCDEFG")),
    # The source page prints 5 here, which needs a block that is not contiguous.
    (["A", "B", "C", "B", "B", "D", "E", "F"], 4, ["B", "D", "E", "F"]),
]
SOURCE_STRING_EXAMPLES = [
    ("abcabcbb", 3, "abc"),
    ("bbbbb", 1, "b"),
    ("pwwkew", 3, "wke"),
    ("", 0, ""),
    ("dvdf", 3, "vdf"),
]
OWN_EXAMPLES = [
    ([7], 1, [7]),
    ([7, 7], 1, [7]),
    ([7, 8], 2, [7, 8]),
    ([1, 2, 2, 1], 2, [1, 2]),  # the old copy of 1 lies before the window
    ([1, 2, 3, 1], 3, [1, 2, 3]),  # the repeat is the first item of the window
    ([1, 2, 1, 3, 4, 3], 4, [2, 1, 3, 4]),
    ([0, -1, 0, -5], 3, [-1, 0, -5]),  # zero and negative ids are plain values
    (["Dark", "dark", "Dark "], 3, ["Dark", "dark", "Dark "]),
    ("a b a", 3, "a b"),
    ([1, True, 1.0, 2], 2, [1.0, 2]),  # values that compare equal are one item
    ("e\u0301e\u00e9", 3, "\u0301e\u00e9"),  # one character is one code point
]
EXAMPLES = SOURCE_NAME_EXAMPLES + SOURCE_STRING_EXAMPLES + OWN_EXAMPLES


def brute_block(items, k=1):
    """Check every block. Return the first longest one with at most k copies of each item."""
    best = items[:0]
    for start in range(len(items)):
        for end in range(start + 1, len(items) + 1):
            block = items[start:end]
            if len(block) > len(best) and all(block.count(x) <= k for x in block):
                best = block
    return best


def random_lists(seed, rounds, max_length=13):
    rng = random.Random(seed)
    for _ in range(rounds):
        id_count = rng.choice([1, 2, 3, 6, 12])
        yield [rng.randrange(id_count) for _ in range(rng.randint(0, max_length))]


class SliceCounter(list):
    """A list that counts how many items its slices copy."""

    copied = 0

    def __getitem__(self, index):
        result = super().__getitem__(index)
        if isinstance(index, slice):
            self.copied += len(result)
        return result


class LengthForm(unittest.TestCase):
    def test_examples(self):
        for items, length, _ in EXAMPLES:
            self.assertEqual(longest_unique_length(items), length, repr(items))

    def test_random_against_brute_force(self):
        for items in random_lists(7, 1500):
            self.assertEqual(longest_unique_length(items), len(brute_block(items)), items)

    def test_length_limit(self):
        names = [f"show{i}" for i in range(LENGTH_LIMIT // 2)]
        self.assertEqual(longest_unique_length(names + names), LENGTH_LIMIT // 2)
        self.assertEqual(longest_unique_length(["same"] * LENGTH_LIMIT), 1)


class BlockForm(unittest.TestCase):
    functions = (longest_unique_block, longest_unique_block_alt)

    def test_examples_and_ties(self):
        for function in self.functions:
            for items, _, block in EXAMPLES:
                self.assertEqual(function(items), block, (function.__name__, items))

    def test_random_is_first_longest_block(self):
        for items in random_lists(21, 1000):
            expected = brute_block(items)
            for function in self.functions:
                self.assertEqual(function(items), expected, (function.__name__, items))

    def test_input_is_unchanged_and_result_is_a_new_list(self):
        for function in self.functions:
            items = [1, 2, 3]
            result = function(items)
            result.append(4)
            self.assertEqual(items, [1, 2, 3], function.__name__)

    def test_total_copying_stays_linear(self):
        for function in self.functions:
            items = SliceCounter(range(2000))
            self.assertEqual(len(function(items)), 2000)
            self.assertLessEqual(items.copied, 2 * 2000, function.__name__)


class ProgramForm(unittest.TestCase):
    def test_source_examples(self):
        for names, length, _ in SOURCE_NAME_EXAMPLES:
            text = f"{len(names)}\n{' '.join(names)}\n"
            self.assertEqual(answer_for_input(text), length, repr(text))

    def test_accepted_layouts(self):
        cases = [("0", 0), ("0\n", 0), ("0\n\n", 0), ("0\r\n\r\n", 0), ("2\nA B", 2),
                 ("2\r\nA A\r\n", 1), (" 3 \n A  B   A \n\n", 2), ("1\nCaf\u00e9\n", 1)]
        for text, expected in cases:
            self.assertEqual(answer_for_input(text), expected, repr(text))

    def test_only_spaces_and_line_feeds_separate(self):
        # A tab, a no-break space and a Unicode line separator belong to a name.
        for name in ("A\tA", "A\u00a0A", "A\u2028A", "A\x0cA"):
            self.assertEqual(answer_for_input(f"2\n{name} A\n"), 2, repr(name))

    def test_rejected_input(self):
        for text in ("", "\n", "x\nA", "-1\n", "+1\nA", "1.0\nA", "1_0\nA", "\u0661\nA",
                     "\u00b2\nA B", "2\nA", "1\nA B", "1", "0\nA", "1\nA\nB"):
            with self.assertRaises(ValueError, msg=repr(text)):
                answer_for_input(text)


class SmallIds(unittest.TestCase):
    def test_small_cases(self):
        cases = [([], 0, 0), ([], 5, 0), ([0], 1, 1), ([0, 0], 1, 1), ([1, 0, 0, 1], 2, 2),
                 ([0, 1, 0, 2], 3, 3), ([63, 0, 63, 64], 65, 3)]
        for ids, id_count, expected in cases:
            self.assertEqual(longest_unique_length_small_ids(ids, id_count), expected, ids)

    def test_random_against_brute_force(self):
        for ids in random_lists(33, 1000):
            self.assertEqual(longest_unique_length_small_ids(ids, 12), len(brute_block(ids)), ids)

    def test_rejected_input(self):
        for ids, id_count in (([-1], 3), ([0, 3], 3), ([0], 0), ([], -1), ([True], 3),
                              (["a"], 3), ([1.0], 3)):
            with self.assertRaises(ValueError, msg=repr((ids, id_count))):
                longest_unique_length_small_ids(ids, id_count)


class AtMostKCopies(unittest.TestCase):
    def test_small_cases(self):
        cases = [("aaabb", 1, 2), ("aaabb", 2, 4), ("aaabb", 3, 5), ("aaa", 2, 2), ("aaa", 3, 3),
                 ("abc", 0, 0), ("", 0, 0), ("", 5, 0), (["A", "B", "A", "A"], 2, 3)]
        for items, k, expected in cases:
            self.assertEqual(longest_at_most_k_copies(items, k), expected, (items, k))

    def test_negative_k(self):
        for items in ([], [1, 2]):
            with self.assertRaises(ValueError):
                longest_at_most_k_copies(items, -1)

    def test_random_against_brute_force(self):
        for items in random_lists(47, 500):
            for k in range(4):
                expected = len(brute_block(items, k))
                self.assertEqual(longest_at_most_k_copies(items, k), expected, (items, k))


class Stream(unittest.TestCase):
    def test_block_crosses_batches(self):
        stream = LongestUniqueStream()
        batches = (["A", "B"], [], ["C", "D"], ["A"], ["E"])
        self.assertEqual([stream.feed(b) for b in batches], [2, 2, 4, 4, 5])

    def test_nothing_received(self):
        self.assertEqual(LongestUniqueStream().feed([]), 0)

    def test_streams_do_not_share_state(self):
        first, second = LongestUniqueStream(), LongestUniqueStream()
        first.feed([1, 2, 3])
        self.assertEqual(second.feed([1]), 1)

    def test_random_batches_match_every_prefix(self):
        rng = random.Random(58)
        for items in random_lists(59, 400):
            stream = LongestUniqueStream()
            done = 0
            while done < len(items):
                size = rng.randint(0, 4)
                answer = stream.feed(items[done:done + size])
                done = min(len(items), done + size)
                self.assertEqual(answer, len(brute_block(items[:done])), (items, done))


if __name__ == "__main__":
    unittest.main()
