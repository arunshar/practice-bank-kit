"""Tests for b002. They import only from `solution`."""
import random
import unittest
from itertools import permutations

from solution import (
    can_finish,
    find_cycle,
    find_order,
    find_order_dfs,
    find_order_reversed,
    shortest_ladder,
    smallest_topological_order,
    text_has_cycle,
)

ORDER_FUNCTIONS = (find_order, find_order_dfs, find_order_reversed)


def respects(order, n, before_edges):
    """True when order holds 0..n-1 once each and u precedes v for every edge (u, v)."""
    if sorted(order) != list(range(n)):
        return False
    place = {vertex: i for i, vertex in enumerate(order)}
    return all(place[u] < place[v] for u, v in before_edges)


def brute_smallest(n, before_edges):
    """First valid permutation in lexicographic order, or None when there is none."""
    for candidate in permutations(range(n)):
        if respects(candidate, n, before_edges):
            return list(candidate)
    return None


def swap(pairs):
    return [(b, a) for a, b in pairs]


def is_cycle(cycle, pairs):
    """Each course comes before the next, the last before the first, with no repeats."""
    before = set(swap(pairs))
    if not cycle or len(set(cycle)) != len(cycle):
        return False
    return all((cycle[i], cycle[(i + 1) % len(cycle)]) in before for i in range(len(cycle)))


def one_apart(a, b):
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b, strict=True)) == 1


def brute_ladder_length(begin, end, words):
    """Number of words in a shortest chain, by relaxing until nothing changes. 0 if none."""
    best = {begin: 1}
    changed = True
    while changed:
        changed = False
        for a in list(best):
            for b in words:
                if one_apart(a, b) and best[a] + 1 < best.get(b, 10**9):
                    best[b] = best[a] + 1
                    changed = True
    return best.get(end, 0)


