import copy
import itertools
import random
import unittest

from solution import (
    AliasIndex,
    alias_chain,
    canonical_names,
    first_conflict,
    group_aliases,
)

BAD_ENTRIES = ["ab", ["a"], [], ["a", "b", "c"], ["a", ""], ["", "a"], ["a", 1],
               [None, "a"], None, 7, {"a", "b"}]


def brute_groups(pairs):
    """Merge overlapping sets again and again until nothing changes."""
    sets = [set(pair) for pair in pairs]
    changed = True
    while changed:
        changed = False
        for i, j in itertools.combinations(range(len(sets)), 2):
            if sets[i] & sets[j]:
                sets[i] |= sets[j]
                del sets[j]
                changed = True
                break
    return {min(group): sorted(group) for group in sets}


def brute_chain(pairs, start, end):
    """Try every simple path, in order of length and then of words."""
    words = sorted({word for pair in pairs for word in pair})
    linked = {(a, b) for a, b in pairs} | {(b, a) for a, b in pairs}
    if start == end:
        return [start]
    middle = [word for word in words if word not in (start, end)]
    for count in range(len(middle) + 1):
        for inner in itertools.permutations(middle, count):
            path = [start, *inner, end]
            if all(step in linked for step in zip(path, path[1:])):
                return path
    return []


def random_pairs(rng, words, most):
    return [[rng.choice(words), rng.choice(words)] for _ in range(rng.randint(0, most))]


class GroupAliasesTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(group_aliases([["a", "b"], ["b", "c"], ["d", "e"]]),
                         {"a": ["a", "b", "c"], "d": ["d", "e"]})

    def test_late_pair_joins_two_groups(self):
        self.assertEqual(group_aliases([["d", "c"], ["b", "a"], ["c", "b"]]),
                         {"a": ["a", "b", "c", "d"]})

    def test_repeated_and_reversed_pairs(self):
        self.assertEqual(group_aliases([["x", "y"], ["y", "x"], ["x", "y"]]),
                         {"x": ["x", "y"]})

    def test_word_paired_with_itself(self):
        self.assertEqual(group_aliases([["m", "m"]]), {"m": ["m"]})
        self.assertEqual(group_aliases([["m", "m"], ["m", "k"]]), {"k": ["k", "m"]})

    def test_empty(self):
        self.assertEqual(group_aliases([]), {})

    def test_code_point_order(self):
        self.assertEqual(group_aliases([["b", "B"], ["item10", "item9"]]),
                         {"B": ["B", "b"], "item10": ["item10", "item9"]})
        self.assertEqual(group_aliases([["ab", "a"], ["\u00e9", "z"]]),
                         {"a": ["a", "ab"], "z": ["z", "\u00e9"]})

    def test_spaces_are_kept(self):
        self.assertEqual(group_aliases([["a", "b"], ["a ", "c"]]),
                         {"a": ["a", "b"], "a ": ["a ", "c"]})

    def test_keys_ascend(self):
        result = group_aliases([["z", "y"], ["q", "a"], ["m", "n"]])
        self.assertEqual(list(result), ["a", "m", "y"])

    def test_tuples_and_input_unchanged(self):
        pairs = [("b", "a"), ["c", "b"]]
        before = copy.deepcopy(pairs)
        self.assertEqual(group_aliases(pairs), {"a": ["a", "b", "c"]})
        self.assertEqual(pairs, before)

    def test_bad_entries(self):
        for bad in BAD_ENTRIES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                group_aliases([["a", "b"], bad])

    def test_long_chains(self):
        words = [f"w{i:06d}" for i in range(50_000)]
        forward = [[a, b] for a, b in zip(words, words[1:])]
        shuffled = forward[:]
        random.Random(3).shuffle(shuffled)
        for pairs in (forward, forward[::-1], shuffled):
            self.assertEqual(group_aliases(pairs), {words[0]: words})

    def test_words_that_only_look_equal(self):
        # One letter with an accent, then a plain letter plus a combining accent.
        one, two = "\u00e9", "e\u0301"
        self.assertEqual(group_aliases([[one, "x"], [two, "y"]]),
                         {two: [two, "y"], "x": ["x", one]})
        # The digit three in ASCII and in Arabic script are different words.
        self.assertEqual(group_aliases([["3", "4"], ["\u0663", "5"]]),
                         {"3": ["3", "4"], "5": ["5", "\u0663"]})

    def test_order_is_by_code_point_not_by_utf16_unit(self):
        # U+1F600 sorts after U+FFFD by code point, and before it by UTF-16 unit.
        high, astral = "\ufffd", "\U0001f600"
        self.assertEqual(group_aliases([[astral, high]]), {high: [high, astral]})
        self.assertEqual(canonical_names([[astral, high]]), {astral: high, high: high})

    def test_balanced_joins_of_equal_groups(self):
        # Join blocks of 1, 2, 4, ... words through their last members.
        words = [f"{i:04d}" for i in range(1024)]
        pairs, step = [], 1
        while step < len(words):
            pairs += [[words[i + 2 * step - 1], words[i + step - 1]]
                      for i in range(0, len(words), 2 * step)]
            step *= 2
        self.assertEqual(group_aliases(pairs), {words[0]: words})
        self.assertEqual(len(group_aliases(pairs[:-1])), 2)
        self.assertEqual(set(canonical_names(pairs).values()), {words[0]})

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        words = ["a", "B", "b", "ab", "ba", "c", "d", "e10", "e9", "f", "g", "h"]
        for _ in range(1500):
            pairs = random_pairs(rng, words, 10)
            expected = brute_groups(pairs)
            result = group_aliases(pairs)
            self.assertEqual(result, expected)
            self.assertEqual(list(result), sorted(expected))


class CanonicalNamesTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(canonical_names([["c", "b"], ["b", "a"], ["e", "d"], ["m", "m"]]),
                         {"a": "a", "b": "a", "c": "a", "d": "d", "e": "d", "m": "m"})
        self.assertEqual(canonical_names([]), {})

    def test_bad_entries(self):
        for bad in BAD_ENTRIES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                canonical_names([bad])

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(500):
            pairs = random_pairs(rng, list("abcdefghij"), 9)
            expected = {word: key for key, group in brute_groups(pairs).items()
                        for word in group}
            self.assertEqual(canonical_names(pairs), expected)


class AliasIndexTest(unittest.TestCase):
    def test_walkthrough(self):
        index = AliasIndex()
        self.assertEqual(index.groups(), {})
        self.assertTrue(index.add("d", "c"))
        self.assertTrue(index.add("b", "a"))
        self.assertFalse(index.are_aliases("d", "a"))
        self.assertEqual(index.smallest("d"), "c")
        self.assertTrue(index.add("c", "b"))
        self.assertFalse(index.add("a", "d"))
        self.assertTrue(index.are_aliases("d", "a"))
        self.assertEqual(index.smallest("d"), "a")
        self.assertEqual(index.group("c"), ["a", "b", "c", "d"])

    def test_word_added_with_itself(self):
        index = AliasIndex()
        self.assertFalse(index.add("m", "m"))
        self.assertEqual(index.groups(), {"m": ["m"]})

    def test_unknown_words(self):
        index = AliasIndex()
        index.add("a", "b")
        for ask in (lambda: index.smallest("z"), lambda: index.group("z"),
                    lambda: index.are_aliases("a", "z"),
                    lambda: index.are_aliases("z", "z")):
            with self.assertRaises(KeyError):
                ask()

    def test_bad_words_change_nothing(self):
        index = AliasIndex()
        for bad in ("", None, 3):
            with self.assertRaises(ValueError):
                index.add("a", bad)
            with self.assertRaises(ValueError):
                index.add(bad, "a")
        self.assertEqual(index.groups(), {})

    def test_long_chain_added_from_the_far_end(self):
        words = [f"w{i:05d}" for i in range(20_000)]
        index = AliasIndex()
        for a, b in reversed(list(zip(words, words[1:]))):
            self.assertTrue(index.add(b, a))
        self.assertEqual(index.smallest(words[-1]), words[0])
        self.assertEqual(index.group(words[7]), words)

    def test_returned_lists_are_copies(self):
        index = AliasIndex()
        index.add("a", "b")
        index.group("a").append("zzz")
        index.groups()["a"].append("zzz")
        self.assertEqual(index.group("b"), ["a", "b"])

    def test_random_against_brute_force(self):
        rng = random.Random(36)
        words = list("abcdefgh")
        for _ in range(200):
            index, seen = AliasIndex(), []
            for _ in range(10):
                first, second = rng.choice(words), rng.choice(words)
                old = brute_groups(seen + [[first, first], [second, second]])
                was_linked = any(first in g and second in g for g in old.values())
                self.assertEqual(index.add(first, second), not was_linked)
                seen.append([first, second])
                expected = brute_groups(seen)
                self.assertEqual(index.groups(), expected)
                self.assertEqual(list(index.groups()), sorted(expected))
                for key, group in expected.items():
                    for word in group:
                        self.assertEqual(index.smallest(word), key)
                        self.assertEqual(index.group(word), group)
                        self.assertEqual(index.are_aliases(first, word), first in group)


