"""Tests for q027. They import only public names from solution."""

import random
import time
import unittest

from solution import (
    DROP_ALL,
    KEEP_ALL,
    KEEP_FIRST,
    SurvivorStream,
    remove_extended_strings,
    remove_parent_folders,
    remove_prefix_strings,
    remove_prefix_strings_with_copies,
    remove_suffix_strings,
)

LIST_FUNCTIONS = (
    remove_prefix_strings,
    lambda words: remove_prefix_strings_with_copies(words, KEEP_ALL),
    remove_extended_strings,
    remove_parent_folders,
    remove_suffix_strings,
)


def brute_prefix(words):
    return [
        w for w in words if not any(len(o) > len(w) and o.startswith(w) for o in words)
    ]


def brute_extended(words):
    return [
        w for w in words if not any(len(o) < len(w) and w.startswith(o) for o in words)
    ]


def brute_suffix(words):
    return [
        w for w in words if not any(len(o) > len(w) and o.endswith(w) for o in words)
    ]


def brute_drop_all(words):
    return [
        w
        for i, w in enumerate(words)
        if not any(i != j and o.startswith(w) for j, o in enumerate(words))
    ]


def brute_folders(paths):
    def is_ancestor(a, b):
        return a != b and (a == "/" or b.startswith(a + "/"))

    return [p for p in paths if not any(is_ancestor(p, q) for q in paths)]


def random_words(rng):
    # "!" sorts before the letters, and the last character is outside ASCII.
    return [
        "".join(rng.choice("ab!\u00e9") for _ in range(rng.randint(0, 5)))
        for _ in range(rng.randint(0, 12))
    ]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            (
                ["rob", "roblox", "game", "robux", "games", "gear"],
                ["roblox", "robux", "games", "gear"],
            ),
            (["abc", "a", "ab"], ["abc"]),
            (["cat", "scat", "Cats"], ["cat", "scat", "Cats"]),
            (["map", "sky", "map", "skyline"], ["map", "map", "skyline"]),
            (["", "x"], ["x"]),
            ([""], [""]),
            ([], []),
        ]
        for words, expected in cases:
            with self.subTest(words=words):
                self.assertEqual(remove_prefix_strings(words), expected)

    def test_copies_of_a_removed_string_all_go(self):
        self.assertEqual(remove_prefix_strings(["a", "ab", "a"]), ["ab"])

    def test_only_empty_strings_stay(self):
        self.assertEqual(remove_prefix_strings(["", ""]), ["", ""])

    def test_characters_that_sort_before_letters(self):
        self.assertEqual(remove_prefix_strings(["ab", "a", "a b", "a!"]), ["ab", "a b", "a!"])

    def test_any_unicode(self):
        self.assertEqual(remove_prefix_strings(["日本", "日", "本"]), ["日本", "本"])

    def test_look_alike_text_is_different(self):
        # Arabic-Indic digits are not ASCII digits.
        words = ["3", "\u0663\u0664", "\u0663", "34"]
        self.assertEqual(remove_prefix_strings(words), ["\u0663\u0664", "34"])
        # "e" begins "e" plus an accent mark, but not the single character.
        words = ["e", "\u00e9"]
        self.assertEqual(remove_prefix_strings(words), words)
        self.assertEqual(remove_prefix_strings(["e", "e\u0301"]), ["e\u0301"])

    def test_long_chain_in_any_order(self):
        words = ["a" * size for size in range(1500)] + ["a" * 700 + "!", "a" * 700 + "~"]
        random.Random(5).shuffle(words)
        expected = [w for w in words if len(w) == 1499 or w[-1:] in ("!", "~")]
        self.assertEqual(remove_prefix_strings(words), expected)

    def test_input_is_unchanged(self):
        words = ["b", "a", "ab"]
        remove_prefix_strings(words)
        self.assertEqual(words, ["b", "a", "ab"])

    def test_random_against_brute_force(self):
        rng = random.Random(27)
        for _ in range(4000):
            words = random_words(rng)
            self.assertEqual(remove_prefix_strings(words), brute_prefix(words), words)

    def test_large_input(self):
        rng = random.Random(1)
        words = ["".join(rng.choice("abcd") for _ in range(12)) for _ in range(100_000)]
        long_word = "z" * 100_000
        start = time.perf_counter()
        result = remove_prefix_strings(words + ["z", long_word])
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(result, words + [long_word])


