"""Tests for g059. Run: practicebank test g059 --target solution"""

from __future__ import annotations

import random
import unittest
from itertools import permutations
from typing import List, Sequence, Tuple

from solution import (
    count_prefix_paths,
    count_prefix_paths_edge_dp,
    count_prefix_paths_general_graph,
    count_prefix_paths_undirected,
    count_prefix_walks,
    solve_text,
)

EXAMPLE_EDGES = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (4, 7), (5, 8), (3, 6), (6, 9)]


def brute_paths(n: int, labels: str, edges: Sequence[Tuple[int, int]], s: str) -> List[int]:
    """Enumerate every ordered tuple of distinct nodes up to len(s) and test it."""
    adj = {(u, v) for u, v in edges} | {(v, u) for u, v in edges}
    m = len(s)
    ans = [0] * m
    for k in range(1, min(m, n) + 1):
        for seq in permutations(range(n), k):
            if all((seq[i], seq[i + 1]) in adj for i in range(k - 1)) and all(
                labels[seq[i]] == s[i] for i in range(k)
            ):
                ans[k - 1] += 1
    return ans


def brute_walks(n: int, labels: str, edges: Sequence[Tuple[int, int]], s: str) -> List[int]:
    """Enumerate walks node by node with repetition allowed."""
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    ans = [0] * len(s)

    def go(v: int, k: int) -> None:
        ans[k - 1] += 1
        if k == len(s):
            return
        for w in adj[v]:
            if labels[w] == s[k]:
                go(w, k + 1)

    for v in range(n):
        if s and labels[v] == s[0]:
            go(v, 1)
    return ans


def random_tree(rng: random.Random, n: int) -> List[Tuple[int, int]]:
    return [(i, rng.randrange(i)) for i in range(1, n)]


class TestExamples(unittest.TestCase):
    def test_record_example_with_consistent_labels(self) -> None:
        # Labels rebuilt so they agree with the path lists in the record
        # ("t" at 2 and 8, "tr" = [2,0] and [8,5], "tree" = [2,0,3,6]).
        labels = "roteoreoto"
        self.assertEqual(count_prefix_paths(10, labels, EXAMPLE_EDGES, "trees"), [2, 2, 1, 1, 0])
        self.assertEqual(count_prefix_paths_edge_dp(10, labels, EXAMPLE_EDGES, "trees"), [2, 2, 1, 1, 0])

    def test_record_example_as_printed(self) -> None:
        # The printed label string "toreorteeo" does not produce the printed
        # output "2 2 1 1 0". The true answer for the printed input is below.
        labels = "toreorteeo"
        got = count_prefix_paths(10, labels, EXAMPLE_EDGES, "trees")
        self.assertEqual(got, [2, 1, 0, 0, 0])
        self.assertEqual(got, brute_paths(10, labels, EXAMPLE_EDGES, "trees"))

    def test_text_format(self) -> None:
        text = "10\nroteoreoto\n" + "\n".join(f"{u} {v}" for u, v in EXAMPLE_EDGES) + "\ntrees\n"
        self.assertEqual(solve_text(text), "2 2 1 1 0")


class TestEdgeCases(unittest.TestCase):
    def test_single_node_match_and_miss(self) -> None:
        self.assertEqual(count_prefix_paths(1, "a", [], "a"), [1])
        self.assertEqual(count_prefix_paths(1, "a", [], "ab"), [1, 0])
        self.assertEqual(count_prefix_paths(1, "b", [], "abc"), [0, 0, 0])

    def test_empty_string(self) -> None:
        self.assertEqual(count_prefix_paths(3, "abc", [(0, 1), (1, 2)], ""), [])

    def test_no_backtracking_on_two_nodes(self) -> None:
        # "aa" has two directed paths, and "aaa" has none because 0-1-0 repeats a node.
        self.assertEqual(count_prefix_paths(2, "aa", [(0, 1)], "aaa"), [2, 2, 0])

    def test_star_all_same(self) -> None:
        n = 6
        edges = [(0, i) for i in range(1, n)]
        # k=2: 2*(n-1), and k=3: leaf-center-leaf ordered pairs = (n-1)(n-2).
        self.assertEqual(count_prefix_paths(n, "a" * n, edges, "aaaa"), [6, 10, 20, 0])

    def test_long_line_all_same_large(self) -> None:
        n = 2000
        edges = [(i, i + 1) for i in range(n - 1)]
        s = "a" * n
        ans = count_prefix_paths(n, "a" * n, edges, s)
        # A path graph has n single nodes and 2*(n-k+1) directed paths of k >= 2 nodes.
        self.assertEqual(ans[0], n)
        self.assertEqual(ans[1], 2 * (n - 1))
        self.assertEqual(ans[n - 1], 2)

    def test_bad_input(self) -> None:
        with self.assertRaises(ValueError):
            count_prefix_paths(2, "a", [(0, 1)], "a")
        with self.assertRaises(ValueError):
            count_prefix_paths(2, "ab", [(0, 5)], "a")


