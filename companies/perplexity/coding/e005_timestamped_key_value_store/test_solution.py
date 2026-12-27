import random
import time
import unittest

from solution import BackfillStore, BankLedger, TimestampedStore

BAD_TIMES = (-1, -100, 1.0, "1", None, True)
BAD_NAMES = ("", None, 3)
BAD_VALUES = (None, 3, b"x")


class Replay:
    """Keeps every change call and replays all of them for each read."""

    def __init__(self):
        self.calls = []

    def add(self, timestamp, name, *args):
        self.calls.append((timestamp, len(self.calls), name, args))

    def state(self, timestamp):
        """The whole contents after all changes with time <= timestamp."""
        current = {}
        after = {}  # time -> contents after the last change at that time
        for t, _, name, args in sorted(self.calls, key=lambda c: c[:2]):
            if t > timestamp:
                break
            if name == "set":
                current[args[0]] = args[1]
            elif name == "delete":
                current.pop(args[0], None)
            elif args[0] < t:
                earlier = [u for u in after if u <= args[0]]
                current = dict(after[max(earlier)]) if earlier else {}
            after[t] = dict(current)
        return current


def run_examples(case, store_class, delete_returns):
    def delete(store, key, t, expected):
        case.assertIs(store.delete(key, t), expected if delete_returns else None)

    s = store_class()
    case.assertIsNone(s.set("city", "Oslo", 10))
    s.set("city", "Rome", 20)
    delete(s, "city", 30, True)
    delete(s, "city", 31, False)
    for t, want in ((9, None), (10, "Oslo"), (29, "Rome"), (30, None)):
        case.assertEqual(s.get("city", t), want)

    s = store_class()
    s.set("a", "1", 1)
    s.set("a", "2", 5)
    s.set("b", "9", 6)
    delete(s, "a", 7, True)
    case.assertIsNone(s.restore(10, 5))
    for key, t, want in (("a", 10, "2"), ("b", 10, None), ("a", 8, None), ("b", 9, "9")):
        case.assertEqual(s.get(key, t), want)

    s = store_class()
    s.set("x", "old", 1)
    s.set("x", "new", 2)
    s.restore(3, 1)
    s.set("x", "newer", 4)
    s.restore(5, 3)
    case.assertEqual(s.get("x", 5), "old")
    case.assertEqual(s.get("x", 4), "newer")


