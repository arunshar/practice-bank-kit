import hashlib
import inspect
import random
import subprocess
import sys
import unittest

from solution import DEFAULT_RING_SIZE, HashRing, stable_position

# Fixed positions on a ring of 100, used by the hand examples.
POSITIONS = {
    "A": 10, "B": 40, "C": 75, "D": 60,
    "k5": 5, "k10": 10, "k11": 11, "k40": 40, "k41": 41, "k50": 50,
    "k60": 60, "k61": 61, "k75": 75, "k76": 76, "k99": 99, "k0": 0,
}


def table_ring(nodes=(), table=None, size=100, points=1):
    table = POSITIONS if table is None else table
    return HashRing(
        nodes, ring_size=size, hash_fn=lambda t: table[t], points_per_node=points
    )


def brute_order(points, position, size):
    """Distinct nodes met on a clockwise walk, one position at a time.

    points maps a node name to its set of positions.
    """
    order = []
    for step in range(size):
        here = (position + step) % size
        for name in sorted(points):
            if here in points[name] and name not in order:
                order.append(name)
    return order


class ExampleTests(unittest.TestCase):
    def test_lookup(self):
        ring = table_ring(["A", "B", "C"])
        expected = {
            "k0": "A", "k5": "A", "k10": "A", "k11": "B", "k40": "B",
            "k41": "C", "k75": "C", "k76": "A", "k99": "A",
        }
        for key, node in expected.items():
            with self.subTest(key=key):
                self.assertEqual(ring.get_node(key), node)

    def test_add_then_remove(self):
        ring = table_ring(["A", "B", "C"])
        ring.add_node("D")
        self.assertEqual(
            [ring.get_node(k) for k in ("k40", "k41", "k50", "k60", "k61")],
            ["B", "D", "D", "D", "C"],
        )
        ring.remove_node("B")
        self.assertEqual(
            [ring.get_node(k) for k in ("k10", "k11", "k40", "k41")],
            ["A", "D", "D", "D"],
        )
        self.assertEqual(ring.nodes(), ["A", "C", "D"])

    def test_empty_and_single(self):
        ring = table_ring()
        self.assertIsNone(ring.get_node("k5"))
        self.assertIsNone(ring.owner_at(0))
        self.assertEqual(ring.nodes(), [])
        ring.add_node("B")
        for position in range(100):
            self.assertEqual(ring.owner_at(position), "B")
        ring.remove_node("B")
        self.assertIsNone(ring.get_node("k5"))

    def test_shared_position(self):
        table = {"x": 7, "y": 7, "z": 50, "key": 3}
        for order in (["x", "y", "z"], ["z", "y", "x"], ["y", "x", "z"]):
            with self.subTest(order=order):
                ring = table_ring(order, table)
                self.assertEqual(ring.get_node("key"), "x")
                self.assertEqual(ring.owned_positions(), {"x": 57, "y": 0, "z": 43})
                ring.remove_node("x")
                self.assertEqual(ring.get_node("key"), "y")
                self.assertEqual(ring.owned_positions(), {"y": 57, "z": 43})

    def test_variant_examples(self):
        ring = table_ring(["A", "B", "C"])
        self.assertEqual(ring.get_nodes("k50", 2), ["C", "A"])
        self.assertEqual(ring.get_nodes("k50", 9), ["C", "A", "B"])
        self.assertEqual(ring.owned_positions(), {"A": 35, "B": 30, "C": 35})
        self.assertEqual(ring.moves_if_added("D"), [(41, 60, "C")])
        self.assertEqual(ring.nodes(), ["A", "B", "C"])


