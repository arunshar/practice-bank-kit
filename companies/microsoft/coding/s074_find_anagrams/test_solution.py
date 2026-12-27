import itertools
import random
import unittest

from solution import (
    AnagramIndex,
    anagram_key,
    find_anagram_starts,
    find_anagrams,
    find_anagrams_any,
    integer_key,
    prime_product,
    solve_text,
)


def brute_is_anagram(left, right):
    """Cross off the characters of left one at a time."""
    rest = list(right)
    for char in left:
        if char not in rest:
            return False
        rest.remove(char)
    return not rest


def brute_find(words, target):
    return [word for word in words if brute_is_anagram(word, target)]


def brute_starts(text, target):
    size = len(target)
    return [i for i in range(len(text) - size + 1)
            if brute_is_anagram(text[i:i + size], target)]


def index_find(words, target):
    return AnagramIndex(words).find(target)


def list_versions():
    return (find_anagrams, find_anagrams_any, index_find)


class ListTests(unittest.TestCase):
    CASES = [
        (["listen", "silent", "google", "enlist", "banana"], "listen",
         ["listen", "silent", "enlist"]),
        (["aab", "abb", "ab", "baa", "aab"], "aba", ["aab", "baa", "aab"]),
        (["cat", "dog"], "bird", []),
        (["a", "", "b", ""], "", ["", ""]),
        ([], "a", []),
        ([], "", []),
        (["", "a"], "a", ["a"]),
        (["z", "a", "zz", "az"], "za", ["az"]),
    ]

    def test_examples_and_edges(self):
        for version in list_versions():
            for words, target, expected in self.CASES:
                with self.subTest(version=version.__name__, words=words, target=target):
                    self.assertEqual(version(words, target), expected)

    def test_same_letters_with_different_counts(self):
        words = ["a" + "b" * 11, "a" * 11 + "b", "b" * 11 + "a", "ab"]
        for version in list_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words, "bbbbbabbbbbb"), [words[0], words[2]])

    def test_input_is_not_changed_and_may_be_an_iterator(self):
        words = ["ab", "c", "ba"]
        for version in list_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words, "ab"), ["ab", "ba"])
                self.assertEqual(words, ["ab", "c", "ba"])
                self.assertEqual(version(iter(words), "ab"), ["ab", "ba"])

    def test_bad_arguments(self):
        for version in list_versions():
            for words, target in (("ab", "ab"), ("", ""), (["ab", 3], "ab"), ([None], "a"),
                                  ([b"a"], "a"), (["a"], None), (["a"], 5), (["a"], ["a"])):
                with self.subTest(version=version.__name__, words=words, target=target):
                    with self.assertRaises(ValueError):
                        version(words, target)

    def test_only_a_to_z(self):
        # The backtick and the brace sit right next to a and z in ASCII.
        for version in (find_anagrams, index_find):
            for bad in ("`", "{", "A", "Z", " ", "1", "\u00e9", "\u0430"):
                with self.subTest(version=version.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        version(["ab", "longer" + bad], "ab")
                    with self.assertRaises(ValueError):
                        version(["ab"], bad)

    def test_any_characters(self):
        words = ["Tea", "eat", "tea", "n\u00e9", "\u00e9n", "ne\u0301", "a b", "ab"]
        self.assertEqual(find_anagrams_any(words, "ate"), ["eat", "tea"])
        self.assertEqual(find_anagrams_any(words, "\u00e9n"), ["n\u00e9", "\u00e9n"])
        self.assertEqual(find_anagrams_any(words, " ab"), ["a b"])

    def test_random_against_brute_force(self):
        rng = random.Random(74)
        for _ in range(1500):
            alphabet = rng.choice(("ab", "abc", "ayz", "abcdefghijklmnopqrstuvwxyz"))
            target = "".join(rng.choices(alphabet, k=rng.randint(0, 6)))
            words = ["".join(rng.choices(alphabet, k=rng.randint(0, 6)))
                     for _ in range(rng.randint(0, 12))]
            words += ["".join(rng.sample(target, len(target))) for _ in range(2)]
            rng.shuffle(words)
            expected = brute_find(words, target)
            for version in list_versions():
                self.assertEqual(version(words, target), expected,
                                 (version.__name__, words, target))

    def test_full_size(self):
        many = ["a", "b"] * 100000
        for version in list_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(many, "b"), ["b"] * 100000)
                half = 50000
                word = "a" * half + "b" * half
                self.assertEqual(version([word, "a" * (2 * half)], "ba" * half), [word])


