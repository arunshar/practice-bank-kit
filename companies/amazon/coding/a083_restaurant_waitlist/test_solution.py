import random
import sys
import threading
import unittest

from solution import FlexibleWaitlist, PartyTooLarge, RestaurantWaitlist


class SlowModel:
    """Restates the rules with one list and full scans."""

    def __init__(self, tables, flexible):
        self.tables = dict(tables)
        self.flexible = flexible
        self.line = []  # (party, size) in arrival order
        self.at = {}  # table -> party

    def table_size(self, size):
        return min(s for s in self.tables.values() if s >= size)

    def join(self, party, size):
        free = [t for t in self.tables if t not in self.at]
        if self.flexible:
            usable = [t for t in free if self.tables[t] >= size]
        else:
            usable = [t for t in free if self.tables[t] == self.table_size(size)]
        if usable:
            table = min(usable, key=lambda t: self.tables[t])  # min keeps the first tie
            self.at[table] = party
            return table
        self.line.append((party, size))
        return None

    def release(self, table):
        del self.at[table]
        seats = self.tables[table]
        chosen = next((e for e in self.line if self.table_size(e[1]) == seats), None)
        if chosen is None and self.flexible:
            chosen = next((e for e in self.line if e[1] <= seats), None)
        if chosen is None:
            return None
        self.line.remove(chosen)
        self.at[table] = chosen[0]
        return chosen[0]

    def leave(self, party):
        before = len(self.line)
        self.line = [e for e in self.line if e[0] != party]
        return len(self.line) < before


class ExampleTests(unittest.TestCase):
    def test_example_1_large_table_skips_earlier_small_party(self):
        w = RestaurantWaitlist({"T2": 2, "T8": 8})
        self.assertEqual(w.join("A", 2), "T2")
        self.assertEqual(w.join("B", 8), "T8")
        for party, size in (("C", 2), ("D", 8), ("E", 8)):
            self.assertIsNone(w.join(party, size))
        self.assertEqual(w.release_table("T8", "B"), "D")
        self.assertEqual(w.waiting(), ["C", "E"])
        self.assertEqual(w.table_of("D"), "T8")
        self.assertEqual(w.party_at("T8"), "D")
        self.assertIsNone(w.table_of("B"))
        self.assertIsNone(w.table_of("C"))

    def test_example_2_large_table_stays_empty(self):
        w = RestaurantWaitlist({"T2": 2, "T8": 8})
        self.assertEqual(w.join("A", 2), "T2")
        self.assertIsNone(w.join("B", 2))
        self.assertEqual(w.join("C", 5), "T8")
        self.assertIsNone(w.release_table("T8", "C"))
        self.assertIsNone(w.party_at("T8"))
        self.assertEqual(w.release_table("T2", "A"), "B")

    def test_example_3_repeated_release_is_refused(self):
        w = RestaurantWaitlist({"T4": 4})
        w.join("A", 4)
        w.join("B", 3)
        self.assertEqual(w.release_table("T4", "A"), "B")
        with self.assertRaises(ValueError):
            w.release_table("T4", "A")
        self.assertEqual(w.party_at("T4"), "B")
        self.assertEqual(w.table_of("B"), "T4")