class PointsAndWeightTests(unittest.TestCase):
    TABLE = {"a": 10, "a#1": 60, "a#2": 80, "a#3": 90, "b": 30, "b#1": 70}

    def test_several_points(self):
        ring = table_ring(["a", "b"], self.TABLE, points=2)
        got = [ring.owner_at(p) for p in (10, 11, 30, 31, 60, 61, 70, 71)]
        self.assertEqual(got, ["a", "b", "b", "a", "a", "b", "b", "a"])
        ring.remove_node("a")
        self.assertEqual(ring.owned_positions(), {"b": 100})

    def test_weight_multiplies_points(self):
        ring = table_ring((), self.TABLE, points=2)
        ring.add_node("b")
        ring.add_node("a", weight=2)
        # a has 10, 60, 80, 90 and b has 30, 70.
        self.assertEqual(ring.owned_positions(), {"a": 70, "b": 30})

    def test_same_node_meets_itself(self):
        ring = table_ring(["a"], {"a": 5, "a#1": 5, "k": 1}, points=2)
        self.assertEqual(ring.owned_positions(), {"a": 100})
        self.assertEqual(ring.get_nodes("k", 3), ["a"])
        ring.remove_node("a")
        self.assertIsNone(ring.get_node("k"))

    def test_arc_across_zero(self):
        table = {"m": 50, "n": 5}
        ring = table_ring(["m"], table)
        self.assertEqual(ring.moves_if_added("n"), [(51, 5, "m")])

    def test_new_node_wins_or_loses_a_tie(self):
        table = {"m": 50, "a": 50, "z": 50}
        ring = table_ring(["m"], table)
        self.assertEqual(ring.moves_if_added("z"), [])
        # The whole circle moves: 51 .. 99 and then 0 .. 50.
        self.assertEqual(ring.moves_if_added("a"), [(51, 50, "m")])

    def test_ring_with_one_position(self):
        ring = HashRing(["b", "a"], ring_size=1)
        self.assertEqual(ring.get_node("anything"), "a")
        self.assertEqual(ring.get_nodes("anything", 2), ["a", "b"])
        self.assertEqual(ring.owned_positions(), {"a": 1, "b": 0})

    def test_empty_ring(self):
        ring = table_ring()
        self.assertEqual(ring.get_nodes("k5", 2), [])
        self.assertEqual(ring.owned_positions(), {})
        self.assertEqual(ring.moves_if_added("A"), [])


