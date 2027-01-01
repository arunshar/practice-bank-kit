"""Tests for s018. Run with: practicebank test s018 --target solution"""

import random
import unittest
from itertools import combinations, islice, permutations

from solution import (
    buildSubsequences,
    format_subsets,
    iter_sorted_subsets,
    kth_subset,
    sorted_subsets,
    sorted_unique_subsets,
)


def brute_force(s):
    """Every different subsequence of s, built by position sets and sorted."""
    found = set()
    for size in range(len(s) + 1):
        for chosen in combinations(range(len(s)), size):
            found.add("".join(s[i] for i in chosen))
    return sorted(found)


ABC = ["", "a", "ab", "abc", "ac", "b", "bc", "c"]
CAB = ["", "a", "ab", "b", "c", "ca", "cab", "cb"]


class SortedSubsetsTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(sorted_subsets("abc"), ABC)
        self.assertEqual(sorted_subsets("cab"), CAB)

    def test_small_inputs(self):
        self.assertEqual(sorted_subsets(""), [""])
        self.assertEqual(sorted_subsets("z"), ["", "z"])
        self.assertEqual(sorted_subsets("ba"), ["", "a", "b", "ba"])

    def test_order_is_by_code_point(self):
        self.assertEqual(
            sorted_subsets("aB1"), ["", "1", "B", "B1", "a", "a1", "aB", "aB1"]
        )
        self.assertEqual(sorted_subsets("\u00e9z"), ["", "z", "\u00e9", "\u00e9z"])

    def test_digits_outside_ascii(self):
        # U+0663 is an Arabic digit and U+1F600 lies outside the first 65536 code points.
        s = "\U0001f600\u06639"
        self.assertEqual(sorted_subsets(s), brute_force(s))
        self.assertEqual(sorted_subsets("\u06639"), ["", "9", "\u0663", "\u06639"])

    def test_length_limit(self):
        self.assertEqual(len(sorted_subsets("tsrqponmlkjihgfedcba")), 2**20)
        with self.assertRaises(ValueError):
            sorted_subsets("abcdefghijklmnopqrstu")

    def test_bad_input(self):
        for bad in ("aa", "abca", None, 5, ["a", "b"], b"ab"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sorted_subsets(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(300):
            s = "".join(rng.sample("abcdefgXYZ019 _\u00e9\u4e2d", rng.randint(0, 9)))
            with self.subTest(s=s):
                self.assertEqual(sorted_subsets(s), brute_force(s))


class BuildSubsequencesTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            buildSubsequences("xyz"), ["x", "xy", "xyz", "xz", "y", "yz", "z"]
        )

    def test_unsorted_input(self):
        # Trying the positions in input order gives "z" first, and a loop over
        # bit masks gives "z", "x", "zx". Neither order is sorted.
        self.assertEqual(
            buildSubsequences("zxy"), ["x", "xy", "y", "z", "zx", "zxy", "zy"]
        )

    def test_every_ordering_of_five_letters(self):
        for letters in permutations("amnyz"):
            s = "".join(letters)
            with self.subTest(s=s):
                result = buildSubsequences(s)
                self.assertEqual(result, brute_force(s)[1:])
                self.assertEqual(len(result), 31)

    def test_examples(self):
        self.assertEqual(buildSubsequences("abc"), ABC[1:])
        self.assertEqual(buildSubsequences("cab"), CAB[1:])
        self.assertEqual(buildSubsequences("ba"), ["a", "b", "ba"])
        self.assertEqual(buildSubsequences("z"), ["z"])

    def test_length_limits(self):
        result = buildSubsequences("ponmlkjihgfedcba")
        self.assertEqual(len(result), 65_535)
        self.assertEqual(sum(map(len, result)), 524_288)
        self.assertEqual(result[:3], ["a", "b", "ba"])
        self.assertEqual(result[-1], "ponmlkjihgfedcba")
        for bad in ("", "abcdefghijklmnopq"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                buildSubsequences(bad)

    def test_bad_characters(self):
        for bad in ("aa", "aB", "a1", "a b", "\u00e9", "`a", "a{", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                buildSubsequences(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(181)
        for _ in range(100):
            s = "".join(rng.sample("abcdefghijklmnopqrstuvwxyz", rng.randint(1, 9)))
            with self.subTest(s=s):
                self.assertEqual(buildSubsequences(s), brute_force(s)[1:])


class FormatSubsetsTest(unittest.TestCase):
    def test_text(self):
        self.assertEqual(format_subsets("abc"), "\na\nab\nabc\nac\nb\nbc\nc\n")
        self.assertEqual(format_subsets("ba"), "\na\nb\nba\n")
        self.assertEqual(format_subsets(""), "\n")

    def test_bad_input(self):
        for bad in ("a\n", "\rb", "aa", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                format_subsets(bad)


class IterSortedSubsetsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(list(iter_sorted_subsets("abc")), ABC)
        self.assertEqual(list(iter_sorted_subsets("cab")), CAB)
        self.assertEqual(list(iter_sorted_subsets("")), [""])

    def test_yields_one_at_a_time(self):
        items = iter_sorted_subsets("ba")
        self.assertEqual([next(items) for _ in range(4)], ["", "a", "b", "ba"])
        with self.assertRaises(StopIteration):
            next(items)

    def test_long_string_can_stop_early(self):
        # The first results are the prefixes, so this also goes 1500 deep.
        s = "".join(chr(0x4E00 + i) for i in range(1500))
        first = list(islice(iter_sorted_subsets(s), 1503))
        self.assertEqual(first[:1501], [s[:size] for size in range(1501)])
        self.assertEqual(first[1501], s[:1498] + s[1499])
        self.assertEqual(first[1502], s[:1497] + s[1498])

    def test_two_generators_do_not_share_state(self):
        # Interleaved calls fail when the path or the stack is shared.
        first, second = iter_sorted_subsets("cab"), iter_sorted_subsets("cab")
        mixed = [next(first), next(first), next(first)]
        self.assertEqual(list(second), CAB)
        self.assertEqual(mixed + list(first), CAB)

    def test_bad_input_raises_at_the_call(self):
        for bad in ("aa", None, 7):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                iter_sorted_subsets(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(182)
        for _ in range(200):
            s = "".join(rng.sample("abcdefghijkXYZ", rng.randint(0, 9)))
            with self.subTest(s=s):
                self.assertEqual(list(iter_sorted_subsets(s)), brute_force(s))


class SortedUniqueSubsetsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            sorted_unique_subsets("aba"), ["", "a", "aa", "ab", "aba", "b", "ba"]
        )
        self.assertEqual(sorted_unique_subsets("aaa"), ["", "a", "aa", "aaa"])
        self.assertEqual(sorted_unique_subsets("cab"), CAB)
        # The onsite follow-up: repeated characters, without the empty string.
        self.assertEqual(
            sorted_unique_subsets("zxz")[1:], ["x", "xz", "z", "zx", "zxz", "zz"]
        )
        self.assertEqual(sorted_unique_subsets(""), [""])

    def test_limits(self):
        self.assertEqual(len(sorted_unique_subsets("a" * 20)), 21)
        for bad in ("a" * 21, None, ["a"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sorted_unique_subsets(bad)

    def test_few_repeats_at_the_length_limit(self):
        # Count the different results with the usual recurrence, and check the order.
        for s in ("ab" * 10, "zyxwv" * 4, "aabbccddeeffgghhiijj"):
            with self.subTest(s=s):
                count, last = 1, {}
                for character in s:
                    count, last[character] = 2 * count - last.get(character, 0), count
                result = sorted_unique_subsets(s)
                self.assertEqual(len(result), count)
                self.assertTrue(all(a < b for a, b in zip(result, result[1:])))

    def test_random_against_brute_force(self):
        rng = random.Random(183)
        for _ in range(300):
            alphabet = "abcd"[: rng.randint(1, 4)]
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 10)))
            with self.subTest(s=s):
                self.assertEqual(sorted_unique_subsets(s), brute_force(s))


def index_of(s, item):
    """Index of item among the sorted subsequences of s, by counting blocks."""
    index, start = 0, 0
    for character in item:
        position = s.index(character)
        index += 1 + sum(
            2 ** (len(s) - j - 1) for j in range(start, len(s)) if s[j] < character
        )
        start = position + 1
    return index


class KthSubsetTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual([kth_subset("cab", k) for k in range(8)], CAB)
        self.assertEqual(kth_subset("", 0), "")

    def test_long_string(self):
        s = "".join(chr(0x4E00 + i) for i in range(1200))
        self.assertEqual(kth_subset(s, 1200), s)
        # Half of the results start with s[0], after the empty string.
        self.assertEqual(kth_subset(s, 2**1199), s[0] + s[-1])
        self.assertEqual(kth_subset(s, 2**1199 + 1), s[1])
        self.assertEqual(kth_subset(s, 2**1200 - 1), s[-1])

    def test_edges_of_blocks(self):
        # For 20 letters in reverse order, "t" starts the last 2**19 results.
        s = "tsrqponmlkjihgfedcba"
        self.assertEqual(kth_subset(s, 2**19 - 1), "srqponmlkjihgfedcba")
        self.assertEqual(kth_subset(s, 2**19), "t")
        self.assertEqual(kth_subset(s, 2**20 - 1), s)

    def test_index_round_trip_on_50_letters(self):
        # 2**50 results cannot be listed, so count the index of a known item.
        rng = random.Random(185)
        letters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWX"
        for _ in range(200):
            s = "".join(rng.sample(letters, 50))
            chosen = sorted(rng.sample(range(50), rng.randint(0, 50)))
            item = "".join(s[i] for i in chosen)
            self.assertEqual(kth_subset(s, index_of(s, item)), item, s)

    def test_bad_k(self):
        for bad in (-1, 8, 1.0, "1", None, True, False):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                kth_subset("abc", bad)
        with self.assertRaises(ValueError):
            kth_subset("", 1)

    def test_bad_string(self):
        for bad in ("aa", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                kth_subset(bad, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(184)
        for _ in range(100):
            s = "".join(rng.sample("abcdefghijkXYZ", rng.randint(0, 8)))
            with self.subTest(s=s):
                expected = brute_force(s)
                actual = [kth_subset(s, k) for k in range(len(expected))]
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
