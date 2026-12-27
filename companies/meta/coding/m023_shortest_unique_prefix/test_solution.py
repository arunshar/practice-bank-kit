"""Tests for m023: shortest unique prefix for every word."""
import random
import unittest

from solution import (
    WordRegistry,
    shortest_unique_prefixes,
    shortest_unique_prefixes_or_none,
    shortest_unique_prefixes_or_word,
)


def brute_force(words):
    """Check every prefix of every word against every other entry."""
    result = []
    for i, word in enumerate(words):
        others = words[:i] + words[i + 1:]
        answer = None
        for length in range(1, len(word) + 1):
            prefix = word[:length]
            if not any(other.startswith(prefix) for other in others):
                answer = prefix
                break
        result.append(answer)
    return result


def random_words(rng, alphabet, count, shortest, longest):
    return [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(shortest, longest)))
        for _ in range(count)
    ]


class BaseProblemTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            shortest_unique_prefixes(["zebra", "dog", "duck", "dove"]),
            ["z", "dog", "du", "dov"],
        )

    def test_single_word_needs_one_letter(self):
        self.assertEqual(shortest_unique_prefixes(["zebra"]), ["z"])

    def test_whole_word_can_be_the_answer(self):
        self.assertEqual(shortest_unique_prefixes(["ab", "ac"]), ["ab", "ac"])

    def test_input_order_is_kept(self):
        self.assertEqual(shortest_unique_prefixes(["b", "a"]), ["b", "a"])

    def test_empty_list(self):
        self.assertEqual(shortest_unique_prefixes([]), [])

    def test_shared_ending_does_not_matter(self):
        self.assertEqual(shortest_unique_prefixes(["xing", "ying"]), ["x", "y"])

    def test_case_and_other_alphabets(self):
        words = ["Dog", "dog", "1st", "1nd", "\u00e9t\u00e9", "\u00e9cole"]
        self.assertEqual(
            shortest_unique_prefixes(words),
            ["D", "d", "1s", "1n", "\u00e9t", "\u00e9c"],
        )

    def test_input_is_unchanged(self):
        words = ["zebra", "dog", "duck", "dove"]
        shortest_unique_prefixes(words)
        self.assertEqual(words, ["zebra", "dog", "duck", "dove"])

    def test_broken_promise_raises(self):
        for words in (["dog", "dogma"], ["dogma", "dog"], ["dog", "dog"], ["", "a"], [""]):
            with self.subTest(words=words), self.assertRaises(ValueError):
                shortest_unique_prefixes(words)

    def test_wrong_types_raise(self):
        for words in (["dog", 3], [None], [["d"]], "dog"):
            for function in (
                shortest_unique_prefixes,
                shortest_unique_prefixes_or_none,
                shortest_unique_prefixes_or_word,
            ):
                with self.subTest(words=words, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(words)

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        valid = 0
        for _ in range(3000):
            words = random_words(rng, "abc", rng.randint(0, 6), 1, 6)
            expected = brute_force(words)
            if None in expected:
                with self.assertRaises(ValueError):
                    shortest_unique_prefixes(words)
            else:
                valid += 1
                self.assertEqual(shortest_unique_prefixes(words), expected)
        self.assertGreater(valid, 500)

    def test_large_input(self):
        # 200 words of 1000 letters that differ only in the last 8 letters.
        words = ["a" * 992 + format(i, "08b").replace("0", "x").replace("1", "y")
                 for i in range(200)]
        result = shortest_unique_prefixes(words)
        self.assertEqual(len(result), 200)
        self.assertEqual(result[0], words[0])
        # Words 198 and 199 differ only in the last letter.
        self.assertEqual(result[199], words[199])

    def test_ten_thousand_words(self):
        words = [format(i, "05d") + "z" * 15 for i in range(10000)]
        self.assertEqual(shortest_unique_prefixes(words), [w[:5] for w in words])

    def test_very_long_words(self):
        stem = "a" * 50000
        self.assertEqual(
            shortest_unique_prefixes([stem + "b", stem + "c"]),
            [stem + "b", stem + "c"],
        )


class NoPromiseTests(unittest.TestCase):
    def test_contained_word(self):
        words = ["dog", "dogma", "cat"]
        self.assertEqual(shortest_unique_prefixes_or_none(words), [None, "dogm", "c"])
        self.assertEqual(shortest_unique_prefixes_or_word(words), ["dog", "dogm", "c"])

    def test_order_of_the_pair_does_not_matter(self):
        self.assertEqual(shortest_unique_prefixes_or_none(["dogma", "dog"]), ["dogm", None])

    def test_duplicates_block_each_other(self):
        words = ["dog", "dog", "duck"]
        self.assertEqual(shortest_unique_prefixes_or_none(words), [None, None, "du"])
        self.assertEqual(shortest_unique_prefixes_or_word(words), ["dog", "dog", "du"])

    def test_chain_of_prefixes(self):
        words = ["a", "aa", "aaa"]
        self.assertEqual(shortest_unique_prefixes_or_none(words), [None, None, "aaa"])
        self.assertEqual(shortest_unique_prefixes_or_word(words), ["a", "aa", "aaa"])

    def test_empty_word_has_no_prefix_and_blocks_nothing(self):
        self.assertEqual(shortest_unique_prefixes_or_none(["", "ab"]), [None, "a"])
        self.assertEqual(shortest_unique_prefixes_or_word(["", "ab"]), ["", "a"])
        self.assertEqual(shortest_unique_prefixes_or_none([""]), [None])

    def test_empty_list(self):
        self.assertEqual(shortest_unique_prefixes_or_none([]), [])
        self.assertEqual(shortest_unique_prefixes_or_word([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(2023)
        for _ in range(3000):
            words = random_words(rng, "ab", rng.randint(0, 8), 0, 5)
            expected = brute_force(words)
            self.assertEqual(shortest_unique_prefixes_or_none(words), expected)
            self.assertEqual(
                shortest_unique_prefixes_or_word(words),
                [w if p is None else p for w, p in zip(words, expected)],
            )


class CharacterTests(unittest.TestCase):
    def test_digits_from_other_scripts_are_different_characters(self):
        words = ["1a", "\u0661a", "\uff11a"]
        self.assertEqual(shortest_unique_prefixes(words), ["1", "\u0661", "\uff11"])

    def test_two_spellings_of_one_visible_letter(self):
        # The second word is a plain letter plus a separate accent mark.
        words = ["\u00e9", "e\u0301", "e"]
        self.assertEqual(
            shortest_unique_prefixes_or_none(words), ["\u00e9", "e\u0301", None]
        )

    def test_equal_but_distinct_string_objects_are_duplicates(self):
        first, second = "dog", "".join(["d", "og"])
        self.assertEqual(shortest_unique_prefixes_or_none([first, second]), [None, None])


class WordRegistryTests(unittest.TestCase):
    def test_removing_the_shorter_word_keeps_the_longer_one(self):
        registry = WordRegistry()
        for word in ("dog", "dogma", "dogs"):
            registry.add(word)
        registry.remove("dog")
        with self.assertRaises(ValueError):
            registry.remove("dog")
        self.assertEqual(registry.shortest_unique_prefix("dogma"), "dogm")
        self.assertEqual(registry.shortest_unique_prefix("dogs"), "dogs")

    def test_answers_follow_the_changes(self):
        registry = WordRegistry()
        registry.add("dog")
        self.assertEqual(registry.shortest_unique_prefix("dog"), "d")
        registry.add("dove")
        self.assertEqual(registry.shortest_unique_prefix("dog"), "dog")
        registry.add("dogma")
        self.assertIsNone(registry.shortest_unique_prefix("dog"))
        registry.remove("dogma")
        self.assertEqual(registry.shortest_unique_prefix("dog"), "dog")
        registry.remove("dove")
        self.assertEqual(registry.shortest_unique_prefix("dog"), "d")

    def test_copies(self):
        registry = WordRegistry()
        registry.add("dog")
        registry.add("dog")
        self.assertIsNone(registry.shortest_unique_prefix("dog"))
        registry.remove("dog")
        self.assertEqual(registry.shortest_unique_prefix("dog"), "d")
        registry.remove("dog")
        with self.assertRaises(ValueError):
            registry.shortest_unique_prefix("dog")

    def test_unregistered_words_raise_and_change_nothing(self):
        registry = WordRegistry()
        registry.add("dogma")
        registry.add("dove")
        for word in ("dog", "dogmas", "cat", "", 7):
            with self.subTest(word=word):
                with self.assertRaises(ValueError):
                    registry.remove(word)
                with self.assertRaises(ValueError):
                    registry.shortest_unique_prefix(word)
        self.assertEqual(registry.shortest_unique_prefix("dogma"), "dog")
        self.assertEqual(registry.shortest_unique_prefix("dove"), "dov")

    def test_add_rejects_non_strings(self):
        with self.assertRaises(ValueError):
            WordRegistry().add(None)

    def test_empty_word(self):
        registry = WordRegistry()
        registry.add("")
        registry.add("ab")
        self.assertIsNone(registry.shortest_unique_prefix(""))
        self.assertEqual(registry.shortest_unique_prefix("ab"), "a")
        registry.remove("")
        with self.assertRaises(ValueError):
            registry.remove("")

    def test_long_word_can_be_removed(self):
        registry = WordRegistry()
        word = "a" * 100000
        registry.add(word)
        registry.add("b")
        registry.remove(word)
        self.assertEqual(registry.shortest_unique_prefix("b"), "b")
        with self.assertRaises(ValueError):
            registry.remove(word)

    def test_random_changes_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(100):
            registry = WordRegistry()
            current = []
            for _ in range(40):
                if current and rng.random() < 0.45:
                    word = current.pop(rng.randrange(len(current)))
                    registry.remove(word)
                else:
                    word = random_words(rng, "ab", 1, 0, 4)[0]
                    current.append(word)
                    registry.add(word)
                for word, expected in zip(current, brute_force(current)):
                    self.assertEqual(registry.shortest_unique_prefix(word), expected)


if __name__ == "__main__":
    unittest.main()
