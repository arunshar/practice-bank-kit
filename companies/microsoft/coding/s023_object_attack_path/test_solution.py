import json
import random
import unittest
from itertools import combinations, permutations

from solution import (
    AttackPath,
    Database,
    Edge,
    Node,
    VirtualMachine,
    build_attack_path,
    find_attack_path,
    is_ordered_path,
    is_path_between,
    solve_json,
)


def make_nodes(count):
    return [Node(i, f"n{i}", 0) for i in range(count)]


def link(nodes, pairs, criticality=0):
    """Edges between positions of the nodes list."""
    return [Edge(nodes[a], nodes[b], criticality) for a, b in pairs]


def ids(path):
    return None if path is None else [node.id for node in path.nodes]


def brute_order(count, pairs):
    """Try every node order and compare its consecutive pairs with the given pairs."""
    for order in permutations(range(count)):
        if count and sorted(zip(order, order[1:])) == sorted(pairs):
            return list(order)
    return None


def brute_search(nodes, edges):
    """Smallest (edge count, id list) over every simple path, found by plain enumeration."""
    pairs = {(e.source.id, e.target.id) for e in edges}
    found = []
    for size in range(1, len(nodes) + 1):
        for order in permutations(nodes, size):
            first, last = order[0], order[-1]
            if not (isinstance(first, VirtualMachine) and first.internet_connectivity):
                continue
            if not (isinstance(last, Database) and last.sensitive_data):
                continue
            chain = [node.id for node in order]
            if all(pair in pairs for pair in zip(chain, chain[1:])):
                found.append((size, chain))
    return min(found)[1] if found else None


class TestClasses(unittest.TestCase):
    def test_inheritance_and_fields(self):
        vm = VirtualMachine(1, "web", 2, True)
        db = Database(2, "db", 5, False)
        self.assertIsInstance(vm, Node)
        self.assertIsInstance(db, Node)
        self.assertNotIsInstance(vm, Database)
        self.assertEqual((vm.id, vm.name, vm.criticality, vm.internet_connectivity), (1, "web", 2, True))
        self.assertIs(db.sensitive_data, False)
        edge = Edge(vm, db, 3)
        self.assertIs(edge.source, vm)
        self.assertIs(edge.target, db)
        self.assertEqual(edge.criticality, 3)

    def test_bad_values(self):
        good = Node(0, "", 0)
        for make in (
            lambda: Node(-1, "a", 0),
            lambda: Node(True, "a", 0),
            lambda: Node(1.0, "a", 0),
            lambda: Node(1, None, 0),
            lambda: Node(1, "a", -1),
            lambda: VirtualMachine(-1, "a", 0, True),
            lambda: VirtualMachine(1, "a", 0, 1),
            lambda: Database(1, "a", 0, "yes"),
            lambda: Edge(good, 1, 0),
            lambda: Edge(good, good, -1),
        ):
            with self.assertRaises(ValueError):
                make()

    def test_attack_path_guards_its_order(self):
        nodes = make_nodes(3)
        edges = link(nodes, [(0, 1), (1, 2)])
        path = AttackPath(nodes, edges, 0)
        nodes.append(Node(9, "late", 0))
        self.assertEqual(ids(path), [0, 1, 2])
        with self.assertRaises(ValueError):
            AttackPath(tuple(nodes[:3]), tuple(edges[::-1]), 0)
        with self.assertRaises(ValueError):
            AttackPath((), (), 0)


