import itertools
import random
import time
import unittest

from solution import (
    min_block_changes,
    min_periodic_changes,
    min_window_changes,
    repair_periodic_password,
)


# The three rules, written straight from the statement.
def blocks_ok(s, k):
    return all(s[i:i + k] == s[i:i + k][::-1] for i in range(0, len(s), k))


def periodic_ok(s, k):
    return blocks_ok(s, k) and all(s[i] == s[i + k] for i in range(len(s) - k))


def windows_ok(s, k):
    return all(s[i:i + k] == s[i:i + k][::-1] for i in range(len(s) - k + 1))


def distance(a, b):
    return sum(x != y for x, y in zip(a, b))


def brute_results(s, k, rule, alphabet):
    """Return (fewest changes, first best string) by trying every string."""
    best = None
    for letters in itertools.product(alphabet, repeat=len(s)):
        candidate = "".join(letters)
        if rule(candidate, k):
            entry = (distance(s, candidate), candidate)
            if best is None or entry < best:
                best = entry
    return best


def cost_from_equalities(n, pairs, s):
    """Link positions that must be equal, then pay for each linked group."""
    links = [[] for _ in range(n)]
    for i, j in pairs:
        links[i].append(j)
        links[j].append(i)
    seen, cost = [False] * n, 0
    for root in range(n):
        if seen[root]:
            continue
        seen[root] = True
        stack, group = [root], []
        while stack:
            i = stack.pop()
            group.append(s[i])
            for j in links[i]:
                if not seen[j]:
                    seen[j] = True
                    stack.append(j)
        cost += len(group) - max(group.count(c) for c in group)
    return cost


def mirror_pairs(starts, k):
    return [(a + d, a + k - 1 - d) for a in starts for d in range(k)]


class BlockRule(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_block_changes("abca", 4), 1)

    def test_our_examples(self):
        self.assertEqual(min_block_changes("aabb", 2), 0)
        self.assertEqual(min_block_changes("abcdef", 3), 2)
        self.assertEqual(min_block_changes("xyz", 1), 0)

    def test_single_letter(self):
        self.assertEqual(min_block_changes("q", 1), 0)

    def test_innermost_pair_counts(self):
        self.assertEqual(min_block_changes("ab", 2), 1)
        self.assertEqual(min_block_changes("xabx", 4), 1)

    def test_middle_letter_is_free(self):
        self.assertEqual(min_block_changes("aba", 3), 0)

    def test_last_block_counts(self):
        self.assertEqual(min_block_changes("aaaaab", 2), 1)


class PeriodicRule(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_periodic_changes("abcaabca", 4), 2)

    def test_source_examples_do_not_separate_the_two_rules(self):
        self.assertEqual(min_periodic_changes("abca", 4), 1)
        self.assertEqual(min_block_changes("abcaabca", 4), 2)

    def test_blocks_must_match_each_other(self):
        self.assertEqual(min_periodic_changes("aabb", 2), 2)

    def test_period_one_makes_all_letters_equal(self):
        self.assertEqual(min_periodic_changes("abcab", 1), 3)

    def test_middle_offset(self):
        # The middle letters are x, y, x, so one change is enough.
        self.assertEqual(min_periodic_changes("axaayaaxa", 3), 1)

    def test_one_block(self):
        self.assertEqual(min_periodic_changes("abcde", 5), 2)


class WindowRule(unittest.TestCase):
    def test_our_examples(self):
        self.assertEqual(min_window_changes("abcab", 3), 3)
        self.assertEqual(min_window_changes("abab", 2), 2)

    def test_width_one_is_free(self):
        self.assertEqual(min_window_changes("abc", 1), 0)

    def test_one_window_is_a_plain_palindrome(self):
        self.assertEqual(min_window_changes("abca", 4), 1)
        self.assertEqual(min_window_changes("abcba", 5), 0)

    def test_one_letter_longer_than_the_window(self):
        self.assertEqual(min_window_changes("abba", 3), 2)
        self.assertEqual(min_window_changes("abbac", 4), 3)

    def test_odd_window_allows_two_letters(self):
        self.assertEqual(min_window_changes("ababab", 3), 0)

    def test_even_window_allows_one_letter(self):
        self.assertEqual(min_window_changes("abcaabca", 4), 4)


class RuleSeparation(unittest.TestCase):
    def test_one_input_gives_three_answers(self):
        self.assertEqual(min_block_changes("aaabbb", 3), 0)
        self.assertEqual(min_periodic_changes("aaabbb", 3), 3)
        self.assertEqual(min_window_changes("aaabbb", 3), 2)


class Repair(unittest.TestCase):
    def test_source_example(self):
        # b and c tie at two each, so the smaller letter is kept.
        self.assertEqual(repair_periodic_password("abcaabca", 4), "abbaabba")

    def test_most_common_letter_beats_the_smaller_letter(self):
        self.assertEqual(repair_periodic_password("bba", 1), "bbb")

    def test_valid_password_is_unchanged(self):
        self.assertEqual(repair_periodic_password("abaaba", 3), "abaaba")


