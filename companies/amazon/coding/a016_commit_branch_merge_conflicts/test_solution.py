import random
import unittest
from itertools import combinations, groupby

from solution import (
    best_merge,
    count_conflicts,
    get_minimum_conflicts,
    minimum_conflicts_of_runs,
    minimum_cross_conflicts,
)


def slow_count(text):
    return sum(a > b for a, b in combinations(text, 2))


def all_merges(primary, secondary):
    """Yield every merge. Earlier primary slots come first."""
    total = len(primary) + len(secondary)
    for slots in combinations(range(total), len(primary)):
        chosen = set(slots)
        p, s = iter(primary), iter(secondary)
        yield "".join(next(p) if k in chosen else next(s) for k in range(total))


def to_runs(text):
    return [(letter, len(list(group))) for letter, group in groupby(text)]


def random_text(rng, letters, low, high):
    return "".join(rng.choice(letters) for _ in range(rng.randint(low, high)))


class CountConflictsTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_conflicts("zab"), 2)

    def test_source_merges(self):
        self.assertEqual(count_conflicts("zcd"), 2)
        self.assertEqual(count_conflicts("zdc"), 3)
        self.assertEqual(count_conflicts("dzc"), 2)

    def test_small_and_equal(self):
        self.assertEqual(count_conflicts(""), 0)
        self.assertEqual(count_conflicts("q"), 0)
        self.assertEqual(count_conflicts("aaaa"), 0)
        self.assertEqual(count_conflicts("cba"), 3)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(300):
            text = random_text(rng, "abcd", 0, 20)
            self.assertEqual(count_conflicts(text), slow_count(text), text)


class MinimumConflictsTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(get_minimum_conflicts("zc", "d"), 2)

    def test_own_examples(self):
        self.assertEqual(get_minimum_conflicts("ace", "bdf"), 0)
        self.assertEqual(get_minimum_conflicts("zaa", "y"), 3)
        self.assertEqual(get_minimum_conflicts("ba", "ba"), 3)
        self.assertEqual(get_minimum_conflicts("aaa", "aa"), 0)

    def test_one_commit_each(self):
        self.assertEqual(get_minimum_conflicts("b", "a"), 0)
        self.assertEqual(get_minimum_conflicts("a", "b"), 0)
        self.assertEqual(get_minimum_conflicts("a", "a"), 0)

    def test_empty_branch(self):
        self.assertEqual(get_minimum_conflicts("", ""), 0)
        self.assertEqual(get_minimum_conflicts("cba", ""), 3)
        self.assertEqual(get_minimum_conflicts("", "cba"), 3)

    def test_code_point_order(self):
        # "Z" comes before "a" by code point.
        self.assertEqual(get_minimum_conflicts("aZ", "a"), 1)
        self.assertEqual(get_minimum_conflicts("Za", "a"), 0)
        self.assertEqual(get_minimum_conflicts("\u00e9a", "z"), 1 + 1)

    def test_random_against_all_merges(self):
        rng = random.Random(2)
        for _ in range(500):
            letters = rng.choice(["ab", "abc", "abcdefgh"])
            p = random_text(rng, letters, 0, 6)
            s = random_text(rng, letters, 0, 6)
            expected = min(map(slow_count, all_merges(p, s)))
            self.assertEqual(get_minimum_conflicts(p, s), expected, (p, s))
            self.assertEqual(get_minimum_conflicts(s, p), expected, (s, p))

    def test_full_size(self):
        # Closed forms at the largest input size.
        self.assertEqual(get_minimum_conflicts("a" * 1000, "b" * 1000), 0)
        self.assertEqual(
            get_minimum_conflicts("b" * 500 + "a" * 500, "a" * 1000), 250_000
        )


class CrossConflictsTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(minimum_cross_conflicts("zc", "d"), 1)

    def test_inside_pairs_are_ignored(self):
        self.assertEqual(minimum_cross_conflicts("cba", ""), 0)
        self.assertEqual(minimum_cross_conflicts("ba", "c"), 0)

    def test_random(self):
        rng = random.Random(3)
        for _ in range(200):
            p = random_text(rng, "abcd", 0, 6)
            s = random_text(rng, "abcd", 0, 6)
            inside = slow_count(p) + slow_count(s)
            expected = min(map(slow_count, all_merges(p, s))) - inside
            self.assertEqual(minimum_cross_conflicts(p, s), expected, (p, s))


class BestMergeTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_merge("zc", "d"), "zcd")
        self.assertEqual(best_merge("zaa", "y"), "zaay")
        self.assertEqual(best_merge("ace", "bdf"), "abcdef")

    def test_empty_branch(self):
        self.assertEqual(best_merge("", ""), "")
        self.assertEqual(best_merge("ba", ""), "ba")
        self.assertEqual(best_merge("", "ba"), "ba")

    def test_random_with_tie_rule(self):
        rng = random.Random(4)
        for _ in range(400):
            letters = rng.choice(["ab", "abc", "abcdefgh"])
            p = random_text(rng, letters, 0, 6)
            s = random_text(rng, letters, 0, 6)
            # min() keeps the first best merge, which favors primary.
            expected = min(all_merges(p, s), key=slow_count)
            self.assertEqual(best_merge(p, s), expected, (p, s))

    def test_long_input_agrees_with_the_count(self):
        rng = random.Random(5)
        p = random_text(rng, "abcdefghij", 300, 300)
        s = random_text(rng, "abcdefghij", 200, 200)
        self.assertEqual(
            count_conflicts(best_merge(p, s)), get_minimum_conflicts(p, s)
        )


class RunsTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            minimum_conflicts_of_runs([("z", 1), ("a", 2)], [("y", 1)]), 3
        )

    def test_empty_and_huge(self):
        self.assertEqual(minimum_conflicts_of_runs([], []), 0)
        big = 10**12
        self.assertEqual(
            minimum_conflicts_of_runs([("b", big), ("a", big)], []), big * big
        )

    def test_repeated_priority_in_neighboring_runs(self):
        self.assertEqual(
            minimum_conflicts_of_runs([("b", 1), ("b", 2), ("a", 1)], [("a", 1)]), 3
        )

    def test_random_against_expanded_strings(self):
        rng = random.Random(6)
        for _ in range(400):
            p = random_text(rng, "abc", 0, 14)
            s = random_text(rng, "abc", 0, 14)
            self.assertEqual(
                minimum_conflicts_of_runs(to_runs(p), to_runs(s)),
                get_minimum_conflicts(p, s),
                (p, s),
            )

    def test_bad_runs(self):
        good = [("a", 1)]
        for bad in ([("a", 0)], [("a", -2)], [("a", 1.5)], [("a", True)],
                    [("", 1)], [("ab", 1)], [(7, 1)]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    minimum_conflicts_of_runs(bad, good)
                with self.assertRaises(ValueError):
                    minimum_conflicts_of_runs(good, bad)


class AdversarialTest(unittest.TestCase):
    def test_reversed_branches_reach_the_largest_inside_cost(self):
        # Every merge of these branches has the same inside cost of 2 * C(26, 2).
        # Merging equal letters side by side costs one more C(26, 2) across.
        text = "zyxwvutsrqponmlkjihgfedcba"
        self.assertEqual(get_minimum_conflicts(text, text), 3 * 325)

    def test_very_uneven_lengths_in_both_argument_orders(self):
        long = "ab" * 500
        # The best place for one "b" is after the last "a", with only "b" behind it.
        self.assertEqual(minimum_cross_conflicts(long, "b"), 0)
        self.assertEqual(minimum_cross_conflicts("b", long), 0)
        # An "a" at the front and a "b" at the end are both free.
        self.assertEqual(minimum_cross_conflicts(long, "ab"), 0)
        # Put "ba" together after i pairs and one more "a". Its "b" is before
        # 499 - i later "a" commits, and its "a" is after i earlier "b" commits.
        self.assertEqual(minimum_cross_conflicts("ba", long), 499)

    def test_tie_rule_with_shared_letters(self):
        self.assertEqual(best_merge("ba", "ba"), "baba")
        # The merge must keep all commits when one branch is much longer.
        merged = best_merge("a", "b" * 1200)
        self.assertEqual(merged, "a" + "b" * 1200)

    def test_non_ascii_digits_and_wide_characters(self):
        # U+0663 is a digit in another script. It is compared by code point only.
        p, s = "\u0663" + "3", "\U0001f600" + "3"
        expected = min(map(slow_count, all_merges(p, s)))
        self.assertEqual(get_minimum_conflicts(p, s), expected)


if __name__ == "__main__":
    unittest.main()