class SharedRules:
    """Rules that hold for both stores when changes arrive in time order."""

    store_class = None
    delete_returns = None

    def test_unknown_key_empty_store_and_empty_value(self):
        s = self.store_class()
        self.assertIsNone(s.get("k", 0))
        s.restore(0, 0)
        s.set("k", "", 0)
        self.assertEqual(s.get("k", 0), "")
        self.assertIsNone(s.get("other", 0))
        s.delete("k", 1)
        s.restore(2, 0)
        self.assertEqual(s.get("k", 2), "")

    def test_read_before_first_write_with_several_versions(self):
        s = self.store_class()
        for t in (5, 6, 7):
            s.set("k", "v%d" % t, t)
        self.assertIsNone(s.get("k", 4))
        self.assertEqual(s.get("k", 10 ** 9), "v7")

    def test_ties_follow_call_order(self):
        s = self.store_class()
        s.set("k", "a", 5)
        s.set("k", "b", 5)
        self.assertEqual(s.get("k", 5), "b")
        s.delete("k", 5)
        self.assertIsNone(s.get("k", 5))
        s.set("k", "c", 5)
        self.assertEqual(s.get("k", 5), "c")

    def test_set_and_restore_at_the_same_time(self):
        s = self.store_class()
        s.set("k", "old", 1)
        s.set("k", "new", 5)
        s.restore(5, 1)
        self.assertEqual(s.get("k", 5), "old")
        s.set("k", "after", 5)
        self.assertEqual(s.get("k", 5), "after")
        self.assertEqual(s.get("k", 4), "old")

    def test_restore_uses_the_last_change_at_the_target_time(self):
        s = self.store_class()
        s.set("k", "first", 3)
        s.set("k", "last", 3)
        s.set("k", "later", 4)
        s.restore(6, 3)
        self.assertEqual(s.get("k", 6), "last")
        self.assertEqual(s.get("k", 5), "later")

    def test_restore_to_own_time_changes_nothing(self):
        s = self.store_class()
        s.set("k", "v", 3)
        s.restore(3, 3)
        self.assertEqual(s.get("k", 3), "v")
        s.set("k", "w", 4)
        s.restore(9, 9)
        self.assertEqual(s.get("k", 9), "w")

    def test_restore_before_first_write_empties_the_store(self):
        s = self.store_class()
        s.set("a", "1", 5)
        s.set("b", "2", 6)
        s.restore(8, 4)
        self.assertIsNone(s.get("a", 8))
        self.assertIsNone(s.get("b", 8))
        self.assertEqual(s.get("a", 7), "1")
        s.set("a", "3", 9)
        self.assertEqual(s.get("a", 9), "3")
        self.assertIsNone(s.get("b", 9))

    def test_restore_brings_back_an_absence(self):
        # The target time falls inside a gap, so the key must disappear again.
        s = self.store_class()
        s.set("k", "a", 1)
        s.delete("k", 3)
        s.set("k", "b", 5)
        s.restore(7, 4)
        self.assertEqual([s.get("k", t) for t in (2, 4, 6, 7, 8)], ["a", None, "b", None, None])
        s.restore(8, 6)
        self.assertEqual(s.get("k", 8), "b")

    def test_two_restores_at_the_same_time(self):
        # The second one reads the state before time 9, and the later call wins.
        s = self.store_class()
        for t in (1, 2, 3):
            s.set("k", str(t), t)
        s.restore(9, 1)
        self.assertEqual(s.get("k", 9), "1")
        s.restore(9, 2)
        self.assertEqual(s.get("k", 9), "2")
        self.assertEqual(s.get("k", 8), "3")

    def test_a_restore_can_be_undone(self):
        s = self.store_class()
        s.set("a", "1", 1)
        s.set("a", "2", 2)
        s.restore(5, 1)
        s.restore(6, 4)
        self.assertEqual(s.get("a", 5), "1")
        self.assertEqual(s.get("a", 6), "2")

    def test_bad_arguments(self):
        s = self.store_class()
        s.set("k", "v", 1)
        for bad in BAD_TIMES:
            for call in (lambda: s.set("k", "x", bad), lambda: s.get("k", bad),
                         lambda: s.delete("k", bad), lambda: s.restore(bad, 0),
                         lambda: s.restore(5, bad)):
                with self.assertRaises(ValueError):
                    call()
        for bad in BAD_NAMES:
            for call in (lambda: s.set(bad, "x", 2), lambda: s.get(bad, 2),
                         lambda: s.delete(bad, 2)):
                with self.assertRaises(ValueError):
                    call()
        for bad in BAD_VALUES:
            with self.assertRaises(ValueError):
                s.set("k", bad, 2)
        with self.assertRaises(ValueError):
            s.restore(5, 6)
        self.assertEqual(s.get("k", 100), "v")

    def test_long_chain_of_restores(self):
        s = self.store_class()
        s.set("k", "v", 0)
        for t in range(1, 5001):
            s.restore(t, t - 1)
        self.assertEqual(s.get("k", 5000), "v")

    def check_random(self, ordered):
        rng = random.Random(505)
        for _ in range(250):
            s, brute = self.store_class(), Replay()
            now = 0
            for _ in range(rng.randint(1, 25)):
                now = now + rng.randint(0, 2) if ordered else rng.randint(0, 14)
                key, roll = rng.choice("abc"), rng.random()
                if roll < 0.5:
                    value = rng.choice(["", "p", "q", "r"])
                    s.set(key, value, now)
                    brute.add(now, "set", key, value)
                elif roll < 0.7:
                    present = key in brute.state(now)
                    got = s.delete(key, now)
                    self.assertIs(got, present if self.delete_returns else None)
                    brute.add(now, "delete", key)
                else:
                    target = rng.randint(0, now)
                    s.restore(now, target)
                    brute.add(now, "restore", target)
                if not ordered:
                    t = rng.randint(0, 15)
                    self.assertEqual(s.get(key, t), brute.state(t).get(key))
            for t in range(max(now, 14) + 2):
                want = brute.state(t)
                for key in "abc":
                    self.assertEqual(s.get(key, t), want.get(key), (brute.calls, key, t))

    def test_random_in_order(self):
        self.check_random(ordered=True)


