import gc
import random
import sys
import threading
import unittest
import weakref
from concurrent.futures import ThreadPoolExecutor

from solution import (
    ConflictError,
    DeepNestingKeyValueStore,
    KeyValueStore,
    NoTransactionError,
    PlainStore,
    SingleTransactionStore,
    ThreadSafeKeyValueStore,
    TransactionOpenError,
)

STORES = (KeyValueStore, DeepNestingKeyValueStore, ThreadSafeKeyValueStore)
KEYS = ("a", "b", "c", "d")


class FullCopyModel:
    """Brute force: begin copies everything, so rollback is a plain swap."""

    def __init__(self):
        self.now, self.saved = {}, []

    def get(self, key):
        return self.now.get(key)

    def set(self, key, value):
        self.now[key] = value

    def delete(self, key):
        self.now.pop(key, None)

    def begin(self):
        self.saved.append(dict(self.now))

    def commit(self):
        self.saved.pop()

    def rollback(self):
        self.now = self.saved.pop()


class ReplayModel:
    """Brute force for threads: keep raw write lists and replay them for every read."""

    def __init__(self, workers):
        self.shared = []
        self.open = [[] for _ in range(workers)]

    def get(self, worker, key):
        value = None
        for log in [self.shared, *self.open[worker]]:
            for written, new in log:
                if written == key:
                    value = new
        return value

    def write(self, worker, key, value):
        (self.open[worker][-1] if self.open[worker] else self.shared).append((key, value))

    def commit(self, worker):
        log = self.open[worker].pop()
        (self.open[worker][-1] if self.open[worker] else self.shared).extend(log)


class CountingKey(str):
    """A str that counts how often a dict asks for its hash."""

    calls = 0

    def __hash__(self):
        CountingKey.calls += 1
        return super().__hash__()


def hashes_used(action):
    before = CountingKey.calls
    action()
    return CountingKey.calls - before


def run_threads(test, targets, timeout=8):
    """Run every target in its own thread. Fail on an exception or on a hang."""
    errors = []

    def guarded(target):
        try:
            target()
        except BaseException as error:  # noqa: BLE001
            errors.append(error)

    threads = [threading.Thread(target=guarded, args=(t,), daemon=True) for t in targets]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout)
    test.assertFalse(any(t.is_alive() for t in threads), "a thread did not finish")
    test.assertEqual(errors, [])


class PlainStoreTests(unittest.TestCase):
    def test_example_1(self):
        kv = PlainStore()
        kv.set("a", 1)
        self.assertEqual(kv.get("a"), 1)
        kv.set("a", 2)
        self.assertEqual(kv.get("a"), 2)
        kv.delete("a")
        self.assertIsNone(kv.get("a"))
        kv.delete("a")
        self.assertIsNone(kv.get("a"))

    def test_edge_values_and_keys(self):
        kv = PlainStore()
        kv.set("", 0)
        self.assertEqual(kv.get(""), 0)
        for bad in (1, None, b"a"):
            self.assertRaises(TypeError, kv.get, bad)
            self.assertRaises(TypeError, kv.set, bad, 1)
            self.assertRaises(TypeError, kv.delete, bad)


