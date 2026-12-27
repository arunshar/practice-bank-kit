"""Tests for h026. They import only from the module `solution`."""
import random
import unittest

from solution import HistoryParcelStore, ParcelStore, SnapshotParcelStore, TtlParcelStore

TIMED = (TtlParcelStore, HistoryParcelStore, SnapshotParcelStore)
EVERY = (ParcelStore,) + TIMED


def listing(store, t, parcel="p1", prefix=None):
    if prefix is None:
        return store.list_attr_by_parcel_id(t, parcel)
    return store.list_attr_by_parcel_id_with_attr_prefix(t, parcel, prefix)


class NaiveStore:
    """Brute force: keep every event, and rebuild the full state by replay for each question."""

    def __init__(self):
        self.events = []  # (time, kind, payload) in call order

    def state(self, at, events=None):
        """Every live (parcel, attr) -> (value, end) at time at. The end is None when permanent."""
        events = self.events if events is None else events
        cells = {}
        for index, (t, kind, payload) in enumerate(events):
            if t > at:
                break
            if kind == "write":
                parcel, attr, value, ttl = payload
                cells[(parcel, attr)] = (value, t + ttl if ttl else None)
            elif kind == "restore":
                saves = [j for j in range(index)
                         if events[j][1] == "backup" and events[j][0] <= payload]
                if saves:
                    saved_at = events[saves[-1]][0]
                    cells = {c: (v, None if end is None else end + t - saved_at)
                             for c, (v, end) in self.state(saved_at, events[:saves[-1]]).items()}
        return {c: (v, end) for c, (v, end) in cells.items() if end is None or at < end}

    def get(self, at, parcel, attr):
        return self.state(at).get((parcel, attr), (None, None))[0]

    def listing(self, at, parcel, prefix=""):
        pairs = sorted((a, v) for (p, a), (v, _) in self.state(at).items()
                       if p == parcel and a[:len(prefix)] == prefix)
        return [a + "(" + v + ")" for a, v in pairs]


class QuestionExamples(unittest.TestCase):
    def test_example_1_single_attributes(self):
        for cls in EVERY:
            with self.subTest(cls=cls.__name__):
                s = cls()
                self.assertIsNone(s.set(1, "p1", "status", "packed"))
                self.assertEqual(s.get(2, "p1", "status"), "packed")
                self.assertIsNone(s.set(3, "p1", "status", "shipped"))
                self.assertIs(s.update_if_match(4, "p1", "status", "packed", "lost"), False)
                self.assertEqual(s.get(5, "p1", "status"), "shipped")
                self.assertIs(s.update_if_match(6, "p1", "status", "shipped", "delivered"), True)
                self.assertEqual(s.get(7, "p1", "status"), "delivered")
                self.assertIsNone(s.get(8, "p1", "weight"))
                self.assertIs(s.update_if_match(9, "p2", "status", "a", "b"), False)
                self.assertIsNone(s.get(10, "p2", "status"))

    def test_example_2_listings(self):
        for cls in EVERY:
            with self.subTest(cls=cls.__name__):
                s = cls()
                s.set(1, "p1", "weight", "5kg")
                s.set(2, "p1", "status", "packed")
                s.set(3, "p1", "state", "MN")
                self.assertEqual(listing(s, 4), ["state(MN)", "status(packed)", "weight(5kg)"])
                self.assertEqual(listing(s, 5, prefix="sta"), ["state(MN)", "status(packed)"])
                self.assertEqual(listing(s, 6, prefix="status"), ["status(packed)"])
                self.assertEqual(listing(s, 7, prefix="z"), [])
                self.assertEqual(listing(s, 8, parcel="p9"), [])

    def test_example_3_expiry(self):
        for cls in TIMED:
            with self.subTest(cls=cls.__name__):
                s = cls()
                self.assertIsNone(s.set(10, "p1", "code", "A7", 5))
                s.set(10, "p1", "city", "Reno", 0)
                self.assertEqual(s.get(14, "p1", "code"), "A7")
                self.assertEqual(listing(s, 14), ["city(Reno)", "code(A7)"])
                self.assertIsNone(s.get(15, "p1", "code"))
                self.assertEqual(listing(s, 15), ["city(Reno)"])
                self.assertEqual(listing(s, 15, prefix="co"), [])
                self.assertIs(s.update_if_match(16, "p1", "code", "A7", "B8", 0), False)
                self.assertIsNone(s.get(16, "p1", "code"))

    def test_example_4_updates_change_the_lifetime(self):
        for cls in TIMED:
            with self.subTest(cls=cls.__name__):
                s = cls()
                s.set(20, "p2", "code", "A7", 5)
                self.assertIs(s.update_if_match(24, "p2", "code", "A7", "B8", 0), True)
                self.assertEqual(s.get(25, "p2", "code"), "B8")
                self.assertIs(s.update_if_match(1000, "p2", "code", "B8", "C9", 3), True)
                self.assertEqual(s.get(1002, "p2", "code"), "C9")
                self.assertIsNone(s.get(1003, "p2", "code"))
                s.set(1004, "p2", "code", "D1", 0)
                self.assertEqual(s.get(1004, "p2", "code"), "D1")

    def test_example_5_read_in_the_past(self):
        s = HistoryParcelStore()
        s.set(5, "p1", "city", "Reno", 0)
        self.assertIs(s.update_if_match(10, "p1", "city", "Reno", "Elko", 5), True)
        s.set(20, "p1", "city", "Boise", 0)
        for at, value in ((4, None), (5, "Reno"), (9, "Reno"), (10, "Elko"), (14, "Elko"),
                          (15, None), (19, None), (20, "Boise"), (21, "Boise")):
            with self.subTest(at=at):
                self.assertEqual(s.get_at(21, "p1", "city", at), value)

    def test_example_6_backup_and_restore(self):
        s = SnapshotParcelStore()
        s.set(1, "p1", "code", "A7", 10)
        self.assertEqual(s.backup(4), 1)
        s.set(5, "p1", "code", "B8", 0)
        self.assertIs(s.restore(100, 50), True)
        self.assertEqual(s.get(106, "p1", "code"), "A7")
        self.assertIsNone(s.get(107, "p1", "code"))
        self.assertIs(s.restore(108, 3), False)


