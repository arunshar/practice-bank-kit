"""Tests for k012. They import only from the module `solution`."""
import random
import unittest

from solution import BasicDatabase, HistoryDatabase, SnapshotDatabase, TimedDatabase


class NaiveDatabase:
    """Brute force: keep every event, and rebuild the full state by replay for each question."""

    def __init__(self):
        self.events = []   # (time, kind, payload) in call order

    def write(self, t, key, field, value, ttl=None):
        self.events.append((t, "write", (key, field, value, ttl)))

    def state(self, at, events=None):
        """Every visible (key, field) -> (value, end) at time at, after all events up to at."""
        events = self.events if events is None else events
        cells = {}
        for index, (t, kind, payload) in enumerate(events):
            if t > at:
                break
            if kind == "write":
                key, field, value, ttl = payload
                cells[(key, field)] = (value, None if ttl is None else t + ttl)
            elif kind == "delete":
                cells.pop(payload, None)
            elif kind == "restore":
                chosen = None
                for j in range(index):
                    if events[j][1] == "backup" and events[j][0] <= payload:
                        chosen = j
                if chosen is not None:
                    saved_at = events[chosen][0]
                    saved = self.state(saved_at, events[:chosen])
                    cells = {c: (v, None if end is None else end + (t - saved_at))
                             for c, (v, end) in saved.items()}
        return {c: (v, end) for c, (v, end) in cells.items() if end is None or at < end}

    def get(self, at, key, field):
        return self.state(at).get((key, field), (None, None))[0]

    def scan(self, at, key, prefix=""):
        return sorted((f, v) for (k, f), (v, _) in self.state(at).items()
                      if k == key and f[:len(prefix)] == prefix)

    def records(self, at, prefix):
        keys = sorted({k for k, _ in self.state(at) if k[:len(prefix)] == prefix})
        return [(k, self.scan(at, k)) for k in keys]


class QuestionExamples(unittest.TestCase):
    def test_example_1_levels_1_and_2(self):
        db = BasicDatabase()
        self.assertIsNone(db.set("car", "color", "red"))
        db.set("car", "code", "x1")
        db.set("car", "seats", "4")
        self.assertEqual(db.get("car", "color"), "red")
        self.assertIsNone(db.get("car", "wheels"))
        self.assertIsNone(db.get("bus", "color"))
        self.assertEqual(db.scan("car"), [("code", "x1"), ("color", "red"), ("seats", "4")])
        self.assertEqual(db.scan_by_prefix("car", "co"), [("code", "x1"), ("color", "red")])
        self.assertIs(db.delete("car", "color"), True)
        self.assertIs(db.delete("car", "color"), False)
        self.assertEqual(db.scan_by_prefix("car", "col"), [])

    def test_example_2_expiry(self):
        for cls in (TimedDatabase, SnapshotDatabase, HistoryDatabase):
            with self.subTest(cls=cls.__name__):
                db = cls()
                db.set(1, "car", "color", "red")
                db.set_with_ttl(2, "car", "code", "x1", 5)
                self.assertEqual(db.get(6, "car", "code"), "x1")
                self.assertEqual(db.scan(6, "car"), [("code", "x1"), ("color", "red")])
                self.assertIsNone(db.get(7, "car", "code"))
                self.assertEqual(db.scan(7, "car"), [("color", "red")])
                self.assertIs(db.delete(8, "car", "code"), False)

    def test_example_3_backup_and_restore(self):
        db = SnapshotDatabase()
        db.set_with_ttl(1, "car", "code", "x1", 10)
        db.set(2, "car", "color", "red")
        self.assertEqual(db.backup(4), 1)
        db.set(5, "car", "color", "blue")
        db.set(6, "bus", "color", "green")
        self.assertIs(db.restore(100, 50), True)
        self.assertEqual(db.scan(100, "car"), [("code", "x1"), ("color", "red")])
        self.assertIsNone(db.get(100, "bus", "color"))
        self.assertEqual(db.get(106, "car", "code"), "x1")
        self.assertIsNone(db.get(107, "car", "code"))
        self.assertIs(db.restore(108, 3), False)
        self.assertEqual(db.get(108, "car", "color"), "red")

    def test_example_4_get_when(self):
        db = HistoryDatabase()
        db.set(5, "car", "color", "red")
        db.set_with_ttl(10, "car", "color", "blue", 5)
        db.set(20, "car", "color", "green")
        db.delete(30, "car", "color")
        expected = {4: None, 5: "red", 9: "red", 10: "blue", 14: "blue", 15: None,
                    19: None, 20: "green", 29: "green", 30: None, 99: None}
        for at, value in expected.items():
            with self.subTest(at=at):
                self.assertEqual(db.get_when("car", "color", at), value)

    def test_example_5_scan_records(self):
        db = TimedDatabase()
        db.set(1, "user:2", "name", "bo")
        db.set(2, "user:1", "name", "ana")
        db.set(3, "user:1", "age", "30")
        db.set(4, "item:1", "name", "pen")
        db.set_with_ttl(5, "user:3", "name", "cy", 2)
        self.assertEqual(db.scan_records(6, "user:"), [
            ("user:1", [("age", "30"), ("name", "ana")]),
            ("user:2", [("name", "bo")]),
            ("user:3", [("name", "cy")])])
        self.assertEqual([k for k, _ in db.scan_records(7, "user:")], ["user:1", "user:2"])
        self.assertEqual([k for k, _ in db.scan_records(7, "")], ["item:1", "user:1", "user:2"])
        self.assertEqual(db.scan_records(7, "x"), [])