class SingleTransactionTests(unittest.TestCase):
    def test_example_2(self):
        kv = SingleTransactionStore()
        kv.set("a", 1)
        kv.begin()
        kv.delete("a")
        kv.set("b", 2)
        self.assertIsNone(kv.get("a"))
        self.assertEqual(kv.get("b"), 2)
        self.assertEqual(kv.get_committed("a"), 1)
        self.assertIsNone(kv.get_committed("b"))
        kv.rollback()
        self.assertEqual(kv.get("a"), 1)
        self.assertIsNone(kv.get("b"))
        kv.begin()
        kv.delete("a")
        kv.commit()
        self.assertIsNone(kv.get("a"))
        self.assertIsNone(kv.get_committed("a"))
        self.assertRaises(NoTransactionError, kv.commit)

    def test_second_begin_is_rejected_and_changes_nothing(self):
        kv = SingleTransactionStore()
        kv.begin()  # Also checked while the transaction is still empty.
        self.assertRaises(TransactionOpenError, kv.begin)
        kv.set("a", 1)
        self.assertRaises(TransactionOpenError, kv.begin)
        self.assertEqual(kv.get("a"), 1)
        kv.rollback()
        self.assertIsNone(kv.get("a"))
        kv.begin()
        kv.commit()
        kv.begin()  # A finished transaction makes room for the next one.

    def test_closing_needs_a_transaction(self):
        kv = SingleTransactionStore()
        kv.set("a", 1)
        self.assertRaises(NoTransactionError, kv.commit)
        self.assertRaises(NoTransactionError, kv.rollback)
        for close in (kv.commit, kv.rollback):
            kv.begin()
            close()  # An empty transaction is legal.
            self.assertRaises(NoTransactionError, kv.commit)
            self.assertRaises(NoTransactionError, kv.rollback)
        self.assertEqual(kv.get("a"), 1)

    def test_set_after_delete_falsy_values_and_missing_delete(self):
        kv = SingleTransactionStore()
        for value in (0, "", False, None, []):
            kv.set("v", "old")
            kv.begin()
            kv.delete("v")
            kv.delete("nope")
            kv.set("v", value)
            self.assertIs(kv.get("v"), value)
            self.assertEqual(kv.get_committed("v"), "old")
            kv.commit()
            self.assertIs(kv.get("v"), value)
            self.assertIsNone(kv.get("nope"))

    def test_non_string_key_is_rejected(self):
        for inside in (False, True):
            kv = SingleTransactionStore()
            if inside:
                kv.begin()
            for method in (kv.get, kv.get_committed, kv.delete):
                self.assertRaises(TypeError, method, 1)
            self.assertRaises(TypeError, kv.set, None, 1)

    def test_random_scripts_match_full_copies(self):
        rng = random.Random(16)
        for _ in range(300):
            kv, model, trace = SingleTransactionStore(), FullCopyModel(), []
            for step in range(50):
                name = rng.choice(("set", "set", "delete", "begin", "commit", "rollback"))
                trace.append(name)
                if name == "begin" and model.saved:
                    self.assertRaises(TransactionOpenError, kv.begin)
                elif name in ("commit", "rollback") and not model.saved:
                    self.assertRaises(NoTransactionError, getattr(kv, name))
                else:
                    args = (rng.choice(KEYS),) if name in ("set", "delete") else ()
                    if name == "set":
                        args += (rng.choice((None, 0, step)),)
                    getattr(kv, name)(*args)
                    getattr(model, name)(*args)
                committed = model.saved[0] if model.saved else model.now
                self.assertEqual([kv.get(k) for k in KEYS], [model.get(k) for k in KEYS], trace)
                self.assertEqual(
                    [kv.get_committed(k) for k in KEYS], [committed.get(k) for k in KEYS], trace
                )


class CommitAllTests(unittest.TestCase):
    def test_example_4(self):
        kv = KeyValueStore()
        kv.set("a", 1)
        kv.set("b", 1)
        kv.begin()
        kv.set("a", 2)
        kv.begin()
        kv.set("a", 3)
        kv.delete("b")
        kv.commit_all()
        self.assertEqual(kv.get("a"), 3)
        self.assertIsNone(kv.get("b"))
        self.assertRaises(NoTransactionError, kv.rollback)
        self.assertRaises(NoTransactionError, kv.commit_all)

    def test_same_result_as_repeated_commit(self):
        rng = random.Random(61)
        for _ in range(200):
            one, many, depth = KeyValueStore(), KeyValueStore(), 0
            for step in range(30):
                name = rng.choice(("set", "delete", "begin"))
                key = rng.choice(KEYS)
                args = {"set": (key, step), "delete": (key,), "begin": ()}[name]
                depth += name == "begin"
                for kv in (one, many):
                    getattr(kv, name)(*args)
            if depth:
                one.commit_all()
            for _ in range(depth):
                many.commit()
            self.assertEqual([one.get(k) for k in KEYS], [many.get(k) for k in KEYS])
            self.assertRaises(NoTransactionError, one.rollback)