class RuleTests(unittest.TestCase):
    def test_table_size_boundaries(self):
        for size, table in ((1, "T2"), (2, "T2"), (3, "T4"), (4, "T4"), (5, "T8"), (8, "T8")):
            for cls in (RestaurantWaitlist, FlexibleWaitlist):
                with self.subTest(size=size, cls=cls.__name__):
                    w = cls({"T8": 8, "T2": 2, "T4": 4})
                    self.assertEqual(w.join("A", size), table)

    def test_single_table_size_keeps_plain_arrival_order(self):
        w = RestaurantWaitlist({"T8": 8})
        w.join("A", 8)
        w.join("B", 2)
        w.join("C", 8)
        self.assertEqual(w.release_table("T8", "A"), "B")

    def test_ties_follow_inventory_order(self):
        # The ids are not in alphabetical order on purpose.
        w = RestaurantWaitlist({"Z": 4, "M": 4, "A": 4})
        self.assertEqual([w.join(p, 4) for p in "pqr"], ["Z", "M", "A"])
        w.release_table("A", "r")
        w.release_table("Z", "p")
        self.assertEqual(w.join("s", 4), "Z")
        self.assertEqual(w.join("t", 4), "A")

    def test_too_large(self):
        w = RestaurantWaitlist({"T4": 4})
        with self.assertRaises(PartyTooLarge):
            w.join("A", 5)
        self.assertEqual(w.waiting(), [])
        self.assertEqual(w.join("A", 4), "T4")  # the refused id was not stored
        with self.assertRaises(PartyTooLarge):
            RestaurantWaitlist({}).join("A", 1)
        self.assertTrue(issubclass(PartyTooLarge, ValueError))

    def test_leave(self):
        w = RestaurantWaitlist({"T2": 2})
        w.join("A", 2)
        for party in "BCD":
            w.join(party, 2)
        self.assertTrue(w.leave("B"))
        self.assertFalse(w.leave("B"))
        self.assertFalse(w.leave("A"))  # seated
        self.assertFalse(w.leave("nobody"))
        self.assertEqual(w.table_of("A"), "T2")
        self.assertIsNone(w.join("B", 2))  # returns to the back
        self.assertEqual(w.waiting(), ["C", "D", "B"])
        self.assertEqual(w.release_table("T2", "A"), "C")

    def test_duplicate_party(self):
        w = RestaurantWaitlist({"T2": 2})
        w.join("A", 2)
        w.join("B", 2)
        for party in "AB":
            with self.assertRaises(ValueError):
                w.join(party, 1)
        self.assertEqual(w.waiting(), ["B"])
        w.release_table("T2", "A")
        self.assertIsNone(w.join("A", 2))  # a former guest may return

    def test_bad_release_changes_nothing(self):
        w = RestaurantWaitlist({"T2": 2, "T4": 4})
        w.join("A", 2)
        w.join("B", 2)
        for table, party in (("T9", "A"), ("T4", "A"), ("T2", "B"), ("T2", "X")):
            with self.subTest(table=table, party=party), self.assertRaises(ValueError):
                w.release_table(table, party)
        self.assertEqual(w.party_at("T2"), "A")
        self.assertEqual(w.waiting(), ["B"])

    def test_bad_arguments(self):
        for tables in ({"": 2}, {3: 2}, {"T": 0}, {"T": -2}, {"T": True}, {"T": 2.0}, {"T": "2"}):
            with self.subTest(tables=tables), self.assertRaises(ValueError):
                RestaurantWaitlist(tables)
        w = RestaurantWaitlist({"T2": 2})
        for size in (0, -1, True, 1.0, "1", None):
            with self.subTest(size=size), self.assertRaises(ValueError):
                w.join("A", size)
        for bad in ("", None, 7):
            with self.subTest(bad=bad):
                for call in (
                    lambda: w.join(bad, 1),
                    lambda: w.leave(bad),
                    lambda: w.table_of(bad),
                    lambda: w.party_at(bad),
                    lambda: w.release_table(bad, "A"),
                    lambda: w.release_table("T2", bad),
                ):
                    with self.assertRaises(ValueError):
                        call()
        with self.assertRaises(ValueError):
            w.party_at("T9")
        self.assertEqual(w.join("A", 1), "T2")

    def test_input_and_output_are_not_shared(self):
        tables = {"T2": 2}
        w = RestaurantWaitlist(tables)
        tables["T4"] = 4
        with self.assertRaises(PartyTooLarge):
            w.join("A", 4)
        w.join("A", 2)
        w.join("B", 2)
        w.waiting().clear()
        self.assertEqual(w.waiting(), ["B"])


class FlexibleTests(unittest.TestCase):
    def test_source_example_still_holds(self):
        w = FlexibleWaitlist({"T2": 2, "T8": 8})
        w.join("A", 2)
        w.join("B", 8)
        w.join("C", 2)
        w.join("D", 8)
        self.assertEqual(w.release_table("T8", "B"), "D")
        self.assertEqual(w.release_table("T8", "D"), "C")

    def test_new_party_takes_the_fewest_seats(self):
        w = FlexibleWaitlist({"T8": 8, "T4": 4, "T2": 2})
        self.assertEqual([w.join(p, 1) for p in "ABCD"], ["T2", "T4", "T8", None])

    def test_fallback_takes_earliest_not_largest(self):
        w = FlexibleWaitlist({"T2": 2, "T4": 4, "T8": 8})
        w.join("A", 2)
        w.join("B", 4)
        w.join("C", 8)
        w.join("D", 2)
        w.join("E", 4)
        self.assertEqual(w.release_table("T8", "C"), "D")
        self.assertEqual(w.release_table("T8", "D"), "E")

    def test_small_table_never_takes_a_larger_party(self):
        w = FlexibleWaitlist({"T2": 2, "T4": 4})
        w.join("A", 2)
        w.join("B", 4)
        w.join("C", 3)
        self.assertIsNone(w.release_table("T2", "A"))
        self.assertEqual(w.waiting(), ["C"])


class RandomTests(unittest.TestCase):
    def test_against_slow_model(self):
        rng = random.Random(83)
        for flexible, cls in ((False, RestaurantWaitlist), (True, FlexibleWaitlist)):
            for _ in range(250):
                tables = {f"t{i}": rng.randint(1, 7) for i in rng.sample(range(20), rng.randint(1, 6))}
                fast, slow = cls(tables), SlowModel(tables, flexible)
                biggest, count = max(tables.values()), 0
                for _ in range(80):
                    roll = rng.random()
                    if roll < 0.5:
                        count += 1
                        party, size = f"p{count}", rng.randint(1, biggest)
                        self.assertEqual(fast.join(party, size), slow.join(party, size))
                    elif roll < 0.85 and slow.at:
                        table = rng.choice(sorted(slow.at))
                        self.assertEqual(
                            fast.release_table(table, slow.at[table]), slow.release(table)
                        )
                    elif count:
                        party = f"p{rng.randint(1, count)}"
                        self.assertEqual(fast.leave(party), slow.leave(party))
                    self.assertEqual(fast.waiting(), [p for p, _ in slow.line])
                    self.assertEqual({t: fast.party_at(t) for t in tables},
                                     {t: slow.at.get(t) for t in tables})