class EdgeCases(unittest.TestCase):
    def test_timestamps_have_no_effect_on_levels_1_and_2(self):
        s = ParcelStore()
        s.set(100, "p1", "a", "new")
        self.assertEqual(s.get(1, "p1", "a"), "new")
        s.set(50, "p1", "a", "newest")
        self.assertEqual(s.get(100, "p1", "a"), "newest")

    def test_empty_value_is_a_value(self):
        for cls in EVERY:
            with self.subTest(cls=cls.__name__):
                s = cls()
                self.assertIs(s.update_if_match(1, "p1", "a", "", "x"), False)
                s.set(1, "p1", "a", "")
                self.assertEqual(s.get(1, "p1", "a"), "")
                self.assertEqual(listing(s, 1), ["a()"])
                self.assertIs(s.update_if_match(1, "p1", "a", "", "x"), True)
                self.assertEqual(s.get(1, "p1", "a"), "x")

    def test_match_is_exact(self):
        for cls in EVERY:
            s = cls()
            s.set(1, "p1", "a", "Red")
            for expected in ("red", "Red ", "Re", "Redd", ""):
                with self.subTest(cls=cls.__name__, expected=expected):
                    self.assertIs(s.update_if_match(1, "p1", "a", expected, "x"), False)
            self.assertEqual(s.get(1, "p1", "a"), "Red")

    def test_order_is_by_name_and_not_by_the_finished_text(self):
        for cls in EVERY:
            with self.subTest(cls=cls.__name__):
                s = cls()
                for name in ("a2", "a!", "b", "a", "B", "a10"):
                    s.set(1, "p1", name, "1")
                self.assertEqual(listing(s, 1),
                                 ["B(1)", "a(1)", "a!(1)", "a10(1)", "a2(1)", "b(1)"])

    def test_prefix_is_literal_and_matches_only_the_start(self):
        for cls in EVERY:
            with self.subTest(cls=cls.__name__):
                s = cls()
                for name in ("a.c", "abc", "xa"):
                    s.set(1, "p1", name, "1")
                self.assertEqual(listing(s, 1, prefix="a."), ["a.c(1)"])
                self.assertEqual(listing(s, 1, prefix="a"), ["a.c(1)", "abc(1)"])
                self.assertEqual(listing(s, 1, prefix=""), ["a.c(1)", "abc(1)", "xa(1)"])
                self.assertEqual(listing(s, 1, prefix="abcd"), [])

    def test_parcels_do_not_mix(self):
        for cls in EVERY:
            with self.subTest(cls=cls.__name__):
                s = cls()
                s.set(1, "p", "1a", "x")
                s.set(1, "p1", "a", "y")
                self.assertEqual(listing(s, 1, "p"), ["1a(x)"])
                self.assertEqual(listing(s, 1, "p1"), ["a(y)"])
                self.assertIs(s.update_if_match(1, "p", "a", "y", "z"), False)

    def test_missing_ttl_means_permanent(self):
        s = TtlParcelStore()
        s.set(1, "p1", "a", "x", 5)
        s.set(2, "p1", "a", "y")
        s.set(2, "p1", "b", "x", 5)
        self.assertIs(s.update_if_match(3, "p1", "b", "x", "y"), True)
        self.assertEqual(listing(s, 10**9), ["a(y)", "b(y)"])

    def test_a_write_restarts_the_lifetime(self):
        s = TtlParcelStore()
        s.set(0, "p1", "a", "x", 5)
        self.assertIs(s.update_if_match(4, "p1", "a", "x", "x", 5), True)
        self.assertEqual(s.get(8, "p1", "a"), "x")
        s.set(8, "p1", "a", "x", 1)
        self.assertEqual(s.get(8, "p1", "a"), "x")
        self.assertIsNone(s.get(9, "p1", "a"))

    def test_a_failed_update_keeps_the_lifetime(self):
        s = TtlParcelStore()
        s.set(0, "p1", "a", "x", 5)
        self.assertIs(s.update_if_match(3, "p1", "a", "wrong", "y", 0), False)
        self.assertEqual(s.get(4, "p1", "a"), "x")
        self.assertIsNone(s.get(5, "p1", "a"))

    def test_update_at_the_expiry_time_fails(self):
        for seen_by_listing in (False, True):
            with self.subTest(seen_by_listing=seen_by_listing):
                s = TtlParcelStore()
                s.set(0, "p1", "a", "x", 5)
                if seen_by_listing:
                    self.assertEqual(listing(s, 5), [])
                self.assertIs(s.update_if_match(5, "p1", "a", "x", "y", 0), False)
                self.assertEqual(listing(s, 5), [])

    def test_reads_do_not_extend_the_lifetime(self):
        s = TtlParcelStore()
        s.set(0, "p1", "a", "x", 3)
        s.get(2, "p1", "a")
        listing(s, 2)
        self.assertIsNone(s.get(3, "p1", "a"))

    def test_history_ties_failed_updates_and_dropped_records(self):
        s = HistoryParcelStore()
        s.set(3, "p1", "a", "x")
        s.set(3, "p1", "a", "y", 2)
        self.assertIs(s.update_if_match(4, "p1", "a", "x", "z"), False)
        self.assertEqual(listing(s, 9), [])
        self.assertEqual(s.get_at(9, "p1", "a", 3), "y")
        self.assertEqual(s.get_at(9, "p1", "a", 4), "y")
        self.assertIsNone(s.get_at(9, "p1", "a", 5))
        self.assertIsNone(s.get_at(9, "p2", "a", 5))

    def test_backup_counts_live_parcels_and_is_independent(self):
        s = SnapshotParcelStore()
        self.assertEqual(s.backup(0), 0)
        s.set(1, "p1", "a", "x")
        s.set(1, "p2", "a", "x", 2)
        self.assertEqual(s.backup(3), 1)
        for t in (5, 7):
            s.set(t, "p1", "a", "changed")
            s.set(t, "p3", "a", "new")
            self.assertIs(s.restore(t, 4), True)
            self.assertEqual(listing(s, t), ["a(x)"])
            self.assertEqual(listing(s, t, "p2"), [])
            self.assertEqual(listing(s, t, "p3"), [])
        self.assertIs(s.restore(8, 0), True)
        self.assertEqual(listing(s, 8), [])

    def test_the_last_backup_wins_at_equal_times(self):
        s = SnapshotParcelStore()
        s.set(1, "p1", "a", "x")
        s.backup(2)
        s.set(2, "p1", "a", "y")
        s.backup(2)
        s.set(3, "p1", "a", "z")
        self.assertIs(s.restore(4, 2), True)
        self.assertEqual(s.get(4, "p1", "a"), "y")


