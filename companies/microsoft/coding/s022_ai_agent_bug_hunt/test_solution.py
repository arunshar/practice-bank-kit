"""Tests for s022. They import only from the module `solution`."""
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from solution import (LOG_NAME, SNAPSHOT_NAME, CorruptDataError, DurableTicketStore, TicketStore,
                      load_store)


def view(store):
    """Everything a caller can see, without the next id."""
    ids = store.ranked()
    tickets = {i: store.get(i) for i in ids}
    tags = {t for ticket in tickets.values() for t in ticket["tags"]}
    return ids, tickets, {t: store.find_by_tag(t) for t in sorted(tags)}, store.counts()


def fill(store):
    store.add("Printer is on fire", priority=5, tags=["hardware"], due=20)
    store.add("Reset my password", priority=2, tags=["account"], due=50)
    store.add("Laptop will not start", priority=4, tags=["hardware"])
    return store


class Model:
    """Brute force: one plain list of rows and a full scan for every question."""

    def __init__(self):
        self.rows, self.next_id = [], 1

    def row(self, i):
        return next(r for r in self.rows if r["id"] == i)

    def add(self, title, priority, tags, due):
        self.rows.append({"id": self.next_id, "title": title, "priority": priority,
                          "tags": list(tags), "due": due, "resolved": False})
        self.next_id += 1
        return self.next_id - 1

    def ranked(self):
        out = []
        for priority in (5, 4, 3, 2, 1):
            out += [r["id"] for r in self.rows if r["priority"] == priority]
        return out

    def counts(self):
        done = sum(r["resolved"] for r in self.rows)
        return {"open": len(self.rows) - done, "resolved": done}


class TempCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)

    def compare(self, store, model, tag_pool, time):
        self.assertEqual(store.ranked(), model.ranked())
        self.assertEqual(store.counts(), model.counts())
        for r in model.rows:
            self.assertEqual(store.get(r["id"]), r)
        for tag in tag_pool:
            self.assertEqual(store.find_by_tag(tag),
                             [r["id"] for r in model.rows if tag in r["tags"]])
        self.assertEqual(store.due_before(time),
                         [r["id"] for r in model.rows
                          if r["due"] is not None and r["due"] < time and not r["resolved"]])

    def random_step(self, rng, store, model, tag_pool):
        ids = [r["id"] for r in model.rows]
        action = rng.choice(["add", "add", "add", "set", "tag", "resolve", "remove", "purge"])
        if action == "add" or not ids:
            args = (rng.choice(["a", "b\nc", "caf\u00e9", '"q"']), rng.randint(1, 5),
                    rng.sample(tag_pool, rng.randint(0, 3)), rng.choice([None, 0, 1, 2, 3, -1]))
            self.assertEqual(store.add(*args), model.add(*args))
            return
        i = rng.choice(ids)
        row = model.row(i)
        if action == "set":
            tags = rng.sample(tag_pool, rng.randint(0, 3))
            store.set_tags(i, tags)
            row["tags"] = tags
        elif action == "tag":
            tag = rng.choice(tag_pool)
            store.add_tag(i, tag)
            if tag not in row["tags"]:
                row["tags"].append(tag)
        elif action == "resolve":
            self.assertEqual(store.resolve(i), not row["resolved"])
            row["resolved"] = True
        elif action == "remove":
            store.remove(i)
            model.rows.remove(row)
        else:
            self.assertEqual(store.purge_resolved(), model.counts()["resolved"])
            model.rows = [r for r in model.rows if not r["resolved"]]