class BadInputTests(unittest.TestCase):
    def test_single_string_and_wrong_items(self):
        for function in LIST_FUNCTIONS:
            for bad in ("/ab", ["/a", 3], ["/a", None], [b"/a"]):
                with self.subTest(function=function, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)

    def test_stream_rejects_other_types(self):
        stream = SurvivorStream()
        for bad in (None, 5, ["a"]):
            with self.assertRaises(ValueError):
                stream.add(bad)
        self.assertEqual(stream.survivors(), [])


class CopiesTests(unittest.TestCase):
    def test_example(self):
        words = ["map", "sky", "map"]
        expected = {
            KEEP_ALL: ["map", "sky", "map"],
            KEEP_FIRST: ["map", "sky"],
            DROP_ALL: ["sky"],
        }
        for rule, answer in expected.items():
            self.assertEqual(remove_prefix_strings_with_copies(words, rule), answer)

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            remove_prefix_strings_with_copies(["a"], "other")

    def test_dropped_copies_still_remove_their_prefixes(self):
        self.assertEqual(remove_prefix_strings_with_copies(["a", "ab", "ab"], DROP_ALL), [])

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(2000):
            words = random_words(rng)
            kept = brute_prefix(words)
            first = [w for i, w in enumerate(kept) if w not in kept[:i]]
            self.assertEqual(remove_prefix_strings_with_copies(words, KEEP_ALL), kept)
            self.assertEqual(remove_prefix_strings_with_copies(words, KEEP_FIRST), first)
            self.assertEqual(
                remove_prefix_strings_with_copies(words, DROP_ALL), brute_drop_all(words)
            )


class ExtendedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(remove_extended_strings(["abc", "a", "b", "ab"]), ["a", "b"])
        self.assertEqual(remove_extended_strings(["x", "", "y"]), [""])
        self.assertEqual(remove_extended_strings(["a", "ab", "a"]), ["a", "a"])
        self.assertEqual(remove_extended_strings([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(2000):
            words = random_words(rng)
            self.assertEqual(remove_extended_strings(words), brute_extended(words), words)


class FolderTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(remove_parent_folders(["/a", "/ab", "/a/b"]), ["/ab", "/a/b"])
        self.assertEqual(remove_parent_folders(["/", "/a"]), ["/a"])
        self.assertEqual(remove_parent_folders(["/", "/"]), ["/", "/"])
        self.assertEqual(remove_parent_folders([]), [])

    def test_name_that_sorts_between(self):
        # As plain text, "/a!" stands between "/a" and "/a/b".
        self.assertEqual(remove_parent_folders(["/a", "/a!", "/a/b"]), ["/a!", "/a/b"])

    def test_deep_path(self):
        deep = "/a" * 5000
        self.assertEqual(remove_parent_folders([deep, "/", "/a/a"]), [deep])

    def test_malformed_paths(self):
        for bad in ("", "a", "a/b", "/a/", "//", "/a//b"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    remove_parent_folders([bad])

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(2000):
            paths = [
                "/" + "/".join(rng.choice(("a", "ab", "a!")) for _ in range(rng.randint(0, 4)))
                for _ in range(rng.randint(0, 10))
            ]
            self.assertEqual(remove_parent_folders(paths), brute_folders(paths), paths)


class SuffixTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            remove_suffix_strings(["time", "me", "bell", "ell"]), ["time", "bell"]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(2000):
            words = random_words(rng)
            self.assertEqual(remove_suffix_strings(words), brute_suffix(words), words)


class StreamTests(unittest.TestCase):
    def test_example(self):
        stream = SurvivorStream()
        self.assertEqual([stream.add(w) for w in ("rob", "roblox", "rob")], [None, "rob", None])
        self.assertEqual(stream.survivors(), ["roblox"])

    def test_empty_string_is_pushed_out_once(self):
        stream = SurvivorStream()
        self.assertEqual(stream.survivors(), [])
        self.assertEqual([stream.add(w) for w in ("", "", "x", "y")], [None, None, "", None])
        self.assertEqual(stream.survivors(), ["x", "y"])

    def test_very_long_string(self):
        stream = SurvivorStream()
        word = "a" * 100_000
        self.assertIsNone(stream.add(word))
        self.assertEqual(stream.add(word + "b"), word)
        self.assertEqual(stream.survivors(), [word + "b"])

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(1000):
            stream = SurvivorStream()
            seen = []
            for word in random_words(rng):
                before = set(brute_prefix(seen))
                seen.append(word)
                after = brute_prefix(seen)
                gone = before - set(after)
                self.assertEqual(stream.add(word), gone.pop() if gone else None)
                self.assertEqual(gone, set())
                self.assertEqual(stream.survivors(), after)


if __name__ == "__main__":
    unittest.main()
