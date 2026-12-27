"""Tests for n008. The reference method in this file is slow and simple."""

import itertools
import random
import unittest
from concurrent.futures import ThreadPoolExecutor

from solution import (
    UNK,
    StreamTokenizer,
    Tokenizer,
    balanced_batches,
    collapse_unknown,
    detokenize,
    tokenize,
    tokenize_many,
    tokenize_merged,
)

VOCAB = {"app": 1, "apple": 2, "UNK": -1}


def reference(text, vocab):
    """Collect every token that starts here and keep the longest one."""
    ids = []
    while text:
        fits = [t for t in vocab if t != "UNK" and text.startswith(t)]
        best = max(fits, key=len, default=None)
        ids.append(vocab["UNK"] if best is None else vocab[best])
        text = text[1 if best is None else len(best):]
    return ids


def reference_merged(text, vocab):
    ids = []
    for token_id, run in itertools.groupby(reference(text, vocab)):
        ids += [token_id] if token_id == vocab["UNK"] else list(run)
    return ids


def shipped_tokenize(text, vocab):
    """The faulty shortest-match code of the bug-hunt variant (rebuilt)."""
    ids, key = [], ""
    for char in text:
        key += char
        if key in vocab:
            ids.append(vocab[key])
            key = ""
    if key:
        ids.append(vocab["UNK"])
    return ids


def stream(chunks, vocab, merge_unknown=False):
    tokenizer = StreamTokenizer(vocab, merge_unknown)
    ids = []
    for chunk in chunks:
        ids += tokenizer.feed(chunk)
    return ids + tokenizer.finish()


def random_case(rng):
    alphabet = rng.choice(["a", "ab", "abc", "UNK", "a\u00e9\u20ac\U0001f600"])
    words = {
        "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 6)))
        for _ in range(rng.randint(0, 8))
    } - {"UNK"}
    ids = rng.sample(range(-20, 21), len(words) + 1)
    vocab = dict(zip(sorted(words) + ["UNK"], ids))
    text = "".join(rng.choice(alphabet + "x") for _ in range(rng.randint(0, 25)))
    return text, vocab


class TokenizeCases:
    """Cases that every whole-text encoder must pass."""

    def encode(self, text, vocab):
        raise NotImplementedError

    def test_source_examples(self):
        self.assertEqual(self.encode("apple", VOCAB), [2])
        self.assertEqual(self.encode("bbb", VOCAB), [-1, -1, -1])
        self.assertEqual(self.encode("appbbbapp", VOCAB), [1, -1, -1, -1, 1])

    def test_bug_hunt_input_without_unk(self):
        self.assertEqual(self.encode("ab", {"a": 1, "ab": 2}), [2])

    def test_empty_text(self):
        self.assertEqual(self.encode("", VOCAB), [])
        self.assertEqual(self.encode("", {}), [])

    def test_only_unk_in_vocab(self):
        self.assertEqual(self.encode("UNK", {"UNK": 0}), [0, 0, 0])

    def test_sentinel_never_matches(self):
        vocab = {"app": 1, "UN": 5, "UNK": -1}
        self.assertEqual(self.encode("UNKapp", vocab), [5, -1, 1])
        self.assertEqual(self.encode("UNK", {"long": 1, "UNK": -1}), [-1] * 3)

    def test_token_that_contains_the_sentinel_text(self):
        vocab = {"UNKNOWN": 7, "UNK": -1}
        self.assertEqual(self.encode("UNKNOWNUNK", vocab), [7, -1, -1, -1])

    def test_falls_back_to_shorter_token(self):
        self.assertEqual(self.encode("appl", VOCAB), [1, -1])
        self.assertEqual(self.encode("applapple", VOCAB), [1, -1, 2])

    def test_greedy_choice_is_kept(self):
        vocab = {"ab": 1, "abc": 2, "cd": 3, "UNK": -1}
        self.assertEqual(self.encode("abcd", vocab), [2, -1])

    def test_id_zero_is_a_real_id(self):
        self.assertEqual(self.encode("aab", {"a": 0, "UNK": 9}), [0, 0, 9])

    def test_composed_and_decomposed_letters_differ(self):
        vocab = {"\u00e9": 1, "e": 2, "UNK": -1}
        self.assertEqual(self.encode("\u00e9e\u0301", vocab), [1, 2, -1])

    def test_several_falls_after_one_near_miss(self):
        # The first token fails at its last letter, and the rest splits in three.
        vocab = {"abcdef": 1, "ab": 2, "cde": 3, "cdeg": 4, "d": 5, "UNK": -1}
        self.assertEqual(self.encode("abcdex", vocab), [2, 3, -1])
        self.assertEqual(self.encode("abcdeg", vocab), [2, 4])
        self.assertEqual(self.encode("abcdabcde", vocab), [2, -1, 5, 2, 3])

    def test_longest_token_ends_at_text_end(self):
        self.assertEqual(self.encode("xapple", VOCAB), [-1, 2])

    def test_case_space_and_non_ascii(self):
        vocab = {"caf\u00e9": 4, " ": 5, "UNK": -1}
        self.assertEqual(self.encode("caf\u00e9 Caf\u00e9", vocab), [4, 5, -1, -1, -1, -1])

    def test_missing_unk_raises_only_when_needed(self):
        self.assertEqual(self.encode("aa", {"a": 1}), [1, 1])
        with self.assertRaises(ValueError):
            self.encode("ab", {"a": 1})

    def test_invalid_vocab(self):
        for bad in (
            {"": 1, "UNK": -1},
            {3: 1, "UNK": -1},
            {"a": True, "UNK": -1},
            {"a": "1", "UNK": -1},
            {"a": 1, "b": 1, "UNK": -1},
            {"a": -1, "UNK": -1},
        ):
            with self.subTest(vocab=bad), self.assertRaises(ValueError):
                self.encode("", bad)

    def test_random_against_reference(self):
        rng = random.Random(8)
        for _ in range(3000):
            text, vocab = random_case(rng)
            self.assertEqual(self.encode(text, vocab), reference(text, vocab), (text, vocab))


