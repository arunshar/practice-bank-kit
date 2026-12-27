import itertools
import random
import unittest

from solution import count_three_colorings, is_valid_coloring, k_color, three_color


def complete(n):
    return [(a, b) for a in range(n) for b in range(a + 1, n)]


def cycle(n):
    return [(i, (i + 1) % n) for i in range(n)]


def wheel(rim):
    return cycle(rim) + [(rim, i) for i in range(rim)]


def squared_cycle(n):
    return cycle(n) + [(i, (i + 2) % n) for i in range(n)]


def prism(n):
    """Two rings of n nodes with a rung between matching nodes."""
    return (
        cycle(n)
        + [(n + a, n + b) for a, b in cycle(n)]
        + [(i, n + i) for i in range(n)]
    )


def shifted(edges, by):
    return [(a + by, b + by) for a, b in edges]


PETERSEN = (
    cycle(5) + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
)
# Built from a 5-cycle: node 5 + i copies the neighbors of i, node 10 sees all copies.
GROTZSCH = (
    cycle(5)
    + [(5 + i, (i + 1) % 5) for i in range(5)]
    + [(5 + i, (i - 1) % 5) for i in range(5)]
    + [(10, 5 + i) for i in range(5)]
)


def all_valid(n, edges, k, use_all=False):
    """Try every assignment of k colors."""
    found = []
    for colors in itertools.product(range(k), repeat=n):
        if all(colors[a] != colors[b] for a, b in edges):
            if not use_all or len(set(colors)) == k:
                found.append(colors)
    return found


class Base(unittest.TestCase):
    def check(self, n, edges, colors, k=3):
        self.assertIsNotNone(colors)
        self.assertEqual(len(colors), n)
        self.assertTrue(all(type(c) is int and 0 <= c < k for c in colors))
        for a, b in edges:
            self.assertNotEqual(colors[a], colors[b], (a, b))


class TestExamples(Base):
    def test_example_1_two_triangles_sharing_an_edge(self):
        edges = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)]
        colors = three_color(4, edges)
        self.check(4, edges, colors)
        self.assertEqual(colors[0], colors[3])
        self.assertEqual(count_three_colorings(4, edges), 6)

    def test_example_2_four_mutual_neighbors(self):
        self.assertIsNone(three_color(4, complete(4)))
        self.assertEqual(count_three_colorings(4, complete(4)), 0)

    def test_example_3_five_wheel(self):
        self.assertIsNone(three_color(6, wheel(5)))

    def test_example_4_path_with_and_without_all_colors(self):
        edges = [(0, 1), (1, 2)]
        self.check(3, edges, three_color(3, edges))
        colors = three_color(3, edges, use_all=True)
        self.check(3, edges, colors)
        self.assertEqual(set(colors), {0, 1, 2})
        self.assertEqual(count_three_colorings(3, edges), 12)
        self.assertEqual(count_three_colorings(3, edges, use_all=True), 6)

    def test_example_5_two_nodes_cannot_show_three_colors(self):
        self.check(2, [(0, 1)], three_color(2, [(0, 1)]))
        self.assertIsNone(three_color(2, [(0, 1)], use_all=True))


