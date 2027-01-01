import random
import unittest
from collections import Counter

from solution import (
    count_palindrome_ancestors,
    count_palindrome_leaf_paths,
    count_palindrome_pairs,
    palindrome_path_counts,
    solve,
)


def can_be_palindrome(letters):
    return sum(c % 2 for c in Counter(letters).values()) <= 1


def random_parent(rng, n):
    """A random tree rooted at 0 whose other node numbers are shuffled."""
    order = [0] + rng.sample(range(1, n), n - 1)
    parent = [-1] * n
    for i in range(1, n):
        parent[order[i]] = order[rng.randrange(i)]
    return parent


def shuffled_edges(rng, parent):
    edges = [
        (p, c) if rng.random() < 0.5 else (c, p)
        for c, p in enumerate(parent)
        if p >= 0
    ]
    rng.shuffle(edges)
    return edges


def up_path(parent, u):
    path = []
    while u >= 0:
        path.append(u)
        u = parent[u]
    return path


def chain(n):
    return [(i, i + 1) for i in range(n - 1)]


class TestAncestors(unittest.TestCase):
    def test_source_example_one(self):
        self.assertEqual(
            count_palindrome_ancestors("zaaa", [(0, 1), (0, 2), (1, 3)], [3]), [3]
        )

    def test_source_example_two(self):
        self.assertEqual(count_palindrome_ancestors("a", [], [0]), [1])

    def test_own_chain_example(self):
        self.assertEqual(
            count_palindrome_ancestors("abab", chain(4), [3, 2, 0]), [3, 2, 1]
        )

    def test_sibling_branch_is_not_counted(self):
        # One child is finished before the other. It must not leak into it.
        edges = [(0, 1), (0, 2)]
        self.assertEqual(count_palindrome_ancestors("aaa", edges, [1, 2]), [2, 2])
        self.assertEqual(count_palindrome_ancestors("abc", edges, [1, 2]), [1, 1])

    def test_first_and_last_letters_of_alphabet(self):
        self.assertEqual(count_palindrome_ancestors("aa", chain(2), [1]), [2])
        self.assertEqual(count_palindrome_ancestors("zz", chain(2), [1]), [2])
        self.assertEqual(count_palindrome_ancestors("az", chain(2), [1]), [1])
        # An a on top of z z: the whole path has one odd letter.
        self.assertEqual(count_palindrome_ancestors("azz", chain(3), [2]), [3])

    def test_repeated_and_empty_queries(self):
        self.assertEqual(
            count_palindrome_ancestors("aa", chain(2), [1, 0, 1]), [2, 1, 2]
        )
        self.assertEqual(count_palindrome_ancestors("aa", chain(2), []), [])

    def test_deep_chain(self):
        n = 100_000
        self.assertEqual(
            count_palindrome_ancestors("a" * n, chain(n), [n - 1, 0]), [n, 1]
        )

    def test_invalid_input(self):
        bad = [
            ("", [], []),
            ("A", [], [0]),
            ("\u00e9", [], [0]),
            ("aa", [], [0]),
            ("aa", [(0, 1), (1, 0)], [0]),
            ("aa", [(0, 2)], [0]),
            ("aa", [(0, -1)], [0]),
            ("aaa", [(0, 1), (0, 1)], [0]),
            ("aaaa", [(1, 2), (2, 3), (3, 1)], [0]),
            ("aa", [(0, 1)], [-1]),
            ("aa", [(0, 1)], [2]),
        ]
        for labels, edges, queries in bad:
            with self.subTest(labels=labels, edges=edges, queries=queries):
                with self.assertRaises(ValueError):
                    count_palindrome_ancestors(labels, edges, queries)

    def test_random_against_brute_force(self):
        rng = random.Random(99)
        for _ in range(500):
            n = rng.randint(1, 12)
            alphabet = rng.choice(["a", "ab", "abz", "abcdefghijklmnopqrstuvwxyz"])
            labels = "".join(rng.choice(alphabet) for _ in range(n))
            parent = random_parent(rng, n)
            queries = [rng.randrange(n) for _ in range(8)]
            expected = []
            for u in queries:
                path = up_path(parent, u)
                expected.append(
                    sum(
                        can_be_palindrome(labels[x] for x in path[: k + 1])
                        for k in range(len(path))
                    )
                )
            got = count_palindrome_ancestors(
                labels, shuffled_edges(rng, parent), queries
            )
            self.assertEqual(got, expected, (labels, parent, queries))


