import itertools
import random
import unittest

from solution import (
    LiveAnagramGroups,
    group_anagrams,
    group_anagrams_baseline,
    group_anagrams_integer,
    group_anagrams_lowercase,
    integer_key,
    prime_product,
)


def any_character_versions():
    return (group_anagrams, group_anagrams_baseline)


def all_versions():
    return any_character_versions() + (group_anagrams_lowercase, group_anagrams_integer)


def unordered(groups):
    """Sort the groups and their members, because any order is correct."""
    return sorted(sorted(group) for group in groups)


def brute_is_anagram(left, right):
    """Cross off the characters of left one at a time."""
    rest = list(right)
    for char in left:
        if char not in rest:
            return False
        rest.remove(char)
    return not rest


def brute_groups(strings):
    """Compare each string with the first member of every group."""
    groups = []
    for text in strings:
        for group in groups:
            if brute_is_anagram(group[0], text):
                group.append(text)
                break
        else:
            groups.append([text])
    return groups


class GroupTestCase(unittest.TestCase):
    def assertGroups(self, actual, expected, msg=None):
        self.assertEqual(unordered(actual), unordered(expected), msg)


class ExampleTests(GroupTestCase):
    CASES = [
        (["act", "pots", "tops", "cat", "stop", "hat"],
         [["hat"], ["act", "cat"], ["stop", "pots", "tops"]]),
        (["x"], [["x"]]),
        ([""], [[""]]),
        (["", "x", "", "x", "y"], [["", ""], ["x", "x"], ["y"]]),
        (["aab", "abb", "ab", "bba", "baa"], [["aab", "baa"], ["abb", "bba"], ["ab"]]),
        ([], []),
    ]

    def test_examples(self):
        for version in all_versions():
            for strings, expected in self.CASES:
                with self.subTest(version=version.__name__, strings=strings):
                    self.assertGroups(version(strings), expected)

    def test_any_characters_example(self):
        strings = ["Tea", "eat", "né", "én", "a b", "b a", "ab"]
        expected = [["Tea"], ["eat"], ["né", "én"], ["a b", "b a"], ["ab"]]
        for version in any_character_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version(strings), expected)