class TestEdgeCases(Base):
    def test_empty_graph(self):
        self.assertEqual(three_color(0, []), [])
        self.assertIsNone(three_color(0, [], use_all=True))
        self.assertEqual(count_three_colorings(0, []), 1)
        self.assertEqual(count_three_colorings(0, [], use_all=True), 0)

    def test_no_edges(self):
        self.check(5, [], three_color(5, []))
        self.assertEqual(set(three_color(3, [], use_all=True)), {0, 1, 2})
        self.assertIsNone(three_color(2, [], use_all=True))
        self.assertEqual(count_three_colorings(5, []), 243)
        self.assertEqual(count_three_colorings(5, [], use_all=True), 150)

    def test_self_loop_means_no_coloring(self):
        self.assertIsNone(three_color(3, [(0, 1), (2, 2)]))
        self.assertEqual(count_three_colorings(3, [(2, 2)]), 0)
        self.assertEqual(count_three_colorings(3, [(2, 2)], use_all=True), 0)
        self.assertFalse(is_valid_coloring(1, [(0, 0)], [0]))

    def test_repeated_and_reversed_edges_change_nothing(self):
        edges = [(0, 1), (1, 0), (0, 1), [1, 2], (0, 2)]
        self.check(3, edges, three_color(3, edges))
        self.assertEqual(count_three_colorings(3, edges), 6)

    def test_edges_may_be_a_generator(self):
        self.assertIsNone(three_color(4, (e for e in complete(4))))
        self.assertEqual(count_three_colorings(3, (e for e in cycle(3)), use_all=True), 6)

    def test_input_is_not_changed(self):
        edges = wheel(6)
        before = list(edges)
        three_color(7, edges)
        self.assertEqual(edges, before)

    def test_bad_graph(self):
        bad = [
            (-1, []), (2.0, []), (True, []), ("3", []),
            (3, [(0, 3)]), (3, [(-1, 0)]), (3, [(0, -3)]), (3, [(0, 1.0)]),
            (3, [(0, True)]), (3, [(0, 1, 2)]), (3, [(0,)]), (3, [5]), (3, ["01"]),
            (0, [(0, 0)]),
        ]
        for n, edges in bad:
            with self.subTest(n=n, edges=edges):
                with self.assertRaises(ValueError):
                    three_color(n, edges)
                with self.assertRaises(ValueError):
                    count_three_colorings(n, edges)
                with self.assertRaises(ValueError):
                    k_color(n, edges, 2)
                with self.assertRaises(ValueError):
                    is_valid_coloring(n, edges, [])

    def test_bad_edge_after_a_self_loop_still_raises(self):
        with self.assertRaises(ValueError):
            three_color(2, [(0, 0), (0, 2)])


class TestKnownGraphs(Base):
    def test_colorable(self):
        for n, edges in [(10, PETERSEN), (7, wheel(6)), (12, prism(6)), (9, squared_cycle(9))]:
            self.check(n, edges, three_color(n, edges))

    def test_not_colorable_without_four_mutual_neighbors(self):
        for n, edges in [(11, GROTZSCH), (8, wheel(7)), (8, squared_cycle(8))]:
            self.assertIsNone(three_color(n, edges))
            self.check(n, edges, k_color(n, edges, 4), 4)

    def test_known_counts(self):
        self.assertEqual(count_three_colorings(10, PETERSEN), 120)
        self.assertEqual(count_three_colorings(11, GROTZSCH), 0)
        # A ring of n nodes has 2^n + 2(-1)^n colorings.
        for n in range(3, 13):
            self.assertEqual(count_three_colorings(n, cycle(n)), 2**n + 2 * (-1) ** n)


class TestKColors(Base):
    def test_small_k(self):
        self.assertEqual(k_color(0, [], 0), [])
        self.assertIsNone(k_color(1, [], 0))
        self.assertEqual(k_color(3, [], 1), [0, 0, 0])
        self.assertIsNone(k_color(2, [(0, 1)], 1))
        self.assertIsNone(k_color(5, cycle(5), 2))
        self.check(6, cycle(6), k_color(6, cycle(6), 2), 2)

    def test_complete_graph_needs_n_colors(self):
        for n in range(1, 8):
            self.assertIsNone(k_color(n, complete(n), n - 1))
            self.assertEqual(sorted(k_color(n, complete(n), n)), list(range(n)))

    def test_bad_k(self):
        for k in (-1, 1.5, True, None):
            with self.assertRaises(ValueError):
                k_color(2, [], k)


class TestChecker(unittest.TestCase):
    def test_checker(self):
        edges = [(0, 1), (1, 2)]
        self.assertTrue(is_valid_coloring(3, edges, [0, 1, 0]))
        self.assertFalse(is_valid_coloring(3, edges, [0, 1, 0], use_all=True))
        self.assertTrue(is_valid_coloring(3, edges, [0, 1, 2], use_all=True))
        self.assertFalse(is_valid_coloring(3, edges, [0, 1, 1]))
        self.assertFalse(is_valid_coloring(3, edges, [0, 1]))
        self.assertFalse(is_valid_coloring(3, edges, [0, 1, 3]))
        self.assertFalse(is_valid_coloring(3, edges, [0, 1, -1]))
        self.assertTrue(is_valid_coloring(3, edges, [0, 1, 3], k=4))
        self.assertTrue(is_valid_coloring(0, [], []))