class TestFunctionForm(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(palindrome_path_counts(4, "zaaa", [0, 0, 1], [1, 2, 3], [3]), [3])
        got = palindrome_path_counts(5, "abaca", [0, 0, 1, 1], [1, 2, 3, 4], [3, 4, 2, 0])
        self.assertEqual(got, [1, 2, 2, 1])

    def test_one_node(self):
        self.assertEqual(palindrome_path_counts(1, "a", [], [], [0, 0]), [1, 1])

    def test_edge_direction_does_not_matter(self):
        got = palindrome_path_counts(5, "abaca", [1, 0, 3, 1], [0, 2, 1, 4], [3, 4, 2, 0])
        self.assertEqual(got, [1, 2, 2, 1])

    def test_invalid(self):
        for args in [
            (2, "a", [0], [1], [0]),
            (1, "aa", [0], [1], [0]),
            (2, "aa", [0], [], [0]),
            (2, "aa", [0], [1, 1], [0]),
            (2, "aa", [0, 0], [1], [0]),
            (2, "aa", [0], [2], [0]),
            (2, "aa", [0], [1], [2]),
            (0, "", [], [], []),
        ]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    palindrome_path_counts(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(121)
        for _ in range(200):
            n = rng.randint(1, 10)
            s = "".join(rng.choice("abc") for _ in range(n))
            parent = random_parent(rng, n)
            edges = shuffled_edges(rng, parent)
            queries = [rng.randrange(n) for _ in range(5)]
            expected = []
            for u in queries:
                path = up_path(parent, u)
                expected.append(
                    sum(
                        can_be_palindrome(s[x] for x in path[: k + 1])
                        for k in range(len(path))
                    )
                )
            got = palindrome_path_counts(
                n, s, [a for a, _ in edges], [b for _, b in edges], queries
            )
            self.assertEqual(got, expected, (s, parent, queries))


class TestSolve(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(solve("4\nzaaa\n0 1\n0 2\n1 3\n1\n3\n"), "3")
        self.assertEqual(solve("1\na\n1\n0\n"), "1")

    def test_several_queries(self):
        self.assertEqual(solve("2\naa\n0 1\n2\n1\n0"), "2\n1")

    def test_malformed_text(self):
        bad = [
            "",
            "1",
            "0\n\n0",
            "2\na\n0 1\n1\n0",
            "2\naa\n0 1",
            "1\na\n2\n0",
            "1\na\n1\n0\n0",
            "1\na\n1\n-0",
            "1\na\n1\n+0",
            "1\na\n1\n\u0660",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)


class TestLeafPaths(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            count_palindrome_leaf_paths("zaaa", [(0, 1), (0, 2), (1, 3)]), 1
        )
        self.assertEqual(count_palindrome_leaf_paths("q", []), 1)
        # The root has one neighbor but it is not a leaf.
        self.assertEqual(count_palindrome_leaf_paths("ab", [(0, 1)]), 0)
        self.assertEqual(count_palindrome_leaf_paths("aa", [(0, 1)]), 1)

    def test_deep_chain(self):
        self.assertEqual(count_palindrome_leaf_paths("a" * 5000, chain(5000)), 1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            count_palindrome_leaf_paths("a1", [(0, 1)])

    def test_random_against_brute_force(self):
        rng = random.Random(1457)
        for _ in range(300):
            n = rng.randint(1, 12)
            labels = "".join(rng.choice("abc") for _ in range(n))
            parent = random_parent(rng, n)
            expected = sum(
                can_be_palindrome(labels[x] for x in up_path(parent, u))
                for u in range(n)
                if u not in parent
            )
            got = count_palindrome_leaf_paths(labels, shuffled_edges(rng, parent))
            self.assertEqual(got, expected, (labels, parent))


class TestPairs(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_palindrome_pairs([-1, 0, 0, 1, 1, 2], "acaabc"), 8)
        self.assertEqual(count_palindrome_pairs([-1, 0, 0, 0, 0], "aaaaa"), 10)
        self.assertEqual(count_palindrome_pairs([-1, 0, 1], "abc"), 2)
        self.assertEqual(count_palindrome_pairs([-1], "a"), 0)
        self.assertEqual(count_palindrome_pairs([-1, 0], "?b"), 1)

    def test_parent_with_a_larger_number_than_its_child(self):
        # The chain is 0 - 2 - 1. Edge 2-0 holds b, and edge 1-2 holds a.
        self.assertEqual(count_palindrome_pairs([-1, 2, 0], "xab"), 2)
        self.assertEqual(count_palindrome_pairs([-1, 2, 0], "xaa"), 3)

    def test_count_passes_32_bits(self):
        # Every pair counts in a chain of one letter.
        n = 100_000
        self.assertEqual(count_palindrome_pairs(list(range(-1, n - 1)), "a" * n), 4_999_950_000)

    def test_invalid(self):
        for parent, s in [
            ([], ""),
            ([0], "a"),
            ([-1, -1], "aa"),
            ([-1, 2], "aa"),
            ([-1, 2, 1], "aaa"),
            ([-1, 0], "a"),
            ([-1, 0], "aA"),
        ]:
            with self.subTest(parent=parent, s=s):
                with self.assertRaises(ValueError):
                    count_palindrome_pairs(parent, s)

    def test_random_against_brute_force(self):
        rng = random.Random(2791)
        for _ in range(300):
            n = rng.randint(1, 11)
            s = "".join(rng.choice("abz") for _ in range(n))
            parent = random_parent(rng, n)
            expected = 0
            for u in range(n):
                for v in range(u + 1, n):
                    # Edges on exactly one of the two root paths form the u-v path.
                    edges = set(up_path(parent, u)) ^ set(up_path(parent, v))
                    expected += can_be_palindrome(s[x] for x in edges)
            self.assertEqual(count_palindrome_pairs(parent, s), expected, (parent, s))


class TestAdversarial(unittest.TestCase):
    def test_full_size_chain_with_child_listed_first(self):
        n = 200_000
        edges = [(i + 1, i) for i in range(n - 1)]
        got = count_palindrome_ancestors("a" * n, edges, list(range(n)))
        # assertTrue, because a diff of two very long lists takes minutes to build.
        self.assertTrue(got == list(range(1, n + 1)), "wrong counts on the long chain")

    def test_star_siblings_stay_apart(self):
        n = 5_000
        edges = [(0, i) for i in range(1, n)]
        got = count_palindrome_ancestors("a" + "b" * (n - 1), edges, list(range(n)))
        self.assertTrue(got == [1] * n, "a sibling leaked into the count")

    def test_self_loop_and_detached_cycle_are_rejected(self):
        with self.assertRaises(ValueError):
            count_palindrome_ancestors("aa", [(1, 1)], [0])
        with self.assertRaises(ValueError):
            count_palindrome_ancestors("aaaa", [(0, 1), (2, 3), (3, 2)], [0])

    def test_changing_one_letter_changes_an_even_chain(self):
        # This backs the lower bound argument in solution.md.
        n = 8
        for x in range(n):
            labels = "a" * x + "b" + "a" * (n - 1 - x)
            self.assertLess(
                count_palindrome_ancestors(labels, chain(n), [n - 1])[0], n, x
            )


class TestReviewCases(unittest.TestCase):
    def test_every_letter_twice_on_one_chain(self):
        # Node 51 qualifies alone, with the path that skips the root, and with the whole path.
        # Node 50 qualifies alone and with the whole path, which holds only one z.
        labels = "abcdefghijklmnopqrstuvwxyz" * 2
        got = palindrome_path_counts(
            52, labels, list(range(51)), list(range(1, 52)), [51, 50, 26, 25, 0]
        )
        self.assertEqual(got, [3, 2, 1, 1, 1])

    def test_pairs_on_a_long_chain_with_falling_numbers(self):
        # The chain is 0, n - 1, n - 2, ..., 1, so almost every parent has the larger number.
        # The edge letters alternate, and only masks that differ in both letters fail.
        n = 40_001
        parent = [-1] + [i + 1 for i in range(1, n - 1)] + [0]
        s = "".join("ab"[(n - 1 - i) % 2] for i in range(n))
        sizes = Counter([0, 1, 3, 2][depth % 4] for depth in range(n))
        failing = sizes[0] * sizes[3] + sizes[1] * sizes[2]
        self.assertEqual(
            count_palindrome_pairs(parent, s), n * (n - 1) // 2 - failing
        )


if __name__ == "__main__":
    unittest.main()