class TimestampedStoreTests(SharedRules, unittest.TestCase):
    store_class = TimestampedStore
    delete_returns = True

    def test_examples(self):
        run_examples(self, self.store_class, self.delete_returns)

    def test_order_rule_covers_the_whole_store(self):
        s = TimestampedStore()
        s.set("a", "1", 5)
        for call in (lambda: s.set("b", "2", 4), lambda: s.delete("a", 4),
                     lambda: s.restore(4, 1)):
            with self.assertRaises(ValueError):
                call()
        self.assertIsNone(s.get("b", 9))
        self.assertEqual(s.get("a", 9), "1")
        s.set("b", "2", 5)
        self.assertEqual(s.get("b", 5), "2")

    def test_calls_without_effect_still_count_for_the_order(self):
        s = TimestampedStore()
        self.assertIs(s.delete("a", 5), False)
        with self.assertRaises(ValueError):
            s.set("a", "1", 4)
        s.restore(8, 8)
        with self.assertRaises(ValueError):
            s.set("a", "1", 7)
        s.set("a", "1", 8)

    def test_reads_and_rejected_calls_do_not_count_for_the_order(self):
        s = TimestampedStore()
        s.get("a", 100)
        for call in (lambda: s.set("a", None, 50), lambda: s.delete("", 50),
                     lambda: s.restore(50, 51)):
            with self.assertRaises(ValueError):
                call()
        s.set("a", "1", 1)
        self.assertEqual(s.get("a", 1), "1")

    def test_delete_after_restore_reports_presence(self):
        s = TimestampedStore()
        s.set("a", "1", 1)
        self.assertIs(s.delete("a", 2), True)
        s.restore(3, 1)
        self.assertIs(s.delete("a", 3), True)
        self.assertIs(s.delete("a", 3), False)

    def test_long_history_is_fast(self):
        s = TimestampedStore()
        n = 60000
        start = time.perf_counter()
        for t in range(n):
            s.set("k", str(t), t)
        for t in range(n):
            self.assertEqual(s.get("k", t), str(t))
        self.assertLess(time.perf_counter() - start, 3)


class BackfillStoreTests(SharedRules, unittest.TestCase):
    store_class = BackfillStore
    delete_returns = False

    def test_examples(self):
        run_examples(self, self.store_class, self.delete_returns)

    def test_late_writes_and_deletes(self):
        s = BackfillStore()
        s.set("k", "late", 20)
        s.set("k", "early", 5)
        s.delete("k", 10)
        for t, want in ((4, None), (5, "early"), (9, "early"), (10, None), (20, "late")):
            self.assertEqual(s.get("k", t), want)

    def test_late_data_around_a_restore(self):
        s = BackfillStore()
        s.restore(10, 5)
        s.set("a", "before target", 4)
        s.set("b", "between", 7)
        self.assertEqual(s.get("a", 10), "before target")
        self.assertEqual(s.get("b", 9), "between")
        self.assertIsNone(s.get("b", 10))
        s.set("a", "at target", 5)
        self.assertEqual(s.get("a", 10), "at target")

    def test_late_restore(self):
        s = BackfillStore()
        s.set("a", "1", 1)
        s.set("a", "2", 5)
        s.set("a", "3", 9)
        s.restore(7, 2)
        for t, want in ((6, "2"), (7, "1"), (8, "1"), (9, "3")):
            self.assertEqual(s.get("a", t), want)

    def test_random_any_order(self):
        self.check_random(ordered=False)

    def test_restore_stays_cheap_with_many_keys(self):
        s = BackfillStore()
        n = 20000
        for i in range(n):
            s.set("k%d" % i, "v", 1)
        start = time.perf_counter()
        for t in range(2, n + 2):
            s.restore(t, 1)
        self.assertEqual(s.get("k7", n + 1), "v")
        self.assertLess(time.perf_counter() - start, 3)