class Adversarial(unittest.TestCase):
    def test_non_ascii_names_values_and_brackets(self):
        for cls in EVERY:
            with self.subTest(cls=cls.__name__):
                s = cls()
                for name, value in (("\u0663", "x"), ("3", "y"), ("\u00e9", "a(b)"), ("z", "\u0663")):
                    s.set(1, "p1", name, value)
                self.assertEqual(listing(s, 1),
                                 ["3(y)", "z(\u0663)", "\u00e9(a(b))", "\u0663(x)"])
                self.assertEqual(listing(s, 1, prefix="\u0663"), ["\u0663(x)"])
                self.assertIs(s.update_if_match(1, "p1", "z", "3", "no"), False)

    def test_one_parcel_expires_in_steps(self):
        for cls in TIMED:
            with self.subTest(cls=cls.__name__):
                s = cls()
                for ttl, name in enumerate("abc", start=1):
                    s.set(0, "p1", name, "v", ttl)
                self.assertEqual([listing(s, t) for t in range(4)],
                                 [["a(v)", "b(v)", "c(v)"], ["b(v)", "c(v)"], ["c(v)"], []])
                s.set(3, "p1", "a", "w", 1)  # the emptied parcel can be used again
                self.assertEqual(listing(s, 3), ["a(w)"])

    def test_a_restored_lifetime_can_be_backed_up_again(self):
        s = SnapshotParcelStore()
        s.set(0, "p1", "a", "x", 10)
        s.backup(4)  # 6 units left
        self.assertIs(s.restore(20, 4), True)
        s.backup(25)  # 1 unit left
        self.assertIs(s.restore(40, 25), True)
        self.assertEqual(s.get(40, "p1", "a"), "x")
        self.assertIsNone(s.get(41, "p1", "a"))
        self.assertIs(s.restore(50, 24), True)  # the first backup still has 6 units
        self.assertEqual(s.get(55, "p1", "a"), "x")
        self.assertIsNone(s.get(56, "p1", "a"))