class IndexTests(unittest.TestCase):
    def test_many_targets_and_copies(self):
        words = ["ab", "c", "ba"]
        index = AnagramIndex(words)
        words.append("ab")
        self.assertEqual(index.find("ba"), ["ab", "ba"])
        index.find("ba").append("x")
        self.assertEqual(index.find("ba"), ["ab", "ba"])
        self.assertEqual(index.find("abc"), [])
        self.assertEqual(index.find("c"), ["c"])


class KeyTests(unittest.TestCase):
    def test_equal_exactly_for_anagrams(self):
        words = ["".join(p) for size in range(5) for p in itertools.product("abz", repeat=size)]
        keys = {word: (anagram_key(word), integer_key(word, 4)) for word in words}
        for left, right in itertools.combinations(words, 2):
            same = brute_is_anagram(left, right)
            self.assertEqual(keys[left][0] == keys[right][0], same, (left, right))
            self.assertEqual(keys[left][1] == keys[right][1], same, (left, right))

    def test_key_is_hashable(self):
        self.assertEqual(len({anagram_key(w) for w in ("tea", "eat", "tee", "")}), 3)

    def test_every_letter_has_its_own_key(self):
        letters = "abcdefghijklmnopqrstuvwxyz"
        self.assertEqual(len({anagram_key(c) for c in letters}), 26)

    def test_full_count_does_not_spill_into_the_next_letter(self):
        for longest in (1, 2, 3, 4, 7, 8, 15, 16):
            with self.subTest(longest=longest):
                keys = {integer_key(letter * size, longest)
                        for letter in "abcyz" for size in range(1, longest + 1)}
                self.assertEqual(len(keys), 5 * longest)
                self.assertGreaterEqual(min(keys), 0)

    def test_bad_key_arguments(self):
        for bad in (None, 3, ["a"], "A", "`", "{"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                anagram_key(bad)
        for word, longest in (("ab", 1), ("", -1), ("a", True), ("a", 1.0), ("A", 1), (5, 9)):
            with self.subTest(word=word, longest=longest), self.assertRaises(ValueError):
                integer_key(word, longest)
        for word, modulus in (("a", 0), ("a", -5), ("a", True), ("a", 2.0), ("{", 7), (3, 7)):
            with self.subTest(word=word, modulus=modulus), self.assertRaises(ValueError):
                prime_product(word, modulus)

    def test_prime_product(self):
        self.assertEqual(prime_product("", 2**64), 1)
        self.assertEqual(prime_product("", 1), 0)
        self.assertEqual(prime_product("cab", 2**64), 30)
        self.assertEqual(prime_product("zz", 10**6), 10201)
        self.assertEqual(prime_product("z" * 9, 2**64), 101**9)
        self.assertNotEqual(prime_product("z" * 10, 2**64), 101**10)

    def test_reduced_prime_products_collide(self):
        for left, right, modulus in (("a" * 64 + "b", "a" * 64 + "c", 2**64),
                                     ("orttt", "acekvy", 10**9 + 7)):
            with self.subTest(left=left, right=right):
                self.assertEqual(prime_product(left, modulus), prime_product(right, modulus))
                self.assertEqual(find_anagrams([left, right], left), [left])


class TextTests(unittest.TestCase):
    SOURCE = "5\nlisten\nsilent\ngoogle\nenlist\nbanana\nlisten"

    def test_source_example(self):
        expected = "listen\nsilent\nenlist"
        self.assertEqual(solve_text(self.SOURCE), expected)
        self.assertEqual(solve_text(self.SOURCE + "\n"), expected)
        self.assertEqual(solve_text(self.SOURCE + "\n\n\n"), expected)
        self.assertEqual(solve_text(self.SOURCE.replace("\n", "\r\n") + "\r\n"), expected)

    def test_no_match_and_smallest_input(self):
        self.assertEqual(solve_text("2\ncat\ndog\nbird\n"), "")
        self.assertEqual(solve_text("1\na\na"), "a")

    def test_blank_lines_are_empty_words(self):
        self.assertEqual(solve_text("3\n\na\n\n\n"), "\n")  # two empty matches
        self.assertEqual(solve_text("2\n\nab\nba\n"), "ab")

    def test_malformed_input(self):
        for bad in ("", "\n", "x\na\na", "-1\na\na", "0\na", " 1\na\na", "1.0\na\na",
                    "\u0661\na\na", "\u00b2\na\nb\na", "1\na", "1\na\n", "2\na\nb\n",
                    "1\na\na\nb", "1\nA\na", "1\na b\na", None, 5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                solve_text(bad)


    def test_empty_target_and_odd_first_lines(self):
        self.assertEqual(solve_text("2\na\nb\n\n"), "")  # empty target, no match
        self.assertEqual(solve_text("002\nab\nba\nab"), "ab\nba")
        for bad in ("9" * 5000 + "\na\na", "1\na\rb\nab", "1\na\na\n \n"):
            with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                solve_text(bad)


class SubstringTests(unittest.TestCase):
    def test_examples_and_edges(self):
        for text, target, expected in (
            ("cbaebabacd", "abc", [0, 6]),
            ("abab", "ab", [0, 1, 2]),
            ("abba", "ab", [0, 2]),  # touching pieces
            ("aaaa", "aa", [0, 1, 2]),
            ("ab", "ab", [0]),
            ("a", "ab", []),
            ("", "a", []),
            ("aab", "abb", []),
            ("n\u00e9 \u00e9n", "\u00e9n", [0, 3]),
        ):
            with self.subTest(text=text, target=target):
                self.assertEqual(find_anagram_starts(text, target), expected)

    def test_bad_arguments(self):
        for text, target in (("abc", ""), ("", ""), (None, "a"), ("a", None), (["a"], "a")):
            with self.subTest(text=text, target=target), self.assertRaises(ValueError):
                find_anagram_starts(text, target)

    def test_random_against_brute_force(self):
        rng = random.Random(438)
        for _ in range(3000):
            alphabet = rng.choice(("ab", "abc", "abcd"))
            text = "".join(rng.choices(alphabet + "x", k=rng.randint(0, 25)))
            target = "".join(rng.choices(alphabet, k=rng.randint(1, 5)))
            self.assertEqual(find_anagram_starts(text, target),
                             brute_starts(text, target), (text, target))

    def test_extra_copies_and_characters_outside_the_target(self):
        for text, target, expected in (
            ("aaab", "ab", [2]),  # the need for a drops to -2 and comes back
            ("abxba", "ab", [0, 3]),
            ("xxxx", "ab", []),
            ("aabbaa", "aabb", [0, 1, 2]),
            ("\U0001f600a\U0001f600", "a\U0001f600", [0, 1]),
        ):
            with self.subTest(text=text, target=target):
                self.assertEqual(find_anagram_starts(text, target), expected)

    def test_long_target(self):
        half = 50000
        self.assertEqual(find_anagram_starts("ab" * (2 * half), "a" * half + "b" * half),
                         list(range(2 * half + 1)))


if __name__ == "__main__":
    unittest.main()
