import random
import sqlite3
import unittest

from solution import backfill_gap, number_all_entries, process_day, repair_late_events

SCHEMA = """
CREATE TABLE entries (
    entry_uuid TEXT PRIMARY KEY, context_uuid TEXT NOT NULL, visitor_id TEXT,
    created_at INTEGER NOT NULL, platform TEXT);
CREATE INDEX entries_by_time ON entries (created_at);
CREATE TABLE numbered_entries (
    entry_uuid TEXT PRIMARY KEY, context_uuid TEXT NOT NULL,
    created_at INTEGER NOT NULL, entry_number INTEGER NOT NULL);
CREATE INDEX numbered_by_context ON numbered_entries (context_uuid, created_at, entry_uuid);
CREATE TABLE context_state (
    context_uuid TEXT PRIMARY KEY, max_entry_number INTEGER NOT NULL);
"""


def make_db(events=(), isolation_level=""):
    conn = sqlite3.connect(":memory:", isolation_level=isolation_level)
    unittest.addModuleCleanup(conn.close)
    conn.executescript(SCHEMA)
    load(conn, events)
    return conn


def load(conn, events):
    """Each event is (entry_uuid, context_uuid, created_at)."""
    conn.executemany("INSERT INTO entries VALUES (?, ?, 'v', ?, 'web')", list(events))
    conn.commit()


def numbers(conn):
    return dict(conn.execute("SELECT entry_uuid, entry_number FROM numbered_entries"))


def state(conn):
    return dict(conn.execute("SELECT context_uuid, max_entry_number FROM context_state"))


def brute(events):
    """Count, for each event, the events of its context that sort at or before it."""
    result = {}
    for uuid, ctx, at in events:
        result[uuid] = sum(1 for u, c, t in events if c == ctx and (t, u) <= (at, uuid))
    return result


def brute_state(events):
    return {ctx: sum(1 for e in events if e[1] == ctx) for _, ctx, _ in events}


SOURCE_1 = [("e28", "c", -28), ("e27", "c", -27), ("e24", "c", -24),
            ("e10", "c", -10), ("e01", "c", -1)]


class FullHistoryTest(unittest.TestCase):
    def test_source_example_two(self):
        conn = make_db([("C", "x", -24), ("A", "x", -28), ("B", "x", -27)])
        self.assertEqual(number_all_entries(conn),
                         [("x", 1, "A"), ("x", 2, "B"), ("x", 3, "C")])

    def test_tie_uses_uuid_and_contexts_are_separate(self):
        conn = make_db([("b", "c", 5), ("a", "c", 5), ("z", "d", 1)])
        self.assertEqual(number_all_entries(conn),
                         [("c", 1, "a"), ("c", 2, "b"), ("d", 1, "z")])

    def test_time_wins_over_uuid(self):
        conn = make_db([("z", "c", 1), ("a", "c", 2)])
        self.assertEqual(number_all_entries(conn), [("c", 1, "z"), ("c", 2, "a")])

    def test_empty_table_and_read_only(self):
        self.assertEqual(number_all_entries(make_db()), [])
        conn = make_db(SOURCE_1)
        number_all_entries(conn)
        self.assertEqual(numbers(conn), {})


class DailyTest(unittest.TestCase):
    def test_continues_from_state_without_history(self):
        conn = make_db([("new2", "c", 11), ("new1", "c", 10)])
        conn.execute("INSERT INTO context_state VALUES ('c', 5)")
        self.assertEqual(process_day(conn, 10, 12), 2)
        self.assertEqual(numbers(conn), {"new1": 6, "new2": 7})
        self.assertEqual(state(conn), {"c": 7})

    def test_window_edges(self):
        conn = make_db([("before", "c", 9), ("start", "c", 10), ("end", "c", 20)])
        self.assertEqual(process_day(conn, 10, 20), 1)
        self.assertEqual(numbers(conn), {"start": 1})

    def test_rerun_changes_nothing(self):
        conn = make_db(SOURCE_1)
        self.assertEqual(process_day(conn, -30, 0), 5)
        before = (numbers(conn), state(conn))
        self.assertEqual(process_day(conn, -30, 0), 0)
        self.assertEqual((numbers(conn), state(conn)), before)

    def test_quiet_context_keeps_state(self):
        conn = make_db([("a", "c", 1), ("b", "d", 2)])
        process_day(conn, 1, 2)
        process_day(conn, 2, 3)
        self.assertEqual(state(conn), {"c": 1, "d": 1})

    def test_bad_windows(self):
        conn = make_db()
        for start, end in [(3, 3), (4, 3), (1.5, 3), (1, "3"), (None, 3), (False, 3)]:
            for job in (process_day, backfill_gap):
                with self.subTest(start=start, end=end, job=job.__name__):
                    with self.assertRaises(ValueError):
                        job(conn, start, end)

    def test_autocommit_connection_commits(self):
        conn = make_db(SOURCE_1, isolation_level=None)
        process_day(conn, -30, 0)
        self.assertFalse(conn.in_transaction)
        self.assertEqual(len(numbers(conn)), 5)

    def test_failure_leaves_no_partial_write(self):
        for level in ("", None):
            conn = make_db(SOURCE_1, isolation_level=level)
            conn.execute("CREATE TRIGGER boom BEFORE INSERT ON context_state "
                         "BEGIN SELECT RAISE(ABORT, 'boom'); END")
            conn.commit()
            with self.assertRaises(sqlite3.DatabaseError):
                process_day(conn, -30, 0)
            self.assertEqual(numbers(conn), {})
            conn.execute("DROP TRIGGER boom")
            self.assertEqual(process_day(conn, -30, 0), 5)