class TestBuild(unittest.TestCase):
    def test_source_example(self):
        db = Database(2, "db", 5, True)
        web = VirtualMachine(1, "web", 2, True)
        edge = Edge(web, db, 3)
        path = build_attack_path([db, web], [edge])
        self.assertIsInstance(path, AttackPath)
        self.assertEqual(path.nodes, (web, db))
        self.assertEqual(path.edges, (edge,))
        self.assertEqual(path.severity, 5)

    def test_unordered_input_is_sorted_and_untouched(self):
        nodes = make_nodes(4)
        edges = link(nodes, [(1, 0), (3, 1), (2, 3)])
        before = (list(nodes), list(edges))
        path = build_attack_path(nodes, edges)
        self.assertEqual(ids(path), [2, 3, 1, 0])
        self.assertEqual(path.edges, (edges[2], edges[1], edges[0]))
        self.assertEqual((nodes, edges), before)

    def test_single_and_empty(self):
        only = Node(0, "only", 7)
        path = build_attack_path([only], [])
        self.assertEqual((path.nodes, path.edges, path.severity), ((only,), (), 7))
        self.assertIsNone(build_attack_path([], []))
        self.assertIsNone(build_attack_path([], [Edge(only, only, 1)]))

    def test_invalid_shapes(self):
        cases = {
            "self loop alone": (1, [(0, 0)]),
            "self loop with right count": (2, [(0, 0)]),
            "self loop at the end": (3, [(0, 1), (2, 2)]),
            "two-node cycle": (2, [(0, 1), (1, 0)]),
            "full cycle": (3, [(0, 1), (1, 2), (2, 0)]),
            "fork": (3, [(0, 1), (0, 2)]),
            "join": (3, [(0, 2), (1, 2)]),
            "duplicate edge": (3, [(0, 1), (0, 1)]),
            "extra duplicate edge": (2, [(0, 1), (0, 1)]),
            "no edges": (2, []),
            "path plus cycle": (4, [(0, 1), (2, 3), (3, 2)]),
            "lone node plus cycle": (4, [(1, 2), (2, 3), (3, 1)]),
        }
        for label, (count, pairs) in cases.items():
            with self.subTest(label):
                nodes = make_nodes(count)
                self.assertIsNone(build_attack_path(nodes, link(nodes, pairs)))

    def test_duplicate_id_and_unknown_endpoint(self):
        a, b, stranger = Node(1, "a", 0), Node(2, "b", 0), Node(3, "c", 0)
        self.assertIsNone(build_attack_path([a, Node(1, "copy", 0)], [Edge(a, b, 0)]))
        self.assertIsNone(build_attack_path([a, b, Node(2, "copy", 0)], [Edge(a, b, 0)]))
        self.assertIsNone(build_attack_path([a, b], [Edge(a, stranger, 0)]))
        self.assertIsNone(build_attack_path([a, b], [Edge(stranger, b, 0)]))

    def test_edges_that_hold_copies_of_the_nodes(self):
        # The edges carry stale copies, and the result must hold the nodes from the argument.
        web, db = VirtualMachine(1, "web", 2, True), Database(2, "db", 5, True)
        edge = Edge(Node(1, "old web", 9), Node(2, "old db", 9), 3)
        path = build_attack_path([db, web], [edge])
        self.assertIs(path.nodes[0], web)
        self.assertIs(path.nodes[1], db)
        self.assertEqual(path.severity, 5)

    def test_walk_that_would_never_end_without_the_join_check(self):
        nodes = make_nodes(4)
        for pairs in permutations([(0, 1), (1, 2), (2, 1)]):
            self.assertIsNone(build_attack_path(nodes, link(nodes, pairs)))

    def test_severity(self):
        a, b, c = Node(1, "a", 1), Node(2, "b", 4), Node(3, "c", 2)
        edges = [Edge(b, c, 9), Edge(a, b, 3)]
        self.assertEqual(build_attack_path([a, b, c], edges).severity, 9)
        low = [Edge(b, c, 0), Edge(a, b, 0)]
        self.assertEqual(build_attack_path([a, b, c], low).severity, 4)
        self.assertEqual(build_attack_path([a], []).severity, 1)

    def test_every_small_graph(self):
        for count in range(5):
            nodes = make_nodes(count)
            all_pairs = [(a, b) for a in range(count) for b in range(count)]
            for size in range(min(len(all_pairs), count + 1) + 1):
                for pairs in combinations(all_pairs, size):
                    got = ids(build_attack_path(nodes, link(nodes, pairs)))
                    self.assertEqual(got, brute_order(count, list(pairs)), (count, pairs))

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        valid = 0
        for _ in range(1500):
            count = rng.randint(1, 6)
            labels = rng.sample(range(10**9 + 1), count)
            nodes = [Node(label, "x", rng.randint(0, 50)) for label in labels]
            order = rng.sample(range(count), count)
            pairs = list(zip(order, order[1:]))
            if pairs and rng.random() < 0.5:
                pairs[rng.randrange(len(pairs))] = (rng.randrange(count), rng.randrange(count))
            rng.shuffle(pairs)
            edges = [Edge(nodes[a], nodes[b], rng.randint(0, 50)) for a, b in pairs]
            path = build_attack_path(nodes, edges)
            expected = brute_order(count, pairs)
            if expected is None:
                self.assertIsNone(path)
                continue
            valid += 1
            self.assertEqual(ids(path), [labels[i] for i in expected])
            self.assertTrue(is_ordered_path(path.nodes, path.edges))
            self.assertEqual(
                path.severity, max([n.criticality for n in nodes] + [e.criticality for e in edges])
            )
        self.assertGreater(valid, 500)

    def test_large_path(self):
        count = 100_000
        nodes = make_nodes(count)
        edges = link(nodes, [(i, i + 1) for i in range(count - 1)])
        edges.reverse()
        path = build_attack_path(nodes, edges)
        self.assertEqual(ids(path), list(range(count)))


