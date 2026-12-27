"""Tests for g007. Run: practicebank test g007 --target solution"""

import json
import random
import unittest

from solution import (Node, copy_tree, from_dict, merge_in_place, merge_json,
                      merge_many, merge_trees, merge_trees_unique,
                      merge_with_rules, to_dict, to_json)


def N(name, value, *children):
    return Node(name, value, list(children))


def shape(node):
    """Compact (name, value, [children]) tuple for readable asserts."""
    return (node.name, node.value, [shape(c) for c in node.children])


# Brute force: a direct recursive reading of the statement, with a linear
# scan for the leftmost unmatched same-name child (O(k^2) per level).
def brute_merge(a, b, rule=lambda n, v1, v2: v2, replace=frozenset()):
    out = {"name": a["name"], "value": rule(a["name"], a["value"], b["value"]),
           "children": []}
    used = [False] * len(b["children"])
    for c1 in a["children"]:
        hit = None
        for j, c2 in enumerate(b["children"]):
            if not used[j] and c2["name"] == c1["name"]:
                hit = j
                break
        if hit is None:
            out["children"].append(json.loads(json.dumps(c1)))
        else:
            used[hit] = True
            c2 = b["children"][hit]
            if c1["name"] in replace:
                out["children"].append(json.loads(json.dumps(c2)))
            else:
                out["children"].append(brute_merge(c1, c2, rule, replace))
    for j, c2 in enumerate(b["children"]):
        if not used[j]:
            out["children"].append(json.loads(json.dumps(c2)))
    return out


def random_tree(rng, max_nodes, names):
    root = {"name": rng.choice(names), "value": rng.randint(-5, 5), "children": []}
    nodes = [root]
    for _ in range(rng.randint(0, max_nodes - 1)):
        parent = rng.choice(nodes)
        c = {"name": rng.choice(names), "value": rng.randint(-10**12, 10**12),
             "children": []}
        parent["children"].append(c)
        nodes.append(c)
    return root


class TestExamples(unittest.TestCase):
    def test_example1_roots_only(self):
        out = merge_json('{"name":"a","value":1,"children":[]}',
                         '{"name":"b","value":9,"children":[]}')
        self.assertEqual(out, '{"name":"a","value":9,"children":[]}')

    def test_example2_match_keep_append(self):
        l1 = ('{"name":"r","value":1,"children":[{"name":"x","value":2,"children":[]},'
              '{"name":"y","value":3,"children":[]}]}')
        l2 = ('{"name":"r","value":10,"children":[{"name":"z","value":40,"children":[]},'
              '{"name":"x","value":20,"children":[]}]}')
        want = ('{"name":"r","value":10,"children":[{"name":"x","value":20,"children":[]},'
                '{"name":"y","value":3,"children":[]},{"name":"z","value":40,"children":[]}]}')
        self.assertEqual(merge_json(l1, l2), want)

    def test_example3_duplicate_names(self):
        t1 = N("r", 0, N("a", 1), N("a", 2), N("b", 3))
        t2 = N("r", 0, N("a", 10), N("b", 30), N("a", 20), N("a", 99))
        got = [(c.name, c.value) for c in merge_trees(t1, t2).children]
        self.assertEqual(got, [("a", 10), ("a", 20), ("b", 30), ("a", 99)])

    def test_example4_recursive(self):
        t1 = N("r", 0, N("cfg", 1, N("port", 80), N("host", 5)))
        t2 = N("r", 0, N("cfg", 2, N("port", 8080), N("tls", 1)))
        self.assertEqual(shape(merge_trees(t1, t2)),
                         ("r", 0, [("cfg", 2, [("port", 8080, []), ("host", 5, []),
                                              ("tls", 1, [])])]))