class BackfillTest(unittest.TestCase):
    def processed_without_gap(self):
        conn = make_db(SOURCE_1[2:])
        for day in (-24, -10, -1):
            process_day(conn, day, day + 1)
        load(conn, SOURCE_1[:2])
        return conn

    def test_source_example_one(self):
        conn = self.processed_without_gap()
        self.assertEqual(numbers(conn), {"e24": 1, "e10": 2, "e01": 3})
        self.assertEqual(backfill_gap(conn, -30, -24), 2)
        self.assertEqual(numbers(conn),
                         {"e28": 1, "e27": 2, "e24": 3, "e10": 4, "e01": 5})
        self.assertEqual(state(conn), {"c": 5})

    def test_rerun_changes_nothing(self):
        conn = self.processed_without_gap()
        backfill_gap(conn, -30, -24)
        before = (numbers(conn), state(conn))
        self.assertEqual(backfill_gap(conn, -30, -24), 0)
        self.assertEqual((numbers(conn), state(conn)), before)

    def test_edges_start_from_state_before_gap(self):
        early = [("p", "c", -31)]
        late = [("s", "c", -24)]
        missing = [("q", "c", -30), ("r", "c", -25)]
        conn = make_db(early + late)
        process_day(conn, -31, -30)
        process_day(conn, -24, -23)
        load(conn, missing)
        self.assertEqual(backfill_gap(conn, -30, -24), 2)
        self.assertEqual(numbers(conn), {"p": 1, "q": 2, "r": 3, "s": 4})
        self.assertEqual(state(conn), {"c": 4})

    def test_only_later_rows_of_affected_contexts_are_updated(self):
        conn = make_db([("p", "c", 1), ("s", "c", 9), ("o", "other", 9)])
        process_day(conn, 1, 10)
        load(conn, [("q", "c", 5), ("n", "newctx", 5)])
        conn.executescript("CREATE TABLE touched (u TEXT);"
                           "CREATE TRIGGER t AFTER UPDATE ON numbered_entries "
                           "BEGIN INSERT INTO touched VALUES (new.entry_uuid); END;")
        self.assertEqual(backfill_gap(conn, 4, 9), 2)
        self.assertEqual(conn.execute("SELECT u FROM touched").fetchall(), [("s",)])
        self.assertEqual(numbers(conn), {"p": 1, "q": 2, "s": 3, "o": 1, "n": 1})
        self.assertEqual(state(conn), {"c": 3, "other": 1, "newctx": 1})

    def test_interleaved_window_is_refused(self):
        conn = make_db([("a", "c", 5)])
        process_day(conn, 5, 6)
        load(conn, [("b", "c", 4)])
        with self.assertRaises(ValueError):
            backfill_gap(conn, 0, 10)
        self.assertEqual(numbers(conn), {"a": 1})
        self.assertEqual(state(conn), {"c": 1})


class LateDataTest(unittest.TestCase):
    def test_interleaved_and_tied(self):
        conn = make_db([("b", "c", 1), ("d", "c", 3), ("f", "c", 5)])
        process_day(conn, 1, 6)
        load(conn, [("a", "c", 1), ("e", "c", 3), ("g", "c", 9)])
        self.assertEqual(repair_late_events(conn, ["g", "a", "e", "a"]), 3)
        self.assertEqual(numbers(conn),
                         {"a": 1, "b": 2, "d": 3, "e": 4, "f": 5, "g": 6})
        self.assertEqual(state(conn), {"c": 6})
        self.assertEqual(repair_late_events(conn, ["g", "a", "e"]), 0)
        self.assertEqual(state(conn), {"c": 6})

    def test_prefix_is_not_rewritten(self):
        conn = make_db([("a", "c", 1), ("b", "c", 2), ("d", "c", 4)])
        process_day(conn, 1, 5)
        load(conn, [("x", "c", 3)])
        conn.executescript("CREATE TABLE touched (u TEXT);"
                           "CREATE TRIGGER t AFTER UPDATE ON numbered_entries "
                           "BEGIN INSERT INTO touched VALUES (new.entry_uuid); END;")
        repair_late_events(conn, ["x"])
        self.assertEqual(conn.execute("SELECT u FROM touched").fetchall(), [("d",)])

    def test_unknown_id_changes_nothing(self):
        conn = make_db([("a", "c", 1)])
        with self.assertRaises(ValueError):
            repair_late_events(conn, ["a", "nope"])
        self.assertEqual(numbers(conn), {})
        self.assertEqual(repair_late_events(conn, []), 0)
        self.assertEqual(repair_late_events(conn, ["a"]), 1)


