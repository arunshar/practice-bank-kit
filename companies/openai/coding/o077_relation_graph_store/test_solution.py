import random
import sys
import unittest

from solution import GraphStore, run_commands


def script(*commands):
    """Build the text input from a list of command lines."""
    return "\n".join([str(len(commands))] + list(commands))


def store_with(*ids):
    store = GraphStore()
    for object_id in ids:
        store.upsert(object_id)
    return store


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        text = ("5\nUPSERT a name=A\nUPSERT b name=B\n"
                "CONNECT a knows b since=2020\nHASEDGE a knows b\n"
                "HASEDGE b knows a")
        self.assertEqual(run_commands(text), "true\nfalse")

    def test_reverse_example(self):
        text = script(
            "UPSERT ann", "UPSERT bob", "REVERSE follows followed_by",
            "CONNECT ann follows bob since=2024", "HASEDGE bob followed_by ann",
            "OUTGOING bob followed_by", "DISCONNECT bob followed_by ann",
            "HASEDGE ann follows bob", "OUTGOING ann follows")
        self.assertEqual(run_commands(text), "true\nann\nfalse\nNONE")


class BasicStoreTests(unittest.TestCase):
    def test_upsert_merges(self):
        store = GraphStore()
        self.assertIsNone(store.get_object("a"))
        store.upsert("a", {"x": "1", "y": "2"})
        store.upsert("a", {"y": "3", "z": "4"})
        store.upsert("a")
        self.assertEqual(store.get_object("a"), {"x": "1", "y": "3", "z": "4"})

    def test_connect_needs_both_ends(self):
        store = store_with("a")
        store.register_reverse("r", "s")
        store.connect("a", "r", "b")
        store.connect("b", "r", "a")
        store.upsert("b")
        # The ignored calls must not come back later.
        for source, target in (("a", "b"), ("b", "a")):
            for relation in ("r", "s"):
                self.assertFalse(store.has_edge(source, relation, target))
        self.assertEqual(store.outgoing("a", "r"), [])

    def test_connect_updates_edge(self):
        store = store_with("a", "b")
        store.connect("a", "r", "b", {"x": "1", "y": "2"})
        store.connect("a", "r", "b", {"y": "3"})
        self.assertEqual(store.get_edge("a", "r", "b"), {"x": "1", "y": "3"})
        self.assertEqual(store.outgoing("a", "r"), ["b"])

    def test_relations_are_separate(self):
        store = store_with("a", "b")
        store.connect("a", "r", "b", {"x": "1"})
        store.connect("a", "s", "b", {"x": "2"})
        store.disconnect("a", "r", "b")
        self.assertIsNone(store.get_edge("a", "r", "b"))
        self.assertEqual(store.get_edge("a", "s", "b"), {"x": "2"})

    def test_disconnect_missing_is_silent(self):
        store = store_with("a", "b", "c")
        store.disconnect("a", "r", "b")
        store.connect("a", "r", "b")
        store.disconnect("a", "r", "c")
        store.disconnect("z", "r", "b")
        self.assertEqual(store.outgoing("a", "r"), ["b"])

    def test_reconnect_starts_clean(self):
        store = store_with("a", "b")
        store.connect("a", "r", "b", {"x": "1"})
        store.disconnect("a", "r", "b")
        store.connect("a", "r", "b")
        self.assertEqual(store.get_edge("a", "r", "b"), {})

    def test_order_is_by_string(self):
        ids = ["n2", "n10", "b", "B", "a"]
        store = store_with("s", *ids)
        for target in ids:
            store.connect("s", "r", target)
        self.assertEqual(store.outgoing("s", "r"), ["B", "a", "b", "n10", "n2"])

    def test_inputs_and_outputs_are_copies(self):
        store = GraphStore()
        props = {"x": "1"}
        store.upsert("a", props)
        store.connect("a", "r", "a", props)
        props["x"] = "changed"
        store.get_object("a")["x"] = "changed"
        store.get_edge("a", "r", "a")["x"] = "changed"
        self.assertEqual(store.get_object("a"), {"x": "1"})
        self.assertEqual(store.get_edge("a", "r", "a"), {"x": "1"})