class ValidationTests(unittest.TestCase):
    def test_node_names(self):
        ring = table_ring(["A"])
        for bad in ("", "A", "x#1", "#", None, 3):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ring.add_node(bad)
                with self.assertRaises(ValueError):
                    ring.moves_if_added(bad)
        with self.assertRaises(ValueError):
            table_ring(["A", "A"])
        with self.assertRaises(ValueError):
            ring.remove_node("B")
        self.assertEqual(ring.nodes(), ["A"])

    def test_numbers(self):
        for bad in (0, -1, 1.5, True, "2", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    HashRing(ring_size=bad)
                with self.assertRaises(ValueError):
                    HashRing(points_per_node=bad)
                with self.assertRaises(ValueError):
                    HashRing().add_node("a", weight=bad)
                with self.assertRaises(ValueError):
                    HashRing(["a"]).get_nodes("k", bad)
                with self.assertRaises(ValueError):
                    stable_position("a", bad)

    def test_positions(self):
        for ring in (table_ring(), table_ring(["A"])):
            for bad in (-1, 100, 2.0, True, None):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    ring.owner_at(bad)

    def test_hash_result_out_of_range(self):
        for bad in (-1, 100):
            ring = table_ring(["A"], {"A": 10, "k": bad, "N": bad})
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ring.get_node("k")
                with self.assertRaises(ValueError):
                    ring.add_node("N")

    def test_key_type(self):
        for bad in (None, 5, b"k"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                HashRing(["a"]).get_node(bad)
        self.assertEqual(HashRing(["a"]).get_node(""), "a")

    def test_failed_add_changes_nothing(self):
        # The second point of N is invalid, so the first must not stay behind.
        table = {"A": 10, "A#1": 20, "N": 50, "N#1": 100}
        ring = table_ring(["A"], table, points=2)
        with self.assertRaises(ValueError):
            ring.add_node("N")
        self.assertEqual(ring.nodes(), ["A"])
        self.assertEqual(ring.owned_positions(), {"A": 100})


class DefaultHashTests(unittest.TestCase):
    def test_range(self):
        for size in (1, 2, 97, DEFAULT_RING_SIZE):
            for i in range(200):
                self.assertIn(stable_position(f"k{i}", size), range(size))

    def test_same_value_in_another_process(self):
        # Load the file under test by path, so the folder layout does not matter.
        code = (
            "import importlib.util as u, sys\n"
            "spec = u.spec_from_file_location('under_test', sys.argv[1])\n"
            "module = u.module_from_spec(spec)\n"
            "spec.loader.exec_module(module)\n"
            "print(module.stable_position('caf\\u00e9'))"
        )
        path = inspect.getsourcefile(stable_position)
        for seed in ("1", "2"):
            out = subprocess.run(
                [sys.executable, "-B", "-c", code, path], check=True,
                capture_output=True, text=True, env={"PYTHONHASHSEED": seed},
            )
            self.assertEqual(int(out.stdout), stable_position("caf\u00e9"))

    def test_only_the_changed_node_gains_or_loses_keys(self):
        keys = [f"key-{i}" for i in range(3000)]
        ring = HashRing([f"n{i}" for i in range(9)], points_per_node=100)
        before = {k: ring.get_node(k) for k in keys}
        ring.add_node("extra")
        after = {k: ring.get_node(k) for k in keys}
        moved = [k for k in keys if before[k] != after[k]]
        self.assertTrue(moved)
        self.assertEqual({after[k] for k in moved}, {"extra"})
        # The fair share is one tenth. The bound is loose on purpose.
        self.assertLess(len(moved), len(keys) // 4)
        ring.remove_node("extra")
        self.assertEqual({k: ring.get_node(k) for k in keys}, before)


class AdversarialTests(unittest.TestCase):
    def test_default_hash_follows_its_written_rule(self):
        # Another program must be able to compute the same position.
        for text in ("", "node-1", "caf\u00e9", "\u0661", "1"):
            for size in (1, 2, 97, DEFAULT_RING_SIZE):
                with self.subTest(text=text, size=size):
                    whole = int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16)
                    self.assertEqual(stable_position(text, size), whole % size)

    def test_callable_that_is_falsy_is_still_used(self):
        class Table(dict):
            def __call__(self, text):
                return 5

        ring = HashRing(["a"], ring_size=10, hash_fn=Table())
        self.assertEqual(ring.moves_if_added("Z"), [(6, 5, "a")])

    def test_lookalike_digits_are_different_names(self):
        ring = table_ring(["1", "\u0661"], {"1": 10, "\u0661": 20})
        self.assertEqual([ring.owner_at(p) for p in (10, 11, 20, 21)], ["1", "\u0661", "\u0661", "1"])

    def test_nodes_on_the_first_and_last_position(self):
        ring = table_ring(["first", "last"], {"first": 0, "last": 99})
        self.assertEqual([ring.owner_at(p) for p in (0, 1, 98, 99)], ["first", "last", "last", "last"])
        self.assertEqual(ring.owned_positions(), {"first": 1, "last": 99})


class RandomizedTests(unittest.TestCase):
    def test_against_walk(self):
        rng = random.Random(16)
        for _ in range(250):
            size = rng.randint(1, 24)
            points = rng.randint(1, 3)
            names = ["a", "b", "c", "d", "e"]
            table = {f"key{p}": p for p in range(size)}
            for name in names:
                table[name] = rng.randrange(size)
                for i in range(1, points * 2):
                    table[f"{name}#{i}"] = rng.randrange(size)
            ring = table_ring((), table, size, points)
            model = {}
            for _ in range(8):
                name = rng.choice(names)
                if name in model:
                    ring.remove_node(name)
                    del model[name]
                else:
                    weight = rng.randint(1, 2)
                    labels = [name] + [f"{name}#{i}" for i in range(1, points * weight)]
                    old = [brute_order(model, p, size) for p in range(size)]
                    arcs = ring.moves_if_added(name, weight)
                    ring.add_node(name, weight)
                    model[name] = {table[label] for label in labels}
                    self.check_arcs(arcs, old, model, name, size)
                self.assertEqual(ring.nodes(), sorted(model))
                owned = {n: 0 for n in model}
                for p in range(size):
                    order = brute_order(model, p, size)
                    self.assertEqual(ring.owner_at(p), order[0] if order else None)
                    self.assertEqual(ring.get_node(f"key{p}"), ring.owner_at(p))
                    for count in (1, 2, 6):
                        self.assertEqual(ring.get_nodes(f"key{p}", count), order[:count])
                    if order:
                        owned[order[0]] += 1
                self.assertEqual(ring.owned_positions(), owned)

    def check_arcs(self, arcs, old, model, name, size):
        got = {}
        for first, last, old_owner in arcs:
            for step in range((last - first) % size + 1):
                p = (first + step) % size
                self.assertNotIn(p, got)
                got[p] = old_owner
        expected = {
            p: old[p][0]
            for p in range(size)
            if old[p] and brute_order(model, p, size)[0] == name
        }
        self.assertEqual(got, expected)
        self.assertEqual([a[1] for a in arcs], sorted(a[1] for a in arcs))


if __name__ == "__main__":
    unittest.main()