class CourseForm(unittest.TestCase):
    def check(self, n, pairs, feasible):
        self.assertIs(can_finish(n, pairs), feasible)
        for function in ORDER_FUNCTIONS:
            with self.subTest(function=function.__name__):
                order = function(n, pairs)
                if feasible:
                    self.assertTrue(respects(order, n, swap(pairs)), order)
                else:
                    self.assertEqual(order, [])
        cycle = find_cycle(n, pairs)
        if feasible:
            self.assertEqual(cycle, [])
        else:
            self.assertTrue(is_cycle(cycle, pairs), cycle)

    def test_source_cycle(self):
        self.check(2, [[1, 0], [0, 1]], False)

    def test_source_no_cycle(self):
        self.check(3, [[1, 0], [2, 1]], True)

    def test_direction_of_a_pair(self):
        # [1, 0] says that course 0 comes first, so only one order is valid.
        for function in ORDER_FUNCTIONS:
            self.assertEqual(function(2, [[1, 0]]), [0, 1])
            self.assertEqual(function(2, [[0, 1]]), [1, 0])

    def test_zero_courses(self):
        self.check(0, [], True)

    def test_one_course(self):
        self.check(1, [], True)

    def test_no_pairs(self):
        self.check(5, [], True)

    def test_self_loop(self):
        self.check(1, [[0, 0]], False)
        self.check(3, [[1, 1]], False)
        self.assertEqual(find_cycle(3, [[1, 1]]), [1])

    def test_diamond_is_not_a_cycle(self):
        self.check(4, [[1, 0], [2, 0], [3, 1], [3, 2]], True)

    def test_repeated_pairs(self):
        self.check(3, [[1, 0], [1, 0], [2, 1], [1, 0]], True)
        self.check(2, [[1, 0], [1, 0], [0, 1]], False)

    def test_cycle_in_one_component_only(self):
        self.check(6, [[1, 0], [3, 2], [4, 3], [2, 4]], False)

    def test_cycle_excludes_courses_that_lead_in_or_out(self):
        # 0 leads into the cycle 1, 2, 3 and 4 follows it.
        pairs = [[1, 0], [2, 1], [3, 2], [1, 3], [4, 3]]
        self.check(5, pairs, False)
        self.assertEqual(set(find_cycle(5, pairs)), {1, 2, 3})

    def test_cycle_direction(self):
        # 0 before 1, 1 before 2, 2 before 0. The reverse reading would be wrong.
        cycle = find_cycle(3, [[1, 0], [2, 1], [0, 2]])
        start = cycle.index(0)
        self.assertEqual(cycle[start:] + cycle[:start], [0, 1, 2])

    def test_two_cycles_that_share_a_course(self):
        # 0 -> 1 -> 0 and 0 -> 2 -> 0. The reported cycle must not repeat course 0.
        self.check(3, [[1, 0], [0, 1], [2, 0], [0, 2]], False)

    def test_repeated_self_loop_beside_a_valid_part(self):
        self.check(4, [[3, 3], [3, 3], [1, 0]], False)
        self.assertEqual(find_cycle(4, [[3, 3], [3, 3], [1, 0]]), [3])

    def test_pairs_can_come_from_a_generator(self):
        for function in ORDER_FUNCTIONS:
            self.assertEqual(function(3, ([i + 1, i] for i in range(2))), [0, 1, 2])
        self.assertIs(can_finish(2, iter([[0, 1], [1, 0]])), False)

    def test_input_is_not_changed(self):
        pairs = [[1, 0], [2, 1]]
        for function in (can_finish, find_cycle, *ORDER_FUNCTIONS):
            function(3, pairs)
            self.assertEqual(pairs, [[1, 0], [2, 1]])

    def test_bad_input(self):
        bad = [
            (2, [[-1, 0]]), (2, [[0, -1]]), (2, [[2, 0]]), (2, [[0, 2]]),
            (0, [[0, 0]]), (-1, []), (2, [[1]]), (2, [[1, 0, 1]]), (2, [["1", 0]]),
            (2, [[True, 0]]), (2, [[1.0, 0]]), (2.0, []),
        ]
        for function in (can_finish, find_cycle, *ORDER_FUNCTIONS):
            for n, pairs in bad:
                with self.subTest(function=function.__name__, n=n, pairs=pairs):
                    with self.assertRaises(ValueError):
                        function(n, pairs)

    def test_long_chain_does_not_recurse(self):
        n = 50_000
        forward = [(i + 1, i) for i in range(n - 1)]
        backward = [(i, i + 1) for i in range(n - 1)]
        for function in ORDER_FUNCTIONS:
            self.assertEqual(function(n, forward), list(range(n)))
            self.assertEqual(function(n, backward), list(range(n))[::-1])
        self.assertEqual(len(find_cycle(n, [*forward, (0, n - 1)])), n)

    def test_random_against_permutations(self):
        rng = random.Random(2002)
        seen = {True: 0, False: 0}
        for _ in range(700):
            n = rng.randint(1, 5)
            pairs = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 6))]
            feasible = brute_smallest(n, swap(pairs)) is not None
            seen[feasible] += 1
            self.check(n, pairs, feasible)
        self.assertGreater(min(seen.values()), 100)


class SmallestOrder(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(smallest_topological_order(4, [[0, 2], [1, 2], [2, 3]]), [0, 1, 2, 3])

    def test_new_ready_vertex_beats_an_older_one(self):
        # 1 becomes ready after 0 leaves and must pass 2. A plain queue gives [0, 2, 1].
        self.assertEqual(smallest_topological_order(3, [[0, 1]]), [0, 1, 2])
        self.assertEqual(smallest_topological_order(4, [[3, 0], [1, 2]]), [1, 2, 3, 0])

    def test_first_position_decides(self):
        # Vertex 0 waits for 3. The rule asks for the smallest first value, so 1 leads.
        self.assertEqual(smallest_topological_order(4, [[3, 0]]), [1, 2, 3, 0])

    def test_reversing_a_run_on_the_reversed_graph_is_not_enough(self):
        # Peeling the smallest label from the end and reversing would give [2, 1, 0].
        self.assertEqual(smallest_topological_order(3, [[2, 0]]), [1, 2, 0])

    def test_repeated_edges(self):
        self.assertEqual(smallest_topological_order(3, [[2, 0], [2, 0], [2, 1]]), [2, 0, 1])

    def test_cycle_and_self_loop(self):
        self.assertEqual(smallest_topological_order(3, [[0, 1], [1, 2], [2, 1]]), [])
        self.assertEqual(smallest_topological_order(1, [[0, 0]]), [])

    def test_small_and_disconnected(self):
        self.assertEqual(smallest_topological_order(0, []), [])
        self.assertEqual(smallest_topological_order(1, []), [0])
        self.assertEqual(smallest_topological_order(4, []), [0, 1, 2, 3])

    def test_bad_input(self):
        for n, edges in [(2, [[-1, 0]]), (2, [[0, 2]]), (-1, []), (2, [[0]])]:
            with self.subTest(n=n, edges=edges), self.assertRaises(ValueError):
                smallest_topological_order(n, edges)

    def test_random_against_permutations(self):
        rng = random.Random(210)
        for _ in range(700):
            n = rng.randint(1, 6)
            edges = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 6))]
            expected = brute_smallest(n, edges) or []
            self.assertEqual(smallest_topological_order(n, edges), expected, (n, edges))

    def test_stated_limits(self):
        rng = random.Random(7)
        n = 100_000
        rank = list(range(n))
        rng.shuffle(rank)
        edges = set()
        while len(edges) < 200_000:
            i, j = rng.randrange(n), rng.randrange(n)
            if i != j:
                edges.add((rank[min(i, j)], rank[max(i, j)]))
        self.assertTrue(respects(smallest_topological_order(n, edges), n, edges))


