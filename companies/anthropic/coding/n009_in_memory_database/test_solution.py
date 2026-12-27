"""Tests for n009. They import only from the module `solution`."""
import random
import unittest

from solution import BackupDatabase, Database, LookBackDatabase, run_commands

ALL_CLASSES = (Database, BackupDatabase, LookBackDatabase)


class ReplayDatabase:
    """Brute force: keep every event, and rebuild the full state by replay for each question."""

    def __init__(self, inclusive=False):
        self.events = []   # (time, kind, payload) in call order
        self.inclusive = inclusive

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
        return {c: (v, end) for c, (v, end) in cells.items()
                if end is None or at < end or (self.inclusive and at == end)}

    def get(self, at, key, field):
        return self.state(at).get((key, field), (None, None))[0]

    def scan(self, at, key, prefix=""):
        return sorted((f, v) for (k, f), (v, _) in self.state(at).items()
                      if k == key and f[:len(prefix)] == prefix)


class SourceExamples(unittest.TestCase):
    def check(self, commands, expected):
        for rotation in ("backup", "look_back"):
            with self.subTest(rotation=rotation):
                self.assertEqual(run_commands(commands, rotation), expected)

    def test_example_1_level_1(self):
        self.check([["SET", "0", "A", "B", "4"], ["SET", "1", "A", "C", "6"],
                    ["COMPARE_AND_SET", "2", "A", "B", "4", "9"],
                    ["COMPARE_AND_SET", "3", "A", "C", "4", "9"],
                    ["COMPARE_AND_DELETE", "4", "A", "C", "6"],
                    ["GET", "5", "A", "C"], ["GET", "6", "A", "B"]],
                   ["", "", "true", "false", "true", "", "9"])

    def test_example_2_level_2(self):
        self.check([["SET", "1", "A", "BC", "1"], ["SET", "2", "A", "BD", "2"],
                    ["SET", "3", "A", "C", "3"], ["SCAN_BY_PREFIX", "4", "A", "B"],
                    ["SCAN", "5", "A"], ["SCAN_BY_PREFIX", "6", "B", "B"]],
                   ["", "", "", "BC(1), BD(2)", "BC(1), BD(2), C(3)", ""])

    def test_example_3_level_3(self):
        self.check([["SET_WITH_TTL", "1", "A", "BC", "1", "9"],
                    ["SET_WITH_TTL", "5", "A", "BC", "2", "10"],
                    ["SET", "6", "A", "BD", "3"], ["SCAN_BY_PREFIX", "14", "A", "B"],
                    ["SCAN_BY_PREFIX", "15", "A", "B"]],
                   ["", "", "", "BC(2), BD(3)", "BD(3)"])


class OwnExamples(unittest.TestCase):
    def test_example_4_backup_and_restore(self):
        self.assertEqual(run_commands([
            ["SET_WITH_TTL", "1", "car", "code", "x1", "10"],
            ["SET", "2", "car", "color", "red"],
            ["BACKUP", "4"],
            ["SET", "5", "car", "color", "blue"],
            ["SET", "6", "bus", "color", "green"],
            ["RESTORE", "100", "50"],
            ["SCAN", "101", "car"],
            ["GET", "102", "bus", "color"],
            ["GET", "106", "car", "code"],
            ["GET", "107", "car", "code"],
            ["RESTORE", "108", "3"],
            ["GET", "109", "car", "color"],
        ]), ["", "", "", "", "", "true", "code(x1), color(red)", "", "x1", "", "false", "red"])

    def test_example_5_look_back(self):
        self.assertEqual(run_commands([
            ["SET", "5", "car", "color", "red"],
            ["SET_WITH_TTL", "10", "car", "color", "blue", "5"],
            ["SET", "20", "car", "color", "green"],
            ["GET_WHEN", "21", "car", "color", "4"],
            ["GET_WHEN", "22", "car", "color", "5"],
            ["GET_WHEN", "23", "car", "color", "9"],
            ["GET_WHEN", "24", "car", "color", "10"],
            ["GET_WHEN", "25", "car", "color", "14"],
            ["GET_WHEN", "26", "car", "color", "15"],
            ["GET_WHEN", "27", "car", "color", "20"],
            ["GET_WHEN", "28", "car", "color", "0"],
            ["DELETE", "30", "car", "color"],
            ["GET_WHEN", "31", "car", "color", "29"],
            ["GET_WHEN", "32", "car", "color", "30"],
            ["GET_WHEN", "33", "car", "color", "0"],
        ], "look_back"),
            ["", "", "", "", "red", "red", "blue", "blue", "", "green", "green", "true", "green", "", ""])

    def test_example_6_expiry_rule_can_be_switched(self):
        commands = [["SET_WITH_TTL", "1", "A", "B", "v", "4"], ["GET", "4", "A", "B"],
                    ["GET", "5", "A", "B"], ["GET", "6", "A", "B"]]
        self.assertEqual(run_commands(commands), ["", "v", "", ""])
        self.assertEqual(run_commands(commands, alive_at_expiry=True), ["", "v", "v", ""])


