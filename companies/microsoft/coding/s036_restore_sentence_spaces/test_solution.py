import random
import unittest

from solution import all_sentences, best_sentence, count_sentences, restore_sentence


def brute_force(text, words):
    """Try every set of cut positions, and sort by the word lengths."""
    if not text:
        return [""]
    found = []
    for mask in range(1 << (len(text) - 1)):
        pieces, start = [], 0
        for cut in range(1, len(text)):
            if mask >> (cut - 1) & 1:
                pieces.append(text[start:cut])
                start = cut
        pieces.append(text[start:])
        if all(piece in words for piece in pieces):
            found.append(pieces)
    found.sort(key=lambda pieces: [len(piece) for piece in pieces])
    return [" ".join(pieces) for pieces in found]


class RestoreSentenceTest(unittest.TestCase):
    def check(self, text, words, expected):
        """Compare the functions with the full ordered list of sentences."""
        self.assertEqual(
            restore_sentence(text, words), expected[0] if expected else None
        )
        self.assertEqual(all_sentences(text, words), expected)
        self.assertEqual(count_sentences(text, words), len(expected))

    def test_examples(self):
        self.check("thecatsat", ["the", "cat", "sat"], ["the cat sat"])
        self.check("abcd", ["abc", "ab", "cd"], ["ab cd"])
        self.check("redbluered", ["blue", "red"], ["red blue red"])
        self.check("catsandog", ["cats", "dog", "sand", "and", "cat"], [])
        self.check(
            "catsanddog",
            ["cats", "cat", "sand", "and", "dog"],
            ["cat sand dog", "cats and dog"],
        )

    def test_shortest_first_choice_is_not_enough(self):
        self.check("abcd", ["ab", "abc", "d"], ["abc d"])
        self.check("aaaaaaa", ["aaaa", "aaa"], ["aaa aaaa", "aaaa aaa"])

    def test_words_do_not_overlap_or_leave_gaps(self):
        self.check("abc", ["ab", "bc"], [])
        self.check("abxcd", ["ab", "cd"], [])
        self.check("xab", ["ab"], [])
        self.check("abx", ["ab"], [])

    def test_whole_text_is_one_word(self):
        self.check("a", ["a"], ["a"])
        self.check("hello", ["hello"], ["hello"])
        self.check("a", ["b"], [])

    def test_word_longer_than_text(self):
        self.check("ab", ["abc"], [])
        self.check("ab", ["abc", "a", "b"], ["a b"])

    def test_short_and_long_words_together(self):
        self.check("a" * 8, ["a" * 8, "a"], ["a a a a a a a a", "a" * 8])
        self.check("b" + "a" * 8, ["a" * 8, "b"], ["b " + "a" * 8])

    def test_duplicate_words_do_not_repeat_sentences(self):
        self.check("aa", ["a", "a", "aa", "aa"], ["a a", "aa"])

    def test_empty_text_and_empty_list(self):
        self.check("", ["a"], [""])
        self.check("", [], [""])
        self.check("abc", [], [])
        self.assertEqual(best_sentence("", {}), "")
        self.assertEqual(best_sentence("", {"a": 1}), "")
        self.assertIsNone(best_sentence("abc", {}))

    def test_exact_characters(self):
        self.check("Ab", ["ab"], [])
        self.check("caf\u00e99!", ["caf\u00e9", "9!"], ["caf\u00e9 9!"])
        # One accented character is not the same as a letter plus an accent.
        self.check("e\u0301", ["\u00e9"], [])
        self.check("\u0663", ["3"], [])

    def test_invalid_words(self):
        for function in (restore_sentence, all_sentences, count_sentences):
            for text in ("abc", ""):
                for words in ("abc", ["a", ""], ["abc", "a b"], ["abc", " "]):
                    with self.subTest(f=function.__name__, text=text, words=words):
                        with self.assertRaises(ValueError):
                            function(text, words)

    def test_space_in_text(self):
        for function in (restore_sentence, all_sentences, count_sentences):
            with self.assertRaises(ValueError):
                function("a b", ["a", "b"])
        with self.assertRaises(ValueError):
            best_sentence("a b", {"a": 1, "b": 1})

    def test_words_can_be_a_generator_and_are_not_changed(self):
        self.assertEqual(restore_sentence("abab", (w for w in ["ab"])), "ab ab")
        words = ["b", "a", "b"]
        all_sentences("ab", words)
        self.assertEqual(words, ["b", "a", "b"])

    def test_only_the_last_word_rescues_the_text(self):
        words = ["a" * length for length in range(1, 20)] + ["ab"]
        self.assertEqual(
            restore_sentence("a" * 299 + "b", words), "a " * 298 + "ab"
        )

    def test_dead_ends_stay_fast(self):
        words = ["a" * length for length in range(1, 21)]
        self.check("a" * 1000 + "b", words, [])
        self.check("b" + "a" * 1000, words, [])

    def test_many_words(self):
        self.check("a" * 5000, ["a"], [" ".join("a" * 5000)])
        self.assertEqual(best_sentence("a" * 5000, {"a": 1}), " ".join("a" * 5000))

    def test_large_counts(self):
        # With words of length 1 and 2 the counts follow the Fibonacci rule.
        previous, current = 1, 1
        for _ in range(299):
            previous, current = current, previous + current
        self.assertEqual(count_sentences("a" * 300, ["a", "aa"]), current)
        # With every length allowed, each of the 11 gaps is cut or not cut.
        words = ["a" * length for length in range(1, 13)]
        self.assertEqual(len(all_sentences("a" * 12, words)), 2**11)

    def test_best_sentence_example(self):
        scores = {"cat": 2, "cats": 2, "sand": 1, "and": 5, "dog": 2}
        self.assertEqual(best_sentence("catsanddog", scores), "cats and dog")
        scores["sand"] = 5  # Both totals are now 9.
        self.assertEqual(best_sentence("catsanddog", scores), "cat sand dog")
        self.assertIsNone(best_sentence("catsandog", scores))

    def test_best_sentence_with_negative_scores(self):
        self.assertEqual(best_sentence("aa", {"a": -1, "aa": -3}), "a a")
        self.assertEqual(best_sentence("aa", {"a": -2, "aa": -3}), "aa")
        self.assertEqual(best_sentence("aa", {"a": 0, "aa": 0}), "a a")

    def test_best_sentence_rejects_bad_input(self):
        for scores in (
            {"a": float("nan")},
            {"a": float("inf")},
            {"a": 1, "b": float("-inf")},
            {"a": 1, "": 1},
            {"a": 1, "b c": 1},
        ):
            with self.subTest(scores=scores):
                with self.assertRaises(ValueError):
                    best_sentence("a", scores)

    def test_best_sentence_keeps_large_integers_exact(self):
        # A floating-point total cannot tell 2**53 from 2**53 + 1.
        big = 2**53
        self.assertEqual(best_sentence("ab", {"a": big, "b": 0, "ab": big + 1}), "ab")
        self.assertEqual(best_sentence("a", {"a": 10**400}), "a")

    def test_matching_words_outside_the_only_split_are_ignored(self):
        # Many words match inside the text, but only one chain covers it.
        self.check("abababc", ["ab", "aba", "bab", "ba", "babc"], ["aba babc"])
        self.check("\U0001f600a\U0001f600", ["\U0001f600", "a\U0001f600"],
                   ["\U0001f600 a\U0001f600"])

    def test_random_against_brute_force(self):
        rng = random.Random(36)
        outcomes = {True: 0, False: 0}
        for _ in range(2500):
            alphabet = rng.choice(["ab", "abc"])
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 9)))
            words = [
                "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 4)))
                for _ in range(rng.randint(0, 7))
            ]
            scores = {word: rng.randint(-3, 3) for word in words}
            expected = brute_force(text, words)
            outcomes[bool(expected)] += 1
            with self.subTest(text=text, words=words):
                self.check(text, words, expected)
                # max keeps the first of several equal totals.
                best = max(
                    expected,
                    key=lambda sentence: sum(scores[w] for w in sentence.split()),
                    default=None,
                )
                self.assertEqual(best_sentence(text, scores), best)
        self.assertGreater(min(outcomes.values()), 300)


if __name__ == "__main__":
    unittest.main()
