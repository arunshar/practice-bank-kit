import random
import unittest

from solution import (
    RANK_BY_COUNT,
    RANK_BY_TYPES,
    BasicParcelTracker,
    CourierTracker,
    GlobalUndoTracker,
    ParcelTracker,
)

ALL_CLASSES = (BasicParcelTracker, CourierTracker, ParcelTracker, GlobalUndoTracker)


class LevelOneTests(unittest.TestCase):
    def test_source_example_on_every_class(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                t = cls()
                self.assertEqual(t.record_event("A", "B", 5), 5)
                self.assertEqual(t.record_event("A", "B", 6), 11)
                self.assertEqual(t.get_event_count("A", "B"), 11)
                self.assertIsNone(t.get_event_count("A", "C"))
                self.assertIs(t.remove_event("A", "B"), True)
                self.assertIs(t.remove_event("A", "B"), False)

    def test_types_and_parcels_are_independent(self):
        t = BasicParcelTracker()
        t.record_event("A", "scan", 1)
        t.record_event("A", "load", 2)
        t.record_event("B", "scan", 4)
        self.assertEqual(t.get_event_count("A", "scan"), 1)
        self.assertEqual(t.get_event_count("A", "load"), 2)
        self.assertEqual(t.get_event_count("B", "scan"), 4)
        self.assertIsNone(t.get_event_count("Z", "scan"))
        self.assertFalse(t.remove_event("Z", "scan"))

    def test_parcel_is_deleted_only_with_its_last_type(self):
        t = BasicParcelTracker()
        t.record_event("A", "scan", 1)
        t.record_event("A", "load", 2)
        self.assertTrue(t.remove_event("A", "scan"))
        self.assertEqual(t.top_parcels(5), [("A", 2)])
        self.assertTrue(t.remove_event("A", "load"))
        self.assertEqual(t.top_parcels(5), [])
        self.assertEqual(t.record_event("A", "scan", 3), 3)

    def test_lookup_creates_nothing(self):
        t = BasicParcelTracker()
        t.get_event_count("A", "scan")
        t.remove_event("A", "scan")
        self.assertEqual(t.top_parcels(5), [])

    def test_bad_arguments_change_nothing(self):
        t = ParcelTracker()
        for bad in (0, -1, 1.0, "1", True, None):
            with self.assertRaises(ValueError):
                t.record_event("A", "scan", bad)
        for bad in ("", None, 3):
            with self.assertRaises(ValueError):
                t.record_event(bad, "scan", 1)
            with self.assertRaises(ValueError):
                t.record_event("A", bad, 1)
            with self.assertRaises(ValueError):
                t.get_event_count("A", bad)
            with self.assertRaises(ValueError):
                t.remove_event(bad, "scan")
        self.assertEqual(t.top_parcels(5), [])


class LevelTwoTests(unittest.TestCase):
    def setUp(self):
        self.t = BasicParcelTracker()
        for parcel, event, count in (
            ("p2", "scan", 3), ("p1", "scan", 2), ("p1", "load", 1), ("p3", "scan", 9), ("p10", "x", 3),
        ):
            self.t.record_event(parcel, event, count)

    def test_order_ties_and_limits(self):
        full = [("p3", 9), ("p1", 3), ("p10", 3), ("p2", 3)]
        for limit in range(6):
            self.assertEqual(self.t.top_parcels(limit), full[:limit])

    def test_rank_by_types(self):
        self.assertEqual(
            self.t.top_parcels(9, RANK_BY_TYPES), [("p1", 2), ("p10", 1), ("p2", 1), ("p3", 1)]
        )

    def test_removal_updates_the_ranking(self):
        self.t.remove_event("p1", "load")
        self.t.remove_event("p3", "scan")
        self.assertEqual(self.t.top_parcels(9), [("p10", 3), ("p2", 3), ("p1", 2)])

    def test_bad_arguments(self):
        for bad in (-1, 1.5, True, None):
            with self.assertRaises(ValueError):
                self.t.top_parcels(bad)
        with self.assertRaises(ValueError):
            self.t.top_parcels(1, "size")


class LevelThreeTests(unittest.TestCase):
    def test_example(self):
        t = CourierTracker()
        self.assertFalse(t.assign_courier("A", "ann"))
        t.record_event("A", "scan", 5)
        self.assertIsNone(t.record_courier_event("ann", "A", "scan", 2))
        self.assertTrue(t.assign_courier("A", "ann"))
        self.assertFalse(t.assign_courier("A", "ann"))
        self.assertEqual(t.record_courier_event("ann", "A", "scan", 2), 7)
        self.assertEqual(t.get_event_count("A", "scan"), 7)
        self.assertEqual(t.get_courier_event_count("ann", "A", "scan"), 2)
        self.assertTrue(t.assign_courier("A", "bob"))
        self.assertEqual(t.get_courier("A"), "bob")
        self.assertIsNone(t.record_courier_event("ann", "A", "scan", 1))
        self.assertEqual(t.record_courier_event("bob", "A", "scan", 1), 8)
        self.assertEqual(t.get_courier_event_count("ann", "A", "scan"), 2)
        self.assertEqual(t.top_parcels(1), [("A", 8)])

    def test_parcels_of_a_courier(self):
        t = CourierTracker()
        for parcel in ("b", "a", "c"):
            t.record_event(parcel, "scan", 1)
            t.assign_courier(parcel, "ann")
        self.assertEqual(t.get_courier_parcels("ann"), ["a", "b", "c"])
        t.assign_courier("b", "bob")
        self.assertEqual(t.get_courier_parcels("ann"), ["a", "c"])
        self.assertEqual(t.get_courier_parcels("bob"), ["b"])
        self.assertEqual(t.get_courier_parcels("eve"), [])
        self.assertIsNone(t.get_courier("zzz"))

    def test_rejected_courier_event_creates_nothing(self):
        t = CourierTracker()
        self.assertIsNone(t.record_courier_event("ann", "A", "scan", 1))
        self.assertIsNone(t.get_event_count("A", "scan"))
        t.record_event("A", "scan", 1)
        self.assertIsNone(t.record_courier_event("ann", "A", "load", 1))
        self.assertIsNone(t.get_event_count("A", "load"))
        self.assertIsNone(t.get_courier_event_count("ann", "A", "load"))

    def test_removal_clears_courier_shares_and_deletion_clears_assignment(self):
        t = CourierTracker()
        t.record_event("A", "load", 1)
        t.assign_courier("A", "ann")
        t.record_courier_event("ann", "A", "scan", 4)
        t.remove_event("A", "scan")
        self.assertIsNone(t.get_courier_event_count("ann", "A", "scan"))
        self.assertEqual(t.get_courier("A"), "ann")
        t.record_event("A", "scan", 1)
        self.assertIsNone(t.get_courier_event_count("ann", "A", "scan"))
        t.remove_event("A", "scan")
        t.remove_event("A", "load")
        self.assertEqual(t.get_courier_parcels("ann"), [])
        t.record_event("A", "load", 1)
        self.assertIsNone(t.get_courier("A"))

    def test_bad_arguments(self):
        t = CourierTracker()
        t.record_event("A", "scan", 1)
        t.assign_courier("A", "ann")
        for bad in ("", None, 7):
            with self.assertRaises(ValueError):
                t.assign_courier("A", bad)
            with self.assertRaises(ValueError):
                t.get_courier(bad)
            with self.assertRaises(ValueError):
                t.get_courier_parcels(bad)
            with self.assertRaises(ValueError):
                t.record_courier_event("ann", "A", bad, 1)
            with self.assertRaises(ValueError):
                t.get_courier_event_count(bad, "A", "scan")
        with self.assertRaises(ValueError):
            t.record_courier_event("ann", "A", "scan", 0)
        self.assertIsNone(t.get_courier_event_count("ann", "A", "scan"))
        self.assertEqual(t.get_event_count("A", "scan"), 1)


def parcels(cls, *ids):
    t = cls()
    for parcel in ids:
        t.record_event(parcel, "scan", 1)
    return t


class LevelFourTests(unittest.TestCase):
    def test_example_undo_steps_back(self):
        t = parcels(ParcelTracker, "A")
        self.assertFalse(t.undo_courier_change("A"))
        t.assign_courier("A", "ann")
        t.assign_courier("A", "bob")
        t.assign_courier("A", "bob")  # rejected, so it leaves nothing to undo
        self.assertTrue(t.undo_courier_change("A"))
        self.assertEqual(t.get_courier("A"), "ann")
        self.assertTrue(t.undo_courier_change("A"))
        self.assertIsNone(t.get_courier("A"))
        self.assertFalse(t.undo_courier_change("A"))
        self.assertFalse(t.undo_courier_change("Z"))

    def test_example_sign_out_after_reassignment(self):
        t = parcels(ParcelTracker, "A", "B")
        t.assign_courier("A", "ann")
        t.assign_courier("B", "ann")
        t.assign_courier("A", "bob")
        self.assertEqual(t.sign_out("ann"), ["B"])
        self.assertIsNone(t.sign_out("ann"))
        self.assertEqual(t.get_courier("A"), "bob")
        self.assertIsNone(t.get_courier("B"))
        self.assertTrue(t.undo_courier_change("A"))
        self.assertIsNone(t.get_courier("A"))  # ann is signed out

    def test_undo_after_the_new_courier_signed_out(self):
        t = parcels(ParcelTracker, "A")
        t.assign_courier("A", "ann")
        t.assign_courier("A", "bob")
        self.assertEqual(t.sign_out("bob"), ["A"])
        self.assertTrue(t.undo_courier_change("A"))
        self.assertEqual(t.get_courier("A"), "ann")

    def test_only_the_present_sign_in_state_counts(self):
        t = parcels(ParcelTracker, "A", "B")
        t.assign_courier("A", "ann")
        t.assign_courier("A", "bob")
        t.sign_out("ann")
        t.assign_courier("B", "ann")  # signs ann in again
        self.assertTrue(t.undo_courier_change("A"))
        self.assertEqual(t.get_courier_parcels("ann"), ["A", "B"])

    def test_undo_is_per_parcel_and_keeps_events_and_sign_in(self):
        t = parcels(ParcelTracker, "A", "B")
        t.assign_courier("A", "ann")
        t.record_courier_event("ann", "A", "scan", 4)
        t.assign_courier("B", "bob")
        t.undo_courier_change("A")
        self.assertEqual(t.get_courier("B"), "bob")
        self.assertEqual(t.get_event_count("A", "scan"), 5)
        self.assertEqual(t.get_courier_event_count("ann", "A", "scan"), 4)
        self.assertIsNone(t.record_courier_event("ann", "A", "scan", 1))
        self.assertEqual(t.sign_out("ann"), [])

    def test_deleted_parcel_loses_its_history(self):
        t = parcels(ParcelTracker, "A")
        t.assign_courier("A", "ann")
        t.assign_courier("A", "bob")
        t.remove_event("A", "scan")
        self.assertFalse(t.undo_courier_change("A"))
        t.record_event("A", "scan", 1)
        self.assertFalse(t.undo_courier_change("A"))
        self.assertEqual(t.sign_out("bob"), [])

    def test_sign_out_unknown_and_bad(self):
        for cls in (ParcelTracker, GlobalUndoTracker):
            t = cls()
            self.assertIsNone(t.sign_out("ann"))
            with self.assertRaises(ValueError):
                t.sign_out("")
        with self.assertRaises(ValueError):
            ParcelTracker().undo_courier_change("")

    def test_many_undos(self):
        t = parcels(ParcelTracker, "A")
        for i in range(5000):
            t.assign_courier("A", f"c{i}")
        for i in range(4998, -1, -1):
            t.undo_courier_change("A")
            self.assertEqual(t.get_courier("A"), f"c{i}")


class GlobalUndoTests(unittest.TestCase):
    def test_example(self):
        t = parcels(GlobalUndoTracker, "A", "B")
        self.assertFalse(t.undo_last_change())
        t.assign_courier("A", "ann")
        t.assign_courier("B", "ann")
        t.assign_courier("A", "bob")
        self.assertEqual(t.sign_out("ann"), ["B"])
        self.assertTrue(t.undo_last_change())
        self.assertEqual(t.get_courier_parcels("ann"), ["B"])
        self.assertTrue(t.undo_last_change())
        self.assertEqual(t.get_courier_parcels("ann"), ["A", "B"])
        self.assertTrue(t.undo_last_change())
        self.assertTrue(t.undo_last_change())
        self.assertFalse(t.undo_last_change())
        self.assertIsNone(t.get_courier("A"))

    def test_deleted_and_recreated_parcel_is_skipped(self):
        t = parcels(GlobalUndoTracker, "A", "B")
        t.assign_courier("B", "ann")
        t.assign_courier("A", "ann")
        t.assign_courier("A", "bob")
        t.remove_event("A", "scan")
        t.record_event("A", "scan", 1)
        self.assertTrue(t.undo_last_change())  # skips both changes of the old A
        self.assertIsNone(t.get_courier("A"))
        self.assertIsNone(t.get_courier("B"))
        self.assertFalse(t.undo_last_change())

    def test_sign_out_with_no_parcels_can_be_undone(self):
        t = parcels(GlobalUndoTracker, "A")
        t.assign_courier("A", "ann")
        t.assign_courier("A", "bob")
        self.assertEqual(t.sign_out("ann"), [])
        self.assertTrue(t.undo_last_change())
        self.assertEqual(t.get_courier("A"), "bob")
        self.assertEqual(t.sign_out("ann"), [])


class AdversarialTests(unittest.TestCase):
    def test_sign_out_clears_nothing_but_the_link(self):
        for cls in (ParcelTracker, GlobalUndoTracker):
            t = parcels(cls, "p10", "p2")
            t.assign_courier("p2", "ann")
            t.assign_courier("p10", "ann")
            t.record_courier_event("ann", "p2", "scan", 4)
            self.assertEqual(t.sign_out("ann"), ["p10", "p2"])  # string order
            self.assertEqual(t.get_courier_parcels("ann"), [])
            self.assertIsNone(t.record_courier_event("ann", "p2", "scan", 1))
            self.assertEqual(t.get_courier_event_count("ann", "p2", "scan"), 4)
            self.assertEqual(t.top_parcels(2), [("p2", 5), ("p10", 1)])
            self.assertTrue(t.assign_courier("p2", "ann"))  # the same courier may come back

    def test_undo_restores_nobody_after_sign_out_and_new_assignment(self):
        t = parcels(ParcelTracker, "A")
        t.assign_courier("A", "ann")
        t.sign_out("ann")
        t.assign_courier("A", "bob")
        self.assertTrue(t.undo_courier_change("A"))  # nobody held A before bob
        self.assertIsNone(t.get_courier("A"))
        self.assertTrue(t.undo_courier_change("A"))  # uses up the assignment of ann
        self.assertIsNone(t.get_courier("A"))
        self.assertFalse(t.undo_courier_change("A"))

    def test_global_undo_of_a_sign_out_skips_a_recreated_parcel(self):
        t = parcels(GlobalUndoTracker, "A", "B")
        t.assign_courier("A", "ann")
        t.assign_courier("B", "ann")
        t.sign_out("ann")
        t.remove_event("A", "scan")
        t.record_event("A", "scan", 1)
        self.assertTrue(t.undo_last_change())
        self.assertIsNone(t.get_courier("A"))
        self.assertEqual(t.get_courier_parcels("ann"), ["B"])

    def test_names_are_exact_and_limits_can_be_huge(self):
        t = BasicParcelTracker()
        for name in ("\u0663", "3", "a", "A", " "):
            t.record_event(name, "x", 10 ** 30)
        self.assertEqual([p for p, _ in t.top_parcels(10 ** 30)], [" ", "3", "A", "a", "\u0663"])
        self.assertIsNone(t.get_event_count("3", "X"))


class Reference:
    """Slow version: flat lists that are scanned again on every call."""

    def __init__(self):
        self.events = []  # (parcel, type, count, courier or None)
        self.changes = []  # (parcel, courier before)
        self.sessions = []  # (courier, "in" or "out")
        self.holder = []  # (parcel, courier or None), the latest entry wins
        self.snapshots = []  # [kind, courier or parcel, {parcel: courier}] for the global undo

    def exists(self, p):
        return any(e[0] == p for e in self.events)

    def names(self):
        return {e[0] for e in self.events}

    def get_courier(self, p):
        return next((c for q, c in reversed(self.holder) if q == p), None)

    def signed_in(self, c):
        return next((s for d, s in reversed(self.sessions) if d == c), "out") == "in"

    def held(self, c):
        return sorted(p for p in self.names() if self.get_courier(p) == c)

    def count(self, p, e):
        found = [x[2] for x in self.events if x[:2] == (p, e)]
        return sum(found) if found else None

    def share(self, c, p, e):
        found = [x[2] for x in self.events if x[:2] == (p, e) and x[3] == c]
        return sum(found) if found else None

    def record(self, p, e, n, courier=None):
        self.events.append((p, e, n, courier))
        return self.count(p, e)

    def courier_record(self, c, p, e, n):
        return self.record(p, e, n, c) if self.get_courier(p) == c else None

    def remove(self, p, e):
        kept = [x for x in self.events if x[:2] != (p, e)]
        if len(kept) == len(self.events):
            return False
        self.events = kept
        if not self.exists(p):
            self.holder = [x for x in self.holder if x[0] != p]
            self.changes = [x for x in self.changes if x[0] != p]
            self.snapshots = [s for s in self.snapshots if s[:2] != ["assign", p]]
            for s in self.snapshots:
                s[2].pop(p, None)
        return True

    def top(self, limit, by_types):
        rows = []
        for p in self.names():
            mine = [x for x in self.events if x[0] == p]
            rows.append((p, len({x[1] for x in mine}) if by_types else sum(x[2] for x in mine)))
        return sorted(rows, key=lambda r: (-r[1], r[0]))[:limit]

    def snapshot(self, kind, name):
        self.snapshots.append([kind, name, {p: self.get_courier(p) for p in self.names()}])

    def assign(self, p, c):
        if not self.exists(p) or self.get_courier(p) == c:
            return False
        self.snapshot("assign", p)
        self.changes.append((p, self.get_courier(p)))
        self.holder.append((p, c))
        self.sessions.append((c, "in"))
        return True

    def sign_out(self, c):
        if not self.signed_in(c):
            return None
        self.snapshot("out", c)
        released = self.held(c)
        self.sessions.append((c, "out"))
        self.holder.extend((p, None) for p in released)
        return released

    def undo_parcel(self, p):
        spots = [i for i, x in enumerate(self.changes) if x[0] == p]
        if not spots:
            return False
        before = self.changes.pop(spots[-1])[1]
        self.holder.append((p, before if before and self.signed_in(before) else None))
        return True

    def undo_global(self):
        if not self.snapshots:
            return False
        kind, name, state = self.snapshots.pop()
        self.holder = list(state.items())
        if kind == "out":
            self.sessions.append((name, "in"))
        return True


class RandomizedTests(unittest.TestCase):
    def run_against_reference(self, cls, seed):
        rng = random.Random(seed)
        fast, slow = cls(), Reference()
        ids, types, people = ("p1", "p2", "p10"), ("x", "y"), ("ann", "bob", "cy")
        for _ in range(70):
            p, e, c, n = rng.choice(ids), rng.choice(types), rng.choice(people), rng.randint(1, 3)
            step = rng.randrange(12)
            if step < 3:
                got, want = fast.record_event(p, e, n), slow.record(p, e, n)
            elif step < 5:
                got, want = fast.remove_event(p, e), slow.remove(p, e)
            elif step < 8:
                got, want = fast.assign_courier(p, c), slow.assign(p, c)
            elif step == 8:
                got, want = fast.record_courier_event(c, p, e, n), slow.courier_record(c, p, e, n)
            elif step == 9:
                got, want = fast.sign_out(c), slow.sign_out(c)
            elif cls is ParcelTracker:
                got, want = fast.undo_courier_change(p), slow.undo_parcel(p)
            else:
                got, want = fast.undo_last_change(), slow.undo_global()
            self.assertEqual(got, want)
            for q in ids:
                self.assertEqual(fast.get_courier(q), slow.get_courier(q))
                for f in types:
                    self.assertEqual(fast.get_event_count(q, f), slow.count(q, f))
                    self.assertEqual(fast.get_courier_event_count(c, q, f), slow.share(c, q, f))
            for d in people:
                self.assertEqual(fast.get_courier_parcels(d), slow.held(d))
            limit = rng.randint(0, 4)
            self.assertEqual(fast.top_parcels(limit, RANK_BY_COUNT), slow.top(limit, False))
            self.assertEqual(fast.top_parcels(limit, RANK_BY_TYPES), slow.top(limit, True))

    def test_parcel_undo(self):
        for seed in range(150):
            self.run_against_reference(ParcelTracker, seed)

    def test_global_undo(self):
        for seed in range(150):
            self.run_against_reference(GlobalUndoTracker, 1000 + seed)


if __name__ == "__main__":
    unittest.main()
