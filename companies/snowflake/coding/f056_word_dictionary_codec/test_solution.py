"""Tests for f056. They check behavior and size, and never a fixed text format."""

import itertools
import random
import unittest

from solution import (
    build_trie,
    contains,
    deserialize,
    deserialize_any,
    deserialize_compact,
    iter_words,
    serialize,
    serialize_any,
    serialize_compact,
)

EXAMPLES = [
    ["dog", "cart", "car", "care"],
    ["snow"],
    ["b", "ab", "a"],
    ["to", "tea", "ted", "ten", "i", "in", "inn"],
    [],
    [""],
    ["a", ""],
]
LOWERCASE_CODECS = [
    (serialize, deserialize),
    (serialize_compact, deserialize_compact),
]
ALL_CODECS = LOWERCASE_CODECS + [(serialize_any, deserialize_any)]


def count_prefixes(words):
    """Count the different non-empty prefixes, straight from the definition."""
    return len({w[:i] for w in words for i in range(1, len(w) + 1)})


def random_words(rng, alphabet, most_words, longest):
    size = rng.randint(0, most_words)
    words = list({"".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))
                  for _ in range(size)})
    rng.shuffle(words)
    return words


class RoundTrip(unittest.TestCase):
    def test_examples(self):
        for encode, decode in ALL_CODECS:
            for words in EXAMPLES:
                with self.subTest(codec=encode.__name__, words=words):
                    text = encode(words)
                    self.assertIsInstance(text, str)
                    self.assertEqual(decode(text), sorted(words))

    def test_first_example_literal(self):
        self.assertEqual(deserialize(serialize(["dog", "cart", "car", "care"])),
                         ["car", "care", "cart", "dog"])

    def test_input_is_not_changed(self):
        words = ["b", "a"]
        for encode, _ in ALL_CODECS:
            encode(words)
            self.assertEqual(words, ["b", "a"])

    def test_input_order_does_not_matter(self):
        for encode, _ in ALL_CODECS:
            texts = {encode(list(p)) for p in itertools.permutations(["a", "ab", "b", ""])}
            self.assertEqual(len(texts), 1)

    def test_every_small_dictionary(self):
        pool = ["", "a", "b", "aa", "ab", "ba", "bb"]
        for encode, decode in ALL_CODECS:
            seen = set()
            for bits in range(1 << len(pool)):
                words = [w for i, w in enumerate(pool) if bits >> i & 1]
                text = encode(words)
                self.assertEqual(decode(text), sorted(words))
                seen.add(text)
            self.assertEqual(len(seen), 1 << len(pool))

    def test_random_against_sorted(self):
        rng = random.Random(56)
        for _ in range(400):
            words = random_words(rng, rng.choice(["ab", "abc", "xyz", "az"]), 30, 12)
            for encode, decode in ALL_CODECS:
                self.assertEqual(decode(encode(words)), sorted(words))

    def test_full_alphabet(self):
        words = [a + b for a in "abcdefghijklmnopqrstuvwxyz"
                 for b in "abcdefghijklmnopqrstuvwxyz"]
        for encode, decode in ALL_CODECS:
            self.assertEqual(decode(encode(words[::-1])), words)

    def test_very_long_words(self):
        words = ["a" * 100_000, "a" * 99_999 + "b", "b" * 12_345]
        for encode, decode in ALL_CODECS:
            self.assertEqual(decode(encode(words)), sorted(words))


class Size(unittest.TestCase):
    def check(self, words):
        prefixes = count_prefixes(words)
        digits = len(str(max(map(len, words), default=0)))
        base = len(serialize(words))
        compact = len(serialize_compact(words))
        self.assertLessEqual(base, 3 * prefixes + 1)
        self.assertLessEqual(compact, prefixes + len(words) * digits)
        self.assertLessEqual(compact, base)

    def test_examples(self):
        for words in EXAMPLES:
            with self.subTest(words=words):
                self.check(words)

    def test_random(self):
        rng = random.Random(5)
        for _ in range(300):
            self.check(random_words(rng, "abc", 40, 15))

    def test_shared_prefix_is_stored_once(self):
        self.check(["s" * 1000 + c for c in "abcdefghijklmnopqrstuvwxyz"])


    def test_word_lengths_around_powers_of_ten(self):
        # The number of digits in a length changes at each of these sizes.
        for n in (9, 10, 11, 99, 100, 101, 999, 1000):
            words = ["a" * n, "a" * (n - 1) + "b", "b"]
            with self.subTest(n=n):
                self.check(words)
                for encode, decode in ALL_CODECS:
                    self.assertEqual(decode(encode(words)), sorted(words))


