"""Tests for p098. Run with: practicebank test p098 --target solution"""

import random
import unittest

from solution import DeletableSnapshotMap, ReleasingSnapshotMap, SnapshotMap


def run_calls(names, args, factory=SnapshotMap):
    """Replay a call list in the source format and return the outputs."""
    methods = {"put": "put", "get": "get", "snapshot": "snapshot",
               "getSnapshot": "get_snapshot"}
    store, out = None, []
    for name, arg in zip(names, args):
        if name == "SnapshotMap":
            store = factory()
            out.append(None)
        else:
            out.append(getattr(store, methods[name])(*arg))
    return out


class CopyingModel:
    """Brute force: every snapshot is a full copy of the live dictionary."""

    def __init__(self):
        self.live, self.copies = {}, []

    def put(self, key, value):
        self.live[key] = value

    def delete(self, key):
        return self.live.pop(key, None) is not None

    def get(self, key):
        return self.live.get(key, "")

    def snapshot(self):
        self.copies.append(dict(self.live))
        return len(self.copies) - 1

    def get_snapshot(self, snap_id, key):
        return self.copies[snap_id].get(key, "")


class SourceExamples(unittest.TestCase):
    def test_example_1(self):
        names = ["SnapshotMap", "put", "put", "snapshot", "put", "get",
                 "getSnapshot", "get", "getSnapshot"]
        args = [[], ["a", "a-foo"], ["b", "b-foo"], [], ["a", "a-foo-prime"],
                ["a"], [0, "a"], ["b"], [0, "b"]]
        self.assertEqual(run_calls(names, args),
                         [None, None, None, 0, None, "a-foo-prime", "a-foo",
                          "b-foo", "b-foo"])

    def test_example_2(self):
        names = ["SnapshotMap", "put", "snapshot", "put", "snapshot",
                 "getSnapshot", "getSnapshot", "get"]
        args = [[], ["k", "v0"], [], ["k", "v1"], [], [0, "k"], [1, "k"], ["k"]]
        self.assertEqual(run_calls(names, args),
                         [None, None, 0, None, 1, "v0", "v1", "v1"])

    def test_example_3(self):
        names = ["SnapshotMap", "snapshot", "getSnapshot", "get"]
        args = [[], [], [0, "missing"], ["missing"]]
        self.assertEqual(run_calls(names, args), [None, 0, "", ""])


