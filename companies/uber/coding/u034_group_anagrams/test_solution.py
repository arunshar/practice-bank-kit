import json
import random
import tempfile
import tracemalloc
import unittest
from pathlib import Path

from solution import (
    LiveAnagramGroups,
    group_anagrams,
    group_anagrams_any_text,
    group_anagrams_baseline,
    group_large_file,
    solve_text,
)


def any_character_versions():
    return (group_anagrams_baseline, group_anagrams_any_text)


def all_versions():
    return (group_anagrams,) + any_character_versions()


def brute_is_anagram(left, right):
    """Cross off the characters of left one at a time."""
    rest = list(right)
    for char in left:
        if char not in rest:
            return False
        rest.remove(char)
    return not rest


def brute_groups(strs):
    """Compare each string with one member of every group, then sort."""
    groups = []
    for text in strs:
        for group in groups:
            if brute_is_anagram(group[0], text):
                group.append(text)
                break
        else:
            groups.append([text])
    return sorted(sorted(group) for group in groups)


def as_text(strs):
    return "".join(line + "\n" for line in [str(len(strs)), *strs])


def random_words(rng):
    alphabet = rng.choice(("ab", "abc", "ayz", "abcdefghijklmnopqrstuvwxyz"))
    words = ["".join(rng.choices(alphabet, k=rng.randint(0, 6)))
             for _ in range(rng.randint(0, 14))]
    # Add shuffled copies so that wide alphabets also have real groups.
    for word in words[:4]:
        words.append("".join(rng.sample(word, len(word))))
    rng.shuffle(words)
    return words


class ExampleTests(unittest.TestCase):
    SOURCE_INPUT = ["eat", "tea", "tan", "ate", "nat", "bat"]
    SOURCE_OUTPUT = [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]
    CASES = [
        (SOURCE_INPUT, SOURCE_OUTPUT),
        (["", "x", "", "x", "y"], [["", ""], ["x", "x"], ["y"]]),
        (["bba", "aab", "ab", "abb", "baa"], [["aab", "baa"], ["ab"], ["abb", "bba"]]),
        ([], []),
    ]

    def test_examples(self):
        for version in all_versions():
            for strs, expected in self.CASES:
                with self.subTest(version=version.__name__, strs=strs):
                    self.assertEqual(version(strs), expected)

    def test_source_example_as_text(self):
        self.assertEqual(solve_text("6\neat\ntea\ntan\nate\nnat\nbat\n"),
                         '[["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]')

    def test_any_characters_example(self):
        strs = ["eat", "Tea", "én", "né", "b a", "ab", "a b"]
        expected = [["Tea"], ["a b", "b a"], ["ab"], ["eat"], ["né", "én"]]
        for version in any_character_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(strs), expected)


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
                self.assertEqual(version(letters + letters),
                                 [[c, c] for c in reversed(letters)])

    def test_groups_are_ordered_by_their_smallest_string(self):
        # The first string seen in a group is not always its smallest one.
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(["za", "m", "az"]), [["az", "za"], ["m"]])
                # A prefix comes before a longer string.
                self.assertEqual(version(["ab", "a", "aab"]), [["a"], ["aab"], ["ab"]])

    def test_same_letters_with_different_counts(self):
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(["aaaa", "b", "aa", "ab", "a"]),
                                 [["a"], ["aa"], ["aaaa"], ["ab"], ["b"]])

    def test_counts_of_two_digits(self):
        # Joining counts without a separator would confuse such words.
        words = ["a" + "b" * 11, "a" * 11 + "b", "b" * 11 + "a"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words), [[words[1]], [words[0], words[2]]])

    def test_counts_that_differ_by_a_power_of_two(self):
        # A 64-bit product of primes would merge the first two words.
        words = ["a" * 64 + "b", "a" * 64 + "c", "b" + "a" * 64]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version(words), [[words[0], words[2]], [words[1]]])

    def test_long_strings(self):
        first = "ab" * 20000
        second = "b" * 20000 + "a" * 20000
        third = "a" * 20001 + "b" * 19999
        for version in all_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version([second, third, first]), [[third], [first, second]])

    def test_input_is_not_changed_and_may_be_an_iterator(self):
        words = ["ba", "c", "ab"]
        for version in all_versions():
            with self.subTest(version=version.__name__):
                version(words)
                self.assertEqual(words, ["ba", "c", "ab"])
                self.assertEqual(version(iter(words)), [["ab", "ba"], ["c"]])

    def test_composed_and_decomposed_accents_differ(self):
        composed, decomposed = "\u00e9", "e\u0301"
        for version in any_character_versions():
            with self.subTest(version=version.__name__):
                self.assertEqual(version([composed, decomposed]), [[decomposed], [composed]])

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

    def test_stated_limits(self):
        # 100,000 strings and 1,000,000 characters in total.
        rng = random.Random(34)
        words = ["".join(rng.choices("abc", k=10)) for _ in range(100_000)]
        result = group_anagrams(words)
        self.assertEqual(sorted(words), sorted(w for group in result for w in group))
        # Ten letters over three symbols allow 66 different count triples.
        self.assertEqual(len(result), 66)


