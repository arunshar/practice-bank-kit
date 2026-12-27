"""Tests for w019. The brute force below is recursive and shares no code with the solution."""
import contextlib
import copy
import io
import json
import random
import unittest
from unittest import mock

from solution import (INDENT, main, parse_json, parse_request, prune_tree, render_html,
                      render_text, solve, text_lines, tree_rows)

SOURCE_INPUT = ('{"query":"bad","tree":{"value":"root","children":'
                '[{"value":"keep","children":[]},{"value":"bad-node","children":'
                '[{"value":"child","children":[]}]}]}}')


def n(value, *children):
    return {"value": value, "children": list(children)}


def contains(value, query):
    """Substring test by comparing every slice."""
    return any(value[i:i + len(query)] == query
               for i in range(len(value) - len(query) + 1))


def brute_rows(tree, query):
    """List every node with its full root path, then keep paths that have no match."""
    paths = []

    def walk(node, above):
        path = above + [node["value"]]
        paths.append(path)
        for child in node["children"]:
            walk(child, path)

    if tree is not None:
        walk(tree, [])
    return [(len(p) - 1, p[-1]) for p in paths if not any(contains(v, query) for v in p)]


def random_tree(rng, size):
    nodes = [n(random_word(rng))]
    for _ in range(size - 1):
        child = n(random_word(rng))
        siblings = rng.choice(nodes)["children"]
        siblings.insert(rng.randint(0, len(siblings)), child)
        nodes.append(child)
    return nodes[0]


def random_word(rng):
    return "".join(rng.choice("abAé ") for _ in range(rng.randint(0, 4)))


def chain(depth, value="x"):
    root = tail = n(value)
    for _ in range(depth - 1):
        child = n(value)
        tail["children"].append(child)
        tail = child
    return root


class PruneTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve(SOURCE_INPUT), "root\n  keep")

    def test_bank_examples(self):
        self.assertEqual(solve('{"query":"oo","tree":{"value":"root","children":'
                               '[{"value":"keep","children":[]}]}}'), "")
        self.assertEqual(solve('{"query":"bad","tree":{"value":"a","children":[{"value":"Bad",'
                               '"children":[{"value":"c","children":[]}]},{"value":"bad",'
                               '"children":[]},{"value":"d","children":[]}]}}'),
                         "a\n  Bad\n    c\n  d")

    def test_returns_tree(self):
        tree = n("root", n("keep"), n("bad-node", n("child")))
        self.assertEqual(prune_tree(tree, "bad"), n("root", n("keep")))

    def test_root_removed(self):
        self.assertIsNone(prune_tree(n("a bad root", n("fine")), "bad"))
        self.assertEqual(solve('{"query":"r","tree":{"value":"root","children":[]}}'), "")

    def test_empty_tree(self):
        self.assertIsNone(prune_tree(None, "x"))
        self.assertIsNone(prune_tree({}, "x"))
        self.assertEqual(list(tree_rows(None)), [])
        self.assertEqual(render_text({}), "")
        self.assertEqual(solve('{"query":"x","tree":null}'), "")
        self.assertEqual(solve('{"query":"x"}'), "")

    def test_no_match_keeps_everything(self):
        tree = n("a", n("b", n("c")), n("d"))
        self.assertEqual(prune_tree(tree, "z"), tree)

    def test_case_sensitive(self):
        tree = n("root", n("Bad"), n("bad"), n("BAD"))
        self.assertEqual(prune_tree(tree, "bad"), n("root", n("Bad"), n("BAD")))

    def test_match_position_and_length(self):
        tree = n("r", n("bad"), n("xbad"), n("badx"), n("xbadx"), n("ba"), n("b ad"), n("ad"))
        self.assertEqual(prune_tree(tree, "bad"), n("r", n("ba"), n("b ad"), n("ad")))

    def test_query_is_literal_text(self):
        tree = n("root", n("a.c"), n("abc"), n(".*"))
        self.assertEqual(prune_tree(tree, "."), n("root", n("abc")))

    def test_empty_query_removes_everything(self):
        self.assertIsNone(prune_tree(n("root", n("a")), ""))
        self.assertIsNone(prune_tree(n(""), ""))

    def test_empty_value_is_kept(self):
        pruned = prune_tree(n("", n("a")), "z")
        self.assertEqual(list(tree_rows(pruned)), [(0, ""), (1, "a")])
        self.assertEqual(render_text(pruned), "\n  a")

    def test_adjacent_matching_siblings(self):
        tree = n("r", n("x1"), n("x2"), n("a"), n("x3"), n("x4"), n("b"))
        self.assertEqual(prune_tree(tree, "x"), n("r", n("a"), n("b")))

    def test_input_unchanged_and_not_shared(self):
        tree = n("r", n("a", n("bad")), n("bad"))
        before = copy.deepcopy(tree)
        pruned = prune_tree(tree, "bad")
        self.assertEqual(tree, before)
        pruned["children"][0]["children"].append(n("new"))
        self.assertEqual(tree, before)

    def test_missing_children_is_a_leaf(self):
        self.assertEqual(prune_tree({"value": "a"}, "z"), n("a"))

    def test_malformed_input(self):
        for bad in [[], "root", 7, {"children": []}, {"value": 3}, {"value": None},
                    {"value": "a", "children": None}, {"value": "a", "children": {}},
                    n("a", None), n("a", {}), n("a", "b")]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    prune_tree(bad, "zzz")
                with self.assertRaises(ValueError):
                    list(tree_rows(bad))
        for query in [None, 3, b"a"]:
            with self.assertRaises(ValueError):
                prune_tree(n("a"), query)
            with self.assertRaises(ValueError):
                prune_tree(None, query)

    def test_removed_subtree_is_not_inspected(self):
        tree = n("root", {"value": "bad", "children": [None]})
        self.assertEqual(prune_tree(tree, "bad"), n("root"))

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(1500):
            tree = random_tree(rng, rng.randint(1, 14))
            query = "".join(rng.choice("abAé ") for _ in range(rng.randint(0, 2)))
            expected = brute_rows(tree, query)
            pruned = prune_tree(tree, query)
            self.assertEqual(list(tree_rows(pruned)), expected)
            self.assertEqual(pruned is None, not expected)
            text = "\n".join("  " * depth + value for depth, value in expected)
            self.assertEqual(solve(json.dumps({"tree": tree, "query": query})), text)


class AdversarialTests(unittest.TestCase):
    def test_overlapping_prefix_match(self):
        # A matcher that restarts after a partial match misses "aaab" for "aab".
        tree = n("root", n("aaab"), n("aab"), n("aba"), n("ababac"))
        self.assertEqual(prune_tree(tree, "aab"), n("root", n("aba"), n("ababac")))
        self.assertEqual(prune_tree(tree, "abac"), n("root", n("aaab"), n("aab"), n("aba")))

    def test_code_points_are_compared_without_normalization(self):
        composed, combined = "caf\u00e9", "cafe\u0301"
        tree = n("root", n(composed), n(combined), n("\U0001f697 car"))
        self.assertEqual(prune_tree(tree, "\u00e9"), n("root", n(combined), n("\U0001f697 car")))
        self.assertEqual(prune_tree(tree, "\U0001f697"), n("root", n(composed), n(combined)))

    def test_match_deep_in_a_long_chain(self):
        # The cut must remove everything below it and nothing above it.
        size, cut = 100_000, 60_000
        root = tail = n("x")
        for depth in range(1, size):
            child = n("cut" if depth == cut else "x")
            tail["children"].append(child)
            tail = child
        last_depth = -1
        for last_depth, value in tree_rows(prune_tree(root, "cut")):
            self.assertEqual(value, "x")
        self.assertEqual(last_depth, cut - 1)

    def test_deep_damaged_json_raises_value_error(self):
        size = 100_000
        for text in ("[" * size, "[" * size + "]" * (size - 1),
                     "[" * size + "}" + "]" * size, "[" * size + "]" * (size + 1),
                     '{"a":' * size):
            with self.assertRaises(ValueError):
                parse_json(text)