class EdgeCases(unittest.TestCase):
    def test_key_first_set_after_a_snapshot(self):
        store = SnapshotMap()
        store.snapshot()
        store.put("late", "x")
        self.assertEqual(store.get_snapshot(0, "late"), "")
        self.assertEqual(store.snapshot(), 1)
        self.assertEqual(store.get_snapshot(1, "late"), "x")

    def test_overwrites_between_snapshots(self):
        store = SnapshotMap()
        store.put("k", "one")
        store.put("k", "two")
        store.snapshot()
        store.put("k", "three")
        store.put("k", "four")
        self.assertEqual(store.get_snapshot(0, "k"), "two")
        self.assertEqual(store.get("k"), "four")

    def test_value_carries_over_quiet_snapshots(self):
        store = SnapshotMap()
        store.put("k", "v")
        self.assertEqual([store.snapshot() for _ in range(5)], [0, 1, 2, 3, 4])
        store.put("k", "w")
        for snap_id in range(5):
            self.assertEqual(store.get_snapshot(snap_id, "k"), "v")

    def test_maps_do_not_share_state(self):
        first, second = SnapshotMap(), SnapshotMap()
        first.put("k", "v")
        first.snapshot()
        self.assertEqual(second.get("k"), "")
        self.assertEqual(second.snapshot(), 0)

    def test_bad_snapshot_ids(self):
        store = SnapshotMap()
        with self.assertRaises(ValueError):
            store.get_snapshot(0, "k")
        store.put("k", "v")
        store.snapshot()
        store.put("k", "w")
        for bad in (-1, 1, 2, 0.0, False, "0", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                store.get_snapshot(bad, "k")

    def test_length_limits(self):
        store = SnapshotMap()
        store.put("k" * 100, "v" * 100)
        self.assertEqual(store.get("k" * 100), "v" * 100)
        for key, value in (("", "v"), ("k", ""), ("k" * 101, "v"),
                           ("k", "v" * 101)):
            with self.subTest(key=len(key), value=len(value)):
                with self.assertRaises(ValueError):
                    store.put(key, value)

    def test_characters(self):
        store = SnapshotMap()
        store.put("az-09", "-")
        self.assertEqual(store.get("az-09"), "-")
        # The fourth entry holds an Arabic-Indic digit, which is not ASCII.
        for bad in ("A", "a b", "a_b", "\u0663", "\u00e9", None, 7):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    store.put(bad, "v")
                with self.assertRaises(ValueError):
                    store.put("k", bad)
                with self.assertRaises(ValueError):
                    store.get(bad)
        self.assertEqual(store.get("k"), "")

    def test_bad_key_in_snapshot_read(self):
        store = SnapshotMap()
        store.snapshot()
        with self.assertRaises(ValueError):
            store.get_snapshot(0, "")

    def test_many_versions_of_one_key(self):
        store = SnapshotMap()
        for i in range(20000):
            store.put("k", str(i))
            store.snapshot()
        for i in range(0, 20000, 7):
            self.assertEqual(store.get_snapshot(i, "k"), str(i))


class DeleteVariant(unittest.TestCase):
    def test_delete_keeps_old_snapshots(self):
        store = DeletableSnapshotMap()
        self.assertFalse(store.delete("k"))
        store.put("k", "v")
        store.snapshot()
        self.assertTrue(store.delete("k"))
        self.assertFalse(store.delete("k"))
        store.snapshot()
        self.assertEqual(store.get("k"), "")
        self.assertEqual(store.get_snapshot(0, "k"), "v")
        self.assertEqual(store.get_snapshot(1, "k"), "")

    def test_put_and_delete_between_snapshots(self):
        store = DeletableSnapshotMap()
        store.snapshot()
        store.put("k", "v")
        store.delete("k")
        store.snapshot()
        self.assertEqual(store.get_snapshot(1, "k"), "")

    def test_bad_key(self):
        with self.assertRaises(ValueError):
            DeletableSnapshotMap().delete("")


class ReleaseVariant(unittest.TestCase):
    def build(self):
        store = ReleasingSnapshotMap()
        for value in ("a", "b", "c"):  # snapshots 0, 1 and 2
            store.put("k", value)
            store.snapshot()
        store.put("k", "d")
        return store

    def test_release_drops_only_hidden_versions(self):
        store = self.build()
        self.assertEqual(store.version_count(), 4)
        self.assertEqual(store.release_before(2), 2)
        self.assertEqual(store.version_count(), 2)
        self.assertEqual(store.get_snapshot(2, "k"), "c")
        self.assertEqual(store.get("k"), "d")
        for released in (0, 1):
            with self.assertRaises(ValueError):
                store.get_snapshot(released, "k")

    def test_release_all_keeps_the_live_value(self):
        store = self.build()
        self.assertEqual(store.release_before(3), 3)
        self.assertEqual(store.get("k"), "d")
        self.assertEqual(store.snapshot(), 3)
        self.assertEqual(store.get_snapshot(3, "k"), "d")

    def test_lower_floor_changes_nothing(self):
        store = self.build()
        store.release_before(2)
        self.assertEqual(store.release_before(1), 0)
        self.assertEqual(store.release_before(2), 0)
        with self.assertRaises(ValueError):
            store.get_snapshot(1, "k")

    def test_old_value_that_is_still_visible_stays(self):
        store = ReleasingSnapshotMap()
        store.put("quiet", "q")
        store.snapshot()
        store.snapshot()
        self.assertEqual(store.release_before(1), 0)
        self.assertEqual(store.get_snapshot(1, "quiet"), "q")

    def test_bad_floor(self):
        store = self.build()
        for bad in (-1, 4, 1.0, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                store.release_before(bad)
        self.assertEqual(store.version_count(), 4)


class Randomized(unittest.TestCase):
    KEYS = ["a", "b", "c-1", "d"]

    def check_all(self, store, model, floor=0):
        for key in self.KEYS:
            self.assertEqual(store.get(key), model.get(key))
            for snap_id in range(floor, len(model.copies)):
                self.assertEqual(store.get_snapshot(snap_id, key),
                                 model.get_snapshot(snap_id, key))

    def test_base_and_delete_against_copies(self):
        rng = random.Random(98)
        for _ in range(150):
            store, model = DeletableSnapshotMap(), CopyingModel()
            for _ in range(60):
                op = rng.choice(["put", "put", "delete", "snapshot", "check"])
                key = rng.choice(self.KEYS)
                if op == "put":
                    value = str(rng.randrange(50))
                    store.put(key, value)
                    model.put(key, value)
                elif op == "delete":
                    self.assertEqual(store.delete(key), model.delete(key))
                elif op == "snapshot":
                    self.assertEqual(store.snapshot(), model.snapshot())
                else:
                    self.check_all(store, model)
            self.check_all(store, model)

    def test_release_against_copies(self):
        rng = random.Random(980)
        for _ in range(150):
            store, model = ReleasingSnapshotMap(), CopyingModel()
            written = {}  # key -> snapshot counts at which it was written
            floor = 0
            for _ in range(60):
                op = rng.choice(["put", "put", "snapshot", "release"])
                if op == "put":
                    key, value = rng.choice(self.KEYS), str(rng.randrange(50))
                    store.put(key, value)
                    model.put(key, value)
                    written.setdefault(key, set()).add(len(model.copies))
                elif op == "snapshot":
                    self.assertEqual(store.snapshot(), model.snapshot())
                else:
                    target = rng.randint(0, len(model.copies))
                    dropped = 0
                    if target > floor:
                        floor = target
                        for times in written.values():
                            old = sorted(t for t in times if t <= floor)[:-1]
                            times.difference_update(old)
                            dropped += len(old)
                    self.assertEqual(store.release_before(target), dropped)
                self.assertEqual(store.version_count(),
                                 sum(map(len, written.values())))
            self.check_all(store, model, floor)


class Adversarial(unittest.TestCase):
    def test_same_value_written_again_after_a_snapshot(self):
        store = SnapshotMap()
        store.put("k", "v")
        store.snapshot()
        store.put("k", "v")
        store.snapshot()
        store.put("k", "w")
        self.assertEqual([store.get_snapshot(i, "k") for i in (0, 1)], ["v", "v"])
        with self.assertRaises(ValueError):
            store.get_snapshot(2, "k")

    def test_write_after_releasing_everything(self):
        store = ReleasingSnapshotMap()
        store.put("k", "a")
        store.snapshot()
        self.assertEqual(store.release_before(1), 0)
        store.put("k", "b")
        self.assertEqual(store.release_before(1), 0)
        store.snapshot()
        store.put("k", "c")
        self.assertEqual(store.get_snapshot(1, "k"), "b")


if __name__ == "__main__":
    unittest.main()