class TestVariants(unittest.TestCase):
    def test_undirected_palindrome_prefix(self) -> None:
        # Line a-b-a. Directed: "a"=2, "ab"=2, "aba"=2. Undirected "aba" counts once.
        edges = [(0, 1), (1, 2)]
        self.assertEqual(count_prefix_paths(3, "aba", edges, "aba"), [2, 2, 2])
        self.assertEqual(count_prefix_paths_undirected(3, "aba", edges, "aba"), [2, 2, 1])
        # "aa" is a palindrome, so two directed copies of the edge become one.
        self.assertEqual(count_prefix_paths_undirected(2, "aa", [(0, 1)], "aa"), [2, 1])

    def test_walks_allow_revisits(self) -> None:
        self.assertEqual(count_prefix_walks(2, "aa", [(0, 1)], "aaa"), [2, 2, 2])

    def test_general_graph_cycle(self) -> None:
        # Triangle, all 'a'. Simple paths of 3 nodes: 3! = 6. No simple path of 4 nodes.
        edges = [(0, 1), (1, 2), (2, 0)]
        self.assertEqual(count_prefix_paths_general_graph(3, "aaa", edges, "aaaa"), [3, 6, 6, 0])
        self.assertEqual(count_prefix_walks(3, "aaa", edges, "aaaa"), [3, 6, 12, 24])


class TestRandomized(unittest.TestCase):
    def test_trees_against_brute_force(self) -> None:
        rng = random.Random(59)
        for _ in range(300):
            n = rng.randint(1, 7)
            alphabet = "ab" if rng.random() < 0.6 else "abc"
            labels = "".join(rng.choice(alphabet) for _ in range(n))
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 6)))
            edges = random_tree(rng, n)
            want = brute_paths(n, labels, edges, s)
            self.assertEqual(count_prefix_paths(n, labels, edges, s), want)
            self.assertEqual(count_prefix_paths_edge_dp(n, labels, edges, s), want)
            self.assertEqual(count_prefix_paths_general_graph(n, labels, edges, s), want)
            self.assertEqual(count_prefix_walks(n, labels, edges, s), brute_walks(n, labels, edges, s))

    def test_general_graphs_against_brute_force(self) -> None:
        rng = random.Random(2026)
        for _ in range(150):
            n = rng.randint(1, 6)
            pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
            edges = [p for p in pairs if rng.random() < 0.5]
            labels = "".join(rng.choice("ab") for _ in range(n))
            s = "".join(rng.choice("ab") for _ in range(rng.randint(1, 5)))
            self.assertEqual(
                count_prefix_paths_general_graph(n, labels, edges, s), brute_paths(n, labels, edges, s)
            )
            self.assertEqual(count_prefix_walks(n, labels, edges, s), brute_walks(n, labels, edges, s))

    def test_undirected_against_brute_force(self) -> None:
        rng = random.Random(7)
        for _ in range(150):
            n = rng.randint(1, 7)
            labels = "".join(rng.choice("ab") for _ in range(n))
            s = "".join(rng.choice("ab") for _ in range(rng.randint(1, 6)))
            edges = random_tree(rng, n)
            adj = {(u, v) for u, v in edges} | {(v, u) for u, v in edges}
            want = [0] * len(s)
            for k in range(1, min(len(s), n) + 1):
                seen = set()
                for seq in permutations(range(n), k):
                    if all((seq[i], seq[i + 1]) in adj for i in range(k - 1)) and all(
                        labels[seq[i]] == s[i] for i in range(k)
                    ):
                        seen.add(min(seq, seq[::-1]))
                want[k - 1] = len(seen)
            self.assertEqual(count_prefix_paths_undirected(n, labels, edges, s), want)


class TestAdversarialReview(unittest.TestCase):
    def test_large_star_all_same(self) -> None:
        n = 1000
        edges = [(0, i) for i in range(1, n)]
        ans = count_prefix_paths(n, "a" * n, edges, "aaaa")
        self.assertEqual(ans, [n, 2 * (n - 1), (n - 1) * (n - 2), 0])
        self.assertEqual(count_prefix_paths_edge_dp(n, "a" * n, edges, "aaaa"), ans)

    def test_consistent_example_match_lists(self) -> None:
        edges = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (4, 7), (5, 8), (3, 6), (6, 9)]
        labels = "roteoreoto"
        self.assertEqual([i for i, c in enumerate(labels) if c == "t"], [2, 8])
        self.assertEqual(count_prefix_paths(10, labels, edges, "tre"), [2, 2, 1])

    def test_s_longer_than_n_and_no_start(self) -> None:
        edges = [(0, 1), (1, 2)]
        self.assertEqual(count_prefix_paths(3, "aba", edges, "abab"), [2, 2, 2, 0])  # 0-1-2 and 2-1-0 both spell "aba"
        self.assertEqual(count_prefix_paths(3, "aba", edges, "zab"), [0, 0, 0])

    def test_undirected_path_graph_palindromes(self) -> None:
        n = 300
        edges = [(i, i + 1) for i in range(n - 1)]
        ans = count_prefix_paths_undirected(n, "a" * n, edges, "a" * n)
        self.assertEqual(ans[0], n)
        self.assertEqual(ans[1:], [n - k + 1 for k in range(2, n + 1)])


if __name__ == "__main__":
    unittest.main()