class TestEdgeCases(unittest.TestCase):
    def test_single_nodes_same_name(self):
        self.assertEqual(shape(merge_trees(N("a", 1), N("a", 2))), ("a", 2, []))

    def test_no_children_on_one_side(self):
        t1 = N("r", 1)
        t2 = N("r", 2, N("x", 3, N("y", 4)))
        self.assertEqual(shape(merge_trees(t1, t2)), ("r", 2, [("x", 3, [("y", 4, [])])]))
        self.assertEqual(shape(merge_trees(t2, t1)), ("r", 1, [("x", 3, [("y", 4, [])])]))

    def test_inputs_not_mutated_and_no_sharing(self):
        t1 = N("r", 1, N("a", 1, N("k", 1)))
        t2 = N("r", 2, N("b", 2, N("k", 2)))
        s1, s2 = shape(t1), shape(t2)
        out = merge_trees(t1, t2)
        self.assertEqual((shape(t1), shape(t2)), (s1, s2))
        out.children[0].children[0].value = 999
        out.children[1].children[0].value = 999
        self.assertEqual((shape(t1), shape(t2)), (s1, s2))

    def test_large_values(self):
        big = 10**30
        self.assertEqual(merge_trees(N("a", -big), N("a", big)).value, big)

    def test_ties_all_same_name(self):
        t1 = N("r", 0, *[N("a", i) for i in range(3)])
        t2 = N("r", 0, *[N("a", 10 + i) for i in range(5)])
        self.assertEqual([c.value for c in merge_trees(t1, t2).children],
                         [10, 11, 12, 13, 14])

    def test_deep_path_no_recursion_error(self):
        depth = 100_000
        def path(v):
            root = N("n", v)
            cur = root
            for _ in range(depth - 1):
                nxt = N("n", v)
                cur.children.append(nxt)
                cur = nxt
            return root
        out = merge_trees(path(1), path(2))
        s = to_json(out)
        self.assertEqual(s.count('"value":2'), depth)
        self.assertNotIn('"value":1', s)

    def test_wide_tree(self):
        t1 = N("r", 0, *[N(f"c{i}", i) for i in range(50_000)])
        t2 = N("r", 0, *[N(f"c{i}", -i) for i in range(49_999, -1, -1)])
        out = merge_trees(t1, t2)
        self.assertEqual(len(out.children), 50_000)
        self.assertEqual(out.children[123].value, -123)