class TextTests(unittest.TestCase):
    def test_empty_strings_are_blank_lines(self):
        self.assertEqual(solve_text("3\n\nb\n\n"), '[["", ""], ["b"]]')
        self.assertEqual(solve_text("1\n\n"), '[[""]]')
        self.assertEqual(solve_text("0\n"), "[]")
        self.assertEqual(solve_text("0"), "[]")

    def test_last_newline_may_be_missing(self):
        self.assertEqual(solve_text("2\nba\nab"), '[["ab", "ba"]]')
        # The last string is empty and its own newline is missing.
        self.assertEqual(solve_text("2\na\n"), '[[""], ["a"]]')
        self.assertEqual(solve_text("1\n"), '[[""]]')

    def test_only_newlines_separate_strings(self):
        # str.splitlines would also split at these characters.
        for mark in ("\x0b", "\x0c", "\x1c", "\x85", "\u2028"):
            with self.subTest(mark=mark), self.assertRaises(ValueError):
                solve_text("2\na" + mark + "b\n")

    def test_windows_line_ends_and_extra_blank_lines(self):
        self.assertEqual(solve_text("2\r\nba\r\nab\r\n"), '[["ab", "ba"]]')
        self.assertEqual(solve_text("1\na\n\n\n"), '[["a"]]')

    def test_bad_text(self):
        for bad in ("", "\n", "x\na\n", "-1\n", "+1\na\n", " 1\na\n", "1.0\na\n",
                    "\u0661\na\n", "\u00b2\na\nb\n", "1", "2\na", "3\na\n", "3\n",
                    "1\na\nb\n", "1\na\n\nb\n", "0\na\n", "1\nA\n", "1\na b\n", None, 3):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    solve_text(bad)


class LargeFileTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        self.source = self.folder / "input.txt"
        self.target = self.folder / "output.txt"
        self.work = self.folder / "work"
        self.work.mkdir()

    def run_parts(self, text, parts):
        self.source.write_text(text, encoding="utf-8")
        count = group_large_file(self.source, self.target, self.work, parts)
        groups = [json.loads(line) for line in self.target.read_text().splitlines()]
        self.assertEqual(count, len(groups))
        self.assertEqual(list(self.work.iterdir()), [])  # temporary files are gone
        return groups

    def test_matches_brute_force_for_any_number_of_parts(self):
        rng = random.Random(3434)
        for parts in (1, 2, 3, 7, 40):
            for _ in range(12):
                words = random_words(rng)
                groups = self.run_parts(as_text(words), parts)
                # Lines may come in any order, but each group must be sorted.
                self.assertEqual(sorted(groups), brute_groups(words), (parts, words))

    def test_empty_strings_and_no_strings(self):
        self.assertEqual(sorted(self.run_parts("3\n\na\n", 4)), [["", ""], ["a"]])
        self.assertEqual(self.run_parts("0\n", 4), [])

    def test_bad_input_leaves_output_alone(self):
        self.target.write_text("old")
        for text in ("2\na", "1\na\nb\n", "2\na\nB\n", "x\n", ""):
            with self.subTest(text=text):
                self.source.write_text(text)
                with self.assertRaises(ValueError):
                    group_large_file(self.source, self.target, self.work, 3)
                self.assertEqual(self.target.read_text(), "old")
                self.assertEqual(list(self.work.iterdir()), [])

    def test_bad_parts(self):
        self.source.write_text("1\na\n")
        for parts in (0, -1, True, 2.0, "2", None):
            with self.subTest(parts=parts):
                with self.assertRaises(ValueError):
                    group_large_file(self.source, self.target, self.work, parts)

    def test_more_parts_use_less_memory(self):
        rng = random.Random(340)
        letters = "abcdefghijklmnopqrstuvwxyz"
        words = ["".join(rng.choices(letters, k=8)) for _ in range(30000)]
        self.source.write_text(as_text(words))
        peaks = []
        for parts in (1, 8):
            tracemalloc.start()
            try:
                group_large_file(self.source, self.target, self.work, parts)
                peaks.append(tracemalloc.get_traced_memory()[1])
            finally:
                tracemalloc.stop()
        self.assertLess(peaks[1], peaks[0] / 2)


class LiveTests(unittest.TestCase):
    def test_add_and_query(self):
        live = LiveAnagramGroups()
        self.assertEqual(live.groups(), [])
        self.assertEqual(live.group_of("ab"), [])
        self.assertEqual(live.groups(), [])  # a query stores nothing
        self.assertEqual([live.add(t) for t in ("ba", "c", "ab", "ba", "")], [1, 1, 2, 3, 1])
        self.assertEqual(live.group_of("ab"), ["ba", "ab", "ba"])
        self.assertEqual(live.group_of("abb"), [])
        self.assertEqual(live.groups(), [[""], ["ab", "ba", "ba"], ["c"]])
        self.assertEqual(live.group_of("ab"), ["ba", "ab", "ba"])  # still oldest first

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
        rng = random.Random(23)
        for _ in range(1200):
            words = random_words(rng)
            expected = brute_groups(words)
            for version in all_versions():
                self.assertEqual(version(words), expected, (version.__name__, words))
            self.assertEqual(solve_text(as_text(words)), json.dumps(expected))

    def test_any_characters_against_brute_force(self):
        rng = random.Random(2023)
        for _ in range(500):
            strs = ["".join(rng.choices("aA é\u4e2d\U0001f600", k=rng.randint(0, 4)))
                    for _ in range(rng.randint(0, 20))]
            expected = brute_groups(strs)
            for version in any_character_versions():
                self.assertEqual(version(strs), expected, (version.__name__, strs))
            live = LiveAnagramGroups()
            for text in strs:
                live.add(text)
            self.assertEqual(live.groups(), expected)


if __name__ == "__main__":
    unittest.main()