class TrackerRules(TempCase):
    def test_example_1_session(self):
        store = TicketStore()
        self.assertEqual([store.add("Printer is on fire", 5, ["hardware"], 20),
                          store.add("Reset my password", 2, ["account"], 50),
                          store.add("Laptop will not start", 4, ["hardware"])], [1, 2, 3])
        self.assertIs(store.resolve(2), True)
        self.assertEqual(store.ranked(), [1, 3, 2])
        self.assertEqual(store.find_by_tag("hardware"), [1, 3])
        self.assertEqual(store.due_before(30), [1])
        self.assertEqual(store.counts(), {"open": 2, "resolved": 1})
        self.assertEqual(store.get(3), {"id": 3, "title": "Laptop will not start", "priority": 4,
                                        "tags": ["hardware"], "due": None, "resolved": False})

    def test_ids_are_never_used_twice(self):
        store = fill(TicketStore())
        store.remove(1)
        self.assertEqual(store.add("new"), 4)
        self.assertEqual(store.get(3)["title"], "Laptop will not start")
        store.remove(4)
        self.assertEqual(store.add("newer"), 5)

    def test_tags_are_not_shared(self):
        store = TicketStore()
        a, b = store.add("a"), store.add("b")
        store.add_tag(a, "x")
        self.assertEqual(store.get(b)["tags"], [])
        self.assertEqual(store.get(store.add("c"))["tags"], [])
        mine = ["y"]
        d = store.add("d", tags=mine)
        mine.append("z")
        self.assertEqual(store.get(d)["tags"], ["y"])
        store.set_tags(d, mine)
        mine.clear()
        self.assertEqual(store.get(d)["tags"], ["y", "z"])

    def test_get_returns_a_copy(self):
        store = fill(TicketStore())
        ticket = store.get(1)
        ticket["title"] = "changed"
        ticket["tags"].append("oops")
        self.assertEqual(store.get(1)["title"], "Printer is on fire")
        self.assertEqual(store.get(1)["tags"], ["hardware"])

    def test_tag_lookup_follows_changes(self):
        store = fill(TicketStore())
        store.set_tags(1, ["safety", "urgent", "safety"])
        self.assertEqual(store.get(1)["tags"], ["safety", "urgent"])
        self.assertEqual(store.find_by_tag("hardware"), [3])
        self.assertEqual(store.find_by_tag("safety"), [1])
        store.remove(3)
        self.assertEqual(store.find_by_tag("hardware"), [])
        self.assertEqual(store.find_by_tag("never used"), [])
        store.add_tag(1, "safety")
        self.assertEqual(store.get(1)["tags"], ["safety", "urgent"])

    def test_replaced_tags_are_forgotten(self):
        store = fill(TicketStore())
        store.set_tags(1, ["safety"])
        self.assertEqual(store.find_by_tag("hardware"), [3])
        store.set_tags(1, [])
        self.assertEqual(store.find_by_tag("safety"), [])

    def test_older_ticket_wins_a_tie(self):
        store = TicketStore()
        for priority in (3, 3, 4, 3):
            store.add("t", priority)
        self.assertEqual(store.ranked(), [3, 1, 2, 4])

    def test_first_page_and_last_page(self):
        store = TicketStore()
        for priority in (5, 4, 3, 2, 1):
            store.add("t", priority)
        self.assertEqual([store.page(n, 2) for n in (1, 2, 3, 4)], [[1, 2], [3, 4], [5], []])

    def test_ranked_ties_and_pages(self):
        store = TicketStore()
        for priority in (3, 5, 3, 5, 1):
            store.add("t", priority)
        self.assertEqual(store.ranked(), [2, 4, 1, 3, 5])
        self.assertEqual([store.page(n, 2) for n in (1, 2, 3, 4)], [[2, 4], [1, 3], [5], []])
        for number, size in ((0, 2), (-1, 2), (1, 0), (1, -1), (1.0, 2), (True, 2)):
            with self.assertRaises(ValueError):
                store.page(number, size)

    def test_due_before_boundaries(self):
        store = TicketStore()
        for due in (0, 9, 10, 11, None, -5):
            store.add("t", due=due)
        self.assertEqual(store.due_before(10), [1, 2, 6])
        self.assertEqual(store.due_before(0), [6])
        store.resolve(1)
        self.assertEqual(store.due_before(10), [2, 6])

    def test_resolve_twice_counts_once(self):
        store = fill(TicketStore())
        self.assertIs(store.resolve(1), True)
        self.assertIs(store.resolve(1), False)
        self.assertEqual(store.counts(), {"open": 2, "resolved": 1})
        store.remove(1)
        self.assertEqual(store.counts(), {"open": 2, "resolved": 0})

    def test_purge(self):
        store = fill(TicketStore())
        self.assertEqual(store.purge_resolved(), 0)
        store.resolve(1)
        store.resolve(3)
        self.assertEqual(store.purge_resolved(), 2)
        self.assertEqual(store.ranked(), [2])
        self.assertEqual(store.find_by_tag("hardware"), [])
        self.assertEqual(store.counts(), {"open": 1, "resolved": 0})

    def test_bad_arguments_change_nothing(self):
        store = fill(TicketStore())
        before = view(store)
        for kwargs in ({"title": ""}, {"title": None}, {"title": "t", "priority": 0},
                       {"title": "t", "priority": 6}, {"title": "t", "priority": True},
                       {"title": "t", "priority": 2.0}, {"title": "t", "tags": "abc"},
                       {"title": "t", "tags": [""]}, {"title": "t", "tags": [1]},
                       {"title": "t", "due": "5"}, {"title": "t", "due": 1.5}):
            with self.subTest(kwargs), self.assertRaises(ValueError):
                store.add(**kwargs)
        with self.assertRaises(ValueError):
            store.set_tags(1, ["ok", ""])
        with self.assertRaises(ValueError):
            store.add_tag(1, "")
        for bad in (0, -1, 4):
            for call in (store.get, store.resolve, store.remove):
                with self.assertRaises(KeyError):
                    call(bad)
            with self.assertRaises(KeyError):
                store.set_tags(bad, ["x"])
            with self.assertRaises(KeyError):
                store.add_tag(bad, "x")
        self.assertEqual(view(store), before)
        self.assertEqual(store.add("next"), 4)

    def test_arguments_of_the_wrong_type(self):
        store = fill(TicketStore())
        before = view(store)
        for tags in (None, 5, b"ab", [None], [["a"]]):
            with self.subTest(tags=tags):
                with self.assertRaises(ValueError):
                    store.add("t", tags=tags)
                with self.assertRaises(ValueError):
                    store.set_tags(1, tags)
        for time in ("5", None, 1.5, True):
            for target in (store, TicketStore()):  # An empty store must complain as well.
                with self.subTest(time=time), self.assertRaises(ValueError):
                    target.due_before(time)
        for tag in ("", None, 1, ["hardware"]):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                store.find_by_tag(tag)
        for bad in ("1", None, [1], {}):
            for call in (store.get, store.resolve, store.remove):
                with self.subTest(bad=bad), self.assertRaises(KeyError):
                    call(bad)
        self.assertEqual(view(store), before)

    def test_tags_from_a_generator_reach_the_index(self):
        store = fill(TicketStore())
        store.set_tags(1, (tag for tag in ["n", "m", "n"]))
        self.assertEqual(store.get(1)["tags"], ["n", "m"])
        self.assertEqual((store.find_by_tag("n"), store.find_by_tag("m")), ([1], [1]))

    def test_random_sessions_match_the_model(self):
        rng = random.Random(22)
        pool = ["p", "q", "r", "s"]
        for round_number in range(60):
            store, model = TicketStore(), Model()
            for _ in range(40):
                self.random_step(rng, store, model, pool)
                self.compare(store, model, pool, rng.randint(-1, 4))
            path = self.folder / "s.dat"
            store.save(path)
            store = load_store(path)
            self.compare(store, model, pool, 2)
            self.assertEqual(store.add("after", 1, [], None), model.next_id)