class BadInput(unittest.TestCase):
    def test_repeated_word(self):
        for encode, _ in ALL_CODECS:
            for words in (["a", "b", "a"], ["", ""]):
                with self.assertRaises(ValueError):
                    encode(words)

    def test_not_a_collection_of_strings(self):
        for encode, _ in ALL_CODECS:
            for words in ("abc", "", [1], [None], [b"a"], [["a"]]):
                with self.subTest(codec=encode.__name__, words=words):
                    with self.assertRaises(ValueError):
                        encode(words)

    def test_only_a_to_z_in_the_lowercase_codecs(self):
        for encode, _ in LOWERCASE_CODECS:
            for word in ("Ab", "a b", "a1", "a*", "a^", "a\\", "\u00e9", "a\u0663", "`", "{"):
                with self.subTest(codec=encode.__name__, word=word):
                    with self.assertRaises(ValueError):
                        encode(["ok", word])

    def test_text_must_be_a_string(self):
        for _, decode in ALL_CODECS:
            for text in (None, 5, b"a", ["a"]):
                with self.assertRaises(ValueError):
                    decode(text)

    def test_foreign_characters(self):
        for encode, decode in LOWERCASE_CODECS:
            text = encode(["ab", "b"])
            used = set("".join(encode(words) for words in EXAMPLES))
            # A format may choose its own marks, so skip the characters it uses.
            for char in sorted({"A", "\u00e9", "\u0663", "\u00b2", "\n"} - used):
                for cut in range(len(text) + 1):
                    with self.assertRaises(ValueError):
                        decode(text[:cut] + char + text[cut:])

    def assert_rejected_or_exact(self, encode, decode, text):
        """A text is either refused, or it is what encode gives for its words."""
        try:
            words = decode(text)
        except ValueError:
            return False
        self.assertEqual(encode(words), text)
        return True

    def test_every_short_text(self):
        for encode, decode in ALL_CODECS:
            # Only characters that the codec itself writes, plus one digit zero.
            used = sorted(set(encode(["", "a", "ab", "b"])) | {"0"})
            accepted = 0
            for size in range(7):
                if len(used) ** size > 20_000:
                    break
                for chars in itertools.product(used, repeat=size):
                    accepted += self.assert_rejected_or_exact(encode, decode, "".join(chars))
            self.assertGreater(accepted, 0)

    def test_damaged_texts(self):
        rng = random.Random(560)
        for encode, decode in ALL_CODECS:
            for _ in range(500):
                words = random_words(rng, "abc", 12, 12)
                text = encode(words)
                i = rng.randint(0, len(text))
                j = rng.randint(i, len(text))
                extra = rng.choice(text) if text else "a"
                for damaged in (text[:i], text[i:], text[:i] + text[j:],
                                text[:i] + extra + text[i:],
                                text[:i] + extra + text[i + 1:], text + text):
                    self.assert_rejected_or_exact(encode, decode, damaged)

    def test_one_character_inserted_into_a_longer_text(self):
        words = ["abcdefghijkl", "abcdefghijkm", "b"]
        for encode, decode in ALL_CODECS:
            text = encode(words)
            for char in sorted(set(text) | {"0"}):
                for cut in range(len(text) + 1):
                    self.assert_rejected_or_exact(
                        encode, decode, text[:cut] + char + text[cut:])

    def test_long_digit_runs_finish_quickly(self):
        for encode, decode in LOWERCASE_CODECS:
            for tail in ("9" * 5000, "0" * 5000, "9" * 12):
                self.assert_rejected_or_exact(encode, decode, "a" + tail)