class CostTest(unittest.TestCase):
    """The incremental jobs must not read the whole history."""

    def steps(self, history, job):
        """Return how many blocks of 100 SQLite instructions the job runs."""
        conn = make_db([(f"h{i}", f"x{i % 50}", 0) for i in range(history)])
        process_day(conn, 0, 1)
        load(conn, [("a", "c", 10), ("d", "c", 30)])
        process_day(conn, 10, 40)
        load(conn, [("b", "c", 20)])
        ticks = []
        conn.set_progress_handler(lambda: ticks.append(1), 100)
        job(conn)
        conn.set_progress_handler(None, 0)
        self.assertEqual(numbers(conn)["a"], 1)
        return len(ticks)

    def test_work_does_not_grow_with_history(self):
        jobs = {
            "daily": lambda conn: process_day(conn, 20, 21),
            "backfill": lambda conn: backfill_gap(conn, 20, 21),
            "repair": lambda conn: repair_late_events(conn, ["b"]),
        }
        for name, job in jobs.items():
            with self.subTest(job=name):
                self.assertLess(self.steps(20000, job), self.steps(200, job) + 20)


class AdversarialTest(unittest.TestCase):
    def test_non_ascii_ids_and_negative_times_tie(self):
        ids = ["\u0662", "9", "\uff11", "Z", "a", ""]
        conn = make_db([(u, "c", -5) for u in ids])
        process_day(conn, -5, -4)
        self.assertEqual(numbers(conn), {u: i for i, u in enumerate(sorted(ids), 1)})

    def test_backfill_leaves_the_end_bound_for_later(self):
        conn = make_db([("late", "c", 9)])
        process_day(conn, 9, 10)
        load(conn, [("in", "c", 0), ("edge", "c", 5)])
        self.assertEqual(backfill_gap(conn, 0, 5), 1)
        self.assertEqual(numbers(conn), {"in": 1, "late": 2})

    def test_repair_uses_a_separate_cut_per_context(self):
        conn = make_db([("a", "c", 1), ("b", "c", 5), ("p", "d", 1), ("q", "d", 5)])
        process_day(conn, 0, 6)
        load(conn, [("x", "c", 0), ("y", "d", 3), ("n", "new", -9)])
        self.assertEqual(repair_late_events(conn, ["y", "n", "x"]), 3)
        self.assertEqual(numbers(conn),
                         {"x": 1, "a": 2, "b": 3, "p": 1, "y": 2, "q": 3, "n": 1})
        self.assertEqual(state(conn), {"c": 3, "d": 3, "new": 1})


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(19)
        for trial in range(250):
            events = [(f"u{i:02d}", rng.choice("abc"), rng.randint(-12, 12))
                      for i in rng.sample(range(99), rng.randint(0, 25))]
            gap_start = rng.randint(-12, 8)
            gap_end = gap_start + rng.randint(1, 6)
            missing = [e for e in events if gap_start <= e[2] < gap_end]
            present = [e for e in events if e not in missing]
            late = [e for e in present if rng.random() < 0.2]
            on_time = [e for e in present if e not in late]
            with self.subTest(trial=trial):
                conn = make_db(on_time)
                day = -12
                while day <= 12:
                    step = rng.randint(1, 4)
                    process_day(conn, day, day + step)
                    day += step
                self.assertEqual(numbers(conn), brute(on_time))
                load(conn, missing)
                self.assertEqual(backfill_gap(conn, gap_start, gap_end), len(missing))
                self.assertEqual(numbers(conn), brute(on_time + missing))
                self.assertEqual(state(conn), brute_state(on_time + missing))
                load(conn, late)
                self.assertEqual(repair_late_events(conn, [e[0] for e in late]), len(late))
                self.assertEqual(numbers(conn), brute(events))
                self.assertEqual(state(conn), brute_state(events))
                full = {u: n for _, n, u in number_all_entries(conn)}
                self.assertEqual(full, brute(events))


if __name__ == "__main__":
    unittest.main()