class TestTokenize(TokenizeCases, unittest.TestCase):
    def encode(self, text, vocab):
        return tokenize(text, vocab)

    def test_long_text(self):
        # A scan to the end of the text at each position would take minutes.
        self.assertEqual(tokenize("b" * 200_000, VOCAB), [-1] * 200_000)


class TestTokenizer(TokenizeCases, unittest.TestCase):
    def encode(self, text, vocab):
        return Tokenizer(vocab).encode(text)

    def test_reuse_and_private_copy(self):
        vocab = dict(VOCAB)
        tokenizer = Tokenizer(vocab)
        vocab["b"] = 3
        self.assertEqual(tokenizer.encode("apple"), [2])
        self.assertEqual(tokenizer.encode("b"), [-1])

    def test_very_long_token(self):
        word = "a" * 5000
        self.assertEqual(Tokenizer({word: 1, "UNK": -1}).encode(word), [1])


class TestStreamAsWhole(TokenizeCases, unittest.TestCase):
    def encode(self, text, vocab):
        return stream([text.encode("utf-8")], vocab)


class TestMerge(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(tokenize_merged("appbbbapp", VOCAB), [1, -1, 1])
        self.assertEqual(collapse_unknown([1, -1, -1, -1, 1], -1), [1, -1, 1])

    def test_only_unknown_ids_are_merged(self):
        self.assertEqual(tokenize_merged("appapp", VOCAB), [1, 1])
        self.assertEqual(collapse_unknown([1, 1, 0, 0, 1], 0), [1, 1, 0, 1])

    def test_separate_runs_stay_separate(self):
        self.assertEqual(tokenize_merged("bbappbb", VOCAB), [-1, 1, -1])

    def test_unknown_id_need_not_be_minus_one(self):
        self.assertEqual(tokenize_merged("bbab", {"a": -1, "UNK": 0}), [0, -1, 0])

    def test_empty(self):
        self.assertEqual(tokenize_merged("", VOCAB), [])
        self.assertEqual(collapse_unknown([], -1), [])

    def test_errors(self):
        with self.assertRaises(ValueError):
            tokenize_merged("b", {"a": 1})
        with self.assertRaises(ValueError):
            tokenize_merged("a", {"a": -1, "UNK": -1})

    def test_input_is_not_changed(self):
        ids = [-1, -1]
        collapse_unknown(ids, -1)
        self.assertEqual(ids, [-1, -1])

    def test_random_against_reference(self):
        rng = random.Random(9)
        for _ in range(2000):
            text, vocab = random_case(rng)
            want = reference_merged(text, vocab)
            self.assertEqual(tokenize_merged(text, vocab), want)
            self.assertEqual(collapse_unknown(tokenize(text, vocab), vocab["UNK"]), want)


class TestDetokenize(unittest.TestCase):
    def test_round_trip_without_unknowns(self):
        vocab = {"a": 1, "ab": 2}
        self.assertEqual(detokenize(tokenize("aabab", vocab), vocab), "aabab")

    def test_unknown_text(self):
        self.assertEqual(detokenize([1, -1, 2], VOCAB), "appUNKapple")
        self.assertEqual(detokenize([1, -1, 2], VOCAB, "?"), "app?apple")

    def test_empty(self):
        self.assertEqual(detokenize([], VOCAB), "")

    def test_id_that_is_not_listed(self):
        for bad in (-2, 0, 3):
            with self.subTest(token_id=bad), self.assertRaises(ValueError):
                detokenize([1, bad], VOCAB)
        with self.assertRaises(ValueError):
            detokenize([-1], {"a": 1})

    def test_shared_id_is_rejected(self):
        with self.assertRaises(ValueError):
            detokenize([1], {"a": 1, "b": 1})

    def test_random_round_trip(self):
        rng = random.Random(10)
        for _ in range(500):
            text, vocab = random_case(rng)
            ids = tokenize(text, vocab)
            if vocab["UNK"] not in ids:
                self.assertEqual(detokenize(ids, vocab), text)


class TestBugHunt(unittest.TestCase):
    """The faulty code fails on inputs that tokenize handles."""

    def test_shortest_match_breaks(self):
        with self.assertRaises(KeyError):
            shipped_tokenize("ab", {"a": 1, "ab": 2})
        self.assertEqual(shipped_tokenize("ab", {"a": 1, "ab": 2, "UNK": -1}), [1, -1])
        self.assertEqual(tokenize("ab", {"a": 1, "ab": 2, "UNK": -1}), [2])

    def test_one_unknown_swallows_the_rest(self):
        self.assertEqual(shipped_tokenize("bappapp", VOCAB), [-1])
        self.assertEqual(tokenize("bappapp", VOCAB), [-1, 1, 1])


class TestStream(unittest.TestCase):
    def test_ids_come_out_as_soon_as_they_are_settled(self):
        tokenizer = StreamTokenizer(VOCAB)
        self.assertEqual(tokenizer.feed(b"app"), [])  # "apple" is possible.
        self.assertEqual(tokenizer.feed(b"l"), [])
        self.assertEqual(tokenizer.feed(b"e"), [2])  # Nothing is longer.
        self.assertEqual(tokenizer.feed(b"b"), [-1])
        self.assertEqual(tokenizer.feed(b"appl"), [])
        self.assertEqual(tokenizer.feed(b"x"), [1, -1, -1])
        self.assertEqual(tokenizer.feed(b"app"), [])
        self.assertEqual(tokenizer.finish(), [1])

    def test_leftover_text_can_start_a_new_token(self):
        vocab = {"ab": 1, "abcde": 2, "cdx": 3, "UNK": -1}
        tokenizer = StreamTokenizer(vocab)
        self.assertEqual(tokenizer.feed(b"abcd"), [])
        self.assertEqual(tokenizer.feed(b"x"), [1, 3])
        self.assertEqual(tokenizer.finish(), [])

    def test_character_split_across_chunks(self):
        vocab = {"\u20ac": 1, "UNK": -1}
        self.assertEqual(stream([b"\xe2", b"\x82", b"\xac\xe2\x82", b"\xac"], vocab), [1, 1])

    def test_one_unknown_per_character(self):
        self.assertEqual(stream(["\u20ac".encode("utf-8")], VOCAB), [-1])

    def test_merge_crosses_chunks(self):
        self.assertEqual(stream([b"b", b"b", b"app", b"b", b"", b"b"], VOCAB, True), [-1, 1, -1])

    def test_empty_stream(self):
        self.assertEqual(stream([], VOCAB), [])
        self.assertEqual(stream([b"", b""], VOCAB), [])

    def test_bad_bytes(self):
        with self.assertRaises(ValueError):
            StreamTokenizer(VOCAB).feed(b"\xff")
        tokenizer = StreamTokenizer(VOCAB)
        self.assertEqual(tokenizer.feed(b"\xe2\x82"), [])
        with self.assertRaises(ValueError):
            tokenizer.finish()

    def test_closed_stream(self):
        tokenizer = StreamTokenizer(VOCAB)
        tokenizer.finish()
        with self.assertRaises(ValueError):
            tokenizer.feed(b"app")
        with self.assertRaises(ValueError):
            tokenizer.finish()

    def test_random_chunks(self):
        rng = random.Random(11)
        for _ in range(3000):
            text, vocab = random_case(rng)
            data = text.encode("utf-8")
            cuts = sorted(rng.randint(0, len(data)) for _ in range(rng.randint(0, 6)))
            edges = [0] + cuts + [len(data)]
            chunks = [data[a:b] for a, b in zip(edges, edges[1:])]
            self.assertEqual(stream(chunks, vocab), reference(text, vocab))
            self.assertEqual(stream(chunks, vocab, True), reference_merged(text, vocab))

    def test_long_near_miss(self):
        # Reading the pending text again at each step would take minutes.
        vocab = {"a": 1, "a" * 20_000 + "b": 2, "UNK": -1}
        self.assertEqual(stream([b"a" * 60_000], vocab), [1] * 60_000)


class TestBatches(unittest.TestCase):
    def test_every_index_once(self):
        batches = balanced_batches([5, 0, 3, 3, 9], 3)
        self.assertEqual(len(batches), 3)
        self.assertEqual(sorted(i for batch in batches for i in batch), [0, 1, 2, 3, 4])
        for batch in batches:
            self.assertEqual(batch, sorted(batch))

    def test_one_long_text_does_not_share(self):
        batches = balanced_batches([1, 1, 100, 1, 1], 2)
        self.assertIn([2], batches)

    def test_more_batches_than_items(self):
        self.assertEqual(sorted(balanced_batches([4], 3)), [[], [], [0]])
        self.assertEqual(balanced_batches([], 2), [[], []])

    def test_errors(self):
        for sizes, count in (([1], 0), ([1], -1), ([1, -1], 2)):
            with self.subTest(sizes=sizes, count=count), self.assertRaises(ValueError):
                balanced_batches(sizes, count)

    def test_largest_total_bound(self):
        rng = random.Random(12)
        for _ in range(150):
            sizes = [rng.randint(0, 12) for _ in range(rng.randint(1, 6))]
            count = rng.randint(1, 3)
            best = min(
                max(sum(s for s, b in zip(sizes, pick) if b == k) for k in range(count))
                for pick in itertools.product(range(count), repeat=len(sizes))
            )
            got = max(sum(sizes[i] for i in batch) for batch in balanced_batches(sizes, count))
            self.assertLessEqual(3 * got, 4 * best)


class TestTokenizeMany(unittest.TestCase):
    TEXTS = ["apple", "", "bbb", "appbbbapp", "app", "appleapple"]

    def test_input_order_is_kept(self):
        want = [reference(text, VOCAB) for text in self.TEXTS]
        for count in (1, 2, 4, 10):
            self.assertEqual(tokenize_many(self.TEXTS, VOCAB, count), want)

    def test_with_an_executor(self):
        want = [reference(text, VOCAB) for text in self.TEXTS]
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(tokenize_many(self.TEXTS, VOCAB, 3, pool.map), want)

    def test_no_texts_and_errors(self):
        self.assertEqual(tokenize_many([], VOCAB, 2), [])
        with self.assertRaises(ValueError):
            tokenize_many(["a"], VOCAB, 0)
        with self.assertRaises(ValueError):
            tokenize_many([], {"": 1}, 1)


class TestValidVocab(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(UNK, "UNK")
        self.assertEqual(tokenize("", VOCAB), [])
        self.assertEqual(tokenize("", {}), [])


if __name__ == "__main__":
    unittest.main()