class ReverseTests(unittest.TestCase):
    def test_reverse_gets_same_properties_from_either_side(self):
        store = store_with("a", "b")
        store.register_reverse("parent", "child")
        store.connect("a", "parent", "b", {"x": "1"})
        self.assertEqual(store.get_edge("b", "child", "a"), {"x": "1"})
        store.connect("b", "child", "a", {"y": "2"})
        self.assertEqual(store.get_edge("a", "parent", "b"), {"x": "1", "y": "2"})
        self.assertEqual(store.get_edge("b", "child", "a"), {"x": "1", "y": "2"})

    def test_disconnect_from_either_side(self):
        for side in (("a", "parent", "b"), ("b", "child", "a")):
            store = store_with("a", "b")
            store.register_reverse("parent", "child")
            store.connect("a", "parent", "b")
            store.disconnect(*side)
            self.assertFalse(store.has_edge("a", "parent", "b"))
            self.assertFalse(store.has_edge("b", "child", "a"))

    def test_registration_is_not_applied_to_old_edges(self):
        store = store_with("a", "b")
        store.connect("a", "r", "b")
        store.register_reverse("r", "s")
        self.assertTrue(store.has_edge("a", "r", "b"))
        self.assertFalse(store.has_edge("b", "s", "a"))

    def test_connect_overwrites_older_reverse_properties(self):
        store = store_with("a", "b")
        store.connect("a", "r", "b", {"x": "1"})
        store.connect("b", "s", "a", {"old": "1"})
        store.register_reverse("r", "s")
        store.connect("a", "r", "b", {"y": "2"})
        self.assertEqual(store.get_edge("b", "s", "a"), {"x": "1", "y": "2"})

    def test_disconnect_removes_reverse_without_forward(self):
        store = store_with("a", "b")
        store.connect("b", "s", "a")
        store.register_reverse("r", "s")
        store.disconnect("a", "r", "b")
        self.assertFalse(store.has_edge("b", "s", "a"))

    def test_new_pair_replaces_old_pairs(self):
        store = store_with("a", "b")
        store.register_reverse("r", "s")
        store.register_reverse("t", "u")
        store.register_reverse("r", "t")
        store.connect("a", "s", "b")
        store.connect("a", "u", "b")
        for relation in ("r", "s", "t", "u"):
            self.assertFalse(store.has_edge("b", relation, "a"), relation)
        store.connect("a", "r", "b")
        self.assertTrue(store.has_edge("b", "t", "a"))

    def test_edges_are_independent_after_pair_changes(self):
        store = store_with("a", "b")
        store.register_reverse("r", "s")
        store.connect("a", "r", "b", {"x": "1"})
        store.register_reverse("r", "t")
        store.connect("a", "r", "b", {"x": "2"})
        self.assertEqual(store.get_edge("b", "s", "a"), {"x": "1"})
        self.assertEqual(store.get_edge("b", "t", "a"), {"x": "2"})

    def test_self_reverse(self):
        store = store_with("a", "b")
        store.register_reverse("friend", "friend")
        store.connect("a", "friend", "b", {"x": "1"})
        self.assertEqual(store.get_edge("b", "friend", "a"), {"x": "1"})
        store.disconnect("b", "friend", "a")
        self.assertEqual(store.outgoing("a", "friend"), [])

    def test_self_loops(self):
        store = store_with("a")
        store.register_reverse("friend", "friend")
        store.register_reverse("likes", "liked_by")
        store.connect("a", "friend", "a", {"x": "1"})
        store.connect("a", "likes", "a")
        self.assertEqual(store.get_edge("a", "friend", "a"), {"x": "1"})
        self.assertTrue(store.has_edge("a", "liked_by", "a"))
        store.disconnect("a", "friend", "a")
        store.disconnect("a", "liked_by", "a")
        self.assertFalse(store.has_edge("a", "friend", "a"))
        self.assertFalse(store.has_edge("a", "likes", "a"))