class SaveAndLoad(TempCase):
    def test_example_2_round_trip_keeps_the_next_id(self):
        store = fill(TicketStore())
        store.resolve(2)
        store.remove(3)
        path = self.folder / "tickets.dat"
        store.save(path)
        again = load_store(str(path))
        self.assertEqual(view(again), view(store))
        self.assertEqual(again.add("new"), 4)
        self.assertEqual(again.find_by_tag("hardware"), [1])

    def test_empty_store_and_odd_text(self):
        path = self.folder / "tickets.dat"
        TicketStore().save(path)
        store = load_store(path)
        self.assertEqual(store.ranked(), [])
        store.add('line\nbreak "quoted" \u00e9 \U0001f525 \x00', tags=["a b", "\u4e2d"], due=-7)
        store.save(path)
        self.assertEqual(view(load_store(path)), view(store))

    def test_loaded_store_is_independent(self):
        store = fill(TicketStore())
        path = self.folder / "tickets.dat"
        store.save(path)
        again = load_store(path)
        again.remove(1)
        self.assertEqual(len(store.ranked()), 3)
        self.assertEqual(len(load_store(path).ranked()), 3)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_store(self.folder / "none.dat")

    def test_every_cut_and_every_changed_byte_is_refused(self):
        path = self.folder / "tickets.dat"
        fill(TicketStore()).save(path)
        good = path.read_bytes()
        for length in range(len(good)):
            path.write_bytes(good[:length])
            with self.assertRaises(CorruptDataError):
                load_store(path)
        for i in range(len(good)):
            for flip in (1, 32, 128):
                path.write_bytes(good[:i] + bytes([good[i] ^ flip]) + good[i + 1:])
                with self.assertRaises(CorruptDataError):
                    load_store(path)
        self.assertTrue(issubclass(CorruptDataError, ValueError))

    def test_failed_save_keeps_the_old_file(self):
        store = fill(TicketStore())
        path = self.folder / "tickets.dat"
        store.save(path)
        good = path.read_bytes()
        store.add("one more")
        for name in ("fsync", "replace"):
            with self.subTest(name), mock.patch.object(os, name, side_effect=OSError("disk")):
                with self.assertRaises(OSError):
                    store.save(path)
            self.assertEqual(path.read_bytes(), good)
            self.assertEqual([p.name for p in self.folder.iterdir()], ["tickets.dat"])
        store.save(path)
        self.assertEqual(len(load_store(path).ranked()), 4)

    def test_bytes_are_flushed_before_the_file_takes_its_name(self):
        path = self.folder / "tickets.dat"
        events = []
        real_sync, real_replace = os.fsync, os.replace
        with mock.patch.object(os, "fsync", lambda f: (events.append("sync"), real_sync(f))[1]), \
                mock.patch.object(os, "replace",
                                  lambda a, b: (events.append("name"), real_replace(a, b))[1]):
            fill(TicketStore()).save(path)
        self.assertIn("name", events)
        self.assertEqual(events[0], "sync")


