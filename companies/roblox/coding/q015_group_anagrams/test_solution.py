import random
import unittest

from solution import (
    LiveAnagramGroups,
    group_anagrams,
    group_anagrams_any_text,
    group_anagrams_baseline,
    group_by_contents,
    solve_text,
)

SOURCE_WORDS = ["eat", "tea", "tan", "ate", "nat", "bat"]
SOURCE_GROUPS = [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]


def any_character_versions():
    return (group_anagrams_baseline, group_anagrams_any_text)


def all_versions():
    return (group_anagrams,) + any_character_versions()


def brute_same_contents(left, right):
    """Cross off the parts of left one at a time."""
    rest = list(right)
    for part in left:
        if part not in rest:
            return False
        rest.remove(part)
    return not rest


def brute_groups(strings):
    """Compare each string with the first member of every group."""
    groups = []
    for text in strings:
        for group in groups:
            if brute_same_contents(group[0], text):
                group.append(text)
                break
        else:
            groups.append([text])
    return groups


class ExampleTests(unittest.TestCase):
    CASES = [
        (SOURCE_WORDS, SOURCE_GROUPS),
        (["", "x", "", "x", "y"], [["", ""], ["x", "x"], ["y"]]),
        (["aab", "abb", "ab", "bba", "baa"], [["aab", "baa"], ["abb", "bba"], ["ab"]]),
        ([], []),
    ]

    def test_examples(self):
        for version in all_versions():
            for strings, expected in self.CASES:
                with self.subTest(version=version.__name__, strings=strings):
                    self.assertEqual(version(strings), expected)

    def test_source_example_as_text(self):
        self.assertEqual(solve_text("6\neat\ntea\ntan\nate\nnat\nbat\n"),
                         "eat tea ate\ntan nat\nbat")

    def test_text_example_with_empty_words(self):
        self.assertEqual(solve_text("4\nab\n\nba\n\n"), "ab ba\n ")

    def test_any_characters_example(self):
        strings = ["Tea", "eat", "né", "én", "a b", "b a", "ab"]
        expected = [["Tea"], ["eat"], ["né", "én"], ["a b", "b a"], ["ab"]]
        for version in any_character_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(strings), expected)

    def test_records_example(self):
        records = [("ana", ["hat", "cape", "hat"]), ("bo", ["cape", "hat"]),
                   ("cy", ["hat", "hat", "cape"]), ("di", []), ("eli", ["hat", "cape"])]
        self.assertEqual(group_by_contents(records), [["ana", "cy"], ["bo", "eli"], ["di"]])


class EdgeTests(unittest.TestCase):
    def test_single_inputs(self):
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version([""]), [[""]])
                self.assertEqual(version(["q"]), [["q"]])

    def test_every_single_letter_is_its_own_group(self):
        letters = list("zyxwvutsrqponmlkjihgfedcba")
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(letters + letters), [[c, c] for c in letters])

    def test_input_order_decides_output_order(self):
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(["ba", "c", "ab"]), [["ba", "ab"], ["c"]])
                self.assertEqual(version(["c", "ab", "ba"]), [["c"], ["ab", "ba"]])

    def test_counts_of_two_digits(self):
        # Joining counts without a separator would confuse such words.
        words = ["a" + "b" * 11, "a" * 11 + "b", "b" * 11 + "a"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words), [[words[0], words[2]], [words[1]]])

    def test_largest_source_input(self):
        rng = random.Random(4)
        base = "abcdefghijklmnopqrstuvwxyz" * 3 + "a" * 22
        words = ["".join(rng.sample(base, 100)) for _ in range(10000)]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words), [words])

    def test_input_is_not_changed_and_may_be_an_iterator(self):
        words = ["ab", "c", "ba"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                version(words)
                self.assertEqual(words, ["ab", "c", "ba"])
                self.assertEqual(version(iter(words)), [["ab", "ba"], ["c"]])

    def test_composed_and_decomposed_accents_differ(self):
        composed, decomposed = "\u00e9", "e\u0301"
        for version in any_character_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version([composed, decomposed]), [[composed], [decomposed]])

    def test_bad_input(self):
        for version in all_versions():
            for bad in ("abc", "", ["ab", 3], [None], [b"ab"], [["a"]]):
                with self.subTest(version=version.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        version(bad)

    def test_base_version_rejects_other_characters(self):
        # The backtick and the brace sit right next to a and z in ASCII.
        for bad in ("`", "{", "A", "Z", " ", "1", "\u00e9", "\u0430"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    group_anagrams(["ab", "a" + bad])


class TextTests(unittest.TestCase):
    def test_empty_words_are_blank_lines(self):
        self.assertEqual(solve_text("3\n\nb\n\n"), " \nb")
        self.assertEqual(solve_text("1\n\n"), "")
        self.assertEqual(solve_text("2\nb\n\n"), "b\n")

    def test_last_newline_may_be_missing(self):
        self.assertEqual(solve_text("2\nba\nab"), "ba ab")
        # The last word is empty and its own newline is missing.
        self.assertEqual(solve_text("2\na\n"), "a\n")
        self.assertEqual(solve_text("1\n"), "")

    def test_windows_line_ends_and_extra_blank_lines(self):
        self.assertEqual(solve_text("2\r\nba\r\nab\r\n"), "ba ab")
        self.assertEqual(solve_text("1\na\n\n\n"), "a")

    def test_only_newlines_separate_words(self):
        # str.splitlines would also split at these characters.
        for mark in ("\x0b", "\x0c", "\x1c", "\x85", "\u2028", "\r"):
            with self.subTest(mark=mark), self.assertRaises(ValueError):
                solve_text("2\na" + mark + "b\n")

    def test_bad_text(self):
        for bad in ("", "\n", "x\na\n", "-1\n", "+1\na\n", " 1\na\n", "1.0\na\n",
                    "\u0661\na\n", "\u00b2\na\nb\n", "0", "0\n", "1", "2\na", "3\na\n",
                    "3\n", "1\na\nb\n", "1\na\n\nb\n", "1\nA\n", "1\na b\n", None, 3):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    solve_text(bad)


    def test_header_with_zeros_or_too_many_digits(self):
        self.assertEqual(solve_text("002\nab\nba"), "ab ba")
        for header in ("9" * 5000, "1_0", "1 ", "\uff11", "00"):
            with self.subTest(header=header[:5]), self.assertRaises(ValueError):
                solve_text(header + "\na\n")

    def test_all_words_empty(self):
        self.assertEqual(solve_text("3\n\n\n\n"), "  ")


class KeyCollisionTests(unittest.TestCase):
    def test_same_length_same_letters_or_same_letter_sum(self):
        # Pairs share a letter set, a length, or a sum of letter positions.
        words = ["aabb", "aaab", "abbb", "ad", "bc", "aabb"[::-1]]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words),
                                 [["aabb", "bbaa"], ["aaab"], ["abbb"], ["ad"], ["bc"]])

    def test_prime_product_overflow_words(self):
        # Both products are 0 modulo 2**64 when a, b, c map to 2, 3, 5.
        words = ["a" * 64 + "b", "a" * 64 + "c"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words), [[words[0]], [words[1]]])