class TextInterfaceTests(unittest.TestCase):
    def test_shortest_form_of_every_command(self):
        text = script("UPSERT a", "UPSERT b", "REVERSE r s", "CONNECT a r b",
                      "OUTGOING b s", "HASEDGE a r b", "DISCONNECT a r b",
                      "OUTGOING b s")
        self.assertEqual(run_commands(text), "a\ntrue\nNONE")

    def test_largest_script_on_one_group(self):
        names = [f"t{i}" for i in range(25000)]
        commands = ["UPSERT s"] + [f"UPSERT {n}" for n in names]
        commands += [f"CONNECT s r {n}" for n in names]
        commands += [f"DISCONNECT s r {n}" for n in names[1:]]
        commands += ["OUTGOING s r"] * (100000 - len(commands))
        lines = run_commands(script(*commands)).split("\n")
        self.assertEqual(set(lines), {"t0"})


class SparseGroupTests(unittest.TestCase):
    def test_group_memory_follows_live_targets(self):
        # A dict that only loses keys keeps its old size and iterates slowly.
        names = [f"t{i:05d}" for i in range(5000)]
        store = store_with("s", *names)
        store.register_reverse("r", "back")
        for name in names:
            store.connect("s", "r", name, {"n": name})
        for index, name in enumerate(names[:-1]):
            store.disconnect("s", "r", name)
            live = len(names) - index - 1
            fresh = {name: None for name in names[:max(live, 8)]}
            self.assertLessEqual(sys.getsizeof(store._edges[("s", "r")]),
                                 4 * sys.getsizeof(fresh), live)
        self.assertEqual(store.outgoing("s", "r"), names[-1:])
        self.assertEqual(store.get_edge("s", "r", names[-1]), {"n": names[-1]})

    def test_churn_on_one_group(self):
        rng = random.Random(770)
        names = [f"t{i}" for i in range(40)]
        store = store_with("s", *names)
        live = {}
        for step in range(5000):
            name = rng.choice(names)
            if rng.random() < 0.4:
                store.connect("s", "r", name, {"step": step})
                live[name] = {"step": step}
            else:
                store.disconnect("s", "r", name)
                live.pop(name, None)
            self.assertEqual(store.outgoing("s", "r"), sorted(live))
            self.assertEqual(store.get_edge("s", "r", name), live.get(name))

    def test_emptied_group_can_be_refilled(self):
        store = store_with("a", "b", "c")
        for _ in range(3):
            store.connect("a", "r", "b")
            store.connect("a", "r", "c")
            store.disconnect("a", "r", "b")
            store.disconnect("a", "r", "b")
            store.disconnect("a", "r", "c")
            self.assertEqual(store.outgoing("a", "r"), [])