class ContractTests(unittest.TestCase):
    """Every store with nested transactions must follow the same single-caller contract."""

    def each(self):
        for cls in STORES:
            with self.subTest(store=cls.__name__):
                yield cls()

    def test_nested_overwrite_and_rollback(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.set("a", 2)
            self.assertEqual(kv.get("a"), 2)
            kv.begin()
            kv.set("a", 3)
            kv.rollback()
            self.assertEqual(kv.get("a"), 2)
            kv.commit()
            self.assertEqual(kv.get("a"), 2)

    def test_delete_then_rollback_and_commit(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.delete("a")
            self.assertIsNone(kv.get("a"))
            kv.begin()
            self.assertIsNone(kv.get("a"))
            kv.set("a", 5)
            self.assertEqual(kv.get("a"), 5)
            kv.rollback()
            self.assertIsNone(kv.get("a"))
            kv.rollback()
            self.assertEqual(kv.get("a"), 1)
            kv.begin()
            kv.delete("a")
            kv.commit()
            self.assertIsNone(kv.get("a"))

    def test_nested_delete_commits_through_parent(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.set("a", 2)
            kv.begin()
            kv.delete("a")
            kv.commit()
            self.assertIsNone(kv.get("a"))
            kv.commit()
            self.assertIsNone(kv.get("a"))

    def test_parent_rollback_undoes_committed_child(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.begin()
            kv.set("a", 2)
            kv.set("new", 3)
            kv.commit()
            self.assertEqual((kv.get("a"), kv.get("new")), (2, 3))
            kv.rollback()
            self.assertEqual((kv.get("a"), kv.get("new")), (1, None))

    def test_example_3(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.set("a", 2)
            kv.begin()
            kv.delete("a")
            kv.set("b", 5)
            self.assertIsNone(kv.get("a"))
            kv.commit()
            self.assertIsNone(kv.get("a"))
            self.assertEqual(kv.get("b"), 5)
            kv.rollback()
            self.assertEqual(kv.get("a"), 1)
            self.assertIsNone(kv.get("b"))
            self.assertRaises(NoTransactionError, kv.commit)

    def test_rollback_after_sibling_commit(self):
        for kv in self.each():
            kv.set("a", 0)
            kv.begin()
            kv.begin()
            kv.set("a", 1)
            kv.commit()
            kv.begin()
            kv.set("a", 2)
            kv.set("b", 2)
            kv.rollback()
            self.assertEqual((kv.get("a"), kv.get("b")), (1, None))
            kv.commit()
            self.assertEqual(kv.get("a"), 1)

    def test_commit_and_rollback_need_a_transaction(self):
        for kv in self.each():
            kv.set("a", 1)
            for _ in range(2):
                self.assertRaises(NoTransactionError, kv.commit)
                self.assertRaises(NoTransactionError, kv.rollback)
            kv.begin()
            kv.commit()
            self.assertRaises(NoTransactionError, kv.rollback)
            self.assertEqual(kv.get("a"), 1)

    def test_missing_keys_and_falsy_values(self):
        for kv in self.each():
            kv.delete("nope")
            self.assertIsNone(kv.get("nope"))
            kv.set("", "empty key")
            self.assertEqual(kv.get(""), "empty key")
            for value in (0, "", False, None, []):
                kv.set("v", "old")
                kv.begin()
                kv.delete("nope")
                kv.set("v", value)
                self.assertIs(kv.get("v"), value)
                kv.commit()
                self.assertIs(kv.get("v"), value)

    def test_non_string_key_is_rejected(self):
        for kv in self.each():
            for bad in (1, None, b"a", ("a",)):
                self.assertRaises(TypeError, kv.get, bad)
                self.assertRaises(TypeError, kv.set, bad, 1)
                self.assertRaises(TypeError, kv.delete, bad)

    def test_very_deep_nesting(self):
        depth = 5000
        for kv in self.each():
            kv.set("a", -1)
            for level in range(depth):
                kv.begin()
                kv.set("a", level)
            kv.rollback()
            self.assertEqual(kv.get("a"), depth - 2)
            for _ in range(depth - 1):
                kv.commit()
            self.assertEqual(kv.get("a"), depth - 2)
            self.assertRaises(NoTransactionError, kv.commit)

    def test_random_scripts_match_full_copies(self):
        for cls in STORES:
            rng = random.Random(6)
            for script in range(250):
                kv, model, trace = cls(), FullCopyModel(), []
                for step in range(60):
                    name = rng.choice(("set", "set", "delete", "begin", "commit", "rollback"))
                    if name in ("commit", "rollback") and not model.saved:
                        self.assertRaises(NoTransactionError, getattr(kv, name))
                        continue
                    args = ()
                    if name in ("set", "delete"):
                        args = (rng.choice(KEYS),)
                    if name == "set":
                        args += (rng.choice((None, 0, step)),)
                    getattr(kv, name)(*args)
                    getattr(model, name)(*args)
                    trace.append((name, *args))
                    self.assertEqual(
                        [kv.get(k) for k in KEYS],
                        [model.get(k) for k in KEYS],
                        (cls.__name__, trace),
                    )


class HostileValueTests(unittest.TestCase):
    def test_values_are_never_compared_or_tested_for_truth(self):
        class Hostile:
            def __eq__(self, other):
                raise AssertionError("compared a value")

            __hash__ = None

            def __bool__(self):
                raise AssertionError("tested a value for truth")

        for cls in (SingleTransactionStore, *STORES):
            with self.subTest(store=cls.__name__):
                kv, value = cls(), Hostile()
                kv.set("a", value)
                kv.begin()
                self.assertIs(kv.get("a"), value)
                kv.set("a", Hostile())
                kv.delete("a")
                kv.rollback()
                self.assertIs(kv.get("a"), value)

    def test_nested_commit_copies_the_smaller_log(self):
        for big_child in (False, True):
            kv, keys = DeepNestingKeyValueStore(), [CountingKey(f"k{i}") for i in range(500)]
            kv.begin()
            for key in keys[: 1 if big_child else 500]:
                kv.set(key, 1)
            kv.begin()
            for key in keys if big_child else keys[:1]:
                kv.set(key, 2)
            self.assertLessEqual(hashes_used(kv.commit), 4)
            kv.rollback()
            self.assertTrue(all(kv.get(key) is None for key in keys))


class CostTests(unittest.TestCase):
    """Costs are counted in hash calls, so no test depends on a clock."""

    def test_single_transaction_cost_does_not_depend_on_size(self):
        for cls in (SingleTransactionStore, *STORES):
            with self.subTest(store=cls.__name__):
                costs = []
                for size in (10, 5000):
                    kv, key = cls(), CountingKey("k")
                    for i in range(size):
                        kv.set(f"x{i}", i)
                    kv.set(key, 1)
                    kv.begin()
                    costs.append(
                        [
                            hashes_used(lambda: kv.get(key)),
                            hashes_used(lambda: kv.set(key, 2)),
                            hashes_used(lambda: kv.delete(key)),
                        ]
                    )
                self.assertEqual(costs[0], costs[1])
                self.assertLessEqual(max(costs[0]), 6)

    def test_commit_cost_depends_only_on_the_changes(self):
        for cls in (SingleTransactionStore, *STORES):
            with self.subTest(store=cls.__name__):
                costs = []
                for size in (10, 3000):
                    kv = cls()
                    for i in range(size):
                        kv.set(CountingKey(f"x{i}"), i)
                    key = CountingKey("x0")

                    def change_and_close(close):
                        kv.begin()
                        kv.set(key, 1)
                        close()

                    costs.append(
                        [hashes_used(lambda: change_and_close(c)) for c in (kv.commit, kv.rollback)]
                    )
                self.assertEqual(costs[0], costs[1])

    def test_deleted_key_is_released_after_the_final_commit(self):
        for cls in (SingleTransactionStore, *STORES):
            with self.subTest(store=cls.__name__):
                kv, key = cls(), CountingKey("gone")
                kv.set(key, 1)
                kv.begin()
                kv.delete(key)
                kv.commit()
                self.assertIsNone(kv.get(key))
                watcher = weakref.ref(key)
                del key
                gc.collect()
                self.assertIsNone(watcher(), "the store still holds a deleted key")

    def test_get_cost_does_not_grow_with_depth(self):
        kv, key = DeepNestingKeyValueStore(), CountingKey("k")
        kv.set(key, 1)
        flat = hashes_used(lambda: kv.get(key))
        for level in range(400):
            kv.begin()
            kv.set("other", level)
        self.assertEqual(kv.get(key), 1)
        self.assertEqual(hashes_used(lambda: kv.get(key)), flat)


class ThreadTests(unittest.TestCase):
    def setUp(self):
        # Two one-thread pools let a test choose the exact order of steps in two threads.
        self.pools = [ThreadPoolExecutor(1), ThreadPoolExecutor(1)]
        interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, interval)
        for pool in self.pools:
            self.addCleanup(pool.shutdown)

    def on(self, worker, method, *args):
        return self.pools[worker].submit(method, *args).result(timeout=5)

    def test_uncommitted_changes_are_private(self):
        kv = ThreadSafeKeyValueStore()
        kv.set("a", 1)
        self.on(0, kv.begin)
        self.on(1, kv.begin)
        self.on(0, kv.set, "a", 2)
        self.on(1, kv.delete, "a")
        self.assertEqual(self.on(0, kv.get, "a"), 2)
        self.assertIsNone(self.on(1, kv.get, "a"))
        self.assertEqual(kv.get("a"), 1)
        self.assertRaises(NoTransactionError, kv.commit)
        self.on(0, kv.begin)
        self.on(0, kv.set, "b", 7)
        self.on(0, kv.commit)  # The inner commit must stay private.
        self.assertIsNone(kv.get("b"))
        self.on(0, kv.commit)
        self.assertEqual((kv.get("a"), kv.get("b")), (2, 7))
        self.assertIsNone(self.on(1, kv.get, "a"))
        self.on(1, kv.rollback)
        self.assertEqual(self.on(1, kv.get, "a"), 2)

    def test_last_commit_wins_by_default(self):
        kv = ThreadSafeKeyValueStore()
        for worker in (0, 1):
            self.on(worker, kv.begin)
            self.on(worker, kv.get, "a")
            self.on(worker, kv.set, "a", worker)
        self.on(1, kv.commit)
        self.on(0, kv.commit)
        self.assertEqual(kv.get("a"), 0)

    def test_random_interleavings_match_replay(self):
        rng = random.Random(60)
        for _ in range(25):
            kv, model = ThreadSafeKeyValueStore(), ReplayModel(2)
            for step in range(40):
                worker = rng.randrange(2)
                name = rng.choice(("set", "set", "delete", "begin", "commit", "rollback"))
                key = rng.choice(KEYS)
                if name == "set":
                    self.on(worker, kv.set, key, step)
                    model.write(worker, key, step)
                elif name == "delete":
                    self.on(worker, kv.delete, key)
                    model.write(worker, key, None)
                elif name == "begin":
                    self.on(worker, kv.begin)
                    model.open[worker].append([])
                elif not model.open[worker]:
                    with self.assertRaises(NoTransactionError):
                        self.on(worker, getattr(kv, name))
                else:
                    self.on(worker, getattr(kv, name))
                    model.commit(worker) if name == "commit" else model.open[worker].pop()
                for w in (0, 1):
                    seen = self.on(w, lambda: [kv.get(k) for k in KEYS])
                    self.assertEqual(seen, [model.get(w, k) for k in KEYS])

    def test_conflict_is_reported_and_transaction_is_discarded(self):
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)
        kv.set("a", 1)
        self.on(0, kv.begin)
        self.assertEqual(self.on(0, kv.get, "a"), 1)
        self.on(0, kv.set, "a", 10)
        self.on(0, kv.set, "b", 10)
        self.on(1, kv.set, "a", 2)
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)
        self.assertEqual((kv.get("a"), kv.get("b")), (2, None))
        with self.assertRaises(NoTransactionError):
            self.on(0, kv.rollback)
        self.on(0, kv.begin)  # A retry starts clean.
        self.assertEqual(self.on(0, kv.get, "a"), 2)
        self.on(0, kv.set, "a", 20)
        self.on(0, kv.commit)
        self.assertEqual(kv.get("a"), 20)

    def test_conflict_rules_for_missing_keys_blind_writes_and_inner_rollback(self):
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)
        self.on(0, kv.begin)
        self.on(0, kv.get, "new")  # Reading a missing key counts as a read.
        self.on(1, kv.set, "new", 1)
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)

        self.on(0, kv.begin)
        self.on(0, kv.set, "x", 1)  # A write without a read cannot conflict.
        self.on(0, kv.get, "x")
        self.on(1, kv.set, "x", 2)
        self.on(0, kv.commit)
        self.assertEqual(kv.get("x"), 1)

        self.on(0, kv.begin)
        self.on(0, kv.begin)
        self.on(0, kv.get, "x")
        self.on(0, kv.rollback)  # The outer code may still have used what the inner one read.
        self.on(1, kv.delete, "x")
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)

        self.on(0, kv.begin)
        self.on(0, kv.get, "x")
        self.on(0, kv.rollback)
        self.on(1, kv.set, "x", 9)
        self.on(0, kv.begin)  # Reads of a finished transaction are forgotten.
        self.on(0, kv.commit)

    def test_inner_commit_keeps_its_reads_and_a_missing_key_delete_counts(self):
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)
        kv.set("a", 1)
        self.on(0, kv.begin)
        self.on(0, kv.begin)
        self.on(0, kv.get, "a")
        self.on(0, kv.commit)  # The outer transaction inherits the read of "a".
        self.on(1, kv.set, "a", 1)  # An equal value still counts as a write.
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)

        self.on(0, kv.begin)
        self.assertIsNone(self.on(0, kv.get, "gone"))
        self.on(1, kv.delete, "gone")  # Any write counts, even one with no effect.
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)

    def test_changed_second_read_is_a_conflict(self):
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)
        self.on(0, kv.begin)
        self.assertIsNone(self.on(0, kv.get, "a"))
        self.on(1, kv.set, "a", 1)
        self.assertEqual(self.on(0, kv.get, "a"), 1)  # The first read is now out of date.
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)

    def test_commit_becomes_visible_all_at_once(self):
        sys.setswitchinterval(1e-6)
        kv = ThreadSafeKeyValueStore()
        names = [f"k{i}" for i in range(60)]
        for name in names:
            kv.set(name, 0)
        done = threading.Event()

        def writer():
            try:
                for round_number in range(1, 400):
                    kv.begin()
                    for name in names:
                        kv.set(name, round_number)
                    kv.commit()
            finally:
                done.set()

        def reader(first, second):
            while not done.is_set():
                earlier = kv.get(first)
                self.assertGreaterEqual(kv.get(second), earlier)

        run_threads(
            self,
            [writer, lambda: reader(names[0], names[-1]), lambda: reader(names[-1], names[0])],
        )

    def test_concurrent_counters_lose_no_update(self):
        sys.setswitchinterval(1e-6)
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)

        def add_many():
            for _ in range(150):
                while True:
                    kv.begin()
                    kv.set("n", (kv.get("n") or 0) + 1)
                    try:
                        kv.commit()
                        break
                    except ConflictError:
                        pass

        run_threads(self, [add_many] * 4)
        self.assertEqual(kv.get("n"), 600)


if __name__ == "__main__":
    unittest.main()