class EdgeCases(unittest.TestCase):
    def test_empty_value_is_a_value(self):
        db = BasicDatabase()
        db.set("k", "f", "")
        self.assertEqual(db.get("k", "f"), "")
        self.assertIs(db.delete("k", "f"), True)
        for cls in (TimedDatabase, HistoryDatabase):
            timed = cls()
            timed.set(1, "k", "f", "")
            self.assertEqual(timed.get(1, "k", "f"), "")
            self.assertEqual(timed.scan(1, "k"), [("f", "")])
            self.assertIs(timed.delete(1, "k", "f"), True)
        self.assertIsNone(timed.get_when("k", "f", 1))

    def test_code_point_order(self):
        db = BasicDatabase()
        for f in ("b", "a10", "a2", "B", "\u00e9"):
            db.set("k", f, "v")
        self.assertEqual([f for f, _ in db.scan("k")], ["B", "a10", "a2", "b", "\u00e9"])

    def test_prefix_is_literal_and_can_equal_the_field(self):
        db = BasicDatabase()
        for f in ("a", "ab", "a*", "ba"):
            db.set("k", f, "v")
        self.assertEqual([f for f, _ in db.scan_by_prefix("k", "a")], ["a", "a*", "ab"])
        self.assertEqual([f for f, _ in db.scan_by_prefix("k", "a*")], ["a*"])
        self.assertEqual([f for f, _ in db.scan_by_prefix("k", "")], ["a", "a*", "ab", "ba"])

    def test_plain_set_clears_expiry_and_ttl_restarts(self):
        db = TimedDatabase()
        db.set_with_ttl(1, "k", "f", "old", 5)
        db.set(3, "k", "f", "new")
        self.assertEqual(db.get(50, "k", "f"), "new")
        db.set_with_ttl(50, "k", "f", "a", 5)
        db.set_with_ttl(53, "k", "f", "b", 5)
        self.assertEqual(db.get(57, "k", "f"), "b")
        self.assertIsNone(db.get(58, "k", "f"))

    def test_delete_at_the_expiry_time(self):
        for cls in (TimedDatabase, HistoryDatabase):
            db = cls()
            db.set_with_ttl(1, "k", "f", "v", 4)
            db.set_with_ttl(1, "k", "g", "v", 4)
            self.assertIs(db.delete(4, "k", "f"), True)
            self.assertIs(db.delete(5, "k", "g"), False)

    def test_ttl_of_one(self):
        db = TimedDatabase()
        db.set_with_ttl(3, "k", "f", "v", 1)
        self.assertEqual(db.get(3, "k", "f"), "v")
        self.assertIsNone(db.get(4, "k", "f"))

    def test_history_last_call_wins_at_equal_times(self):
        db = HistoryDatabase()
        db.set(5, "k", "f", "a")
        db.set(5, "k", "f", "b")
        self.assertEqual(db.get_when("k", "f", 5), "b")
        db.delete(5, "k", "f")
        self.assertIsNone(db.get_when("k", "f", 5))
        db.set(5, "k", "f", "c")
        self.assertEqual(db.get_when("k", "f", 5), "c")

    def test_history_survives_a_scan_that_sees_expired_fields(self):
        db = HistoryDatabase()
        db.set_with_ttl(1, "k", "f", "v", 3)
        self.assertEqual(db.scan(10, "k"), [])
        self.assertEqual(db.scan_records(10, ""), [])
        self.assertEqual(db.get_when("k", "f", 3), "v")

    def test_delete_of_an_expired_field_adds_no_history(self):
        db = HistoryDatabase()
        db.set_with_ttl(1, "k", "f", "v", 3)
        self.assertIs(db.delete(4, "k", "f"), False)
        db.set(4, "k", "f", "w")
        for at, value in ((3, "v"), (4, "w"), (9, "w")):
            self.assertEqual(db.get_when("k", "f", at), value)

    def test_key_and_field_boundaries_do_not_mix(self):
        db = HistoryDatabase()
        db.set(1, "ab", "c", "one")
        db.set(1, "a", "bc", "two")
        self.assertEqual(db.get_when("ab", "c", 1), "one")
        self.assertEqual(db.get_when("a", "bc", 1), "two")

    def test_get_when_beyond_the_last_call_does_not_move_the_clock(self):
        db = HistoryDatabase()
        db.set_with_ttl(1, "k", "f", "v", 10)
        self.assertEqual(db.get_when("k", "f", 10), "v")
        self.assertIsNone(db.get_when("k", "f", 11))
        self.assertIsNone(db.get_when("k", "other", 5))
        db.set(2, "k", "f", "w")
        self.assertEqual(db.get_when("k", "f", 11), "w")

    def test_backup_counts_only_keys_with_visible_fields(self):
        db = SnapshotDatabase()
        self.assertEqual(db.backup(0), 0)
        db.set_with_ttl(1, "a", "f", "v", 4)
        db.set(1, "b", "f", "v")
        db.set(1, "b", "g", "v")
        self.assertEqual(db.backup(4), 2)
        self.assertEqual(db.backup(5), 1)

    def test_restore_picks_the_latest_backup_and_ties_go_to_the_last_call(self):
        db = SnapshotDatabase()
        for t, value in ((1, "a"), (5, "b"), (5, "c"), (9, "d")):
            db.set(t, "k", "f", value)
            db.backup(t)
        for target, value in ((1, "a"), (4, "a"), (5, "c"), (8, "c"), (9, "d"), (20, "d")):
            self.assertIs(db.restore(20, target), True)
            self.assertEqual(db.get(20, "k", "f"), value)
        self.assertIs(db.restore(20, 0), False)

    def test_a_snapshot_is_independent_of_later_writes_and_can_be_reused(self):
        db = SnapshotDatabase()
        db.set_with_ttl(1, "k", "f", "v", 5)
        db.backup(2)                                   # four time units are left
        for start in (10, 20):
            self.assertIs(db.restore(start, 2), True)
            self.assertEqual(db.get(start + 3, "k", "f"), "v")
            db.set(start + 3, "k", "g", "extra")
            db.delete(start + 3, "k", "f")
        db.restore(30, 2)
        self.assertEqual(db.scan(33, "k"), [("f", "v")])
        self.assertEqual(db.scan(34, "k"), [])

    def test_restore_brings_back_expired_and_deleted_fields(self):
        db = SnapshotDatabase()
        db.set_with_ttl(1, "k", "short", "v", 3)
        db.set(1, "k", "plain", "w")
        db.backup(3)                                   # one time unit is left
        self.assertEqual(db.scan(4, "k"), [("plain", "w")])
        db.delete(5, "k", "plain")
        self.assertIs(db.restore(5, 3), True)          # same time as the deletion
        self.assertEqual(db.scan(5, "k"), [("plain", "w"), ("short", "v")])
        self.assertEqual(db.scan(6, "k"), [("plain", "w")])

    def test_restore_of_an_empty_backup_clears_everything(self):
        db = SnapshotDatabase()
        db.backup(1)
        db.set(1, "k", "f", "v")                       # after the backup, at the same time
        self.assertIs(db.restore(2, 1), True)
        self.assertIsNone(db.get(2, "k", "f"))
        self.assertEqual(db.scan_records(2, ""), [])

    def test_backup_of_restored_data(self):
        db = SnapshotDatabase()
        db.set_with_ttl(0, "k", "f", "v", 10)
        db.backup(4)                                   # six left
        db.restore(100, 4)
        db.backup(103)                                 # three left
        db.restore(200, 103)
        self.assertEqual(db.get(202, "k", "f"), "v")
        self.assertIsNone(db.get(203, "k", "f"))


    def test_very_large_times_stay_exact(self):
        db, big = HistoryDatabase(), 10 ** 30
        db.set_with_ttl(big, "k", "f", "v", 1)
        self.assertEqual(db.get_when("k", "f", big), "v")
        self.assertIsNone(db.get_when("k", "f", big - 1))
        self.assertIsNone(db.get(big + 1, "k", "f"))

    def test_prefix_of_non_ascii_and_long_names(self):
        db = TimedDatabase()
        for name in ("e\u0301a", "\u00e9a", "\u0661", "x" * 5000):
            db.set(0, name, name, "v")
        # The two spellings of the accented letter are different text.
        self.assertEqual(db.scan_records(0, "\u00e9"), [("\u00e9a", [("\u00e9a", "v")])])
        self.assertEqual(db.scan_by_prefix(0, "\u0661", "1"), [])
        self.assertEqual(len(db.scan_by_prefix(0, "x" * 5000, "x" * 5000)), 1)
        self.assertEqual(db.scan_by_prefix(0, "x" * 5000, "x" * 5001), [])

    def test_restore_of_an_old_backup_keeps_the_newer_ones(self):
        db = SnapshotDatabase()
        db.set(1, "a", "f", "1")
        db.backup(1)
        db.set(2, "b", "f", "2")
        db.backup(2)
        self.assertIs(db.restore(3, 1), True)
        self.assertEqual([k for k, _ in db.scan_records(3, "")], ["a"])
        self.assertIs(db.restore(4, 3), True)
        self.assertEqual([k for k, _ in db.scan_records(4, "")], ["a", "b"])


