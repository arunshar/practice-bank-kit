import random
import unittest

from solution import DeletableStore, HistoryStore, LatestStore

BAD_TIMESTAMPS = (True, False, 1.0, float("nan"), "3", None)


def brute_latest(log, key, last_wins=True, at=None):
    """Scan every (timestamp, key, value) call and return (found, value)."""
    best = None
    for timestamp, k, value in log:
        if k != key or (at is not None and timestamp > at):
            continue
        if (best is None or timestamp > best[0]
                or (last_wins and timestamp == best[0])):
            best = (timestamp, value)
    return (False, None) if best is None else (True, best[1])


class LatestStoreTest(unittest.TestCase):
    def test_example_late_writes(self):
        store = LatestStore()
        store.set(5, "a", "x")
        self.assertEqual(store.get("a"), "x")
        store.set(3, "a", "y")
        self.assertEqual(store.get("a"), "x")
        store.set(9, "a", "z")
        self.assertEqual(store.get("a"), "z")

    def test_example_keys_missing_and_tie(self):
        store = LatestStore()
        store.set(7, "a", 1)
        store.set(2, "b", 2)
        self.assertEqual(store.get("b"), 2)
        self.assertIsNone(store.get("c"))
        store.set(7, "a", 3)
        self.assertEqual(store.get("a"), 3)

    def test_earlier_call_wins_tie(self):
        store = LatestStore(replace_on_tie=False)
        store.set(7, "a", 1)
        store.set(7, "a", 2)
        self.assertEqual(store.get("a"), 1)
        store.set(8, "a", 3)
        self.assertEqual(store.get("a"), 3)
        store.set(7, "a", 4)
        self.assertEqual(store.get("a"), 3)

    def test_missing_key_and_default(self):
        store = LatestStore()
        self.assertIsNone(store.get("a"))
        self.assertEqual(store.get("a", 42), 42)
        self.assertNotIn("a", store)
        self.assertEqual(len(store), 0)

    def test_falsy_values_are_values(self):
        for value in (None, 0, "", False, []):
            store = LatestStore()
            store.set(1, "k", value)
            self.assertIs(store.get("k", "default"), value)
            self.assertIn("k", store)

    def test_zero_and_negative_timestamps(self):
        store = LatestStore()
        store.set(-10, "a", "old")
        self.assertEqual(store.get("a"), "old")
        store.set(-1, "a", "newer")
        self.assertEqual(store.get("a"), "newer")
        store.set(0, "a", "zero")
        store.set(-5, "a", "late")
        self.assertEqual(store.get("a"), "zero")

    def test_huge_timestamps_are_exact(self):
        store = LatestStore()
        store.set(2**53 + 1, "a", "big")
        store.set(2**53, "a", "smaller")
        self.assertEqual(store.get("a"), "big")

    def test_bad_timestamp_changes_nothing(self):
        store = LatestStore()
        store.set(0, "a", "x")
        for bad in BAD_TIMESTAMPS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    store.set(bad, "a", "y")
                with self.assertRaises(ValueError):
                    store.set(bad, "new", "y")
        self.assertEqual(store.get("a"), "x")
        self.assertEqual(len(store), 1)

    def test_unhashable_key(self):
        store = LatestStore()
        with self.assertRaises(TypeError):
            store.set(1, ["a"], 1)
        with self.assertRaises(TypeError):
            store.get(["a"])
        self.assertEqual(len(store), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(66)
        for trial in range(300):
            last_wins = trial % 2 == 0
            store = LatestStore(replace_on_tie=last_wins)
            log = []
            for step in range(40):
                write = (rng.randint(-4, 4), rng.choice("abc"), step)
                store.set(*write)
                log.append(write)
                for key in "abcd":
                    found, value = brute_latest(log, key, last_wins)
                    self.assertEqual(store.get(key, "none"),
                                     value if found else "none")
                    self.assertEqual(key in store, found)
                self.assertEqual(len(store), len({k for _, k, _ in log}))

    def test_many_writes_to_one_key(self):
        store = LatestStore()
        for t in range(200_000):
            store.set(t, "hot", t)
        self.assertEqual(store.get("hot"), 199_999)
        self.assertEqual(len(store), 1)

    def test_tie_after_a_late_write_uses_the_newest_time(self):
        # The ignored late write must not change the time used by the tie rule.
        for last_wins, expected in ((True, "tie"), (False, "first")):
            store = LatestStore(replace_on_tie=last_wins)
            store.set(0, "a", "first")
            store.set(-1, "a", "late")
            store.set(0, "a", "tie")
            self.assertEqual(store.get("a"), expected)

    def test_none_empty_and_tuple_keys(self):
        store = LatestStore()
        for i, key in enumerate((None, "", (), 0)):
            self.assertNotIn(key, store)
            store.set(-i, key, i)
        self.assertEqual([store.get(k) for k in (None, "", (), 0)], [0, 1, 2, 3])
        self.assertEqual(len(store), 4)


class HistoryStoreTest(unittest.TestCase):
    def test_boundaries(self):
        store = HistoryStore()
        store.set(10, "a", "ten")
        store.set(20, "a", "twenty")
        store.set(15, "a", "fifteen")  # arrives late
        expected = [(9, None), (10, "ten"), (14, "ten"), (15, "fifteen"),
                    (19, "fifteen"), (20, "twenty"), (99, "twenty")]
        for at, value in expected:
            self.assertEqual(store.get_at("a", at), value, at)
        self.assertEqual(store.get("a"), "twenty")

    def test_missing_and_default(self):
        store = HistoryStore()
        self.assertIsNone(store.get("a"))
        self.assertEqual(store.get("a", 1), 1)
        self.assertEqual(store.get_at("a", 5, 2), 2)
        store.set(6, "a", None)
        self.assertEqual(store.get_at("a", 5, 2), 2)
        self.assertIsNone(store.get_at("a", 6, 2))
        self.assertIsNone(store.get("a", 2))

    def test_equal_timestamp_replaces_one_version(self):
        store = HistoryStore()
        for t, v in [(1, "p"), (2, "q"), (3, "r"), (2, "s")]:
            store.set(t, "a", v)
        self.assertEqual([store.get_at("a", t) for t in (1, 2, 3)],
                         ["p", "s", "r"])

    def test_bad_timestamp(self):
        store = HistoryStore()
        for bad in BAD_TIMESTAMPS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    store.set(bad, "a", 1)
                with self.assertRaises(ValueError):
                    store.get_at("a", bad)
        self.assertIsNone(store.get("a"))

    def test_random_against_brute_force(self):
        rng = random.Random(981)
        for _ in range(150):
            store, log = HistoryStore(), []
            for step in range(25):
                write = (rng.randint(-5, 5), rng.choice("ab"), step)
                store.set(*write)
                log.append(write)
                for key in "abc":
                    found, value = brute_latest(log, key)
                    self.assertEqual(store.get(key, "none"),
                                     value if found else "none")
                    for at in range(-6, 7):
                        found, value = brute_latest(log, key, at=at)
                        self.assertEqual(store.get_at(key, at, "none"),
                                         value if found else "none")

    def test_time_before_the_first_write_is_not_the_newest(self):
        store = HistoryStore()
        store.set(0, "a", "zero")
        store.set(-3, "a", "early")
        self.assertEqual(store.get_at("a", -4, "none"), "none")
        self.assertEqual(store.get_at("a", -1), "early")
        self.assertEqual(store.get("a"), "zero")


class DeletableStoreTest(unittest.TestCase):
    def test_late_write_does_not_bring_key_back(self):
        store = DeletableStore()
        store.set(5, "a", "x")
        store.delete(8, "a")
        self.assertIsNone(store.get("a"))
        store.set(7, "a", "late")
        self.assertEqual(store.get("a", "none"), "none")
        self.assertNotIn("a", store)
        store.set(9, "a", "new")
        self.assertEqual(store.get("a"), "new")

    def test_delete_that_arrives_before_the_write(self):
        store = DeletableStore()
        store.delete(8, "a")
        self.assertEqual(len(store), 0)
        store.set(5, "a", "x")
        self.assertNotIn("a", store)

    def test_late_delete_is_ignored(self):
        store = DeletableStore()
        store.set(5, "a", "x")
        store.delete(4, "a")
        self.assertEqual(store.get("a"), "x")

    def test_later_call_wins_tie(self):
        store = DeletableStore()
        store.set(5, "a", "x")
        store.delete(5, "a")
        self.assertNotIn("a", store)
        store.set(5, "a", "y")
        self.assertEqual(store.get("a"), "y")

    def test_stored_none(self):
        store = DeletableStore()
        store.set(1, "a", None)
        self.assertIn("a", store)
        self.assertIsNone(store.get("a", "none"))
        store.delete(2, "a")
        self.assertEqual(store.get("a", "none"), "none")

    def test_bad_timestamp(self):
        store = DeletableStore()
        store.set(0, "a", "x")
        for bad in BAD_TIMESTAMPS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    store.set(bad, "a", "y")
                with self.assertRaises(ValueError):
                    store.delete(bad, "a")
        self.assertEqual(store.get("a"), "x")

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(300):
            store, log = DeletableStore(), []
            for step in range(40):
                timestamp, key = rng.randint(-4, 4), rng.choice("abc")
                if rng.random() < 0.4:
                    store.delete(timestamp, key)
                    log.append((timestamp, key, "deleted"))
                else:
                    store.set(timestamp, key, step)
                    log.append((timestamp, key, step))
                live = 0
                for k in "abcd":
                    found, value = brute_latest(log, k)
                    found = found and value != "deleted"
                    live += found
                    self.assertEqual(store.get(k, "none"),
                                     value if found else "none")
                    self.assertEqual(k in store, found)
                self.assertEqual(len(store), live)


if __name__ == "__main__":
    unittest.main()