class ValidationTests(unittest.TestCase):
    def test_bad_names(self):
        store = store_with("a")
        for bad in ("", " ", "a b", " a", None, 0):
            calls = [
                lambda: store.upsert(bad),
                lambda: store.connect("a", bad, "a"),
                lambda: store.connect("missing", "r", bad),
                lambda: store.disconnect(bad, "r", "a"),
                lambda: store.outgoing(bad, "r"),
                lambda: store.outgoing("a", bad),
                lambda: store.has_edge("a", "r", bad),
                lambda: store.get_object(bad),
                lambda: store.get_edge("a", bad, "a"),
                lambda: store.register_reverse("r", bad),
                lambda: store.register_reverse(bad, "r"),
            ]
            for index, call in enumerate(calls):
                with self.subTest(bad=bad, call=index):
                    with self.assertRaises(ValueError):
                        call()

    def test_bad_property_keys_change_nothing(self):
        store = store_with("a")
        for bad in ({"": "v"}, {1: "v"}):
            with self.assertRaises(ValueError):
                store.upsert("n", bad)
            with self.assertRaises(ValueError):
                store.connect("a", "r", "a", bad)
        self.assertIsNone(store.get_object("n"))
        self.assertFalse(store.has_edge("a", "r", "a"))

    def test_property_text(self):
        # A value may hold "=" and may be empty.
        self.assertEqual(run_commands(script("UPSERT a k=x=y e=")), "")
        for bad in ("UPSERT a novalue", "UPSERT a =v", "UPSERT a =v=w"):
            with self.assertRaises(ValueError):
                run_commands(script(bad))

    def test_bad_scripts(self):
        bad = ["", "x", "-1", "+1\nUPSERT a", "\u0661\nUPSERT a",
               "2\nUPSERT a", "1\nUPSERT a\nUPSERT b", "1\n\nUPSERT a",
               script("DROP a"), script("upsert a"), script("UPSERT"),
               script("CONNECT a r"), script("DISCONNECT a r"),
               script("DISCONNECT a r b c"), script("OUTGOING a"),
               script("HASEDGE a r b c"), script("REVERSE r")]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_commands(text)

    def test_empty_and_trailing_lines(self):
        self.assertEqual(run_commands("0"), "")
        self.assertEqual(run_commands("1\r\nOUTGOING a r\r\n\n"), "NONE")


class RandomizedTests(unittest.TestCase):
    """Compare with a plain list of records that is scanned on every call."""

    def test_against_scan(self):
        rng = random.Random(77)
        ids = ["a", "b", "c", "n10", "n2"]
        relations = ["r", "s", "t"]
        for _ in range(400):
            store = GraphStore()
            objects = []
            edges = []  # [source, relation, target, properties]
            pairs = []  # (name, name)

            def partner(name):
                for left, right in pairs:
                    if name == left:
                        return right
                    if name == right:
                        return left
                return None

            def find(source, relation, target):
                for edge in edges:
                    if edge[:3] == [source, relation, target]:
                        return edge
                return None

            def drop(source, relation, target):
                edges[:] = [e for e in edges
                            if e[:3] != [source, relation, target]]

            for _ in range(60):
                kind = rng.choice(["up", "con", "con", "con", "dis", "rev"])
                a, b = rng.choice(ids), rng.choice(ids)
                r = rng.choice(relations)
                props = {rng.choice("xyz"): rng.randrange(5)}
                if kind == "up":
                    store.upsert(a, props)
                    objects.append(a)
                elif kind == "con":
                    store.connect(a, r, b, props)
                    if a in objects and b in objects:
                        edge = find(a, r, b)
                        if edge is None:
                            edge = [a, r, b, {}]
                            edges.append(edge)
                        edge[3].update(props)
                        other = partner(r)
                        if other is not None:
                            merged = dict(edge[3])
                            drop(b, other, a)
                            edges.append([b, other, a, merged])
                elif kind == "dis":
                    store.disconnect(a, r, b)
                    other = partner(r)
                    drop(a, r, b)
                    if other is not None:
                        drop(b, other, a)
                else:
                    other = rng.choice(relations)
                    store.register_reverse(r, other)
                    pairs[:] = [p for p in pairs
                                if r not in p and other not in p]
                    pairs.append((r, other))

                s, q, t = rng.choice(ids), rng.choice(relations), rng.choice(ids)
                expected = sorted(e[2] for e in edges if e[:2] == [s, q])
                self.assertEqual(store.outgoing(s, q), expected)
                found = find(s, q, t)
                self.assertEqual(store.has_edge(s, q, t), found is not None)
                self.assertEqual(store.get_edge(s, q, t),
                                 None if found is None else found[3])
            for source, relation, target, props in edges:
                self.assertEqual(store.get_edge(source, relation, target), props)


if __name__ == "__main__":
    unittest.main()