class Validation(unittest.TestCase):
    def test_bad_names_texts_and_timestamps(self):
        for cls in EVERY:
            s = cls()
            bad_calls = [lambda n=n: s.set(1, n, "a", "x") for n in ("", None, 5)]
            bad_calls += [lambda n=n: s.set(1, "p1", n, "x") for n in ("", None, 5)]
            bad_calls += [lambda n=n: s.get(1, n, "a") for n in ("", None)]
            bad_calls += [lambda n=n: s.get(1, "p1", n) for n in ("", None)]
            bad_calls += [lambda n=n: s.update_if_match(1, n, "a", "x", "y") for n in ("", None)]
            bad_calls += [lambda n=n: s.update_if_match(1, "p1", n, "x", "y") for n in ("", None)]
            bad_calls += [
                lambda: s.set(1, "p1", "a", None),
                lambda: s.update_if_match(1, "p1", "a", None, "y"),
                lambda: s.update_if_match(1, "p1", "a", "x", 7),
                lambda: listing(s, 1, ""),
                lambda: s.list_attr_by_parcel_id_with_attr_prefix(1, "p1", None),
            ]
            for t in (-1, 1.0, "1", None, True):
                bad_calls += [
                    lambda t=t: s.set(t, "p1", "a", "x"),
                    lambda t=t: s.get(t, "p1", "a"),
                    lambda t=t: s.update_if_match(t, "p1", "a", "x", "y"),
                    lambda t=t: listing(s, t),
                ]
            for index, call in enumerate(bad_calls):
                with self.subTest(cls=cls.__name__, index=index):
                    with self.assertRaises(ValueError):
                        call()
            self.assertEqual(listing(s, 0), [])

    def test_a_rejected_call_changes_nothing(self):
        for cls in TIMED:
            s = cls()
            s.set(5, "p1", "a", "x", 10)
            for ttl in (-1, 1.5, "3", None, True):
                with self.subTest(cls=cls.__name__, ttl=ttl):
                    with self.assertRaises(ValueError):
                        s.set(9, "p1", "a", "y", ttl)
                    with self.assertRaises(ValueError):
                        s.update_if_match(9, "p1", "a", "x", "y", ttl)
            self.assertEqual(s.get(5, "p1", "a"), "x")  # the clock is still at 5

    def test_time_cannot_go_back_after_any_method(self):
        moves = (
            lambda s: s.set(7, "p1", "a", "x"),
            lambda s: s.get(7, "p1", "a"),
            lambda s: s.update_if_match(7, "p1", "a", "no", "x"),
            lambda s: listing(s, 7),
            lambda s: listing(s, 7, prefix="a"),
        )
        for index, move in enumerate(moves):
            with self.subTest(index=index):
                s = TtlParcelStore()
                move(s)
                with self.assertRaises(ValueError):
                    s.get(6, "p1", "a")
                s.get(7, "p1", "a")

    def test_level_4_arguments(self):
        h = HistoryParcelStore()
        h.set(2, "p1", "a", "x")
        for at in (10, -1, True, None):
            with self.subTest(at=at), self.assertRaises(ValueError):
                h.get_at(9, "p1", "a", at)
        with self.assertRaises(ValueError):
            h.get_at(1, "p1", "a", 0)
        self.assertEqual(h.get(2, "p1", "a"), "x")
        s = SnapshotParcelStore()
        s.backup(2)
        for target in (10, -1, True, None):
            with self.subTest(target=target), self.assertRaises(ValueError):
                s.restore(9, target)
        with self.assertRaises(ValueError):
            s.backup(1)
        self.assertEqual(s.backup(2), 0)


