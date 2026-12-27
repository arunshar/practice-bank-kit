import itertools
import random
import unittest

from solution import (
    answer_from_text,
    best_subset_large,
    best_subset_medium,
    best_subset_small,
    best_subset_with_limit,
    covered_letters,
    max_alphabet_coverage,
    max_coverage_from_text,
    max_total_length,
)

LETTERS = "abcdefghijklmnopqrstuvwxyz"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"]
SOLVERS = (best_subset_small, best_subset_medium, best_subset_large)


def brute_force_size(words):
    """Try every subset and keep the longest one without a repeated letter."""
    best = 0
    for size in range(len(words) + 1):
        for group in itertools.combinations(words, size):
            joined = "".join(group)
            if len(set(joined)) == len(joined):
                best = max(best, len(joined))
    return best


def random_word(rng, alphabet, low, high):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))


def distinct_word(rng, alphabet, size):
    return "".join(rng.sample(alphabet, size))


class Base(unittest.TestCase):
    def check(self, solver, words, expected):
        before = list(words)
        result = solver(words)
        self.assertEqual(words, before, "the input must not change")
        self.assertIsInstance(result, list)
        joined = "".join(result)
        self.assertEqual(len(set(joined)), len(joined), "a letter repeats")
        self.assertEqual(len(joined), expected)
        self.assertNotIn("", result)
        # Chosen words are distinct, so first positions must increase.
        positions = [words.index(word) for word in result]
        self.assertEqual(positions, sorted(set(positions)))

    def check_all(self, words, expected):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__, words=words[:15]):
                self.check(solver, words, expected)
        self.assertEqual(max_total_length(words), expected)


class CheckerTests(Base):
    def test_counts(self):
        self.assertEqual(covered_letters([]), 0)
        self.assertEqual(covered_letters([""]), 0)
        self.assertEqual(covered_letters(["jan"]), 3)
        self.assertEqual(covered_letters(["jan", "feb"]), 6)
        self.assertEqual(covered_letters([LETTERS]), 26)

    def test_repeats(self):
        self.assertEqual(covered_letters(["jan", "mar"]), -1)
        self.assertEqual(covered_letters(["noon"]), -1)
        self.assertEqual(covered_letters(["a", "a"]), -1)
        self.assertEqual(covered_letters(["ab", "bc"]), -1)


class ExampleTests(Base):
    def test_four_months_from_the_source_list(self):
        self.check_all(["jan", "feb", "mar", "apr"], 6)

    def test_all_months(self):
        self.assertEqual(brute_force_size(MONTHS), 12)
        self.check_all(MONTHS, 12)

    def test_longest_word_is_a_trap(self):
        self.check_all(["abcd", "aef", "bgh", "cij"], 9)

    def test_repeated_letter_inside_a_word(self):
        self.check_all(["noon", "at"], 2)


class EdgeTests(Base):
    def test_nothing_usable(self):
        for words in ([], [""], ["", ""], ["aa"], ["noon", "level"]):
            self.check_all(words, 0)

    def test_single_letters_and_ends_of_the_alphabet(self):
        self.check_all(["a"], 1)
        self.check_all(["z"], 1)
        self.check_all(["az", "z", "a"], 2)
        self.check_all(["a", "a", "a"], 1)

    def test_one_shared_letter_is_a_conflict(self):
        self.check_all(["abc", "cde"], 3)

    def test_anagrams_and_duplicates(self):
        self.check_all(["tea", "eat", "ate", "eat"], 3)

    def test_full_alphabet(self):
        self.check_all([LETTERS], 26)
        self.check_all([LETTERS[:13], LETTERS[13:], LETTERS[5:20]], 26)

    def test_word_longer_than_the_alphabet(self):
        self.check_all([LETTERS + "a", "bc"], 2)

    def test_one_letter_words_next_to_a_long_word(self):
        self.check_all(["a", "b", "cdefghij", "ac"], 10)
        self.check_all(["a", LETTERS[1:14], LETTERS[14:20]], 20)

    def test_a_letter_may_stay_uncovered(self):
        # The word with the rare letter z blocks both longer words.
        self.check_all(["zae", "abcd", "efgh"], 8)

    def test_tuple_input(self):
        for solver in SOLVERS:
            self.assertEqual(sorted(solver(("ab", "cd", "bc"))), ["ab", "cd"])

    def test_bad_input(self):
        bad = ["abc", ["Abc"], ["a b"], ["a1"], ["\u00e9"], [None], [3],
               ["aaB"], ["a`"], ["a{"]]
        for function in SOLVERS + (covered_letters, max_total_length,
                                   best_subset_with_limit):
            for words in bad:
                with self.subTest(function=function.__name__, words=words):
                    with self.assertRaises(ValueError):
                        function(words)