class Validation(unittest.TestCase):
    ALL = (min_block_changes, min_periodic_changes, min_window_changes,
           repair_periodic_password)

    def test_bad_k(self):
        for func in self.ALL:
            for k in (0, -1, -2, 5, True, 2.0, "2", None):
                with self.subTest(func=func.__name__, k=k):
                    with self.assertRaises(ValueError):
                        func("abca", k)

    def test_bad_password(self):
        for func in self.ALL:
            for password in ("", "abC", "ab1", "a b", "ab\u00e9", "ab\n"):
                with self.subTest(func=func.__name__, password=password):
                    with self.assertRaises(ValueError):
                        func(password, 1)

    def test_length_must_be_a_multiple_except_for_windows(self):
        for func in (min_block_changes, min_periodic_changes,
                     repair_periodic_password):
            with self.subTest(func=func.__name__):
                with self.assertRaises(ValueError):
                    func("abcde", 2)
        self.assertEqual(min_window_changes("abcde", 2), 4)


class Randomized(unittest.TestCase):
    def test_against_every_possible_string(self):
        rng = random.Random(2002)
        for _ in range(250):
            n = rng.randint(1, 6)
            s = "".join(rng.choice("abc") for _ in range(n))
            k = rng.randint(1, n)
            with self.subTest(s=s, k=k):
                self.assertEqual(min_window_changes(s, k),
                                 brute_results(s, k, windows_ok, "abc")[0])
                if n % k == 0:
                    self.assertEqual(min_block_changes(s, k),
                                     brute_results(s, k, blocks_ok, "abc")[0])
                    cost, first = brute_results(s, k, periodic_ok, "abc")
                    self.assertEqual(min_periodic_changes(s, k), cost)
                    self.assertEqual(repair_periodic_password(s, k), first)

    def test_longer_strings_against_linked_positions(self):
        rng = random.Random(77)
        for _ in range(400):
            k = rng.randint(1, 9)
            n = k * rng.randint(1, 6)
            letters = rng.choice(("ab", "abcd", "abcdefghijklmnopqrstuvwxyz"))
            s = "".join(rng.choice(letters) for _ in range(n))
            in_blocks = mirror_pairs(range(0, n, k), k)
            repeats = [(i, i + k) for i in range(n - k)]
            with self.subTest(s=s, k=k):
                self.assertEqual(min_block_changes(s, k),
                                 cost_from_equalities(n, in_blocks, s))
                periodic = cost_from_equalities(n, in_blocks + repeats, s)
                self.assertEqual(min_periodic_changes(s, k), periodic)
                fixed = repair_periodic_password(s, k)
                self.assertTrue(periodic_ok(fixed, k))
                self.assertEqual(distance(s, fixed), periodic)
                t = s + "".join(rng.choice(letters) for _ in range(rng.randint(0, 3)))
                m = len(t)
                self.assertEqual(
                    min_window_changes(t, k),
                    cost_from_equalities(m, mirror_pairs(range(m - k + 1), k), t))


class Adversarial(unittest.TestCase):
    def test_letters_that_only_look_like_a_to_z(self):
        # A Cyrillic a, a full-width a, a dotless i and a combining accent.
        for password in ("\u0430a", "\uff41a", "\u0131i", "a\u0301"):
            for func in Validation.ALL:
                with self.subTest(func=func.__name__, password=password):
                    with self.assertRaises(ValueError):
                        func(password, 2)

    def test_all_letters_tied(self):
        s = "zyxwvutsrqponmlkjihgfedcba"
        self.assertEqual(min_periodic_changes(s, 1), 25)
        self.assertEqual(repair_periodic_password(s, 1), "a" * 26)
        self.assertEqual(min_block_changes(s, 26), 13)
        self.assertEqual(repair_periodic_password(s, 26), "abcdefghijklmmlkjihgfedcba")

    def test_pairwise_repair_is_not_enough_for_the_repeating_rule(self):
        # Each block costs 1 alone, but the shared outer pool is b, a, b, c, b, d.
        self.assertEqual(min_block_changes("babcbd", 2), 3)
        self.assertEqual(min_periodic_changes("babcbd", 2), 3)
        self.assertEqual(min_periodic_changes("bbaacc", 2), 4)
        self.assertEqual(min_block_changes("bbaacc", 2), 0)


class LargeInput(unittest.TestCase):
    def test_largest_size_for_small_and_large_k(self):
        n = 200_000
        s = "ab" * (n // 2)
        begin = time.perf_counter()
        for k in (1, 2, n // 2, n):
            with self.subTest(k=k):
                # An even k pairs every a with a b, and k = 1 pairs nothing.
                self.assertEqual(min_block_changes(s, k), 0 if k == 1 else n // 2)
                self.assertEqual(min_periodic_changes(s, k), n // 2)
                self.assertEqual(min_window_changes(s, k), 0 if k == 1 else n // 2)
        # The limit is loose. It only rejects code that is far from linear.
        self.assertLess(time.perf_counter() - begin, 6.0)


if __name__ == "__main__":
    unittest.main()
