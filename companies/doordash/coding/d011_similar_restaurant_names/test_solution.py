import random
import unittest
from itertools import permutations

from solution import (
    are_k_anagrams,
    are_similar,
    are_similar_by_positions,
    are_similar_within_swaps,
)


def brute_swap_distance(first, second):
    """Fewest swaps by breadth-first search over whole strings, or None."""
    seen = {first}
    layer = [first]
    distance = 0
    while layer:
        if second in layer:
            return distance
        following = []
        for word in layer:
            for i in range(len(word)):
                for j in range(i + 1, len(word)):
                    chars = list(word)
                    chars[i], chars[j] = chars[j], chars[i]
                    swapped = "".join(chars)
                    if swapped not in seen:
                        seen.add(swapped)
                        following.append(swapped)
        layer = following
        distance += 1
    return None


def mismatch_count(first, second):
    return sum(a != b for a, b in zip(first, second))


def random_pair(rng, letters, longest):
    """Two names of equal length. About two thirds of the pairs are anagrams."""
    size = rng.randint(0, longest)
    first = [rng.choice(letters) for _ in range(size)]
    second = list(first)
    style = rng.randrange(3)
    if style == 0:
        rng.shuffle(second)
    elif style == 1 and size:
        for _ in range(rng.randint(0, 2)):
            i, j = rng.randrange(size), rng.randrange(size)
            second[i], second[j] = second[j], second[i]
    else:
        second = [rng.choice(letters) for _ in range(size)]
    return "".join(first), "".join(second)


class OneSwapTests(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ("taco", "taco", True),
            ("taco", "toca", True),
            ("pasta", "pasat", True),
            ("abc", "bca", False),
            ("abcd", "badc", False),
            ("taco", "tacos", False),
            ("cafe", "cave", False),
            ("", "", True),
        ]
        for first, second, expected in cases:
            with self.subTest(first=first, second=second):
                self.assertIs(are_similar(first, second), expected)
                self.assertIs(are_similar(second, first), expected)

    def test_shortest_names(self):
        self.assertIs(are_similar("a", "a"), True)
        self.assertIs(are_similar("a", "b"), False)
        self.assertIs(are_similar("", "a"), False)
        self.assertIs(are_similar("ab", "ba"), True)

    def test_swap_of_both_ends(self):
        self.assertIs(are_similar("xmiddley", "ymiddlex"), True)

    def test_two_mismatches_that_are_not_a_swap(self):
        self.assertIs(are_similar("ab", "bc"), False)
        self.assertIs(are_similar("ab", "ca"), False)
        self.assertIs(are_similar("aa", "bb"), False)

    def test_extra_mismatch_after_a_valid_swap(self):
        self.assertIs(are_similar("abc", "bad"), False)

    def test_same_swap_twice(self):
        self.assertIs(are_similar("abab", "baba"), False)

    def test_case_space_and_punctuation_count(self):
        self.assertIs(are_similar("Taco", "taco"), False)
        self.assertIs(are_similar("a b", "ab "), True)
        self.assertIs(are_similar("joe's", "joes'"), True)
        self.assertIs(are_similar("joe's", "joes"), False)

    def test_any_unicode_character(self):
        self.assertIs(are_similar("caf\u00e9", "ca\u00e9f"), True)
        self.assertIs(are_similar("\u5bff\u53f8", "\u53f8\u5bff"), True)

    def test_one_code_point_is_one_character(self):
        # A letter plus a combining accent is two characters, so the lengths differ.
        self.assertIs(are_similar("caf\u00e9", "cafe\u0301"), False)
        self.assertIs(are_similar("\U0001f355a", "a\U0001f355"), True)
        self.assertIs(are_similar("\u0661\u0662", "12"), False)

    def test_repeated_letters_around_the_swap(self):
        self.assertIs(are_similar("aaab", "abaa"), True)
        self.assertIs(are_similar("aab", "abb"), False)

    def test_long_names(self):
        middle = "z" * 99_998
        self.assertIs(are_similar("a" + middle + "b", "b" + middle + "a"), True)
        self.assertIs(are_similar("a" + middle + "b", "b" + middle + "c"), False)


class KAnagramTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertIs(are_k_anagrams("grill", "grins", 2), True)
        self.assertIs(are_k_anagrams("grill", "grins", 1), False)
        self.assertIs(are_k_anagrams("abc", "bca", 0), True)

    def test_edges(self):
        self.assertIs(are_k_anagrams("", "", 0), True)
        self.assertIs(are_k_anagrams("ab", "abc", 5), False)
        self.assertIs(are_k_anagrams("aaa", "bbb", 2), False)
        self.assertIs(are_k_anagrams("aaa", "bbb", 3), True)
        self.assertIs(are_k_anagrams("aaa", "bbb", 99), True)

    def test_random_against_brute_force(self):
        rng = random.Random(1101)
        for _ in range(400):
            first, second = random_pair(rng, "abcd", 5)
            fewest = min(mismatch_count(first, p) for p in permutations(second))
            for k in range(len(first) + 2):
                with self.subTest(first=first, second=second, k=k):
                    self.assertIs(are_k_anagrams(first, second, k), fewest <= k)


class PositionTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertIs(are_similar_by_positions("abc", "bca", 3), True)
        self.assertIs(are_similar_by_positions("abc", "bca", 2), False)

    def test_edges(self):
        self.assertIs(are_similar_by_positions("", "", 0), True)
        self.assertIs(are_similar_by_positions("ab", "ab", 0), True)
        self.assertIs(are_similar_by_positions("ab", "ba", 1), False)
        self.assertIs(are_similar_by_positions("cafe", "cave", 4), False)
        self.assertIs(are_similar_by_positions("ab", "abc", 9), False)


class ManySwapTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertIs(are_similar_within_swaps("abc", "bca", 2), True)
        self.assertIs(are_similar_within_swaps("abc", "bca", 1), False)
        self.assertIs(are_similar_within_swaps("abcbde", "bcadeb", 4), True)
        self.assertIs(are_similar_within_swaps("abcbde", "bcadeb", 3), False)

    def test_half_the_mismatches_is_not_enough(self):
        # Four positions differ, yet two swaps cannot do it.
        self.assertIs(are_similar_within_swaps("abcd", "bcda", 3), True)
        self.assertIs(are_similar_within_swaps("abcd", "bcda", 2), False)

    def test_same_shape_with_other_letters(self):
        # The letters c and d trade roles, so the order of choices changes.
        self.assertIs(are_similar_within_swaps("abdbce", "bdaceb", 4), True)
        self.assertIs(are_similar_within_swaps("abdbce", "bdaceb", 3), False)

    def test_two_separate_rotations(self):
        # Six arrows form two cycles, so four swaps suffice and three do not.
        self.assertIs(are_similar_within_swaps("abcdef", "bcaefd", 4), True)
        self.assertIs(are_similar_within_swaps("abcdef", "bcaefd", 3), False)

    def test_edges(self):
        self.assertIs(are_similar_within_swaps("", "", 0), True)
        self.assertIs(are_similar_within_swaps("ab", "ba", 0), False)
        self.assertIs(are_similar_within_swaps("abcd", "badc", 2), True)
        self.assertIs(are_similar_within_swaps("abcd", "badc", 1), False)
        self.assertIs(are_similar_within_swaps("cafe", "cave", 99), False)
        self.assertIs(are_similar_within_swaps("ab", "abc", 99), False)
        self.assertIs(are_similar_within_swaps("abc", "bca", 99), True)

    def test_half_of_a_long_name_trades_places(self):
        first, second = "ab" * 30_000, "ba" * 30_000
        self.assertIs(are_similar_within_swaps(first, second, 30_000), True)
        self.assertIs(are_similar_within_swaps(first, second, 29_999), False)

    def test_many_swaps(self):
        # 600 separate groups of three characters need two swaps each.
        first, second = [], []
        for group in range(600):
            a, b, c = (chr(0x4E00 + 3 * group + offset) for offset in range(3))
            first += [a, b, c]
            second += [b, c, a]
        start, goal = "".join(first), "".join(second)
        self.assertIs(are_similar_within_swaps(start, goal, 1200), True)
        self.assertIs(are_similar_within_swaps(start, goal, 1199), False)


class SharedTests(unittest.TestCase):
    def test_bad_limit(self):
        for check in (
            are_k_anagrams,
            are_similar_by_positions,
            are_similar_within_swaps,
        ):
            for bad in (-1, True, 1.0, "1", None):
                with self.subTest(check=check.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        check("ab", "ab", bad)
                    with self.assertRaises(ValueError):
                        check("ab", "abc", bad)

    def test_random_swaps_and_positions_against_brute_force(self):
        rng = random.Random(1102)
        for letters, longest, rounds in (("abc", 6, 400), ("abcdef", 6, 250)):
            for _ in range(rounds):
                first, second = random_pair(rng, letters, longest)
                fewest = brute_swap_distance(first, second)
                changed = mismatch_count(first, second)
                with self.subTest(first=first, second=second):
                    one_swap = fewest is not None and fewest <= 1
                    self.assertIs(are_similar(first, second), one_swap)
                    self.assertIs(are_similar_by_positions(first, second, 2), one_swap)
                    for k in range(len(first) + 2):
                        self.assertIs(
                            are_similar_within_swaps(first, second, k),
                            fewest is not None and fewest <= k,
                        )
                        self.assertIs(
                            are_similar_by_positions(first, second, k),
                            fewest is not None and changed <= k,
                        )


if __name__ == "__main__":
    unittest.main()