class Chunks(unittest.TestCase):
    def test_any_cut(self):
        rng = random.Random(8)
        for _ in range(200):
            words = random_words(rng, "abc", 15, 8)
            text = serialize(words)
            chunks, i = [], 0
            while i < len(text):
                step = rng.randint(0, 4)
                chunks.append(text[i:i + step])
                i += step
            self.assertEqual(list(iter_words(chunks)), sorted(words))

    def test_no_chunks(self):
        self.assertEqual(list(iter_words([])), [])
        self.assertEqual(list(iter_words(iter(["", ""]))), [])

    def test_first_word_before_the_end(self):
        text = serialize(["a", "b", "c"])
        read = []

        def source():
            for char in text:
                read.append(char)
                yield char

        self.assertEqual(next(iter_words(source())), "a")
        self.assertLess(len(read), len(text))

    def test_missing_end(self):
        with self.assertRaises(ValueError):
            list(iter_words([serialize(["snow"])[:-1]]))

    def test_chunk_must_be_a_string(self):
        with self.assertRaises(ValueError):
            list(iter_words([None]))


class AnyCharacters(unittest.TestCase):
    def test_marks_and_unicode(self):
        words = ["*", "^", "\\", "\\*", "**", "^\\^", "a,b", "a\nb", "\0", "0", "12",
                 "\u00e9", "\u96ea", "\U0001f600", "Snow", "snow", "", " "]
        self.assertEqual(deserialize_any(serialize_any(words)), sorted(words))

    def test_random(self):
        rng = random.Random(31)
        for _ in range(500):
            words = random_words(rng, "*^\\0#a\u96ea", 20, 6)
            self.assertEqual(deserialize_any(serialize_any(words)), sorted(words))

    def test_every_short_text(self):
        for size in range(7):
            for chars in itertools.product("*^\\a", repeat=size):
                text = "".join(chars)
                try:
                    words = deserialize_any(text)
                except ValueError:
                    continue
                self.assertEqual(serialize_any(words), text)


class Lookup(unittest.TestCase):
    def test_example(self):
        text = serialize(["car", "care", "cart", "dog"])
        for word in ("car", "care", "cart", "dog"):
            self.assertTrue(contains(text, word))
        for word in ("", "c", "ca", "cat", "cars", "carte", "do", "dogs", "og", "*", "^", "Car"):
            self.assertFalse(contains(text, word), word)

    def test_empty_word(self):
        self.assertFalse(contains(serialize([]), ""))
        self.assertTrue(contains(serialize([""]), ""))
        self.assertTrue(contains(serialize(["", "a"]), ""))

    def test_random_against_set(self):
        rng = random.Random(77)
        queries = ["".join(p) for n in range(5) for p in itertools.product("abc", repeat=n)]
        for _ in range(100):
            words = random_words(rng, "abc", 25, 5)
            text, known = serialize(words), set(words)
            for query in queries:
                self.assertEqual(contains(text, query), query in known)

    def test_repeated_letters_do_not_match_across_branches(self):
        # Each missing word can be put together from letters of two branches.
        text = serialize(["aab", "abab", "ba", "bbb"])
        for word in ("aab", "abab", "ba", "bbb"):
            self.assertTrue(contains(text, word), word)
        for word in ("a", "ab", "aa", "aba", "abb", "aabab", "bab", "bb", "bbbb", "b"):
            self.assertFalse(contains(text, word), word)

    def test_arguments_must_be_strings(self):
        for args in ((None, "a"), (serialize(["a"]), None)):
            with self.assertRaises(ValueError):
                contains(*args)


class Trie(unittest.TestCase):
    def test_shape(self):
        root = build_trie(["ab", "a"])
        self.assertFalse(root.is_word)
        self.assertEqual(set(root.children), {"a"})
        self.assertTrue(root.children["a"].is_word)
        self.assertEqual(set(root.children["a"].children), {"b"})
        self.assertTrue(root.children["a"].children["b"].is_word)
        self.assertEqual(root.children["a"].children["b"].children, {})


if __name__ == "__main__":
    unittest.main()