class BankLedgerTests(unittest.TestCase):
    def test_out_of_order_records(self):
        bank = BankLedger()
        self.assertIsNone(bank.add_record("ann", 100, 10))
        bank.add_record("ann", -30, 30)
        bank.add_record("ann", 50, 20)
        bank.add_record("bob", 7, 1)
        for t, want in ((9, 0), (10, 100), (19, 100), (20, 150), (30, 120), (99, 120)):
            self.assertEqual(bank.balance("ann", t), want)
        self.assertEqual(bank.balance("bob", 99), 7)
        self.assertEqual(bank.balance("cy", 99), 0)
        self.assertEqual(bank.records("cy", 0, 99), [])

    def test_ties_ranges_and_negative_balance(self):
        bank = BankLedger()
        bank.add_record("a", 5, 3)
        bank.add_record("a", -9, 3)
        bank.add_record("a", 1, 0)
        self.assertEqual(bank.balance("a", 3), -3)
        self.assertEqual(bank.balance("a", 2), 1)
        self.assertEqual(bank.records("a", 3, 3), [(3, 5), (3, -9)])
        self.assertEqual(bank.records("a", 0, 3), [(0, 1), (3, 5), (3, -9)])
        self.assertEqual(bank.records("a", 1, 2), [])

    def test_bad_arguments(self):
        bank = BankLedger()
        for bad in (0, True, 1.5, "1", None):
            with self.assertRaises(ValueError):
                bank.add_record("a", bad, 1)
        for bad in BAD_TIMES:
            for call in (lambda: bank.add_record("a", 1, bad), lambda: bank.balance("a", bad),
                         lambda: bank.records("a", bad, 5), lambda: bank.records("a", 0, bad)):
                with self.assertRaises(ValueError):
                    call()
        for bad in BAD_NAMES:
            for call in (lambda: bank.add_record(bad, 1, 1), lambda: bank.balance(bad, 1),
                         lambda: bank.records(bad, 0, 1)):
                with self.assertRaises(ValueError):
                    call()
        with self.assertRaises(ValueError):
            bank.records("a", 2, 1)
        self.assertEqual(bank.balance("a", 9), 0)

    def test_late_record_before_everything_shifts_every_balance(self):
        bank = BankLedger()
        for t in (5, 6, 7):
            bank.add_record("a", 1, t)
        bank.add_record("a", 10, 0)
        self.assertEqual([bank.balance("a", t) for t in (0, 4, 5, 6, 7)], [10, 10, 11, 12, 13])

    def test_random_against_a_plain_scan(self):
        rng = random.Random(77)
        for _ in range(200):
            bank, log = BankLedger(), []
            for _ in range(rng.randint(1, 20)):
                account, t = rng.choice("ab"), rng.randint(0, 9)
                amount = rng.choice([-5, -1, 2, 8])
                bank.add_record(account, amount, t)
                log.append((account, t, amount))
                q = rng.randint(0, 10)
                self.assertEqual(bank.balance(account, q),
                                 sum(m for a, u, m in log if a == account and u <= q))
            low = rng.randint(0, 9)
            high = rng.randint(low, 10)
            for account in "ab":
                want = [(u, m) for a, u, m in log if a == account and low <= u <= high]
                self.assertEqual(bank.records(account, low, high),
                                 sorted(want, key=lambda pair: pair[0]))


if __name__ == "__main__":
    unittest.main()