class RecordTests(unittest.TestCase):
    def test_item_borders_and_counts_matter(self):
        records = [("a", ["ab", "c"]), ("b", ["a", "bc"]), ("c", ["c", "ab"]),
                   ("d", ["ab", "c", "c"]), ("e", ["Ab", "c"])]
        self.assertEqual(group_by_contents(records), [["a", "c"], ["b"], ["d"], ["e"]])

    def test_empty_cases_and_iterators(self):
        self.assertEqual(group_by_contents([]), [])
        self.assertEqual(group_by_contents([("a", []), ("b", [""]), ("", [])]),
                         [["a", ""], ["b"]])
        self.assertEqual(group_by_contents(iter([("a", iter("xy")), ("b", ("y", "x"))])),
                         [["a", "b"]])

    def test_bad_records(self):
        for bad in ([("a", ["x"]), ("a", ["y"])], [(1, ["x"])], [("a", "x")],
                    [("a", ["x", 2])]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    group_by_contents(bad)


class LiveTests(unittest.TestCase):
    def test_add_and_query(self):
        live = LiveAnagramGroups()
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


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(1200):
            alphabet = rng.choice(("ab", "abc", "ayz", "abcdefghijklmnopqrstuvwxyz"))
            words = ["".join(rng.choices(alphabet, k=rng.randint(0, 6)))
                     for _ in range(rng.randint(1, 14))]
            # Add shuffled copies so that wide alphabets also have real groups.
            for word in words[:4]:
                words.append("".join(rng.sample(word, len(word))))
            rng.shuffle(words)
            expected = brute_groups(words)
            for version in all_versions():
                self.assertEqual(version(words), expected, (version.__name__, words))
            text = "\n".join([str(len(words)), *words]) + "\n"
            self.assertEqual(solve_text(text), "\n".join(" ".join(g) for g in expected))

    def test_any_characters_against_brute_force(self):
        rng = random.Random(2015)
        for _ in range(500):
            strings = ["".join(rng.choices("aA é\u4e2d\U0001f600", k=rng.randint(0, 4)))
                       for _ in range(rng.randint(0, 20))]
            expected = brute_groups(strings)
            for version in any_character_versions():
                self.assertEqual(version(strings), expected, (version.__name__, strings))
            live = LiveAnagramGroups()
            for text in strings:
                live.add(text)
            self.assertEqual(live.groups(), expected)

    def test_records_against_brute_force(self):
        rng = random.Random(150)
        for _ in range(500):
            bags = [tuple(rng.choices(("a", "b", "ab", "ba"), k=rng.randint(0, 4)))
                    for _ in range(rng.randint(0, 12))]
            records = [(f"r{i}", bag) for i, bag in enumerate(bags)]
            by_name = dict(records)
            result = group_by_contents(records)
            self.assertEqual([[by_name[name] for name in group] for group in result],
                             brute_groups(bags))
            for group in result:
                self.assertEqual(group, sorted(group, key=lambda name: int(name[1:])))


if __name__ == "__main__":
    unittest.main()