class TestVariants(unittest.TestCase):
    def test_unique_matches_base(self):
        t1 = N("r", 0, N("a", 1, N("x", 1)), N("b", 2))
        t2 = N("r", 9, N("c", 3), N("a", 4, N("y", 5)))
        self.assertEqual(shape(merge_trees_unique(t1, t2)), shape(merge_trees(t1, t2)))

    def test_rules_values(self):
        t1 = N("r", 1, N("s", 2), N("m", 7), N("k", 3), N("o", 4))
        t2 = N("r", 10, N("s", 5), N("m", 6), N("k", 30), N("o", 40))
        out = merge_with_rules(t1, t2, {"s": "sum", "m": "max", "k": "t1"})
        self.assertEqual([c.value for c in out.children], [7, 7, 3, 40])
        self.assertEqual(out.value, 10)

    def test_rules_replace(self):
        t1 = N("r", 0, N("db", 1, N("host", 1), N("port", 2)))
        t2 = N("r", 0, N("db", 9, N("url", 3)))
        out = merge_with_rules(t1, t2, {"db": "replace"})
        self.assertEqual(shape(out), ("r", 0, [("db", 9, [("url", 3, [])])]))

    def test_rules_unknown(self):
        with self.assertRaises(ValueError):
            merge_with_rules(N("a", 1), N("a", 2), {"a": "avg"})

    def test_merge_many(self):
        ts = [N("r", 1, N("a", 1)), N("r", 2, N("b", 2)), N("r", 3, N("a", 30))]
        self.assertEqual(shape(merge_many(ts)), ("r", 3, [("a", 30, []), ("b", 2, [])]))
        self.assertEqual(shape(merge_many([ts[0]])), shape(ts[0]))
        with self.assertRaises(ValueError):
            merge_many([])

    def test_in_place(self):
        t1 = N("r", 0, N("a", 1), N("a", 2), N("b", 3))
        t2 = N("r", 5, N("a", 10), N("b", 30), N("a", 20), N("a", 99))
        want = shape(merge_trees(t1, t2))
        res = merge_in_place(t1, t2)
        self.assertIs(res, t1)
        self.assertEqual(shape(t1), want)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(400):
            names = ["a", "b", "c"][: rng.randint(1, 3)]
            d1 = random_tree(rng, 25, names)
            d2 = random_tree(rng, 25, names)
            want = brute_merge(d1, d2)
            self.assertEqual(to_dict(merge_trees(from_dict(d1), from_dict(d2))), want)
            self.assertEqual(json.loads(merge_json(json.dumps(d1), json.dumps(d2))), want)
            t1 = from_dict(d1)
            self.assertEqual(to_dict(merge_in_place(t1, from_dict(d2))), want)

    def test_rules_against_brute_force(self):
        rng = random.Random(11)
        fns = {"t2": lambda a, b: b, "t1": lambda a, b: a, "sum": lambda a, b: a + b,
               "max": max, "min": min}
        for _ in range(300):
            names = ["a", "b", "c"]
            rules = {n: rng.choice(list(fns) + ["replace"]) for n in names
                     if rng.random() < 0.7}
            d1 = random_tree(rng, 20, names)
            d2 = random_tree(rng, 20, names)
            replace = frozenset(n for n, r in rules.items() if r == "replace")

            def rule(n, v1, v2):
                r = rules.get(n, "t2")
                return fns["t2" if r == "replace" else r](v1, v2)

            want = brute_merge(d1, d2, rule, replace)
            got = to_dict(merge_with_rules(from_dict(d1), from_dict(d2), rules))
            self.assertEqual(got, want)

    def test_json_roundtrip(self):
        rng = random.Random(3)
        for _ in range(100):
            d = random_tree(rng, 30, ["x", "y\"q", "zé"])
            self.assertEqual(json.loads(to_json(from_dict(d))), d)
            self.assertEqual(to_dict(copy_tree(from_dict(d))), d)



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_deep_json_line_end_to_end(self):
        depth = 100_000
        node = '{"name":"n","value":%d,"children":['
        l1 = (node % 1) * depth + "]}" * depth
        l2 = (node % 2) * depth + "]}" * depth
        out = merge_json(l1, l2)
        self.assertEqual(out.count('"value":2'), depth)
        self.assertNotIn('"value":1', out)

    def test_iterative_parser_matches_json(self):
        from solution import loads_iterative
        rng = random.Random(7)
        for _ in range(100):
            d = random_tree(rng, 20, ["a", "b", "\u00e9", 'q"x'])
            text = json.dumps(d, indent=rng.choice([None, 1]))
            self.assertEqual(loads_iterative(text), json.loads(text))
        self.assertEqual(loads_iterative('[1, -2.5e3, true, null, "s", {}]'),
                         [1, -2500.0, True, None, "s", {}])
        for bad in ['{"a":1', '[1,]x', '{"a" 1}', '[1] 2']:
            with self.assertRaises(ValueError):
                loads_iterative(bad)

    def test_more_t1_duplicates_than_t2(self):
        t1 = N("r", 0, N("a", 1, N("k", 5)), N("a", 2), N("a", 3))
        t2 = N("r", 9, N("a", 10))
        got = shape(merge_trees(t1, t2))
        self.assertEqual(got, ("r", 9, [("a", 10, [("k", 5, [])]),
                                        ("a", 2, []), ("a", 3, [])]))

    def test_in_place_matches_merge_trees_randomized(self):
        rng = random.Random(11)
        for _ in range(200):
            d1 = random_tree(rng, 25, ["a", "b"])
            d2 = random_tree(rng, 25, ["a", "b"])
            want = to_dict(merge_trees(from_dict(d1), from_dict(d2)))
            got = to_dict(merge_in_place(from_dict(d1), from_dict(d2)))
            self.assertEqual(got, want)

if __name__ == "__main__":
    unittest.main()