class Validation(unittest.TestCase):
    def test_bad_names_values_and_prefixes(self):
        db, timed = BasicDatabase(), HistoryDatabase()
        for bad in ("", None, 3):
            with self.subTest(bad=bad):
                for call in (
                    lambda: db.set(bad, "f", "v"), lambda: db.set("k", bad, "v"),
                    lambda: db.get(bad, "f"), lambda: db.get("k", bad),
                    lambda: db.delete(bad, "f"), lambda: db.delete("k", bad),
                    lambda: db.scan(bad),
                    lambda: timed.set(1, bad, "f", "v"), lambda: timed.set(1, "k", bad, "v"),
                    lambda: timed.set_with_ttl(1, bad, "f", "v", 1),
                    lambda: timed.get(1, "k", bad), lambda: timed.delete(1, bad, "f"),
                    lambda: timed.scan(1, bad), lambda: timed.get_when("k", bad, 1),
                ):
                    self.assertRaises(ValueError, call)
        for bad in (None, 3):
            for call in (
                lambda: db.set("k", "f", bad), lambda: db.scan_by_prefix("k", bad),
                lambda: timed.set(1, "k", "f", bad), lambda: timed.scan_by_prefix(1, "k", bad),
                lambda: timed.scan_records(1, bad),
            ):
                self.assertRaises(ValueError, call)

    def test_bad_numbers(self):
        for bad in (-1, 1.5, "1", None, True):
            with self.subTest(bad=bad):
                timed, snap, hist = TimedDatabase(), SnapshotDatabase(), HistoryDatabase()
                for call in (
                    lambda: timed.set(bad, "k", "f", "v"), lambda: timed.get(bad, "k", "f"),
                    lambda: timed.delete(bad, "k", "f"), lambda: timed.scan(bad, "k"),
                    lambda: timed.scan_records(bad, ""),
                    lambda: timed.set_with_ttl(1, "k", "f", "v", bad),
                    lambda: snap.backup(bad), lambda: snap.restore(5, bad),
                    lambda: hist.get_when("k", "f", bad),
                ):
                    self.assertRaises(ValueError, call)
        with self.assertRaises(ValueError):
            TimedDatabase().set_with_ttl(1, "k", "f", "v", 0)
        with self.assertRaises(ValueError):
            SnapshotDatabase().restore(5, 6)

    def test_time_cannot_go_back_after_any_method(self):
        calls = {
            "set": lambda d: d.set(9, "k", "f", "v"),
            "set_with_ttl": lambda d: d.set_with_ttl(9, "k", "f", "v", 1),
            "get": lambda d: d.get(9, "k", "f"),
            "delete": lambda d: d.delete(9, "k", "f"),
            "scan": lambda d: d.scan(9, "k"),
            "scan_by_prefix": lambda d: d.scan_by_prefix(9, "k", ""),
            "scan_records": lambda d: d.scan_records(9, ""),
            "backup": lambda d: d.backup(9),
            "restore": lambda d: d.restore(9, 0),
        }
        for name, call in calls.items():
            with self.subTest(name=name):
                db = SnapshotDatabase()
                call(db)
                self.assertRaises(ValueError, db.get, 8, "k", "f")
                call(db)   # an equal timestamp is fine

    def test_a_rejected_call_changes_nothing(self):
        db = HistoryDatabase()
        db.set(5, "k", "f", "v")
        for call in (lambda: db.set(4, "k", "f", "x"),
                     lambda: db.set_with_ttl(9, "k", "f", "x", 0),
                     lambda: db.set(9, "k", "f", None),
                     lambda: db.delete(4, "k", "f")):
            self.assertRaises(ValueError, call)
        self.assertEqual(db.get(5, "k", "f"), "v")     # the clock is still at 5
        self.assertEqual(db.get_when("k", "f", 9), "v")
        snap = SnapshotDatabase()
        snap.set(5, "k", "f", "v")
        snap.backup(5)
        self.assertRaises(ValueError, snap.restore, 9, 10)
        self.assertEqual(snap.get(5, "k", "f"), "v")


