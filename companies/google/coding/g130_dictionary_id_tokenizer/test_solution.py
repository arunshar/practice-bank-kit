import random
import time
import unittest
from itertools import accumulate

from solution import (
    CompactTokenizer,
    StreamTokenizer,
    Tokenizer,
    best_total_score,
    first_listed_key,
    join_tokens,
    longest_key,
    tokenize,
)

THEATER = {"the": 1, "theater": 2, "a": 3}


def reference(text, dictionary, rule=longest_key):
    """Collect every key that fits at a position and keep the one the rule likes best."""
    tokens = []
    while text:
        fits = [(rule(key, place), len(key), key_id)
                for place, (key, key_id) in enumerate(dictionary.items())
                if text.startswith(key)]
        if fits:
            _, length, key_id = max(fits)
            tokens.append(key_id)
            text = text[length:]
        else:
            tokens.append(text[0])
            text = text[1:]
    return tokens


def stream(chunks, dictionary, rule=longest_key):
    tokenizer = StreamTokenizer(dictionary, rule)
    tokens = []
    for chunk in chunks:
        tokens += tokenizer.feed(chunk)
    return tokens + tokenizer.finish()


def random_case(rng):
    letters = rng.choice(["a", "ab", "abc"])
    keys = {"".join(rng.choices(letters, k=rng.randint(1, 6))) for _ in range(rng.randint(0, 8))}
    keys = rng.sample(sorted(keys), len(keys))  # a random dictionary order
    dictionary = {key: rng.randint(-3, 9) for key in keys}
    return "".join(rng.choices(letters + "x", k=rng.randint(0, 25))), dictionary


def some_rule(key, place):
    """A rule with many ties, so that the tie rule matters."""
    return key.count("a") % 2


