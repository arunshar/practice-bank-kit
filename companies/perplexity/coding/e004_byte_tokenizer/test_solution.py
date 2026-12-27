import random
import time
import unittest

from solution import (
    ByteTokenizer,
    estimate_token_count,
    estimate_token_count_corrected,
    estimate_with_error,
)


def reference_tokenize(merges, text):
    """The slow reference from question.md."""
    table = {tuple(pair): 256 + k for k, pair in enumerate(merges)}
    ids = list(text.encode("utf-8"))
    while True:
        best_id, best_pos = None, None
        for pos in range(len(ids) - 1):
            new_id = table.get((ids[pos], ids[pos + 1]))
            if new_id is not None and (best_id is None or new_id < best_id):
                best_id, best_pos = new_id, pos
        if best_id is None:
            return ids
        ids[best_pos : best_pos + 2] = [best_id]


def random_merges(rng, alphabet, count):
    """Well-formed merges over the bytes of `alphabet`."""
    known = sorted(set(alphabet.encode("utf-8")))
    merges = []
    for _ in range(count):
        pair = (rng.choice(known), rng.choice(known))
        if pair not in merges:
            merges.append(pair)
            known.append(255 + len(merges))
    return merges


def merges_for_words(words):
    """Merges that build every word from left to right, sharing prefixes."""
    merges = []
    for word in words:
        data = word.encode("utf-8")
        current = data[0]
        for byte in data[1:]:
            pair = (current, byte)
            if pair not in merges:
                merges.append(pair)
            current = 256 + merges.index(pair)
    return merges


class Spy:
    """Wraps a tokenizer and records every argument."""

    def __init__(self, function):
        self.function = function
        self.calls = []

    def __call__(self, text):
        self.calls.append(text)
        return self.function(text)

    def characters(self):
        return sum(len(call) for call in self.calls)


TABLE_A = [(97, 98), (256, 99), (256, 256)]  # ab, abc, abab


class TokenizeTest(unittest.TestCase):
    def check(self, merges, text, expected):
        self.assertEqual(ByteTokenizer(merges).tokenize(text), expected)
        self.assertEqual(reference_tokenize(merges, text), expected)

    def test_examples(self):
        self.check(TABLE_A, "abab", [258])
        self.check(TABLE_A, "ababc", [256, 257])
        self.check([(97, 97)], "aaa", [256, 97])
        self.check([(98, 99), (97, 98)], "abc", [97, 256])
        self.check([], "h\u00e9", [104, 195, 169])
        self.check(TABLE_A, "", [])

    def test_small_inputs(self):
        self.check([], "abc", [97, 98, 99])
        self.check(TABLE_A, "a", [97])
        self.check(TABLE_A, "ab", [256])
        self.check(TABLE_A, "\x00", [0])

    def test_equal_pairs_are_joined_from_the_left(self):
        self.check([(97, 97)], "a" * 5, [256, 256, 97])
        self.check([(97, 97), (256, 97)], "a" * 5, [256, 257])
        self.check([(97, 97), (256, 256)], "a" * 7, [257, 256, 97])

    def test_merge_can_use_a_neighbor_on_either_side(self):
        self.check([(98, 99), (97, 256)], "abc", [257])
        self.check([(97, 98), (256, 99)], "abc", [257])

    def test_merge_inside_a_multibyte_character(self):
        self.check([(195, 169)], "\u00e9\u00e9", [256, 256])
        self.check([(169, 195)], "\u00e9\u00e9", [195, 256, 169])

    def test_random_against_reference(self):
        rng = random.Random(4)
        for _ in range(1500):
            alphabet = rng.choice(["a", "ab", "abc", "a\u00e9\u20ac"])
            merges = random_merges(rng, alphabet, rng.randrange(0, 12))
            text = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 40)))
            self.assertEqual(
                ByteTokenizer(merges).tokenize(text),
                reference_tokenize(merges, text),
                (merges, text),
            )

    def test_stale_entry_with_a_live_twin(self):
        # Joining bc first kills the old ab entry, and a later merge reuses the slot of a.
        self.check([(98, 99), (97, 98), (97, 256)], "abcab", [258, 257])
        # The last two merges compete for the token 256, and the earlier one wins.
        self.check([(97, 97), (256, 256), (256, 97)], "a" * 7, [257, 258])

    def test_non_ascii_digits_and_nul_bytes(self):
        # The Arabic digit one is the two bytes 217 and 161. It is not the byte 49.
        self.check([(217, 161), (256, 49)], "\u06611\u0661", [257, 256])
        self.check([(0, 0)], "\x00\x00\x00", [256, 0])

    def test_long_text_is_fast(self):
        merges = [(97, 97)] + [(256 + k, 256 + k) for k in range(12)]
        tokenizer = ByteTokenizer(merges)
        started = time.perf_counter()
        ids = tokenizer.tokenize("a" * 20000)
        self.assertLess(time.perf_counter() - started, 5.0)
        # 20000 = 2 * 8192 + 2048 + 1024 + 512 + 32
        self.assertEqual(ids, [268, 268, 266, 265, 264, 260])

    def test_bad_merges(self):
        bad = [
            [(97, 256)],  # id 256 does not exist yet
            [(-1, 97)],
            [(97, -1)],
            [(97, 98), (257, 97)],
            [(97, 98), (97, 98)],
            [(97, 98, 99)],
            [(97.0, 98)],
            [(True, 98)],
            ["ab"],
            [5],
        ]
        for merges in bad:
            with self.subTest(merges=merges), self.assertRaises(ValueError):
                ByteTokenizer(merges)
        self.assertEqual(ByteTokenizer([(0, 255), (256, 256)]).tokenize("a"), [97])

    def test_bad_text(self):
        for text in (b"ab", None, 5):
            with self.subTest(text=text), self.assertRaises(TypeError):
                ByteTokenizer(TABLE_A).tokenize(text)
            with self.subTest(text=text), self.assertRaises(TypeError):
                ByteTokenizer(TABLE_A).safe_cuts(text)
        with self.assertRaises(ValueError):  # a lone surrogate has no UTF-8 form
            ByteTokenizer(TABLE_A).tokenize("\ud800")