class RandomTests(Base):
    def test_against_brute_force(self):
        rng = random.Random(20026)
        for _ in range(500):
            alphabet = LETTERS[: rng.choice([3, 6, 10, 16, 26])]
            words = [random_word(rng, alphabet, 0, rng.choice([2, 4, 7]))
                     for _ in range(rng.randint(0, 9))]
            self.check_all(words, brute_force_size(words))

    def test_against_brute_force_without_internal_repeats(self):
        rng = random.Random(7)
        for _ in range(300):
            alphabet = LETTERS[: rng.choice([8, 14, 26])]
            words = [distinct_word(rng, alphabet, rng.randint(1, 8))
                     for _ in range(rng.randint(1, 10))]
            self.check_all(words, brute_force_size(words))

    def test_medium_and_large_agree(self):
        rng = random.Random(11)
        for low, high in ((2, 5), (3, 8), (5, 5), (7, 7), (1, 14)):
            for count in (100, 200):
                words = [distinct_word(rng, LETTERS, rng.randint(low, high))
                         for _ in range(count)]
                expected = max_total_length(words)
                self.check(best_subset_medium, words, expected)
                self.check(best_subset_large, words, expected)


class LimitTests(Base):
    def test_zero_steps(self):
        self.assertEqual(best_subset_with_limit(["ab"], 0), ([], False))
        self.assertEqual(best_subset_with_limit([], 0), ([], True))

    def test_partial_answers_are_valid_and_improve(self):
        rng = random.Random(5)
        words = [distinct_word(rng, LETTERS, rng.randint(3, 6)) for _ in range(120)]
        best = max_total_length(words)
        previous = 0
        finished = []
        for limit in (0, 1, 10, 100, 1000, None):
            subset, proven = best_subset_with_limit(words, limit)
            size = covered_letters(subset)
            self.assertGreaterEqual(size, previous)
            self.assertLessEqual(size, best)
            if proven:
                self.assertEqual(size, best)
            previous = size
            finished.append(proven)
        self.assertFalse(finished[1])
        self.assertTrue(finished[-1])
        self.assertEqual(previous, best)

    def test_exact_step_boundary(self):
        # One word needs exactly one step, and the search is then complete.
        self.assertEqual(best_subset_with_limit(["ab"], 1), (["ab"], True))
        self.assertEqual(best_subset_with_limit(["aa", ""], 0), ([], True))

    def test_bad_limit(self):
        for limit in (-1, 1.5, True, "3"):
            with self.assertRaises(ValueError):
                best_subset_with_limit(["ab"], limit)


class ScaleTests(Base):
    """Each expected value has a short proof, so no solver is trusted here."""

    def test_random_words_with_a_planted_full_cover(self):
        rng = random.Random(1)
        words = [distinct_word(rng, LETTERS, rng.randint(3, 8)) for _ in range(20000)]
        words += [LETTERS[i:i + 5] for i in range(0, 20, 5)] + [LETTERS[20:]]
        self.check(best_subset_large, words, 26)

    def test_five_letter_words_stop_at_25(self):
        # 25 is the largest multiple of 5 that fits in 26 letters.
        rng = random.Random(2)
        words = [distinct_word(rng, LETTERS, 5) for _ in range(20000)]
        words += [LETTERS[i:i + 5] for i in range(0, 25, 5)]
        self.check(best_subset_large, words, 25)

    def test_every_word_shares_one_letter(self):
        # Two words would both hold the letter a, so one word is the maximum.
        rng = random.Random(3)
        words = ["a" + distinct_word(rng, LETTERS[1:], 4) for _ in range(20000)]
        self.check(best_subset_large, words, 5)

    def test_two_odd_groups_of_pairs(self):
        # Pairs inside 13 letters leave one letter over, so 12 + 12 is best.
        words = [a + b for group in (LETTERS[:13], LETTERS[13:])
                 for a, b in itertools.combinations(group, 2)]
        self.check(best_subset_large, words, 24)

    def test_scarce_vowels(self):
        # Each word needs one of five vowels, so at most five words fit.
        consonants = [c for c in LETTERS if c not in "aeiou"]
        words = [v + a + b for v in "aeiou"
                 for a, b in itertools.combinations(consonants, 2)]
        self.check(best_subset_large, words, 15)

    def test_two_scarce_letters_per_word(self):
        # Each word uses two of the letters a to f, so at most three words fit.
        rest = LETTERS[6:]
        words = [a + b + c for a, b in itertools.combinations("abcdef", 2) for c in rest]
        self.check(best_subset_large, words, 9)

    def test_two_small_words_against_one_long_word(self):
        # One "yz" word and one "x" word fit together, and each long word blocks both.
        words = ["yz" + c for c in "abcdefgh"] + ["x" + c for c in "abcdefgh"]
        words += ["xyzabcdefg"[:n] for n in (4, 5)]
        self.check_all(words, brute_force_size(words))

    def test_long_list_of_duplicates(self):
        self.check(best_subset_large, ["ab", "bc", "cd"] * 20000, 4)


def brute_force_coverage(words, alphabet, drop_repeats=False):
    """Try every subset whose words share no character, and count the alphabet."""
    pool = [w for w in words if not drop_repeats or len(set(w)) == len(w)]
    best = 0
    for size in range(len(pool) + 1):
        for group in itertools.combinations(pool, size):
            sets = [set(word) for word in group]
            union = set().union(*sets)
            if len(union) == sum(map(len, sets)):
                best = max(best, len(union & set(alphabet)))
    return best


class AlphabetTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(max_alphabet_coverage(["ab", "bc", "cd", "de"], "abcde"), 4)
        self.assertEqual(max_coverage_from_text("4\nab bc cd de\nabcde\n"), "4")

    def test_only_alphabet_characters_count(self):
        self.assertEqual(max_alphabet_coverage(["abxy", "cd"], "abc"), 3)
        self.assertEqual(max_alphabet_coverage(["axyz", "bc"], "abc"), 3)
        self.assertEqual(max_alphabet_coverage(["xy", "z"], "abc"), 0)
        self.assertEqual(max_alphabet_coverage([], "abc"), 0)
        self.assertEqual(max_alphabet_coverage([""], "abc"), 0)
        self.assertEqual(max_alphabet_coverage(["ab"], ""), 0)

    def test_outside_characters_still_conflict(self):
        self.assertEqual(max_alphabet_coverage(["ax", "bx"], "ab"), 1)
        self.assertEqual(max_alphabet_coverage(["ax", "by"], "ab"), 2)

    def test_a_useless_word_does_not_block(self):
        self.assertEqual(max_alphabet_coverage(["xy", "ax", "by"], "ab"), 2)

    def test_repeated_letter_rule(self):
        self.assertEqual(max_alphabet_coverage(["aab", "c"], "abc"), 3)
        self.assertEqual(max_alphabet_coverage(["aab", "c"], "abc", drop_repeats=True), 1)

    def test_alphabet_is_not_fixed(self):
        self.assertEqual(max_alphabet_coverage(["AB", "12", "B1"], "AB12AA"), 4)

    def test_alphabet_limit(self):
        self.assertEqual(max_alphabet_coverage([LETTERS], LETTERS + "aaa"), 26)
        with self.assertRaises(ValueError):
            max_alphabet_coverage(["a"], LETTERS + "A")

    def test_many_outside_characters(self):
        # More distinct characters than the default recursion limit.
        words = ["a" + chr(0x4E00 + i) for i in range(1500)] + ["b"]
        self.assertEqual(max_alphabet_coverage(words, "ab"), 2)

    def test_thousand_words(self):
        rng = random.Random(9)
        words = [distinct_word(rng, LETTERS, rng.randint(3, 8)) for _ in range(995)]
        words += [LETTERS[i:i + 5] for i in range(0, 25, 5)]
        self.assertEqual(max_alphabet_coverage(words, LETTERS[:25]), 25)

    def test_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(600):
            symbols = LETTERS[: rng.choice([3, 6, 10, 16])]
            words = [random_word(rng, symbols, 0, rng.choice([2, 4, 6]))
                     for _ in range(rng.randint(0, 9))]
            alphabet = "".join(rng.sample(symbols, rng.randint(0, len(symbols))))
            for drop in (False, True):
                with self.subTest(words=words, alphabet=alphabet, drop=drop):
                    self.assertEqual(
                        max_alphabet_coverage(words, alphabet, drop),
                        brute_force_coverage(words, alphabet, drop))

    def test_bad_input(self):
        for words, alphabet in (("ab", "ab"), ([1], "ab"), ([None], "ab"),
                                (["ab"], None), (["ab"], ["a", "b"])):
            with self.subTest(words=words, alphabet=alphabet):
                with self.assertRaises(ValueError):
                    max_alphabet_coverage(words, alphabet)

    def test_bad_text(self):
        for text in ("", "1\nab", "2\nab\nabc", "1\nab cd\nabc", "x\nab\nab",
                     "\u0661\nab\nab", "-1\nab\nab"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    max_coverage_from_text(text)


class AlphabetAdversarialTests(unittest.TestCase):
    def test_best_choice_leaves_the_rarest_letter_uncovered(self):
        # Each of a and b is in one word. The word with a or b blocks a larger one.
        self.assertEqual(max_alphabet_coverage(["ac", "cdef", "bd"], "abcdef"), 4)
        self.assertEqual(max_alphabet_coverage(["axy", "bxy", "cdxz"], "abcd"), 2)

    def test_duplicates_and_a_repeated_outside_character(self):
        self.assertEqual(max_alphabet_coverage(["axx", "axx", "bx"], "ab"), 1)
        self.assertEqual(
            max_alphabet_coverage(["axx", "bx"], "ab", drop_repeats=True), 1)
        self.assertEqual(max_coverage_from_text("0\n\nabc\n"), "0")


class TextTests(unittest.TestCase):
    def test_card_format(self):
        self.assertEqual(answer_from_text("4\njan feb mar apr\n"), "6")
        self.assertEqual(answer_from_text("1\nnoon"), "0")
        self.assertEqual(answer_from_text("0\n"), "0")

    def test_bad_text(self):
        for text in ("", "x\nab", "2\nab", "1\nab cd", "-1\nab", "\u0661\nab",
                     "\u00b2\nab cd", "1\nAB"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    answer_from_text(text)


if __name__ == "__main__":
    unittest.main()