class LevelsOneToThree(unittest.TestCase):
    def test_methods_return_python_values(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                db = cls()
                self.assertIsNone(db.set(0, "k", "b", "2"))
                self.assertIsNone(db.set_with_ttl(1, "k", "a", "1", 9))
                self.assertEqual(db.scan(2, "k"), [("a", "1"), ("b", "2")])
                self.assertEqual(db.scan(3, "none"), [])
                self.assertEqual(db.get(4, "k", "a"), "1")
                self.assertIsNone(db.get(5, "k", "z"))
                self.assertIs(db.delete(6, "k", "b"), True)
                self.assertIs(db.delete(7, "k", "b"), False)
                self.assertIs(db.compare_and_set(8, "k", "a", "0", "5"), False)
                self.assertIs(db.compare_and_set(9, "k", "a", "1", "5"), True)
                self.assertIs(db.compare_and_delete(10, "k", "a", "1"), False)
                self.assertIs(db.compare_and_delete(11, "k", "a", "5"), True)

    def test_empty_value_is_a_value(self):
        db = Database()
        self.assertIs(db.compare_and_set(0, "k", "f", "", "x"), False)     # missing is not ""
        self.assertIs(db.compare_and_delete(1, "k", "f", ""), False)
        db.set(2, "k", "f", "")
        self.assertEqual(db.get(3, "k", "f"), "")
        self.assertEqual(db.scan(4, "k"), [("f", "")])
        self.assertIs(db.compare_and_set(5, "k", "f", "", ""), True)
        self.assertIs(db.delete(6, "k", "f"), True)

    def test_empty_key_and_field_are_ordinary_strings(self):
        self.assertEqual(run_commands([["SET", "0", "", "", "v"], ["GET", "1", "", ""], ["SCAN", "2", ""]]),
                         ["", "v", "(v)"])

    def test_scan_orders_by_field_name_and_not_by_output_text(self):
        # "a" sorts before "a!", but the text "a!(1)" sorts before "a(2)".
        self.assertEqual(run_commands([["SET", "0", "k", "a!", "1"], ["SET", "1", "k", "a", "2"],
                                       ["SCAN", "2", "k"]])[-1], "a(2), a!(1)")

    def test_scan_does_not_order_by_value(self):
        self.assertEqual(run_commands([["SET", "0", "k", "p1", "9"], ["SET", "1", "k", "p2", "1"],
                                       ["SCAN_BY_PREFIX", "2", "k", "p"]])[-1], "p1(9), p2(1)")

    def test_code_point_order_and_literal_prefix(self):
        db = Database()
        for ts, f in enumerate(("b", "a10", "a2", "B", "\u00e9", "a*")):
            db.set(ts, "k", f, "v")
        self.assertEqual([f for f, _ in db.scan(10, "k")], ["B", "a*", "a10", "a2", "b", "\u00e9"])
        self.assertEqual([f for f, _ in db.scan_by_prefix(11, "k", "a*")], ["a*"])
        self.assertEqual([f for f, _ in db.scan_by_prefix(12, "k", "a10")], ["a10"])
        self.assertEqual(len(db.scan_by_prefix(13, "k", "")), 6)

    def test_every_command_treats_an_expired_field_as_absent(self):
        for name, args, before, after in (
                ("GET", [], "v", ""), ("DELETE", [], "true", "false"),
                ("COMPARE_AND_SET", ["v", "w"], "true", "false"),
                ("COMPARE_AND_DELETE", ["v"], "true", "false")):
            for ts, expected in (("4", before), ("5", after)):
                with self.subTest(name=name, ts=ts):
                    self.assertEqual(run_commands([["SET_WITH_TTL", "1", "k", "f", "v", "4"],
                                                   [name, ts, "k", "f", *args]]), ["", expected])

    def test_failed_compare_and_set_does_not_revive_an_expired_field(self):
        db = Database()
        db.set_with_ttl(1, "k", "f", "v", 4)
        self.assertIs(db.compare_and_set(5, "k", "f", "v", "w"), False)
        self.assertIsNone(db.get(6, "k", "f"))

    def test_writes_replace_the_lifetime(self):
        db = Database()
        db.set_with_ttl(1, "k", "plain", "v", 5)
        db.set(2, "k", "plain", "w")
        db.set_with_ttl(3, "k", "swap", "v", 5)
        db.compare_and_set(4, "k", "swap", "v", "w")
        db.set_with_ttl(5, "k", "miss", "v", 5)
        db.compare_and_set(6, "k", "miss", "other", "w")       # a failed update keeps the lifetime
        db.set_with_ttl(7, "k", "short", "v", 100)
        db.set_with_ttl(8, "k", "short", "w", 1)               # a new lifetime can be shorter
        self.assertEqual(db.scan(9, "k"), [("miss", "v"), ("plain", "w"), ("swap", "w")])
        self.assertEqual(db.scan(10, "k"), [("plain", "w"), ("swap", "w")])
        self.assertEqual(db.scan(999, "k"), [("plain", "w"), ("swap", "w")])

    def test_lifetime_of_one(self):
        db = Database()
        db.set_with_ttl(3, "k", "f", "v", 1)
        self.assertIsNone(db.get(4, "k", "f"))

    def test_aliases(self):
        self.assertEqual(run_commands([
            ["SET_AT_WITH_TTL", "1", "k", "f", "v", "9"], ["GET_AT", "2", "k", "f"],
            ["SCAN_AT", "3", "k"], ["DELETE_AT", "4", "k", "f"], ["SCAN_AT", "5", "k"]]),
            ["", "v", "f(v)", "true", ""])

    def test_no_commands(self):
        self.assertEqual(run_commands([]), [])


class BackupRotation(unittest.TestCase):
    def test_latest_backup_at_or_before_the_target(self):
        db = BackupDatabase()
        for t, value in ((1, "a"), (5, "b"), (9, "c")):
            db.set(t, "k", "f", value)
            self.assertIsNone(db.backup(t + 1))                # backups at 2, 6 and 10
        for ts, (target, value) in enumerate(
                ((2, "a"), (5, "a"), (6, "b"), (9, "b"), (10, "c"), (20, "c")), 10):
            self.assertIs(db.restore(2 * ts, target), True)
            self.assertEqual(db.get(2 * ts + 1, "k", "f"), value)
        self.assertIs(db.restore(50, 1), False)
        self.assertEqual(db.get(51, "k", "f"), "c")
        self.assertIs(db.restore(52, 52), True)                # at_ts may equal ts

    def test_snapshot_is_independent_of_later_writes_and_can_be_reused(self):
        db = BackupDatabase()
        db.set_with_ttl(1, "k", "f", "v", 5)
        db.backup(2)                                           # four milliseconds are left
        db.set(3, "k", "g", "late")
        for start in (10, 20):
            self.assertIs(db.restore(start, 2), True)
            self.assertEqual(db.scan(start + 3, "k"), [("f", "v")])
            db.set(start + 4, "k", "g", "extra")
            db.delete(start + 5, "k", "f")
        db.restore(30, 2)
        self.assertEqual(db.scan(33, "k"), [("f", "v")])
        self.assertEqual(db.scan(34, "k"), [])

    def test_field_that_is_expired_at_the_backup_is_not_saved(self):
        for alive, expected in ((False, []), (True, [("f", "v")])):
            with self.subTest(alive=alive):
                db = BackupDatabase(alive_at_expiry=alive)
                db.set_with_ttl(1, "k", "f", "v", 4)
                db.backup(5)
                db.restore(9, 5)
                # Zero milliseconds were left, so nothing is visible one millisecond later.
                self.assertEqual(db.scan(10, "k"), [])
                db.set_with_ttl(11, "j", "f", "v", 4)
                self.assertEqual(db.scan(15, "j"), expected)

    def test_restore_brings_back_expired_and_deleted_fields(self):
        db = BackupDatabase()
        db.set_with_ttl(1, "k", "short", "v", 5)
        db.set(2, "k", "plain", "w")
        db.backup(3)                                           # three milliseconds are left
        self.assertEqual(db.scan(6, "k"), [("plain", "w")])
        db.delete(7, "k", "plain")
        self.assertIs(db.restore(8, 3), True)
        self.assertEqual(db.scan(10, "k"), [("plain", "w"), ("short", "v")])
        self.assertEqual(db.scan(11, "k"), [("plain", "w")])

    def test_empty_backup_clears_everything(self):
        self.assertEqual(run_commands([["BACKUP", "0"], ["SET", "1", "k", "f", "v"], ["RESTORE", "2", "0"],
                                       ["SCAN", "3", "k"]]), ["", "", "true", ""])

    def test_target_after_the_command_time_selects_the_latest_backup(self):
        self.assertEqual(run_commands([["SET", "1", "k", "f", "a"], ["BACKUP", "2"], ["SET", "3", "k", "f", "b"],
                                       ["RESTORE", "4", "99"], ["GET", "5", "k", "f"]]),
                         ["", "", "", "true", "a"])

    def test_time_left_is_counted_from_the_restore_and_not_from_the_target(self):
        db = BackupDatabase()
        db.set_with_ttl(1, "k", "f", "v", 10)
        db.backup(5)                                           # six milliseconds are left
        db.restore(50, 20)
        self.assertEqual(db.get(55, "k", "f"), "v")
        self.assertIsNone(db.get(56, "k", "f"))

    def test_backup_of_restored_data(self):
        db = BackupDatabase()
        db.set_with_ttl(0, "k", "f", "v", 10)
        db.backup(4)                                           # six left
        db.restore(100, 4)
        db.backup(103)                                         # three left
        db.restore(200, 103)
        self.assertEqual(db.get(202, "k", "f"), "v")
        self.assertIsNone(db.get(203, "k", "f"))


class LookBackRotation(unittest.TestCase):
    def test_zero_means_now_even_when_a_write_happened_at_zero(self):
        db = LookBackDatabase()
        db.set(0, "k", "f", "old")
        db.set(1, "k", "f", "new")
        self.assertEqual(db.get_when(2, "k", "f", 0), "new")
        db.set_with_ttl(3, "k", "f", "brief", 2)
        self.assertEqual(db.get_when(4, "k", "f", 0), "brief")
        self.assertIsNone(db.get_when(5, "k", "f", 0))

    def test_history_survives_scans_after_expiry(self):
        db = LookBackDatabase()
        db.set_with_ttl(1, "k", "f", "v", 3)
        self.assertEqual(db.scan(10, "k"), [])
        self.assertEqual(db.get_when(11, "k", "f", 3), "v")
        self.assertIsNone(db.get_when(12, "k", "f", 4))

    def test_expired_value_does_not_reveal_an_older_one(self):
        db = LookBackDatabase()
        db.set(1, "k", "f", "forever")
        db.set_with_ttl(2, "k", "f", "brief", 2)
        self.assertIsNone(db.get_when(9, "k", "f", 5))
        self.assertIsNone(db.get(10, "k", "f"))

    def test_compare_commands_enter_the_history_only_on_success(self):
        db = LookBackDatabase()
        db.set(1, "k", "f", "a")
        db.compare_and_set(2, "k", "f", "x", "no")
        db.compare_and_set(3, "k", "f", "a", "b")
        db.compare_and_delete(4, "k", "f", "a")
        db.compare_and_delete(5, "k", "f", "b")
        got = [db.get_when(10 + at, "k", "f", at) for at in range(1, 7)]
        self.assertEqual(got, ["a", "a", "b", "b", None, None])

    def test_key_and_field_boundaries_do_not_mix(self):
        db = LookBackDatabase()
        db.set(1, "ab", "c", "one")
        db.set(2, "a", "bc", "two")
        self.assertEqual(db.get_when(3, "ab", "c", 2), "one")
        self.assertEqual(db.get_when(4, "a", "bc", 2), "two")

    def test_look_back_time_may_equal_the_command_time(self):
        db = LookBackDatabase()
        db.set_with_ttl(1, "k", "f", "v", 4)
        self.assertEqual(db.get_when(4, "k", "f", 4), "v")
        self.assertIsNone(db.get_when(5, "k", "f", 5))


class Validation(unittest.TestCase):
    def test_bad_commands(self):
        for command in (
                [], ["NOPE", "1"], ["get", "1", "k", "f"], ["GET"], ["GET", "1", "k"],
                ["GET", "1", "k", "f", "x"], ["GET", "-1", "k", "f"], ["GET", "", "k", "f"],
                ["GET", " 1", "k", "f"], ["GET", "+1", "k", "f"], ["GET", "1_0", "k", "f"],
                ["GET", "\u0663", "k", "f"], ["GET", "\u00b2", "k", "f"], ["GET", 1, "k", "f"],
                ["SET", "1", "k", "f", None], ["SET_WITH_TTL", "1", "k", "f", "v", "0"],
                ["SET_WITH_TTL", "1", "k", "f", "v", "-3"], ["RESTORE", "5", "-1"],
                ["GET_WHEN", "1", "k", "f", "1"]):
            with self.subTest(command=command):
                self.assertRaises(ValueError, run_commands, [command])
        for command in (["BACKUP", "1"], ["RESTORE", "1", "1"], ["GET_WHEN", "5", "k", "f", "6"]):
            with self.subTest(command=command):
                self.assertRaises(ValueError, run_commands, [command], "look_back")
        self.assertRaises(ValueError, run_commands, [], "both")

    def test_bad_method_arguments(self):
        for bad in (-1, 1.5, "1", None, True):
            with self.subTest(bad=bad):
                for call in (
                        lambda: Database().set(bad, "k", "f", "v"), lambda: Database().get(bad, "k", "f"),
                        lambda: Database().delete(bad, "k", "f"), lambda: Database().scan(bad, "k"),
                        lambda: Database().compare_and_set(bad, "k", "f", "a", "b"),
                        lambda: Database().compare_and_delete(bad, "k", "f", "a"),
                        lambda: Database().set_with_ttl(1, "k", "f", "v", bad),
                        lambda: BackupDatabase().backup(bad), lambda: BackupDatabase().restore(5, bad),
                        lambda: BackupDatabase().restore(bad, 0),
                        lambda: LookBackDatabase().get_when(5, "k", "f", bad),
                        lambda: LookBackDatabase().get_when(bad, "k", "f", 0)):
                    self.assertRaises(ValueError, call)
        for bad in (None, 3):
            for call in (
                    lambda: Database().set(1, bad, "f", "v"), lambda: Database().set(1, "k", bad, "v"),
                    lambda: Database().set(1, "k", "f", bad), lambda: Database().get(1, bad, "f"),
                    lambda: Database().delete(1, "k", bad), lambda: Database().scan(1, bad),
                    lambda: Database().scan_by_prefix(1, "k", bad),
                    lambda: Database().compare_and_set(1, "k", "f", bad, "v"),
                    lambda: Database().compare_and_delete(1, "k", "f", bad),
                    lambda: LookBackDatabase().get_when(1, bad, "f", 1)):
                self.assertRaises(ValueError, call)

    def test_every_method_moves_the_clock_and_time_must_grow(self):
        shared = {
            "set": lambda d: d.set(9, "k", "f", "v"),
            "set_with_ttl": lambda d: d.set_with_ttl(9, "k", "f", "v", 1),
            "get": lambda d: d.get(9, "k", "f"),
            "delete": lambda d: d.delete(9, "k", "f"),
            "compare_and_set": lambda d: d.compare_and_set(9, "k", "f", "a", "b"),
            "compare_and_delete": lambda d: d.compare_and_delete(9, "k", "f", "a"),
            "scan": lambda d: d.scan(9, "k"),
            "scan_by_prefix": lambda d: d.scan_by_prefix(9, "k", ""),
        }
        cases = [(Database, n, c) for n, c in shared.items()] + [
            (BackupDatabase, "backup", lambda d: d.backup(9)),
            (BackupDatabase, "failed restore", lambda d: d.restore(9, 0)),
            (LookBackDatabase, "get_when", lambda d: d.get_when(9, "k", "f", 3))]
        for cls, name, call in cases:
            with self.subTest(name=name):
                db = cls()
                call(db)
                self.assertRaises(ValueError, db.get, 8, "k", "f")
                self.assertRaises(ValueError, call, db)        # an equal timestamp is rejected
                db.get(10, "k", "f")

    def test_a_rejected_call_changes_nothing(self):
        for cls in (BackupDatabase, LookBackDatabase):
            db = cls()
            db.set(5, "k", "f", "v")
            for call in (lambda: db.set(5, "k", "f", "x"), lambda: db.delete(4, "k", "f"),
                         lambda: db.set_with_ttl(9, "k", "f", "x", 0),
                         lambda: db.set(9, "k", "f", None),
                         lambda: (db.restore(9, -1) if cls is BackupDatabase
                                  else db.get_when(9, "k", "f", 10))):
                self.assertRaises(ValueError, call)
            self.assertEqual(db.get(6, "k", "f"), "v")         # the clock was still at 5


class Randomized(unittest.TestCase):
    KEYS = ("a", "ab")
    FIELDS = ("x", "xy", "y")
    VALUES = ("1", "2", "")

    def run_one(self, rng, cls, inclusive):
        db, naive, t = cls(inclusive), ReplayDatabase(inclusive), -1
        for _ in range(35):
            t += rng.choice((1, 1, 1, 2, 4))
            key, field, value = rng.choice(self.KEYS), rng.choice(self.FIELDS), rng.choice(self.VALUES)
            seen = naive.get(t, key, field)
            op = rng.choice(("set", "ttl", "ttl", "ttl", "get", "delete", "cas", "cad", "scan", "four", "four"))
            if op == "set":
                db.set(t, key, field, value)
                naive.events.append((t, "write", (key, field, value, None)))
            elif op == "ttl":
                ttl = rng.randint(1, 9)
                db.set_with_ttl(t, key, field, value, ttl)
                naive.events.append((t, "write", (key, field, value, ttl)))
            elif op == "get":
                self.assertEqual(db.get(t, key, field), seen)
            elif op == "delete":
                self.assertIs(db.delete(t, key, field), seen is not None)
                naive.events.append((t, "delete", (key, field)))
            elif op == "cas":
                expected = rng.choice(self.VALUES)
                self.assertIs(db.compare_and_set(t, key, field, expected, value), seen == expected)
                if seen == expected:
                    naive.events.append((t, "write", (key, field, value, None)))
            elif op == "cad":
                expected = rng.choice(self.VALUES)
                self.assertIs(db.compare_and_delete(t, key, field, expected), seen == expected)
                if seen == expected:
                    naive.events.append((t, "delete", (key, field)))
            elif op == "scan":
                prefix = rng.choice(("", "x", "xy", "z"))
                self.assertEqual(db.scan_by_prefix(t, key, prefix), naive.scan(t, key, prefix))
            elif cls is LookBackDatabase:
                at = rng.randint(0, t)
                self.assertEqual(db.get_when(t, key, field, at), naive.get(at or t, key, field))
            elif rng.random() < 0.5:
                db.backup(t)
                naive.events.append((t, "backup", None))
            else:
                target = rng.randint(0, t)
                exists = any(e[1] == "backup" and e[0] <= target for e in naive.events)
                self.assertIs(db.restore(t, target), exists)
                naive.events.append((t, "restore", target))
        for step in range(1, 12):                              # watch the remaining lifetimes end
            for key in self.KEYS:
                t += 1
                self.assertEqual(db.scan(t, key), naive.scan(t, key))
        if cls is LookBackDatabase:
            last = t
            for key in self.KEYS:
                for field in self.FIELDS:
                    for at in range(1, last + 1):
                        t += 1
                        self.assertEqual(db.get_when(t, key, field, at), naive.get(at, key, field))

    def test_against_replay(self):
        rng = random.Random(9)
        for cls, rounds in ((BackupDatabase, 400), (LookBackDatabase, 60)):
            for case in range(rounds):
                with self.subTest(cls=cls.__name__, case=case):
                    self.run_one(rng, cls, inclusive=case % 4 == 0)


if __name__ == "__main__":
    unittest.main()