class EncoderCases:
    """Cases for the base rule that every encoder must pass."""

    def encode(self, text, dictionary):
        raise NotImplementedError

    def test_source_example(self):
        self.assertEqual(self.encode("theater", THEATER), [2])

    def test_own_examples(self):
        self.assertEqual(self.encode("theatre!", THEATER), [1, 3, "t", "r", "e", "!"])
        pairs = {"ab": 7, "abc": 8, "c": 9}
        self.assertEqual(self.encode("abcabdc", pairs), [8, 7, "d", 9])

    def test_longest_choice_can_block_a_later_key(self):
        self.assertEqual(self.encode("abcd", {"ab": 1, "abc": 2, "cd": 3}), [2, "d"])

    def test_near_miss_goes_back(self):
        self.assertEqual(self.encode("theate", THEATER), [1, 3, "t", "e"])
        keys = {"abcde": 1, "ab": 2, "cdx": 3}
        self.assertEqual(self.encode("abcdx", keys), [2, 3])

    def test_key_at_the_end_and_whole_text(self):
        self.assertEqual(self.encode("xthe", THEATER), ["x", 1])
        self.assertEqual(self.encode("abc", {"abc": 5, "c": 6}), [5])

    def test_empty_text_and_empty_dictionary(self):
        self.assertEqual(self.encode("", THEATER), [])
        self.assertEqual(self.encode("a b", {}), ["a", " ", "b"])
        self.assertEqual(self.encode("", {}), [])

    def test_ids_zero_negative_and_shared(self):
        self.assertEqual(self.encode("abc", {"a": 0, "b": -4, "c": 0}), [0, -4, 0])

    def test_digit_in_the_text_stays_a_character(self):
        self.assertEqual(self.encode("1a", {"a": 1}), ["1", 1])

    def test_case_and_other_characters(self):
        keys = {"caf\u00e9": 4, "\U0001f600": 5}
        self.assertEqual(self.encode("caf\u00e9Caf\u00e9\U0001f600", keys), [4, "C", "a", "f", "\u00e9", 5])

    def test_bad_dictionaries(self):
        for bad in ({"": 1}, {3: 1}, {"a": "1"}, {"a": True}, {"a": None}, {"a": 1.0}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.encode("", bad)

    def test_random_against_reference(self):
        rng = random.Random(130)
        for _ in range(1500):
            text, dictionary = random_case(rng)
            self.assertEqual(self.encode(text, dictionary), reference(text, dictionary), (text, dictionary))


class TokenizeTests(EncoderCases, unittest.TestCase):
    def encode(self, text, dictionary):
        return tokenize(text, dictionary)

    def test_long_text(self):
        # Trying every end up to the end of the text would take minutes.
        self.assertEqual(tokenize("b" * 200_000, THEATER), ["b"] * 200_000)


class TokenizerTests(EncoderCases, unittest.TestCase):
    def encode(self, text, dictionary):
        return Tokenizer(dictionary).encode(text)

    def test_private_copy(self):
        keys = {"a": 1}
        tokenizer = Tokenizer(keys)
        keys["b"] = 2
        self.assertEqual(tokenizer.encode("ab"), [1, "b"])


class CompactTests(EncoderCases, unittest.TestCase):
    def encode(self, text, dictionary):
        return CompactTokenizer(dictionary).encode(text)

    def test_stored_pieces(self):
        self.assertLessEqual(CompactTokenizer({}).stored_pieces(), 1)
        # One piece per character would be far above these limits.
        self.assertLessEqual(CompactTokenizer({"a" * 5000: 1}).stored_pieces(), 2)
        self.assertLessEqual(CompactTokenizer(THEATER).stored_pieces(), 6)
        self.assertLessEqual(CompactTokenizer({"abcd": 1, "abxy": 2}).stored_pieces(), 4)

    def test_keys_that_split_a_longer_key_again_and_again(self):
        # The longest key comes first, and every later key ends inside it.
        keys = {"a" * k: k for k in range(40, 0, -1)}
        tokenizer = CompactTokenizer(keys)
        self.assertEqual(tokenizer.encode("a" * 97 + "b"), [40, 40, 17, "b"])
        self.assertLessEqual(tokenizer.stored_pieces(), 80)

    def test_stored_pieces_bound(self):
        rng = random.Random(131)
        for _ in range(500):
            _, dictionary = random_case(rng)
            if dictionary:
                self.assertLessEqual(CompactTokenizer(dictionary).stored_pieces(), 2 * len(dictionary))


class StreamWholeTests(EncoderCases, unittest.TestCase):
    def encode(self, text, dictionary):
        return stream([text], dictionary)


class RuleTests(unittest.TestCase):
    def encoders(self, dictionary, rule):
        changed = Tokenizer(dictionary)
        changed.change_rule(rule)
        return [
            Tokenizer(dictionary, rule).encode,
            changed.encode,
            CompactTokenizer(dictionary, rule).encode,
            lambda text: stream([text], dictionary, rule),
            lambda text: stream(list(text), dictionary, rule),
        ]

    def test_first_listed_key_wins(self):
        for encode in self.encoders(THEATER, first_listed_key):
            self.assertEqual(encode("theater"), [1, 3, "t", "e", "r"])
        for encode in self.encoders({"abc": 1, "ab": 2, "a": 3}, first_listed_key):
            self.assertEqual(encode("abcabxa"), [1, 2, "x", 3])
        for encode in self.encoders({"b": 1, "ab": 2, "a": 3, "abc": 4}, first_listed_key):
            self.assertEqual(encode("abcb"), [2, "c", 1])

    def test_short_winner_leaves_a_longer_rest(self):
        # The rule prefers "a", so the long near miss "abab" falls apart into many tokens.
        keys = {"a": 1, "ba": 2, "ababx": 3, "bab": 4}
        for encode in self.encoders(keys, first_listed_key):
            self.assertEqual(encode("ababx"), [1, 2, "b", "x"])
            self.assertEqual(encode("ababab"), [1, 2, 2, "b"])

    def test_a_tie_goes_to_the_longer_key(self):
        for encode in self.encoders({"a": 1, "abc": 2, "ab": 3}, lambda key, place: 0):
            self.assertEqual(encode("abcab"), [2, 3])

    def test_rule_can_change_back(self):
        tokenizer = Tokenizer(THEATER)
        tokenizer.change_rule(first_listed_key)
        tokenizer.change_rule(longest_key)
        self.assertEqual(tokenizer.encode("theater"), [2])

    def test_random_against_reference(self):
        rng = random.Random(132)
        for _ in range(800):
            text, dictionary = random_case(rng)
            for rule in (first_listed_key, some_rule):
                want = reference(text, dictionary, rule)
                for encode in self.encoders(dictionary, rule):
                    self.assertEqual(encode(text), want, (text, dictionary))


class StreamTests(unittest.TestCase):
    def test_tokens_wait_only_while_needed(self):
        tokenizer = StreamTokenizer(THEATER)
        self.assertEqual(tokenizer.feed("the"), [])  # "theater" is still possible
        self.assertEqual(tokenizer.feed("ate"), [])
        self.assertEqual(tokenizer.feed("r"), [2])
        self.assertEqual(tokenizer.feed("x"), ["x"])
        self.assertEqual(tokenizer.feed("theat"), [])
        self.assertEqual(tokenizer.feed("!"), [1, 3, "t", "!"])
        self.assertEqual(tokenizer.feed(""), [])
        self.assertEqual(tokenizer.feed("the"), [])
        self.assertEqual(tokenizer.finish(), [1])

    def test_nothing_waits_after_the_last_possible_key(self):
        tokenizer = StreamTokenizer({"ab": 1, "abc": 2, "c": 3}, first_listed_key)
        self.assertEqual(tokenizer.feed("ab"), [])
        self.assertEqual(tokenizer.feed("c"), [1, 3])
        self.assertEqual(tokenizer.finish(), [])

    def test_closed_stream(self):
        tokenizer = StreamTokenizer(THEATER)
        self.assertEqual(tokenizer.finish(), [])
        with self.assertRaises(ValueError):
            tokenizer.feed("a")
        with self.assertRaises(ValueError):
            tokenizer.finish()

    def test_random_chunks(self):
        rng = random.Random(133)
        for _ in range(1500):
            text, dictionary = random_case(rng)
            cuts = list(accumulate(rng.randint(0, 5) for _ in range(6)))
            chunks = [text[a:b] for a, b in zip([0] + cuts, cuts + [len(text)])]
            for rule in (longest_key, first_listed_key, some_rule):
                self.assertEqual(stream(chunks, dictionary, rule), reference(text, dictionary, rule))

    def test_long_near_miss(self):
        # Reading the waiting text again at each step would take minutes.
        keys = {"a": 1, "a" * 20_000 + "b": 2}
        begin = time.perf_counter()
        self.assertEqual(stream(["a" * 60_000], keys), [1] * 60_000)
        self.assertLess(time.perf_counter() - begin, 4)


class JoinTests(unittest.TestCase):
    def test_join(self):
        self.assertEqual(join_tokens([1, 3, "t", "!"]), "13t!")
        self.assertEqual(join_tokens([]), "")

    def test_joined_text_can_be_ambiguous(self):
        for tokens in ([12], [1, 2], ["1", 2], ["1", "2"]):
            self.assertEqual(join_tokens(tokens), "12")


def best_by_all_splits(text, scores):
    """Try every way to cut the text into pieces."""
    if not text:
        return 0
    return max(scores.get(text[:i], 0 if i == 1 else float("-inf")) + best_by_all_splits(text[i:], scores)
               for i in range(1, len(text) + 1))


class TotalScoreTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_total_score("abcd", {"ab": 2, "abc": 3, "cd": 2}), 4)
        self.assertEqual(best_total_score("abcd", {}), 0)
        self.assertEqual(best_total_score("", {"a": 1}), 0)

    def test_a_key_with_a_bad_score_can_be_left_out(self):
        self.assertEqual(best_total_score("aba", {"a": -5, "b": 1}), 1)

    def test_bad_keys(self):
        for bad in ({"": 1}, {3: 1}):
            with self.assertRaises(ValueError):
                best_total_score("a", bad)

    def test_random_against_all_splits(self):
        rng = random.Random(134)
        for _ in range(300):
            text = "".join(rng.choices("ab", k=rng.randint(0, 9)))
            scores = {"".join(rng.choices("ab", k=rng.randint(1, 4))): rng.randint(1, 9) for _ in range(5)}
            self.assertEqual(best_total_score(text, scores), best_by_all_splits(text, scores))


if __name__ == "__main__":
    unittest.main()