class Randomized(unittest.TestCase):
    PARCELS = ("p", "p1", "q")
    ATTRS = ("a", "ab", "b")
    VALUES = ("x", "y", "")

    def run_one(self, rng, cls):
        s, naive, t = cls(), NaiveStore(), 0
        for _ in range(40):
            t += rng.choice((0, 0, 1, 1, 2, 4))
            parcel, attr = rng.choice(self.PARCELS), rng.choice(self.ATTRS)
            value, ttl = rng.choice(self.VALUES), rng.choice((0, 1, 2, 3, 5, 8))
            op = rng.choice(("set", "set", "update", "update", "get", "list", "backup", "restore"))
            if op == "set":
                s.set(t, parcel, attr, value, ttl)
                naive.events.append((t, "write", (parcel, attr, value, ttl)))
            elif op == "update":
                expected = rng.choice(self.VALUES)
                matches = naive.get(t, parcel, attr) == expected
                self.assertIs(s.update_if_match(t, parcel, attr, expected, value, ttl), matches)
                if matches:
                    naive.events.append((t, "write", (parcel, attr, value, ttl)))
            elif op == "get":
                self.assertEqual(s.get(t, parcel, attr), naive.get(t, parcel, attr))
            elif op == "list":
                prefix = rng.choice(("", "a", "ab", "z"))
                self.assertEqual(listing(s, t, parcel), naive.listing(t, parcel))
                self.assertEqual(listing(s, t, parcel, prefix), naive.listing(t, parcel, prefix))
            elif cls is SnapshotParcelStore and op == "backup":
                self.assertEqual(s.backup(t), len({p for p, _ in naive.state(t)}))
                naive.events.append((t, "backup", None))
            elif cls is SnapshotParcelStore and op == "restore":
                target = rng.randint(0, t)
                exists = any(e[1] == "backup" and e[0] <= target for e in naive.events)
                self.assertIs(s.restore(t, target), exists)
                naive.events.append((t, "restore", target))
        if cls is HistoryParcelStore:
            for parcel in self.PARCELS:
                for attr in self.ATTRS:
                    for at in range(t + 1):
                        self.assertEqual(s.get_at(t, parcel, attr, at), naive.get(at, parcel, attr))

    def test_timed_stores_against_replay(self):
        rng = random.Random(26)
        for cls, rounds in ((TtlParcelStore, 200), (SnapshotParcelStore, 300),
                            (HistoryParcelStore, 60)):
            for case in range(rounds):
                with self.subTest(cls=cls.__name__, case=case):
                    self.run_one(rng, cls)

    def test_levels_1_and_2_against_a_flat_list(self):
        rng = random.Random(27)
        for _ in range(150):
            s, cells = ParcelStore(), []  # cells holds [parcel, attr, value] rows
            for _ in range(30):
                t = rng.randint(0, 50)
                parcel, attr = rng.choice(self.PARCELS), rng.choice(self.ATTRS)
                value, expected = rng.choice(self.VALUES), rng.choice(self.VALUES)
                row = next((c for c in cells if c[:2] == [parcel, attr]), None)
                if rng.random() < 0.5:
                    s.set(t, parcel, attr, value)
                    if row is None:
                        cells.append([parcel, attr, value])
                    else:
                        row[2] = value
                else:
                    matches = row is not None and row[2] == expected
                    self.assertIs(s.update_if_match(t, parcel, attr, expected, value), matches)
                    if matches:
                        row[2] = value
                prefix = rng.choice(("", "a", "ab", "z"))
                rows = sorted((a, v) for p, a, v in cells if p == parcel and a[:len(prefix)] == prefix)
                self.assertEqual(listing(s, t, parcel, prefix), [f"{a}({v})" for a, v in rows])
                self.assertEqual(s.get(t, parcel, attr), dict(
                    (a, v) for p, a, v in cells if p == parcel).get(attr))


if __name__ == "__main__":
    unittest.main()