class Randomized(unittest.TestCase):
    KEYS = ("a", "ab", "b")
    FIELDS = ("x", "xy", "y")

    def run_one(self, rng, cls):
        db, naive, t = cls(), NaiveDatabase(), 0
        for step in range(40):
            t += rng.choice((0, 0, 1, 1, 2, 4))
            key, field = rng.choice(self.KEYS), rng.choice(self.FIELDS)
            op = rng.choice(("set", "ttl", "ttl", "get", "delete", "scan", "records", "backup", "restore"))
            if op == "set":
                db.set(t, key, field, str(step))
                naive.write(t, key, field, str(step))
            elif op == "ttl":
                ttl = rng.randint(1, 8)
                db.set_with_ttl(t, key, field, str(step), ttl)
                naive.write(t, key, field, str(step), ttl)
            elif op == "get":
                self.assertEqual(db.get(t, key, field), naive.get(t, key, field))
            elif op == "delete":
                self.assertEqual(db.delete(t, key, field), naive.get(t, key, field) is not None)
                naive.events.append((t, "delete", (key, field)))
            elif op == "scan":
                prefix = rng.choice(("", "x", "xy", "z"))
                self.assertEqual(db.scan(t, key), naive.scan(t, key))
                self.assertEqual(db.scan_by_prefix(t, key, prefix), naive.scan(t, key, prefix))
            elif op == "records":
                prefix = rng.choice(("", "a", "ab", "z"))
                self.assertEqual(db.scan_records(t, prefix), naive.records(t, prefix))
            elif cls is SnapshotDatabase and op == "backup":
                self.assertEqual(db.backup(t), len(naive.records(t, "")))
                naive.events.append((t, "backup", None))
            elif cls is SnapshotDatabase and op == "restore":
                target = rng.randint(0, t)
                exists = any(e[1] == "backup" and e[0] <= target for e in naive.events)
                self.assertIs(db.restore(t, target), exists)
                naive.events.append((t, "restore", target))
        if cls is HistoryDatabase:
            for key in self.KEYS:
                for field in self.FIELDS:
                    for at in range(t + 10):
                        self.assertEqual(db.get_when(key, field, at), naive.get(at, key, field))

    def test_against_replay(self):
        rng = random.Random(27)
        for cls, rounds in ((TimedDatabase, 150), (SnapshotDatabase, 400), (HistoryDatabase, 60)):
            for case in range(rounds):
                with self.subTest(cls=cls.__name__, case=case):
                    self.run_one(rng, cls)

    def test_basic_against_a_flat_dictionary(self):
        rng = random.Random(28)
        for _ in range(100):
            db, flat = BasicDatabase(), {}
            for step in range(40):
                key, field = rng.choice(self.KEYS), rng.choice(self.FIELDS)
                if rng.random() < 0.6:
                    db.set(key, field, str(step))
                    flat[(key, field)] = str(step)
                else:
                    self.assertIs(db.delete(key, field), flat.pop((key, field), None) is not None)
                self.assertEqual(db.get(key, field), flat.get((key, field)))
                prefix = rng.choice(("", "x", "xy"))
                self.assertEqual(db.scan_by_prefix(key, prefix), sorted(
                    (f, v) for (k, f), v in flat.items() if k == key and f[:len(prefix)] == prefix))


if __name__ == "__main__":
    unittest.main()