class RenderTests(unittest.TestCase):
    def test_order_and_depth(self):
        tree = n("a", n("b", n("c"), n("d")), n("e", n("f")))
        self.assertEqual(render_text(tree), "a\n  b\n    c\n    d\n  e\n    f")
        self.assertEqual(INDENT, "  ")

    def test_line_break_rejected(self):
        for value in ["a\nb", "a\r", "\n"]:
            with self.assertRaises(ValueError):
                list(text_lines(n("root", n(value))))

    def test_html(self):
        expected = ('<div role="tree">'
                    '<div role="treeitem" aria-level="1" style="padding-left:0ch">a</div>'
                    '<div role="treeitem" aria-level="2" style="padding-left:2ch">'
                    '&lt;b&gt; &amp; &quot;c&quot;</div>'
                    '<div role="treeitem" aria-level="3" style="padding-left:4ch">d</div>'
                    '</div>')
        self.assertEqual(render_html(n("a", n('<b> & "c"', n("d")))), expected)
        self.assertEqual(render_html(None), '<div role="tree"></div>')


class ParseTests(unittest.TestCase):
    def test_small_documents(self):
        for text in ['{}', '[]', ' [ ] ', '{"a":[1,{"b":[]},{}],"c":null}', '"x"', '-1.5e3',
                     'true', '[[],[[]]]', '{"a":1,"a":2}', '\n{ "a" : "\\u00e9\\n" , "b" : [ ] }\t']:
            with self.subTest(text=text):
                self.assertEqual(parse_json(text), json.loads(text))

    def test_damaged_documents_agree_with_json(self):
        rng = random.Random(7)
        rejected = 0
        for _ in range(4000):
            text = json.dumps({"query": "a", "tree": random_tree(rng, rng.randint(1, 4))})
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(text))
                text = text[:at] + rng.choice(["", "", ",", "]", "}", "[", "{", '"', ":", " "]) \
                    + text[at + rng.randint(0, 1):]
            try:
                expected = json.loads(text)
            except ValueError:
                rejected += 1
                with self.assertRaises(ValueError, msg=text):
                    parse_json(text)
            else:
                self.assertEqual(parse_json(text), expected, msg=text)
        self.assertGreater(rejected, 500)

    def test_bad_requests(self):
        for text in ["", "  ", "[]", "null", "{}", '{"tree":null}', '{"query":null}',
                     '{"query":3,"tree":null}', '{"query":"a"} x', '{"query":"a",}']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_request(text)

    def test_main(self):
        for text, expected in [(SOURCE_INPUT, "root\n  keep"),
                               ('{"query":"o","tree":{"value":"root","children":[]}}', "")]:
            out = io.StringIO()
            with mock.patch("sys.stdin", io.StringIO(text)), contextlib.redirect_stdout(out):
                main()
            self.assertEqual(out.getvalue(), expected)


class LargeInputTests(unittest.TestCase):
    # assertTrue is deliberate: assertEqual builds a very slow diff of huge lists on failure.

    def test_deepest_chain(self):
        size = 100_000
        text = ('{"query":"q","tree":' + '{"value":"x","children":[' * size
                + "]}" * size + "}")
        tree, query = parse_request(text)
        count = 0
        for expected_depth, (depth, value) in enumerate(tree_rows(prune_tree(tree, query))):
            self.assertEqual((depth, value), (expected_depth, "x"))
            count += 1
        self.assertEqual(count, size)

    def test_deep_text(self):
        lines = render_text(chain(3000)).split("\n")
        self.assertTrue(lines == ["  " * depth + "x" for depth in range(3000)])

    def test_wide_tree(self):
        kids = [n("bad" if i % 2 else f"k{i}") for i in range(99_999)]
        rows = list(tree_rows(prune_tree(n("root", *kids), "bad")))
        self.assertTrue(rows == [(0, "root")] + [(1, f"k{i}") for i in range(0, 99_999, 2)])


if __name__ == "__main__":
    unittest.main()