class TestOrderedCheck(unittest.TestCase):
    def test_order_matters(self):
        nodes = make_nodes(3)
        edges = link(nodes, [(0, 1), (1, 2)])
        self.assertTrue(is_ordered_path(nodes, edges))
        self.assertFalse(is_ordered_path(nodes, edges[::-1]))
        self.assertFalse(is_ordered_path(nodes[::-1], edges))
        self.assertFalse(is_ordered_path(nodes, edges[:1]))
        self.assertFalse(is_ordered_path(nodes[:2], edges))

    def test_edges_and_repeats(self):
        a, b = make_nodes(2)
        self.assertFalse(is_ordered_path([], []))
        self.assertTrue(is_ordered_path([a], []))
        self.assertFalse(is_ordered_path([a, b, a], [Edge(a, b, 0), Edge(b, a, 0)]))
        self.assertFalse(is_ordered_path([a, b], [Edge(b, a, 0)]))


class TestBetween(unittest.TestCase):
    def test_ends(self):
        nodes = make_nodes(3)
        edges = link(nodes, [(1, 2), (0, 1)])
        self.assertTrue(is_path_between(nodes, edges, 0, 2))
        for ends in ((2, 0), (0, 1), (1, 2), (0, 9)):
            self.assertFalse(is_path_between(nodes, edges, *ends))
        self.assertFalse(is_path_between(nodes, edges[:1], 1, 2))
        self.assertTrue(is_path_between(nodes[:1], [], 0, 0))


