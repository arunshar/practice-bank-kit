import random
import time
import unittest
from collections import Counter
from itertools import permutations, product

from solution import (
    PrefixBlockCounter, max_blocks_after_reordering, max_blocks_large_alphabet,
    max_blocks_per_prefix, max_ratio_blocks_per_prefix,
)

EXAMPLES = {
    "aaaa": [1, 2, 3, 4],
    "abba": [1, 1, 1, 2],
    "aabb": [1, 2, 1, 1],
    "abbaab": [1, 1, 1, 2, 1, 3],
    "ababaabb": [1, 1, 1, 2, 1, 2, 1, 2],
}


def most_blocks(text):
    """Try every number of blocks, largest first, and compare real blocks."""
    n = len(text)
    for k in range(n, 0, -1):
        if n % k == 0:
            size = n // k
            blocks = [Counter(text[i:i + size]) for i in range(0, n, size)]
            if all(block == blocks[0] for block in blocks):
                return k


def brute(text):
    return [most_blocks(text[:i]) for i in range(1, len(text) + 1)]


def same_shares(a, b):
    return all(a.count(c) * len(b) == b.count(c) * len(a) for c in set(a + b))


def most_ratio_blocks(text):
    """Try every set of cut points."""
    n, best = len(text), 1
    for mask in range(1 << (n - 1)):
        cuts = [0] + [i + 1 for i in range(n - 1) if mask >> i & 1] + [n]
        parts = [text[a:b] for a, b in zip(cuts, cuts[1:])]
        if all(same_shares(parts[0], part) for part in parts):
            best = max(best, len(parts))
    return best


def stream(text):
    counter = PrefixBlockCounter()
    return [counter.add(char) for char in text]


def exact_versions():
    return [max_blocks_per_prefix, stream,
            max_blocks_large_alphabet]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for text, want in EXAMPLES.items():
            self.assertEqual(brute(text), want)
            for solve in exact_versions():
                with self.subTest(text=text):
                    self.assertEqual(solve(text), want)

    def test_empty_and_single(self):
        for solve in exact_versions():
            self.assertEqual(solve(""), [])
            self.assertEqual(solve("x"), [1])

    def test_all_different(self):
        for solve in exact_versions():
            self.assertEqual(solve("abcdef"), [1] * 6)

    def test_unequal_counts_inside_a_block(self):
        self.assertEqual(max_blocks_per_prefix("aababa")[-1], 2)

    def test_case_digits_spaces_and_non_ascii(self):
        self.assertEqual(max_blocks_per_prefix("aA"), [1, 1])
        self.assertEqual(max_blocks_per_prefix("1  1"), [1, 1, 1, 2])
        self.assertEqual(max_blocks_per_prefix("\u00e9\u0661\u0661\u00e9"), [1, 1, 1, 2])

    def test_new_character_after_a_valid_run(self):
        self.assertEqual(max_blocks_per_prefix("ababc"), [1, 1, 1, 2, 1])

    def test_exhaustive_short_strings(self):
        for n in range(1, 10):
            for code in range(1 << n):
                text = "".join("ab"[code >> i & 1] for i in range(n))
                self.assertEqual(max_blocks_per_prefix(text), brute(text), text)

    def test_exhaustive_three_letters(self):
        for n in range(1, 8):
            for letters in product("abc", repeat=n):
                text = "".join(letters)
                want = brute(text)
                for solve in exact_versions():
                    self.assertEqual(solve(text), want, text)

    def test_digits_of_two_scripts_are_different_characters(self):
        for solve in exact_versions():
            self.assertEqual(solve("1\u06611\u0661"), [1, 1, 1, 2])
            self.assertEqual(solve("11\u0661\u0661"), [1, 2, 1, 1])

    def test_failure_only_in_the_last_block(self):
        text = "ab" * 50 + "aa"
        for solve in exact_versions():
            self.assertEqual(solve(text)[-3:], [50, 1, most_blocks(text)])

    def test_random_against_brute(self):
        rng = random.Random(123)
        for _ in range(300):
            letters = "abcd"[:rng.randint(1, 4)]
            base = [rng.choice(letters) for _ in range(rng.randint(1, 6))]
            text = ""
            for _ in range(rng.randint(1, 8)):  # shuffled copies give long runs
                rng.shuffle(base)
                text += "".join(base)
                if rng.random() < 0.1:
                    text += rng.choice(letters)
            want = brute(text)
            for solve in exact_versions():
                self.assertEqual(solve(text), want, text)

    def test_large_inputs(self):
        n = 200_000
        start = time.perf_counter()
        self.assertEqual(max_blocks_per_prefix("a" * n), list(range(1, n + 1)))
        got = max_blocks_per_prefix("abcdefghijklmnopqrstuvwxyz" * (n // 26))
        self.assertEqual(got[-1], n // 26)
        self.assertLess(time.perf_counter() - start, 8)


class VariantTests(unittest.TestCase):
    def test_ratio_blocks(self):
        self.assertEqual(max_ratio_blocks_per_prefix(""), [])
        # ab | aabb has blocks of different lengths.
        self.assertEqual(max_ratio_blocks_per_prefix("abaabb"), [1, 1, 1, 1, 1, 2])
        self.assertEqual(max_blocks_per_prefix("abaabb")[-1], 1)

    def test_ratio_blocks_random(self):
        rng = random.Random(5)
        for _ in range(150):
            text = "".join(rng.choice("abc"[:rng.randint(1, 3)])
                           for _ in range(rng.randint(1, 8)))
            want = [most_ratio_blocks(text[:i]) for i in range(1, len(text) + 1)]
            self.assertEqual(max_ratio_blocks_per_prefix(text), want, text)

    def test_reordering(self):
        self.assertEqual(max_blocks_after_reordering(""), [])
        self.assertEqual(max_blocks_after_reordering("aabb"), [1, 2, 1, 2])

    def test_reordering_random(self):
        rng = random.Random(6)
        for _ in range(60):
            text = "".join(rng.choice("abc") for _ in range(rng.randint(1, 6)))
            want = [max(most_blocks("".join(p)) for p in set(permutations(text[:i])))
                    for i in range(1, len(text) + 1)]
            self.assertEqual(max_blocks_after_reordering(text), want, text)


class FollowUpTests(unittest.TestCase):
    def test_tokens(self):
        tokens = ["cat", 5, (1, 2), 5, (1, 2), "cat"]
        self.assertEqual(max_blocks_large_alphabet(tokens), [1, 1, 1, 1, 1, 2])

    def test_many_tokens(self):
        half = list(range(50_000))
        got = max_blocks_large_alphabet(half + half[::-1])
        self.assertEqual(got, [1] * 99_999 + [2])

    def test_repeated_calls_give_the_same_answer(self):
        for _ in range(20):
            self.assertEqual(max_blocks_large_alphabet("ababaabb"), EXAMPLES["ababaabb"])

    def test_stream_rejects_bad_input_and_keeps_state(self):
        counter = PrefixBlockCounter()
        self.assertEqual(counter.add("a"), 1)
        for bad in ("", "ab", 7, None, ["a"]):
            with self.assertRaises(ValueError):
                counter.add(bad)
        self.assertEqual(counter.add("a"), 2)


if __name__ == "__main__":
    unittest.main()