class TextForm(unittest.TestCase):
    def test_no_cycle(self):
        self.assertIs(text_has_cycle("db -> api\napi -> web\ndb -> web"), False)

    def test_cycle(self):
        self.assertIs(text_has_cycle("db -> api\napi -> web\nweb -> db"), True)

    def test_self_loop_and_empty_text(self):
        self.assertIs(text_has_cycle("api -> api"), True)
        self.assertIs(text_has_cycle(""), False)

    def test_spacing_blank_lines_and_repeats(self):
        self.assertIs(text_has_cycle("\n  a->b \r\n\n a  ->  b\n"), False)
        self.assertIs(text_has_cycle("a->b\n\n  b ->a"), True)

    def test_names_are_exact_text(self):
        self.assertIs(text_has_cycle("a -> A\nA -> \u0661\n\u0661 -> 1"), False)

    def test_bad_lines(self):
        for text in ("a", "a -> ", "-> b", "a -> b -> c", "a -> b\nc d"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                text_has_cycle(text)

    def test_random_against_course_form_brute_force(self):
        rng = random.Random(31)
        for _ in range(300):
            n = rng.randint(1, 5)
            edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 6))]
            text = "\n".join(f"svc{u} -> svc{v}" for u, v in edges)
            self.assertIs(text_has_cycle(text), brute_smallest(n, edges) is None)


class WordLadder(unittest.TestCase):
    def check(self, begin, end, words):
        chain = shortest_ladder(begin, end, words)
        expected = 1 if begin == end else brute_ladder_length(begin, end, words)
        self.assertEqual(len(chain), expected, (begin, end, words, chain))
        if chain:
            self.assertEqual((chain[0], chain[-1]), (begin, end))
            self.assertTrue(all(one_apart(a, b) for a, b in zip(chain, chain[1:], strict=False)))
            self.assertTrue(all(word in words for word in chain[1:]))

    def test_chain(self):
        self.assertEqual(shortest_ladder("cat", "dog", ["cot", "cog", "dog", "car"]),
                         ["cat", "cot", "cog", "dog"])

    def test_end_must_be_listed(self):
        self.assertEqual(shortest_ladder("cat", "cot", ["cat"]), [])

    def test_no_route_and_mixed_lengths(self):
        self.assertEqual(shortest_ladder("cat", "dog", ["dog"]), [])
        self.assertEqual(shortest_ladder("cat", "cats", ["cats", "at"]), [])

    def test_route_does_not_pass_through_the_first_word_again(self):
        self.assertEqual(shortest_ladder("aa", "bb", ["aa", "ab", "aa", "bb"]), ["aa", "ab", "bb"])

    def test_same_word(self):
        self.assertEqual(shortest_ladder("cat", "cat", []), ["cat"])

    def test_any_alphabet(self):
        self.assertEqual(shortest_ladder("A1", "\u00e92", ["\u00e91", "\u00e92"]),
                         ["A1", "\u00e91", "\u00e92"])

    def test_random_against_relaxation(self):
        rng = random.Random(127)
        for _ in range(500):
            length = rng.randint(1, 4)

            def word(size=length):
                return "".join(rng.choice("abc") for _ in range(size))

            words = [word() for _ in range(rng.randint(0, 14))]
            end = rng.choice(words) if words and rng.random() < 0.8 else word()
            self.check(word(), end, words)


if __name__ == "__main__":
    unittest.main()