class ThreadTests(unittest.TestCase):
    def setUp(self):
        interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, interval)
        sys.setswitchinterval(1e-6)  # switch threads often, to expose races

    def run_threads(self, target, count):
        errors = []
        start = threading.Barrier(count)

        def body(index):
            try:
                start.wait()
                target(index)
            except Exception as error:  # reported in the main thread
                errors.append(error)

        threads = [threading.Thread(target=body, args=(i,)) for i in range(count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])

    def test_no_table_is_given_out_twice(self):
        for _ in range(20):
            tables = {f"t{i}": 2 for i in range(40)}
            w = RestaurantWaitlist(tables)
            seated = []

            def host(index):
                for k in range(15):
                    table = w.join(f"p{index}-{k}", 2)
                    if table is not None:
                        seated.append(table)

            self.run_threads(host, 6)
            self.assertEqual(sorted(seated), sorted(tables))
            self.assertEqual(len(w.waiting()), 6 * 15 - 40)

    def test_same_departure_reported_by_many_hosts(self):
        for _ in range(40):
            w = RestaurantWaitlist({"T": 2})
            w.join("A", 2)
            for party in ("B", "C", "D"):
                w.join(party, 2)
            results = []

            def host(_index):
                try:
                    results.append(w.release_table("T", "A"))
                except ValueError:
                    results.append("refused")

            self.run_threads(host, 6)
            self.assertEqual(sorted(results), ["B"] + ["refused"] * 5)
            self.assertEqual(w.waiting(), ["C", "D"])

    def test_leave_races_with_seating(self):
        for _ in range(100):
            w = RestaurantWaitlist({"T": 2})
            w.join("A", 2)
            w.join("B", 2)
            out = {}

            def act(index):
                if index == 0:
                    out["left"] = w.leave("B")
                else:
                    out["next"] = w.release_table("T", "A")

            self.run_threads(act, 2)
            # Exactly one side wins, and the table agrees with it.
            self.assertEqual(out["next"], None if out["left"] else "B")
            self.assertEqual(w.party_at("T"), out["next"])


class ScaleTests(unittest.TestCase):
    def test_long_line(self):
        w = RestaurantWaitlist({"T2": 2, "T8": 8})
        w.join("a", 2)
        w.join("b", 8)
        n = 50_000
        for i in range(n):
            w.join(f"s{i}", 2)
        for i in range(n):
            w.join(f"g{i}", 8)
        current = "b"
        for i in range(n):  # every small party arrived before all of these
            nxt = w.release_table("T8", current)
            self.assertEqual(nxt, f"g{i}")
            current = nxt
        for i in range(n - 1, 0, -1):
            self.assertTrue(w.leave(f"s{i}"))
        self.assertEqual(w.waiting(), ["s0"])


class AdversarialTests(unittest.TestCase):
    def test_first_party_leaves_and_the_next_one_moves_up(self):
        w = RestaurantWaitlist({"T2": 2, "T8": 8})
        w.join("A", 8)
        for party, size in (("B", 8), ("C", 2), ("D", 7), ("E", 3)):
            w.join(party, size)
        self.assertEqual(w.table_of("C"), "T2")
        self.assertTrue(w.leave("B"))
        self.assertEqual(w.release_table("T8", "A"), "D")
        self.assertTrue(w.leave("E"))
        self.assertIsNone(w.release_table("T8", "D"))
        self.assertEqual(w.join("E", 3), "T8")

    def test_flexible_rejoin_loses_its_place_across_sizes(self):
        w = FlexibleWaitlist({"T1": 1, "T2": 2, "T9": 9})
        for party, size in (("a", 1), ("b", 2), ("c", 9), ("d", 1), ("e", 2)):
            w.join(party, size)
        w.leave("d")
        w.join("d", 1)
        self.assertEqual(w.waiting(), ["e", "d"])
        self.assertEqual(w.release_table("T9", "c"), "e")
        self.assertEqual(w.release_table("T9", "e"), "d")

    def test_flexible_uses_the_largest_table_for_the_smallest_party(self):
        w = FlexibleWaitlist({"T1": 1, "T9": 9})
        self.assertEqual([w.join(p, 1) for p in "abc"], ["T1", "T9", None])
        self.assertEqual(w.release_table("T9", "b"), "c")

    def test_refused_join_keeps_the_free_table(self):
        w = RestaurantWaitlist({"T2": 2, "T3": 2})
        w.join("A", 2)
        with self.assertRaises(ValueError):
            w.join("A", 2)
        self.assertEqual(w.join("B", 2), "T3")


if __name__ == "__main__":
    unittest.main()