class EdgeTests(GroupTestCase):
    def test_single_inputs(self):
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version([""]), [[""]])
                self.assertGroups(version(["q"]), [["q"]])

    def test_every_single_letter_is_its_own_group(self):
        letters = list("zyxwvutsrqponmlkjihgfedcba")
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version(letters + letters), [[c, c] for c in letters])

    def test_input_order_does_not_change_the_groups(self):
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version(["ba", "c", "ab"]), [["ba", "ab"], ["c"]])
                self.assertGroups(version(["c", "ab", "ba"]), [["c"], ["ab", "ba"]])

    def test_largest_input_of_the_source(self):
        # 1000 words of 100 letters: word i has i % 100 letters b and the rest a.
        words = ["b" * (i % 100) + "a" * (100 - i % 100) if i % 2
                 else "a" * (100 - i % 100) + "b" * (i % 100) for i in range(1000)]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                groups = version(words)
                self.assertEqual(len(groups), 100)
                self.assertEqual({len(group) for group in groups}, {10})
                self.assertEqual(sorted(w for g in groups for w in g), sorted(words))

    def test_same_letters_with_different_counts(self):
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version(["aaaa", "b", "aa", "ab", "a"]),
                                 [["aaaa"], ["b"], ["aa"], ["ab"], ["a"]])

    def test_counts_of_two_digits(self):
        # Joining counts without a separator would confuse such words.
        words = ["a" + "b" * 11, "a" * 11 + "b", "b" * 11 + "a"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version(words), [[words[0], words[2]], [words[1]]])

    def test_same_counts_on_swapped_letters(self):
        # The letters and the sorted counts match, but each count belongs to another letter.
        words = ["aabbb", "aaabb", "bbaaa", "ababb"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version(words), [["aabbb", "ababb"], ["aaabb", "bbaaa"]])

    def test_words_with_equal_sums_of_letter_codes(self):
        # Each row has one length and one sum of codes, so a key built from sums merges it.
        for words in (["ad", "bc", "da", "cb"], ["ac", "bb", "ca"], ["adda", "bccb", "acbd"]):
            for version in all_versions():
                with self.subTest(version=version.__name__, words=words):
                    self.assertGroups(version(words), brute_groups(words))

    def test_long_strings(self):
        first = "ab" * 20000
        second = "b" * 20000 + "a" * 20000
        third = "a" * 20001 + "b" * 19999
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version([first, third, second]), [[first, second], [third]])

    def test_input_is_not_changed_and_may_be_an_iterator(self):
        words = ["ab", "c", "ba"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                version(words)
                self.assertEqual(words, ["ab", "c", "ba"])
                self.assertGroups(version(iter(words)), [["ab", "ba"], ["c"]])

    def test_composed_and_decomposed_accents_differ(self):
        composed, decomposed = "\u00e9", "e\u0301"
        for version in any_character_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version([composed, decomposed]), [[composed], [decomposed]])

    def test_digits_of_other_scripts_and_invisible_characters(self):
        # Fullwidth 1 and Arabic-Indic 1 look like digits but are not the ASCII digit.
        strings = ["12", "\uff11\uff12", "\u0661\u0662", "\uff12\uff11", "21", "a\0", "a", "\0a"]
        expected = [["12", "21"], ["\uff11\uff12", "\uff12\uff11"], ["\u0661\u0662"],
                    ["a\0", "\0a"], ["a"]]
        for version in any_character_versions():
            with self.subTest(version=version.__name__):
                self.assertGroups(version(strings), expected)

    def test_batch_whose_longest_word_has_a_power_of_two_length(self):
        for size in (1, 2, 4, 8, 16, 64):
            words = ["a" * size, "b", "z" * size, "b" * size, "z"]
            expected = brute_groups(words)
            for version in all_versions():
                with self.subTest(version=version.__name__, size=size):
                    self.assertGroups(version(words), expected)

    def test_bad_input(self):
        for version in all_versions():
            for bad in ("abc", "", ["ab", 3], [None], [b"ab"], [["a"]]):
                with self.subTest(version=version.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        version(bad)

    def test_lowercase_versions_reject_other_characters(self):
        # The backtick and the brace sit right next to a and z in ASCII.
        for version in (group_anagrams_lowercase, group_anagrams_integer):
            for bad in ("`", "{", "A", "Z", " ", "1", "\u00e9", "\u0430"):
                with self.subTest(version=version.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        version(["ab", "a" + bad])


class IntegerKeyTests(unittest.TestCase):
    def test_equal_exactly_for_anagrams(self):
        for longest in range(5):
            words = ["".join(letters) for size in range(longest + 1)
                     for letters in itertools.product("abz", repeat=size)]
            keys = {word: integer_key(word, longest) for word in words}
            for left, right in itertools.combinations(words, 2):
                self.assertEqual(keys[left] == keys[right],
                                 brute_is_anagram(left, right), (longest, left, right))

    def test_full_count_does_not_spill_into_the_next_letter(self):
        for longest in (1, 2, 3, 4, 7, 8, 15, 16):
            with self.subTest(longest=longest):
                keys = {integer_key(letter * size, longest)
                        for letter in "abcyz" for size in range(1, longest + 1)}
                self.assertEqual(len(keys), 5 * longest)

    def test_result_is_a_non_negative_int(self):
        for word in ("", "a", "zzz"):
            key = integer_key(word, 3)
            self.assertIsInstance(key, int)
            self.assertGreaterEqual(key, 0)

    def test_bad_arguments(self):
        for word, longest in (("ab", 1), ("", -1), ("a", True), ("a", 1.0),
                              ("a", "1"), ("A", 1), ("{", 1), ("`", 1), (5, 9)):
            with self.subTest(word=word, longest=longest):
                with self.assertRaises(ValueError):
                    integer_key(word, longest)


class PrimeProductTests(unittest.TestCase):
    def test_small_values(self):
        self.assertEqual(prime_product("", 2**64), 1)
        self.assertEqual(prime_product("", 1), 0)
        self.assertEqual(prime_product("abc", 2**64), 30)
        self.assertEqual(prime_product("cab", 2**64), 30)
        self.assertEqual(prime_product("zz", 10**6), 10201)

    def test_overflow_starts_at_ten_letters_z(self):
        self.assertEqual(prime_product("z" * 9, 2**64), 101**9)
        self.assertNotEqual(prime_product("z" * 10, 2**64), 101**10)

    def test_different_words_collide_after_reduction(self):
        left, right = "a" * 64 + "b", "a" * 64 + "c"
        self.assertFalse(brute_is_anagram(left, right))
        self.assertEqual(prime_product(left, 2**64), prime_product(right, 2**64))
        for version in (group_anagrams_lowercase, group_anagrams_integer):
            self.assertEqual(unordered(version([left, right])), [[left], [right]])

    def test_short_words_collide_under_a_large_prime_modulus(self):
        modulus = 10**9 + 7
        self.assertEqual(prime_product("orttt", modulus), 26130830)
        self.assertEqual(prime_product("acekvy", modulus), 26130830)

    def test_bad_arguments(self):
        for word, modulus in (("a", 0), ("a", -5), ("a", True), ("a", 2.0),
                              ("A", 7), ("{", 7), (3, 7)):
            with self.subTest(word=word, modulus=modulus):
                with self.assertRaises(ValueError):
                    prime_product(word, modulus)


class LiveTests(unittest.TestCase):
    def test_add_and_query(self):
        live = LiveAnagramGroups()
        self.assertEqual(live.groups(), [])
        self.assertEqual(live.group_of("ab"), [])
        self.assertEqual(live.groups(), [])  # a query stores nothing
        self.assertEqual([live.add(t) for t in ("ba", "c", "ab", "ba", "")], [1, 1, 2, 3, 1])
        self.assertEqual(live.group_of("ab"), ["ba", "ab", "ba"])
        self.assertEqual(live.group_of("abb"), [])
        self.assertEqual(live.groups(), [["ba", "ab", "ba"], ["c"], [""]])

    def test_returned_lists_are_copies(self):
        live = LiveAnagramGroups()
        live.add("ab")
        live.group_of("ab").append("x")
        live.groups()[0].append("y")
        live.groups().clear()
        self.assertEqual(live.groups(), [["ab"]])

    def test_bad_input(self):
        live = LiveAnagramGroups()
        for bad in (None, 3, ["a"]):
            with self.assertRaises(ValueError):
                live.add(bad)
            with self.assertRaises(ValueError):
                live.group_of(bad)
        self.assertEqual(live.groups(), [])


class RandomTests(GroupTestCase):
    def test_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(1200):
            alphabet = rng.choice(("ab", "abc", "ayz", "abcdefghijklmnopqrstuvwxyz"))
            words = ["".join(rng.choices(alphabet, k=rng.randint(0, 6)))
                     for _ in range(rng.randint(0, 14))]
            # Add shuffled copies so that wide alphabets also have real groups.
            for word in words[:4]:
                words.append("".join(rng.sample(word, len(word))))
            rng.shuffle(words)
            expected = brute_groups(words)
            for version in all_versions():
                self.assertGroups(version(words), expected, (version.__name__, words))

    def test_any_characters_against_brute_force(self):
        rng = random.Random(2023)
        for _ in range(500):
            strings = ["".join(rng.choices("aA é\u4e2d\U0001f600", k=rng.randint(0, 4)))
                       for _ in range(rng.randint(0, 20))]
            expected = brute_groups(strings)
            for version in any_character_versions():
                self.assertGroups(version(strings), expected, (version.__name__, strings))
            live = LiveAnagramGroups()
            for text in strings:
                live.add(text)
            self.assertEqual(live.groups(), expected)


if __name__ == "__main__":
    unittest.main()