class TestRandom(Base):
    def test_against_all_assignments(self):
        rng = random.Random(68)
        yes = no = 0
        for _ in range(500):
            n = rng.randint(0, 7)
            density = rng.choice([0.2, 0.4, 0.6, 0.8])
            edges = [e for e in complete(n) if rng.random() < density]
            rng.shuffle(edges)
            truth = all_valid(n, edges, 3)
            truth_all = all_valid(n, edges, 3, use_all=True)
            colors = three_color(n, edges)
            if truth:
                yes += 1
                self.assertIn(tuple(colors), truth)
            else:
                no += 1
                self.assertIsNone(colors)
            full = three_color(n, edges, use_all=True)
            if truth_all:
                self.assertIn(tuple(full), truth_all)
            else:
                self.assertIsNone(full)
            self.assertEqual(count_three_colorings(n, edges), len(truth))
            self.assertEqual(count_three_colorings(n, edges, use_all=True), len(truth_all))
        self.assertGreater(yes, 50)
        self.assertGreater(no, 50)

    def test_other_k_against_all_assignments(self):
        rng = random.Random(680)
        for _ in range(200):
            n = rng.randint(1, 6)
            k = rng.choice([1, 2, 4])
            edges = [e for e in complete(n) if rng.random() < 0.75]
            truth = all_valid(n, edges, k)
            colors = k_color(n, edges, k)
            if truth:
                self.assertIn(tuple(colors), truth)
            else:
                self.assertIsNone(colors)

    def test_larger_graphs_with_a_hidden_coloring(self):
        rng = random.Random(6800)
        for _ in range(20):
            n = 60
            hidden = [rng.randrange(3) for _ in range(n)]
            edges = [(a, b) for a, b in complete(n) if hidden[a] != hidden[b] and rng.random() < 0.12]
            self.check(n, edges, three_color(n, edges))


class TestLarge(Base):
    def test_long_path_and_long_ring(self):
        n = 20001
        self.check(n, cycle(n), three_color(n, cycle(n)))
        path = [(i, i + 1) for i in range(n - 1)]
        self.check(n, path, three_color(n, path))
        self.assertEqual(count_three_colorings(n, path), 3 * 2 ** (n - 1))

    def test_long_forced_chain(self):
        self.check(3000, squared_cycle(3000), three_color(3000, squared_cycle(3000)))
        self.assertIsNone(three_color(3001, squared_cycle(3001)))

    def test_many_open_choices(self):
        edges = prism(1200)
        self.check(2400, edges, three_color(2400, edges))

    def test_one_bad_part_after_many_good_parts(self):
        edges = []
        for part in range(40):
            edges += shifted(prism(6), 12 * part)
        edges += shifted(complete(4), 480)
        self.assertIsNone(three_color(484, edges))


class TestAdversarial(Base):
    def test_checker_rejects_a_bad_k(self):
        for k in (-1, 1.5, True, None, "3"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                is_valid_coloring(1, [], [0], k=k)
        self.assertFalse(is_valid_coloring(1, [], [0], k=0))
        self.assertTrue(is_valid_coloring(0, [], [], k=0, use_all=True))

    def test_checker_rejects_non_integer_colors(self):
        for color in (True, 0.0, None, "0"):
            with self.subTest(color=color):
                self.assertFalse(is_valid_coloring(1, [], [color]))

    def test_all_four_node_graphs(self):
        pairs = complete(4)
        for size in range(len(pairs) + 1):
            for edges in itertools.combinations(pairs, size):
                truth = all_valid(4, edges, 3)
                full = all_valid(4, edges, 3, use_all=True)
                self.assertEqual(count_three_colorings(4, edges), len(truth))
                self.assertEqual(count_three_colorings(4, edges, use_all=True), len(full))
                self.assertEqual(three_color(4, edges, use_all=True) is None, not full)

    def test_dense_parts_tail_and_lonely_nodes(self):
        # A six-spoke wheel, a prism that hangs on it by a path, and two single nodes.
        edges = wheel(6) + shifted(prism(3), 7) + [(6, 13), (13, 7)]
        self.check(16, edges, three_color(16, edges))
        # The wheel has 6 colorings and the prism has 12. In 4 of the 12 the path ends match,
        # and the middle node then has 2 colors. In the other 8 it has 1. Two nodes are free.
        self.assertEqual(count_three_colorings(16, edges), 6 * (4 * 2 + 8 * 1) * 9)

    def test_star_with_all_three_colors(self):
        star = [(0, i) for i in range(1, 6)]
        self.check(6, star, three_color(6, star, use_all=True))
        self.assertEqual(count_three_colorings(6, star, use_all=True), 3 * (2**5 - 2))


if __name__ == "__main__":
    unittest.main()
