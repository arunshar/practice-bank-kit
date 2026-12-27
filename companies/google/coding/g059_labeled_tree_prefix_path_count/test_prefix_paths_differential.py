"""The oracle lists every simple path or walk node by node, reads its letters, and counts the ones that spell each prefix of s."""
from __future__ import annotations

import random
import unittest
from collections import Counter

SEED = 20261211


def _neighbor_sets(n, edges):
    """Return neighbor sets, so a repeated edge between two nodes counts once."""
    nbrs = [set() for _ in range(n)]
    for u, v in edges:
        nbrs[u].add(v)
        nbrs[v].add(u)
    return nbrs


def all_simple_paths(n, edges, max_nodes):
    """Return every ordered sequence of distinct nodes, joined by edges, with at most max_nodes nodes."""
    nbrs = _neighbor_sets(n, edges)
    out = []

    def grow(path):
        out.append(tuple(path))
        if len(path) == max_nodes:
            return
        for w in sorted(nbrs[path[-1]]):
            if w not in path:
                path.append(w)
                grow(path)
                path.pop()

    if max_nodes > 0:
        for v in range(n):
            grow([v])
    return out


def all_walks(n, edges, max_nodes):
    """Return every node sequence joined by edges with at most max_nodes nodes. Nodes may repeat."""
    nbrs = _neighbor_sets(n, edges)
    out = []

    def grow(walk):
        out.append(tuple(walk))
        if len(walk) == max_nodes:
            return
        for w in sorted(nbrs[walk[-1]]):
            walk.append(w)
            grow(walk)
            walk.pop()

    if max_nodes > 0:
        for v in range(n):
            grow([v])
    return out


def _spelled_counts(sequences, labels, s):
    counts = Counter("".join(labels[v] for v in seq) for seq in sequences)
    return [counts.get(s[:k], 0) for k in range(1, len(s) + 1)]


def oracle_directed(n, labels, edges, s):
    return _spelled_counts(all_simple_paths(n, edges, len(s)), labels, s)


def oracle_walks(n, labels, edges, s):
    return _spelled_counts(all_walks(n, edges, len(s)), labels, s)


def oracle_undirected(n, labels, edges, s):
    """A path and its reverse are one undirected path. It counts once if either direction spells the prefix."""
    found = [set() for _ in range(len(s))]
    for path in all_simple_paths(n, edges, len(s)):
        k = len(path)
        if "".join(labels[v] for v in path) == s[:k]:
            found[k - 1].add(min(path, path[::-1]))
    return [len(group) for group in found]


def oracle_text(n, labels, edges, s):
    return " ".join(str(c) for c in oracle_directed(n, labels, edges, s))


def to_text(n, labels, edges, s):
    lines = [str(n), labels] + [f"{u} {v}" for u, v in edges] + [s]
    return "\n".join(lines) + "\n"


def random_tree(rng, n):
    """Return the edges of a random tree with shuffled node names, edge order and edge direction."""
    names = list(range(n))
    rng.shuffle(names)
    edges = []
    for i in range(1, n):
        u, v = names[i], names[rng.randrange(i)]
        edges.append((u, v) if rng.random() < 0.5 else (v, u))
    rng.shuffle(edges)
    return edges


def random_graph(rng, n):
    """Return the edges of a random simple graph. The graph may have cycles and may be disconnected."""
    p = rng.choice([0.2, 0.4, 0.6, 0.9])
    edges = []
    for u in range(n):
        for v in range(u + 1, n):
            if rng.random() < p:
                edges.append((u, v) if rng.random() < 0.5 else (v, u))
    rng.shuffle(edges)
    return edges


def random_path_string(rng, n, labels, edges, max_len):
    """Return the letters along a random simple path, so that s often has matches."""
    nbrs = _neighbor_sets(n, edges)
    path = [rng.randrange(n)]
    while len(path) < max_len:
        options = [w for w in sorted(nbrs[path[-1]]) if w not in path]
        if not options:
            break
        path.append(rng.choice(options))
    return "".join(labels[v] for v in path)


def random_s(rng, n, labels, edges, alphabet, max_len):
    if rng.random() < 0.3:
        return "".join(rng.choice(alphabet) for _ in range(rng.randint(1, max_len)))
    s = random_path_string(rng, n, labels, edges, rng.randint(1, max_len))
    chars = list(s)
    if len(chars) > 1 and rng.random() < 0.3:
        chars[rng.randrange(len(chars))] = rng.choice(alphabet)
    while len(chars) < max_len and rng.random() < 0.3:
        chars.append(rng.choice(alphabet))
    return "".join(chars)


class PrefixPathsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        tree_funcs = [
            ("directed", solution.count_prefix_paths, oracle_directed),
            ("edge_dp", solution.count_prefix_paths_edge_dp, oracle_directed),
            ("undirected", solution.count_prefix_paths_undirected, oracle_undirected),
            ("general_on_tree", solution.count_prefix_paths_general_graph, oracle_directed),
            ("walks_on_tree", solution.count_prefix_walks, oracle_walks),
        ]

        def check_tree(n, labels, edges, s, with_walks=True):
            nonlocal checked
            case = (n, labels, edges, s)
            for name, func, oracle in tree_funcs:
                if name == "walks_on_tree" and not with_walks:
                    continue
                got = func(n, labels, list(edges), s)
                if got != oracle(n, labels, edges, s):
                    self.fail(f"{name} seed {SEED} {case!r} got {got!r}")
                checked += 1
            if s:
                got = solution.solve_text(to_text(n, labels, edges, s))
                if got != oracle_text(n, labels, edges, s):
                    self.fail(f"solve_text seed {SEED} {case!r} got {got!r}")
                checked += 1

        def check_graph(n, labels, edges, s):
            nonlocal checked
            case = (n, labels, edges, s)
            got = solution.count_prefix_paths_general_graph(n, labels, list(edges), s)
            if got != oracle_directed(n, labels, edges, s):
                self.fail(f"general_graph seed {SEED} {case!r} got {got!r}")
            checked += 1
            got = solution.count_prefix_walks(n, labels, list(edges), s)
            if got != oracle_walks(n, labels, edges, s):
                self.fail(f"walks seed {SEED} {case!r} got {got!r}")
            checked += 1

        example_edges = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (4, 7), (5, 8), (3, 6), (6, 9)]
        star6 = [(0, i) for i in range(1, 6)]
        tree_samples = [
            (1, "a", [], "a"),
            (1, "a", [], "ab"),
            (1, "b", [], "abc"),
            (1, "z", [], "z" * 5),
            (3, "abc", [(0, 1), (1, 2)], ""),
            (2, "aa", [(0, 1)], "aaa"),
            (2, "aa", [(1, 0)], "aa"),
            (6, "aaaaaa", star6, "aaaa"),
            (6, "abbbbb", star6, "babab"),
            (10, "roteoreoto", example_edges, "trees"),
            (10, "toreorteeo", example_edges, "trees"),
            (3, "aba", [(0, 1), (1, 2)], "abab"),
            (3, "aba", [(2, 1), (1, 0)], "zab"),
            (3, "zaz", [(1, 0), (2, 1)], "zaz"),
            (4, "abba", [(3, 2), (1, 2), (0, 1)], "abba"),
            (5, "aaaaa", [(0, 1), (1, 2), (2, 3), (3, 4)], "aaaaaaa"),
            (7, "abacaba", [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)], "abacab"),
        ]
        for n, labels, edges, s in tree_samples:
            check_tree(n, labels, edges, s)

        # This case puts a string of the maximum length 2000 on a small tree.
        small_edges = [(0, 1), (1, 2), (1, 3), (3, 4)]
        long_s = "abaa" + "".join(rng.choice("ab") for _ in range(1996))
        check_tree(5, "abaab", small_edges, long_s, with_walks=False)

        # These cases use the maximum tree size 2000 with short strings, so the oracle stays fast.
        big_tree = random_tree(rng, 2000)
        big_labels = "".join(rng.choice("ab") for _ in range(2000))
        for s in ("a", "ab", "aba", "bba"):
            check_tree(2000, big_labels, big_tree, s)
        line = [(i, i + 1) for i in range(1999)]
        check_tree(2000, "a" * 2000, line, "aaaa")
        check_tree(120, "a" * 120, line[:119], "a" * 120, with_walks=False)

        graph_samples = [
            (3, "aaa", [(0, 1), (1, 2), (2, 0)], "aaaa"),
            (4, "abab", [(0, 1), (1, 2), (2, 3), (3, 0)], "ababa"),
            (4, "aaaa", [(0, 1), (2, 3)], "aaa"),
            (5, "abcab", [(0, 1), (3, 4)], "ab"),
            (5, "aaaaa", [(u, v) for u in range(5) for v in range(u + 1, 5)], "aaaaa"),
            (3, "abc", [], "a"),
            (4, "abba", [(0, 1), (1, 2), (2, 3), (0, 3), (1, 3)], "abba"),
        ]
        for n, labels, edges, s in graph_samples:
            check_graph(n, labels, edges, s)

        # Repeated edges between the same two nodes count as one edge for simple paths.
        multi_samples = [
            (2, "ab", [(0, 1), (1, 0), (0, 1)], "ab"),
            (3, "aaa", [(0, 1), (1, 0), (1, 2), (2, 1), (2, 0)], "aaaa"),
        ]
        for n, labels, edges, s in multi_samples:
            got = solution.count_prefix_paths_general_graph(n, labels, list(edges), s)
            if got != oracle_directed(n, labels, edges, s):
                self.fail(f"general_graph repeated edges seed {SEED} {(n, labels, edges, s)!r} got {got!r}")
            checked += 1

        error_cases = [
            (2, "a", [(0, 1)], "a"),
            (2, "abc", [(0, 1)], "a"),
            (2, "ab", [(0, 5)], "a"),
            (2, "ab", [(2, 0)], "a"),
            (2, "ab", [(-1, 0)], "a"),
        ]
        for n, labels, edges, s in error_cases:
            with self.assertRaises(ValueError, msg=f"seed {SEED} {(n, labels, edges, s)!r}"):
                solution.count_prefix_paths(n, labels, edges, s)
            checked += 1

        while checked < 500:
            if rng.random() < 0.65:
                n = rng.randint(1, 8)
                alphabet = rng.choice(["a", "ab", "ab", "abc", "az"])
                labels = "".join(rng.choice(alphabet) for _ in range(n))
                edges = random_tree(rng, n)
                s = random_s(rng, n, labels, edges, alphabet, rng.randint(1, 7))
                check_tree(n, labels, edges, s, with_walks=len(s) <= 6)
            else:
                n = rng.randint(1, 6)
                alphabet = rng.choice(["a", "ab", "abc"])
                labels = "".join(rng.choice(alphabet) for _ in range(n))
                edges = random_graph(rng, n)
                s = random_s(rng, n, labels, edges, alphabet, rng.randint(1, 5))
                check_graph(n, labels, edges, s)


if __name__ == "__main__":
    unittest.main()