class AliasChainTest(unittest.TestCase):
    def test_shortcut_is_used(self):
        pairs = [["a", "b"], ["b", "c"], ["c", "d"], ["a", "c"]]
        self.assertEqual(alias_chain(pairs, "a", "d"), ["a", "c", "d"])
        self.assertEqual(alias_chain(pairs, "d", "a"), ["d", "c", "a"])

    def test_tie_takes_smallest_chain(self):
        pairs = [["s", "y"], ["y", "t"], ["s", "x"], ["x", "t"]]
        self.assertEqual(alias_chain(pairs, "s", "t"), ["s", "x", "t"])

    def test_same_word_and_separate_words(self):
        pairs = [["a", "b"], ["c", "d"]]
        self.assertEqual(alias_chain(pairs, "a", "a"), ["a"])
        self.assertEqual(alias_chain(pairs, "a", "d"), [])

    def test_errors(self):
        for start, end in (("a", "z"), ("z", "a"), ("z", "z")):
            with self.assertRaises(KeyError):
                alias_chain([["a", "b"]], start, end)
        for bad in BAD_ENTRIES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                alias_chain([["a", "b"], bad], "a", "b")

    def test_long_chain(self):
        words = [f"w{i:05d}" for i in range(20_000)]
        pairs = [[b, a] for a, b in zip(words, words[1:])]
        self.assertEqual(alias_chain(pairs, words[0], words[-1]), words)

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(400):
            pairs = random_pairs(rng, list("abcdef"), 9)
            words = sorted({word for pair in pairs for word in pair})
            if words:
                start, end = rng.choice(words), rng.choice(words)
                self.assertEqual(alias_chain(pairs, start, end),
                                 brute_chain(pairs, start, end))


class FirstConflictTest(unittest.TestCase):
    def test_examples(self):
        aliases = [["a", "b"], ["b", "c"]]
        self.assertEqual(first_conflict(aliases, [["a", "z"], ["c", "a"]]), 1)
        self.assertEqual(first_conflict(aliases, [["c", "a"], ["a", "b"]]), 0)
        self.assertEqual(first_conflict(aliases, [["a", "z"], ["y", "z"]]), -1)
        self.assertEqual(first_conflict(aliases, []), -1)

    def test_known_word_paired_with_itself_and_reversed_entry(self):
        aliases = [["a", "a"], ["b", "c"]]
        self.assertEqual(first_conflict(aliases, [["a", "b"], ["c", "b"]]), 1)
        self.assertEqual(first_conflict(aliases, [["a", "b"], ["a", "a"]]), 1)

    def test_word_different_from_itself(self):
        self.assertEqual(first_conflict([], [["p", "q"], ["z", "z"]]), 1)

    def test_bad_entries_in_either_list(self):
        for bad in BAD_ENTRIES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    first_conflict([bad], [])
                with self.assertRaises(ValueError):
                    first_conflict([["a", "b"]], [["a", "b"], bad])

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        words = list("abcdefghij")
        for _ in range(500):
            pairs = random_pairs(rng, words, 6)
            different = random_pairs(rng, words, 5)
            groups = list(brute_groups(pairs).values())
            expected = -1
            for i, (a, b) in enumerate(different):
                if a == b or any(a in g and b in g for g in groups):
                    expected = i
                    break
            self.assertEqual(first_conflict(pairs, different), expected)


if __name__ == "__main__":
    unittest.main()