class Durable(TempCase):
    def open(self):
        store = DurableTicketStore(self.folder / "db")
        self.addCleanup(store.close)
        return store

    @property
    def log(self):
        return self.folder / "db" / LOG_NAME

    @property
    def snapshot(self):
        return self.folder / "db" / SNAPSHOT_NAME

    def test_example_3_reopen_without_save(self):
        store = fill(self.open())
        store.resolve(2)
        store.remove(3)
        before = view(store)
        # The first object is never closed, which is what a killed process looks like.
        again = self.open()
        self.assertEqual(view(again), before)
        self.assertEqual(again.add("new"), 4)

    def test_every_change_is_flushed(self):
        store = fill(self.open())
        steps = [lambda: store.add("x"), lambda: store.set_tags(1, ["n"]),
                 lambda: store.add_tag(1, "m"), lambda: store.resolve(1),
                 lambda: store.remove(2), lambda: store.purge_resolved(), lambda: store.checkpoint()]
        real = os.fsync
        for step in steps:
            with mock.patch.object(os, "fsync", side_effect=real) as sync:
                step()
            self.assertGreaterEqual(sync.call_count, 1)

    def test_a_cut_at_every_byte_of_the_last_change(self):
        store = fill(self.open())
        store.resolve(1)
        store.resolve(2)
        old, old_view = self.log.read_bytes(), view(store)
        self.assertEqual(store.purge_resolved(), 2)
        new, new_view = self.log.read_bytes(), view(store)
        store.close()
        self.assertTrue(new.startswith(old) and len(new) > len(old))
        for length in range(len(old), len(new) + 1):
            self.log.write_bytes(new[:length])
            with self.open() as again:
                self.assertEqual(view(again), new_view if length == len(new) else old_view)
                self.assertEqual(again.add("next"), 4)
            with self.open() as again:  # The next change must not touch the torn bytes.
                self.assertEqual(again.get(4)["title"], "next")

    def test_a_changed_byte_in_a_confirmed_change_is_refused(self):
        fill(self.open()).close()
        good = self.log.read_bytes()
        for i in range(len(good) - 1):
            self.log.write_bytes(good[:i] + bytes([good[i] ^ 1]) + good[i + 1:])
            with self.assertRaises(CorruptDataError):
                self.open()
        self.log.write_bytes(good)
        self.assertEqual(len(self.open().ranked()), 3)

    def test_a_lost_change_in_the_middle_is_refused(self):
        fill(self.open()).close()
        lines = self.log.read_bytes().splitlines(keepends=True)
        self.assertEqual(len(lines), 3)
        for broken in (lines[1:], [lines[0], lines[2]], [lines[1], lines[0], lines[2]]):
            self.log.write_bytes(b"".join(broken))
            with self.assertRaises(CorruptDataError):
                self.open()

    def test_a_gap_among_changes_that_the_snapshot_holds_is_refused(self):
        store = fill(self.open())
        lines = self.log.read_bytes().splitlines(keepends=True)
        store.checkpoint()
        store.close()
        self.log.write_bytes(lines[0] + lines[2])
        with self.assertRaises(CorruptDataError):
            self.open()

    def test_checkpoint_shrinks_the_log_and_keeps_the_state(self):
        store = fill(self.open())
        store.remove(3)
        before = view(store)
        store.checkpoint()
        self.assertEqual(self.log.stat().st_size, 0)
        again = self.open()
        self.assertEqual(view(again), before)
        self.assertEqual(again.add("new"), 4)
        self.assertEqual(self.open().ranked(), [1, 4, 2])

    def test_crash_between_snapshot_and_log_cut(self):
        store = fill(self.open())
        store.set_tags(1, ["later"])
        store.remove(2)
        old_log, before = self.log.read_bytes(), view(store)
        store.checkpoint()
        store.close()
        self.log.write_bytes(old_log)  # The snapshot is new and the log was not cut yet.
        with self.open() as again:
            self.assertEqual(view(again), before)
            self.assertEqual(again.add("new"), 4)
        self.assertEqual(self.open().ranked(), [1, 3, 4])

    def test_short_old_log_under_a_newer_snapshot(self):
        # The snapshot holds changes 1 to 3, and the old log was cut at every possible place.
        store = fill(self.open())
        old_log, before = self.log.read_bytes(), view(store)
        store.checkpoint()
        store.close()
        snapshot = self.snapshot.read_bytes()
        for length in range(len(old_log) + 1):
            self.snapshot.write_bytes(snapshot)
            self.log.write_bytes(old_log[:length])
            with self.open() as again:
                self.assertEqual(view(again), before)
                self.assertEqual(again.add("new"), 4)
            with self.open() as again:  # The confirmed change must still be readable.
                self.assertEqual(again.get(4)["title"], "new")

    def test_failed_checkpoint_loses_nothing(self):
        store = fill(self.open())
        before = view(store)
        with mock.patch.object(os, "replace", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                store.checkpoint()
        self.assertEqual(view(store), before)
        self.assertEqual(view(self.open()), before)

    def test_failed_write_changes_nothing(self):
        store = fill(self.open())
        before = view(store)
        with mock.patch.object(os, "fsync", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                store.resolve(1)
        self.assertEqual(view(store), before)
        with self.assertRaises(RuntimeError):
            store.add("refused")
        again = self.open()
        self.assertEqual(view(again), before)
        self.assertIs(again.resolve(1), True)

    def test_failed_write_right_after_a_checkpoint(self):
        store = fill(self.open())
        store.checkpoint()
        before = view(store)
        with mock.patch.object(os, "fsync", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                store.resolve(1)
        self.assertEqual(view(self.open()), before)

    def test_missing_files_are_refused(self):
        store = fill(self.open())
        store.checkpoint()
        store.close()
        log = self.log.read_bytes()
        self.log.unlink()
        with self.assertRaises(CorruptDataError):
            self.open()
        self.log.write_bytes(log)
        self.snapshot.unlink()
        with self.assertRaises(CorruptDataError):
            self.open()

    def test_close(self):
        with self.open() as store:
            fill(store)
        store.close()
        self.assertEqual(store.ranked(), [1, 3, 2])
        for call in (lambda: store.add("x"), lambda: store.remove(1), store.checkpoint):
            with self.assertRaises(RuntimeError):
                call()
        self.assertEqual(self.open().ranked(), [1, 3, 2])

    def test_bad_arguments_never_reach_the_file(self):
        store = fill(self.open())
        size = self.log.stat().st_size
        with self.assertRaises(ValueError):
            store.add("t", priority=9)
        with self.assertRaises(KeyError):
            store.remove(0)
        self.assertEqual(self.log.stat().st_size, size)
        store.remove(True)  # True == 1, and the file must still open afterward.
        self.assertEqual(self.open().ranked(), [3, 2])

    def test_random_sessions_with_crashes(self):
        rng = random.Random(2022)
        pool = ["p", "q", "r"]
        for number in range(6):
            folder = self.folder / f"r{number}"
            store, model = DurableTicketStore(folder), Model()
            for _ in range(60):
                self.random_step(rng, store, model, pool)
                chance = rng.random()
                if chance < 0.1:
                    store.checkpoint()
                if chance > 0.8:
                    if rng.random() < 0.5:  # Half of a record that was never confirmed.
                        with open(folder / LOG_NAME, "ab") as file:
                            file.write(b'12345678 {"n":')
                    store.close()
                    store = DurableTicketStore(folder)
                self.compare(store, model, pool, 2)
            store.close()


if __name__ == "__main__":
    unittest.main()