class TestFind(unittest.TestCase):
    def setUp(self):
        self.web = VirtualMachine(1, "web", 2, True)
        self.inner = VirtualMachine(2, "inner", 3, False)
        self.other = VirtualMachine(3, "other", 1, True)
        self.db = Database(4, "db", 5, True)
        self.logs = Database(5, "logs", 1, False)
        self.nodes = [self.db, self.logs, self.other, self.inner, self.web]

    def test_shortest_then_smallest_ids(self):
        long_way = [Edge(self.web, self.inner, 1), Edge(self.inner, self.db, 1)]
        self.assertEqual(ids(find_attack_path(self.nodes, long_way)), [1, 2, 4])
        direct = long_way + [Edge(self.other, self.db, 8)]
        path = find_attack_path(self.nodes, direct)
        self.assertEqual((ids(path), path.severity), ([3, 4], 8))
        both = direct + [Edge(self.web, self.db, 0)]
        self.assertEqual(ids(find_attack_path(self.nodes, both)), [1, 4])

    def test_no_path(self):
        edges = [
            Edge(self.web, self.logs, 1),
            Edge(self.inner, self.db, 1),
            Edge(self.db, self.other, 1),
            Edge(self.web, self.web, 1),
        ]
        self.assertIsNone(find_attack_path(self.nodes, edges))
        self.assertIsNone(find_attack_path([], []))

    def test_parallel_edges_use_the_most_critical(self):
        edges = [Edge(self.web, self.db, c) for c in (1, 9, 4)]
        path = find_attack_path(self.nodes, edges)
        self.assertEqual((path.edges, path.severity), ((edges[1],), 9))

    def test_parallel_edges_tie_keeps_the_earliest(self):
        edges = [Edge(self.web, self.db, 9) for _ in range(3)]
        self.assertIs(find_attack_path(self.nodes, edges).edges[0], edges[0])

    def test_middle_node_tie_uses_the_smallest_id(self):
        # Nodes 3 and 2 both join 1 to 4, and the edges through 3 are listed first.
        edges = [
            Edge(self.web, self.other, 1),
            Edge(self.web, self.inner, 1),
            Edge(self.other, self.db, 1),
            Edge(self.inner, self.db, 1),
        ]
        shielded = VirtualMachine(3, "other", 1, False)
        nodes = [shielded if node.id == 3 else node for node in self.nodes]
        self.assertEqual(ids(find_attack_path(nodes, edges)), [1, 2, 4])

    def test_bad_graph(self):
        with self.assertRaises(ValueError):
            find_attack_path([self.web, Node(1, "copy", 0)], [])
        with self.assertRaises(ValueError):
            find_attack_path([self.web], [Edge(self.web, self.db, 1)])

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        found = 0
        for _ in range(500):
            nodes = []
            for label in rng.sample(range(20), rng.randint(1, 5)):
                kind = rng.randrange(3)
                if kind == 0:
                    nodes.append(VirtualMachine(label, "v", 1, rng.random() < 0.7))
                elif kind == 1:
                    nodes.append(Database(label, "d", 1, rng.random() < 0.7))
                else:
                    nodes.append(Node(label, "n", 1))
            edges = [
                Edge(rng.choice(nodes), rng.choice(nodes), rng.randint(0, 9))
                for _ in range(rng.randint(0, 9))
            ]
            expected = brute_search(nodes, edges)
            found += expected is not None
            self.assertEqual(ids(find_attack_path(nodes, edges)), expected)
        self.assertGreater(found, 50)


class TestJson(unittest.TestCase):
    EXAMPLE = (
        '{"nodes":[{"type":"database","id":2,"name":"db","criticality":5,"sensitive_data":true},'
        '{"type":"vm","id":1,"name":"web","criticality":2,"internet_connectivity":true}],'
        '"edges":[{"source":1,"target":2,"criticality":3}]}'
    )

    def test_source_example(self):
        self.assertEqual(solve_json(self.EXAMPLE), '{"valid":true,"node_ids":[1,2],"severity":5}')

    def changed(self, part, index, **fields):
        data = json.loads(self.EXAMPLE)
        data[part][index].update(fields)
        return json.dumps(data)

    def test_invalid_paths(self):
        no = '{"valid":false}'
        self.assertEqual(solve_json('{"nodes":[],"edges":[]}'), no)
        self.assertEqual(solve_json(self.changed("edges", 0, target=7)), no)
        self.assertEqual(solve_json(self.changed("edges", 0, target=1)), no)
        self.assertEqual(solve_json(self.changed("nodes", 0, id=1)), no)

    def test_unknown_endpoint_is_not_silently_dropped(self):
        data = json.loads(self.EXAMPLE)
        data["edges"].append({"source": 2, "target": 7, "criticality": 0})
        self.assertEqual(solve_json(json.dumps(data)), '{"valid":false}')

    def test_bad_input(self):
        for text in (
            "not json",
            "[]",
            '{"nodes":[]}',
            self.changed("nodes", 0, type="router"),
            self.changed("nodes", 0, id=-2),
            self.changed("nodes", 0, sensitive_data=1),
            self.changed("edges", 0, source=True),
            self.changed("edges", 0, source=1.0),
            self.changed("edges", 0, source=-1),
            self.changed("edges", 0, target=[2]),
            self.changed("edges", 0, criticality="3"),
        ):
            with self.subTest(text), self.assertRaises(ValueError):
                solve_json(text)

    def test_containers_of_the_wrong_kind(self):
        for text in (
            '{"nodes":{},"edges":[]}',
            '{"nodes":[],"edges":{}}',
            '{"nodes":"","edges":""}',
            '{"nodes":null,"edges":[]}',
            '{"nodes":' + "[" * 200_000 + "]" * 200_000 + ',"edges":[]}',
        ):
            with self.subTest(text[:30]), self.assertRaises(ValueError):
                solve_json(text)


if __name__ == "__main__":
    unittest.main()