class DecodeTest(unittest.TestCase):
    def test_examples(self):
        tokenizer = ByteTokenizer(TABLE_A)
        self.assertEqual(tokenizer.decode([256, 257]), b"ababc")
        self.assertEqual(tokenizer.decode([]), b"")
        self.assertEqual(tokenizer.decode([195]), b"\xc3")
        self.assertEqual(tokenizer.decode([0, 255, 258]), b"\x00\xffabab")

    def test_round_trip(self):
        rng = random.Random(5)
        for _ in range(200):
            tokenizer = ByteTokenizer(random_merges(rng, "ab\u00e9", 8))
            text = "".join(rng.choice("ab\u00e9") for _ in range(30))
            ids = tokenizer.tokenize(text)
            self.assertEqual(tokenizer.decode(ids), text.encode("utf-8"))

    def test_deep_merges(self):
        left = [(97, 97)] + [(256 + k, 97) for k in range(4999)]
        tokenizer = ByteTokenizer(left)
        self.assertEqual(tokenizer.decode([5255]), b"a" * 5001)

    def test_bad_ids(self):
        for ids in ([-1], [259], [97, 1000], [True], ["a"], [1.0]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                ByteTokenizer(TABLE_A).decode(ids)


class SafeCutsTest(unittest.TestCase):
    def test_examples(self):
        tokenizer = ByteTokenizer(TABLE_A)
        # Tokens hold the byte pairs ab, bc and ba. Only cb, ca and cc are free.
        self.assertEqual(tokenizer.safe_cuts("ababcab"), [5])
        self.assertEqual(tokenizer.safe_cuts("abab"), [])
        self.assertEqual(tokenizer.safe_cuts("a"), [])
        self.assertEqual(tokenizer.safe_cuts(""), [])
        self.assertEqual(ByteTokenizer([]).safe_cuts("abc"), [1, 2])

    def test_pieces_match_the_whole(self):
        rng = random.Random(6)
        cuts_seen = 0
        for _ in range(300):
            merges = random_merges(rng, "abcd", 5)
            tokenizer = ByteTokenizer(merges)
            text = "".join(rng.choice("abcd") for _ in range(40))
            cuts = tokenizer.safe_cuts(text)
            tokens = [tokenizer.decode([256 + k]) for k in range(len(merges))]
            expected = [
                i
                for i in range(1, len(text))
                if not any(text[i - 1 : i + 1].encode() in token for token in tokens)
            ]
            self.assertEqual(cuts, expected)
            edges = [0] + cuts + [len(text)]
            joined = []
            for start, end in zip(edges, edges[1:]):
                joined += tokenizer.tokenize(text[start:end])
            self.assertEqual(joined, tokenizer.tokenize(text))
            cuts_seen += len(cuts)
        self.assertGreater(cuts_seen, 0)

    def test_huge_tokens_are_not_expanded(self):
        # The last token stands for 2 ** 200 bytes.
        merges = [(97, 97)] + [(256 + k, 256 + k) for k in range(199)]
        self.assertEqual(ByteTokenizer(merges).safe_cuts("aab"), [2])


WORDS = ["search", "answer", "token", "model", "the", "of", "citation", "source"]


def english_like(rng, count):
    return " ".join(rng.choice(WORDS) for _ in range(count))


class EstimateTest(unittest.TestCase):
    ESTIMATORS = (
        estimate_token_count,
        estimate_token_count_corrected,
        lambda *args, **kw: estimate_with_error(*args, **kw)[0],
    )

    def test_exact_when_the_text_fits(self):
        tokenizer = ByteTokenizer(TABLE_A)
        for estimate in self.ESTIMATORS:
            for budget in (5, 6, 1000):
                spy = Spy(tokenizer.tokenize)
                self.assertEqual(estimate("ababc", spy, budget, piece_size=2), 2)
                self.assertEqual(spy.calls, ["ababc"])
            self.assertEqual(estimate("", tokenizer.tokenize, 10), 0)
        self.assertEqual(estimate_with_error("ababc", tokenizer.tokenize, 5), (2.0, 0.0))
        self.assertEqual(estimate_with_error("", tokenizer.tokenize, 5), (0.0, 0.0))

    def test_budget_and_slice_limits(self):
        rng = random.Random(7)
        for _ in range(400):
            length = rng.randrange(5, 300)
            text = "".join(rng.choice("abc") for _ in range(length))
            budget = rng.randrange(4, length + 1)
            piece_size = rng.randrange(2, 40)
            for index, estimate in enumerate(self.ESTIMATORS):
                if index == 2 and budget < 2 * piece_size and budget < length:
                    continue
                spy = Spy(list)
                estimate(text, spy, budget, piece_size=piece_size, rng=rng)
                self.assertLessEqual(spy.characters(), budget)
                self.assertGreater(len(spy.calls), 0)
                if budget < length:
                    for call in spy.calls:
                        self.assertLessEqual(len(call), piece_size)
                        self.assertIn(call, text)

    def test_constant_rate_is_recovered(self):
        # One token per character, so every slice shows the true rate.
        for length in (10, 11, 99, 1000, 1001):
            for seed in range(5):
                for estimate in self.ESTIMATORS:
                    got = estimate(
                        "x" * length, list, 8, piece_size=3, rng=random.Random(seed)
                    )
                    self.assertAlmostEqual(got, length)

    def test_tiny_budget(self):
        self.assertEqual(estimate_token_count("x" * 50, list, 1), 50)
        self.assertEqual(estimate_token_count_corrected("x" * 50, list, 4), 50)
        self.assertEqual(estimate_token_count("x" * 50, lambda text: [], 10), 1)
        self.assertEqual(estimate_token_count_corrected("x" * 50, lambda text: [], 10), 1)

    def test_accuracy_on_word_text(self):
        tokenizer = ByteTokenizer(merges_for_words(WORDS))
        text = english_like(random.Random(8), 8000)
        exact = len(tokenizer.tokenize(text))
        for seed in range(10):
            for estimate in self.ESTIMATORS:
                got = estimate(text, tokenizer.tokenize, 8000, rng=random.Random(seed))
                self.assertLess(abs(got - exact) / exact, 0.10)

    def test_rate_that_changes_along_the_text(self):
        # The first half needs one token per character, the second one per four.
        tokenizer = ByteTokenizer(merges_for_words(["abcd"]))
        text = "z" * 20000 + "abcd" * 5000
        exact = 25000
        self.assertEqual(len(tokenizer.tokenize(text)), exact)
        for seed in range(30):
            for estimate in (estimate_token_count, estimate_token_count_corrected):
                got = estimate(
                    text, tokenizer.tokenize, 4000, piece_size=200,
                    rng=random.Random(seed),
                )
                self.assertLess(abs(got - exact) / exact, 0.10)

    def test_correction_removes_the_cost_of_a_cut(self):
        # This stand-in adds one extra token to every call.
        def one_extra(text):
            return [0] * (len(text) // 10 + 1)

        text = "x" * 10000  # the exact count is 1001
        plain = estimate_token_count(text, one_extra, 1000, 100, random.Random(1))
        fixed = estimate_token_count_corrected(
            text, one_extra, 1000, 100, random.Random(1)
        )
        self.assertGreater(plain, 1080)  # about 100 extra tokens stay in
        self.assertLess(abs(fixed - 1001), 15)

    def test_short_last_slice(self):
        # Blocks of 2 leave a last block of one character, which has no inner cut.
        for seed in range(20):
            got = estimate_token_count_corrected(
                "x" * 5, lambda t: list(t) if t else [0], 4, 2, random.Random(seed)
            )
            self.assertEqual(got, 5)

    def test_standard_error_by_hand(self):
        # Four slices "xx", "xx", "yy", "yy". A y slice costs 0 and an x slice 2.
        text = "xxxxyyyy"

        def count_x(piece):
            return [1] * piece.count("x")

        seen = set()
        for seed in range(40):
            seen.add(estimate_with_error(text, count_x, 4, 2, random.Random(seed)))
        # Samples (2, 2), (0, 0) and (2, 0). For the last one the rate is 0.5,
        # the spread is 2 and the error is 4 * sqrt(0.5 * 2 / 2).
        rounded = {(round(a, 9), round(b, 9)) for a, b in seen}
        self.assertEqual(rounded, {(8.0, 0.0), (0.0, 0.0), (4.0, round(8 ** 0.5, 9))})

    def test_standard_error_covers_most_runs(self):
        rng = random.Random(9)
        text = "".join(rng.choice("xy") for _ in range(20000))
        exact = text.count("x")
        inside = 0
        for seed in range(400):
            value, error = estimate_with_error(
                text, lambda t: [1] * t.count("x"), 2000, 50, random.Random(seed)
            )
            inside += abs(value - exact) <= 2 * error
        self.assertGreater(inside, 360)
        self.assertLess(inside, 397)

    def test_random_source_is_optional(self):
        for estimate in self.ESTIMATORS:
            self.assertAlmostEqual(estimate("x" * 100, list, 20, 5), 100)

    def test_same_seed_gives_the_same_estimate(self):
        text = english_like(random.Random(10), 500)
        for estimate in self.ESTIMATORS:
            results = {
                estimate(text, str.split, 600, 100, random.Random(3)) for _ in range(3)
            }
            self.assertEqual(len(results), 1)

    def test_bad_arguments(self):
        for estimate in self.ESTIMATORS:
            for budget, piece_size in ((0, 5), (-1, 5), (1.5, 5), (True, 5), (9, 0), (9, -2),
                                       (9, 2.5), (9, True), (9, None)):
                with self.subTest(budget=budget, piece_size=piece_size):
                    with self.assertRaises(ValueError):
                        estimate("x" * 20, list, budget, piece_size)
        with self.assertRaises(ValueError):
            estimate_token_count_corrected("x" * 20, list, 3, 2)
        with self.assertRaises(ValueError):
            estimate_token_count_corrected("x" * 20, list, 10, 1)
        with self.assertRaises(ValueError):
            estimate_with_error("x" * 20, list, 9, 5)


if __name__ == "__main__":
    unittest.main()
