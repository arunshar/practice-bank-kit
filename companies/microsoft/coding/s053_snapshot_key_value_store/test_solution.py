import random
import unittest

from solution import MAIN_BRANCH, LinearSnapshotStore, SnapshotStore


class CopyModel:
    """Brute force: every snapshot and branch is a full dictionary copy."""

    def __init__(self):
        self.branches = [{}]
        self.snapshots = {}
        self.count = 0

    def snapshot(self, branch):
        return self.keep(self.branches[branch])

    def keep(self, state):
        self.snapshots[self.count] = dict(state)
        self.count += 1
        return self.count - 1

    def branch_from(self, snap):
        self.branches.append(dict(self.snapshots[snap]))
        return len(self.branches) - 1

    def write_from(self, snap, changes):
        state = dict(self.snapshots[snap])
        for key, value in changes.items():
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        return self.keep(state)

    def diff(self, a, b):
        old, new = self.snapshots[a], self.snapshots[b]
        return {
            k: (old.get(k), new.get(k))
            for k in set(old) | set(new)
            if old.get(k) != new.get(k)
        }


class TestExamples(unittest.TestCase):
    def test_example_1(self):
        for make in (SnapshotStore, LinearSnapshotStore):
            with self.subTest(make.__name__):
                s = make()
                self.assertIsNone(s.put("color", "red"))
                self.assertEqual(s.snapshot(), 0)
                s.put("color", "blue")
                s.put("size", "L")
                self.assertEqual(s.get_at("color", 0), "red")
                self.assertIsNone(s.get_at("size", 0))
                self.assertEqual(s.get("color"), "blue")
                self.assertEqual(s.snapshot(), 1)
                self.assertIs(s.delete("color"), True)
                self.assertIsNone(s.get("color"))
                self.assertEqual(s.get_at("color", 1), "blue")

    def test_example_2(self):
        s = SnapshotStore()
        s.put("x", "1")
        self.assertEqual(s.snapshot(), 0)
        s.put("x", "2")
        self.assertEqual(s.snapshot(), 1)
        self.assertEqual(s.branch_from(0), 1)
        self.assertEqual(s.get("x", 1), "1")
        s.put("x", "9", 1)
        s.put("y", "new", 1)
        self.assertEqual(s.snapshot(1), 2)
        self.assertEqual([s.get_at("x", i) for i in range(3)], ["1", "2", "9"])
        self.assertEqual(s.get("x"), "2")
        self.assertIsNone(s.get("y"))


class TestSnapshotStore(unittest.TestCase):
    def test_empty_store_and_equal_snapshots(self):
        s = SnapshotStore()
        self.assertIsNone(s.get("a"))
        self.assertEqual([s.snapshot(), s.snapshot()], [0, 1])
        self.assertEqual(s.items_at(0), {})
        self.assertEqual(s.diff(0, 1), {})
        s.put("a", "1")
        self.assertIsNone(s.get_at("a", 1))
        self.assertEqual(s.get("a", MAIN_BRANCH), "1")

    def test_empty_string_is_a_value(self):
        s = SnapshotStore()
        s.put("a", "")
        s.snapshot()
        self.assertEqual(s.get("a"), "")
        self.assertEqual(s.items_at(0), {"a": ""})
        self.assertIs(s.delete("a"), True)
        s.snapshot()
        self.assertEqual(s.diff(0, 1), {"a": ("", None)})

    def test_delete_absent_key(self):
        s = SnapshotStore()
        self.assertIs(s.delete("a"), False)
        s.put("a", "1")
        self.assertIs(s.delete("a"), True)
        self.assertIs(s.delete("a"), False)
        s.put("a", "2")
        self.assertEqual(s.get("a"), "2")

    def test_two_branches_from_one_snapshot(self):
        s = SnapshotStore()
        s.put("a", "0")
        s.put("b", "0")
        base = s.snapshot()
        left, right = s.branch_from(base), s.branch_from(base)
        self.assertEqual((left, right), (1, 2))
        s.put("a", "left", left)
        s.delete("b", right)
        self.assertEqual([s.get("a", b) for b in (0, left, right)], ["0", "left", "0"])
        self.assertEqual([s.get("b", b) for b in (0, left, right)], ["0", "0", None])
        self.assertEqual(s.items_at(base), {"a": "0", "b": "0"})

    def test_write_from(self):
        s = SnapshotStore()
        s.put("a", "1")
        s.put("b", "1")
        s.snapshot()
        self.assertEqual(s.write_from(0, {"a": "2", "b": None, "c": "3"}), 1)
        self.assertEqual(s.write_from(0, {}), 2)
        self.assertEqual(s.write_from(0, {"ghost": None}), 3)
        self.assertEqual(s.items_at(1), {"a": "2", "c": "3"})
        for same in (0, 2, 3):
            self.assertEqual(s.items_at(same), {"a": "1", "b": "1"})
        self.assertEqual((s.get("a"), s.get("c")), ("1", None))

    def test_write_from_is_all_or_nothing(self):
        s = SnapshotStore()
        s.snapshot()
        for bad in ({"a": "1", "b": 5}, {"a": "1", "": "2"}):
            with self.assertRaises(ValueError):
                s.write_from(0, bad)
        self.assertEqual(s.snapshot(), 1)
        self.assertEqual(s.items_at(1), {})

    def test_diff(self):
        s = SnapshotStore()
        for key in "abcd":
            s.put(key, "1")
        s.snapshot()
        s.put("a", "1")  # equal value, so no difference
        s.put("b", "2")
        s.delete("c")
        s.put("e", "5")
        s.snapshot()
        self.assertEqual(
            s.diff(0, 1), {"b": ("1", "2"), "c": ("1", None), "e": (None, "5")}
        )
        self.assertEqual(
            s.diff(1, 0), {"b": ("2", "1"), "c": (None, "1"), "e": ("5", None)}
        )
        self.assertEqual(s.diff(1, 1), {})

    def test_release(self):
        s = SnapshotStore()
        s.put("a", "1")
        s.snapshot()
        branch = s.branch_from(0)
        s.put("b", "2")
        s.snapshot()
        s.release_snapshot(0)
        for call in (
            lambda: s.get_at("a", 0),
            lambda: s.items_at(0),
            lambda: s.diff(0, 1),
            lambda: s.diff(1, 0),
            lambda: s.branch_from(0),
            lambda: s.write_from(0, {}),
            lambda: s.release_snapshot(0),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(s.get("a", branch), "1")
        self.assertEqual(s.items_at(1), {"a": "1", "b": "2"})
        s.release_snapshot(1)
        self.assertEqual(s.snapshot(), 2)

    def test_bad_ids(self):
        s = SnapshotStore()
        s.put("a", "1")
        s.snapshot()
        s.snapshot()
        for bad in (-1, 2, True, False, 0.0, "0", None):
            with self.subTest(bad=bad):
                for call in (s.branch_from, s.items_at, s.release_snapshot):
                    with self.assertRaises(ValueError):
                        call(bad)
                with self.assertRaises(ValueError):
                    s.get_at("a", bad)
                with self.assertRaises(ValueError):
                    s.write_from(bad, {})
        s.branch_from(0)
        for bad in (-1, 2, True, False, 0.0, "0", None):
            with self.subTest(branch=bad):
                with self.assertRaises(ValueError):
                    s.get("a", bad)
                with self.assertRaises(ValueError):
                    s.put("a", "x", bad)
                with self.assertRaises(ValueError):
                    s.delete("a", bad)
                with self.assertRaises(ValueError):
                    s.snapshot(bad)

    def test_bad_keys_and_values(self):
        for make in (SnapshotStore, LinearSnapshotStore):
            s = make()
            s.snapshot()
            for bad in ("", None, 3, b"a"):
                with self.subTest(make=make.__name__, bad=bad):
                    for call in (s.get, s.delete):
                        with self.assertRaises(ValueError):
                            call(bad)
                    with self.assertRaises(ValueError):
                        s.put(bad, "v")
                    with self.assertRaises(ValueError):
                        s.get_at(bad, 0)
            for bad in (None, 3, b"v", ["v"]):
                with self.assertRaises(ValueError):
                    s.put("a", bad)
            self.assertIsNone(s.get("a"))

    def test_new_key_on_a_branch_stays_invisible_elsewhere(self):
        # The key gets a number that every branch shares, but its value must not be shared.
        s = SnapshotStore()
        empty = s.snapshot()
        left, right = s.branch_from(empty), s.branch_from(empty)
        s.put("late", "L", left)
        self.assertIsNone(s.get("late", right))
        self.assertIs(s.delete("late", right), False)
        self.assertIsNone(s.get_at("late", empty))
        s.put("late", "R", right)
        a, b = s.snapshot(left), s.snapshot(right)
        self.assertEqual(s.diff(a, b), {"late": ("L", "R")})
        self.assertEqual(s.diff(empty, a), {"late": (None, "L")})

    def test_every_position_around_a_power_of_two(self):
        # 65 keys fill six levels of the tree and open a seventh one.
        s = SnapshotStore()
        keys = ["ключ%d" % i for i in range(65)]
        for i, key in enumerate(keys):
            s.put(key, str(i))
        full = s.snapshot()
        for i, key in enumerate(keys):
            gone = s.write_from(full, {key: None})
            self.assertEqual(s.diff(full, gone), {key: (str(i), None)})
            self.assertEqual(len(s.items_at(gone)), 64)
        self.assertEqual(s.items_at(full), {k: str(i) for i, k in enumerate(keys)})

    def test_random_against_full_copies(self):
        rng = random.Random(53)
        for _ in range(60):
            store, model = SnapshotStore(), CopyModel()
            keys = [f"k{i}" for i in range(rng.choice([1, 3, 17]))]
            for step in range(150):
                op = rng.random()
                key = rng.choice(keys)
                branch = rng.randrange(len(model.branches))
                state = model.branches[branch]
                live = sorted(model.snapshots)
                if op < 0.40:
                    store.put(key, str(step % 7), branch)
                    state[key] = str(step % 7)
                elif op < 0.55:
                    present = state.pop(key, None) is not None
                    self.assertIs(store.delete(key, branch), present)
                elif op < 0.70 or not live:
                    self.assertEqual(store.snapshot(branch), model.snapshot(branch))
                elif op < 0.78:
                    snap = rng.choice(live)
                    self.assertEqual(store.branch_from(snap), model.branch_from(snap))
                elif op < 0.86:
                    snap = rng.choice(live)
                    changes = {
                        k: rng.choice([None, "p", "q"])
                        for k in rng.sample(keys, rng.randint(0, len(keys)))
                    }
                    self.assertEqual(
                        store.write_from(snap, changes), model.write_from(snap, changes)
                    )
                elif op < 0.96:
                    a, b = rng.choice(live), rng.choice(live)
                    self.assertEqual(store.diff(a, b), model.diff(a, b))
                else:
                    snap = rng.choice(live)
                    store.release_snapshot(snap)
                    del model.snapshots[snap]
            for snap, state in model.snapshots.items():
                self.assertEqual(store.items_at(snap), state)
                for key in keys:
                    self.assertEqual(store.get_at(key, snap), state.get(key))
            for branch, state in enumerate(model.branches):
                for key in keys:
                    self.assertEqual(store.get(key, branch), state.get(key))

    def test_many_snapshots_of_a_large_store(self):
        s = SnapshotStore()
        n = 5000
        for i in range(n):
            s.put(f"k{i}", "start")
        for i in range(20000):
            s.put(f"k{i % n}", str(i))
            self.assertEqual(s.snapshot(), i)
        self.assertEqual(s.get_at("k7", 6), "start")
        self.assertEqual(s.get_at("k7", 7), "7")
        self.assertEqual(s.get_at("k7", n + 6), "7")
        self.assertEqual(s.get_at("k7", n + 7), str(n + 7))
        self.assertEqual(s.diff(100, 101), {"k101": ("start", "101")})

    def test_long_chain_of_branches(self):
        s = SnapshotStore()
        s.put("first", "here")
        branch = MAIN_BRANCH
        for i in range(20000):
            branch = s.branch_from(s.snapshot(branch))
            s.put("depth", str(i), branch)
        for _ in range(20000):
            self.assertEqual(s.get("first", branch), "here")
        self.assertEqual(s.get("depth", branch), "19999")
        self.assertEqual(s.get("depth", 1), "0")
        self.assertIsNone(s.get("depth"))


class TestLinearSnapshotStore(unittest.TestCase):
    def test_bad_ids(self):
        s = LinearSnapshotStore()
        s.put("a", "1")
        with self.assertRaises(ValueError):
            s.get_at("a", 0)
        s.snapshot()
        for bad in (-1, 1, True, False, 0.0, "0", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.get_at("a", bad)
        self.assertIsNone(s.get_at("other", 0))

    def test_random_against_full_copies(self):
        rng = random.Random(530)
        for _ in range(100):
            s, state, copies = LinearSnapshotStore(), {}, []
            for step in range(120):
                key = rng.choice("abc")
                op = rng.random()
                if op < 0.45:
                    s.put(key, str(step))
                    state[key] = str(step)
                elif op < 0.65:
                    self.assertIs(s.delete(key), state.pop(key, None) is not None)
                else:
                    self.assertEqual(s.snapshot(), len(copies))
                    copies.append(dict(state))
                self.assertEqual(s.get(key), state.get(key))
            for i, copy in enumerate(copies):
                for key in "abc":
                    self.assertEqual(s.get_at(key, i), copy.get(key))


if __name__ == "__main__":
    unittest.main()
