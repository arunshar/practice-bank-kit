import random
import sys
import threading
import unittest

from solution import (
    LOCKED,
    MISSING,
    WAITING,
    ExpiringLockDatabase,
    QueuedLockDatabase,
    ReentrantLockDatabase,
    ThreadSafeDatabase,
    UserLockDatabase,
)


def with_key(cls, key="k", value="v"):
    db = cls()
    db.set_by_user("setup", key, value)
    return db


class ModelDatabase:
    """Brute force: keep every call that worked and replay it for each answer."""

    def __init__(self, reentrant=False, queued=False):
        self.log = []
        self.reentrant = reentrant
        self.queued = queued

    def state(self, key):
        value, owner, depth, line = None, None, 0, []
        for op, user, k, extra in self.log:
            if k != key:
                continue
            if op == "set":
                value = extra
            elif op == "delete":
                value, owner, depth, line = None, None, 0, []
            elif op == "lock":
                if owner is None:
                    owner, depth = user, 1
                elif owner == user:
                    depth = depth + 1 if self.reentrant else 1
                elif user not in line:
                    line.append(user)
            elif op == "unlock":
                depth -= 1
                if depth == 0:
                    owner = line.pop(0) if line else None
                    depth = 1 if owner else 0
        return value, owner, line

    def call(self, op, user, key, extra=None):
        value, owner, _ = self.state(key)
        free = owner is None or owner == user
        if op == "set":
            ok = free
        elif op == "delete":
            ok = value is not None and free
        elif op == "lock":
            if self.queued:
                if value is None:
                    return MISSING
                self.log.append((op, user, key, extra))
                return LOCKED if free else WAITING
            ok = value is not None and free
        else:
            ok = owner == user
        if ok:
            self.log.append((op, user, key, extra))
        return ok


class BaseTests(unittest.TestCase):
    def test_example_1_owner_only(self):
        db = UserLockDatabase()
        self.assertIs(db.set_by_user("ann", "doc", "v1"), True)
        self.assertIs(db.lock("ann", "doc"), True)
        self.assertIs(db.set_by_user("bob", "doc", "v2"), False)
        self.assertIs(db.delete_by_user("bob", "doc"), False)
        self.assertEqual(db.get("doc"), "v1")
        self.assertIs(db.set_by_user("ann", "doc", "v3"), True)
        self.assertIs(db.unlock("bob", "doc"), False)
        self.assertEqual(db.holder("doc"), "ann")
        self.assertIs(db.unlock("ann", "doc"), True)
        self.assertIs(db.set_by_user("bob", "doc", "v2"), True)
        self.assertEqual(db.get("doc"), "v2")

    def test_example_2_missing_and_delete(self):
        db = UserLockDatabase()
        self.assertIs(db.lock("ann", "x"), False)
        self.assertIs(db.unlock("ann", "x"), False)
        self.assertIs(db.delete_by_user("ann", "x"), False)
        self.assertIs(db.set_by_user("ann", "x", "1"), True)
        self.assertIs(db.lock("ann", "x"), True)
        self.assertIs(db.delete_by_user("ann", "x"), True)
        self.assertIsNone(db.holder("x"))
        self.assertIsNone(db.get("x"))
        self.assertIs(db.set_by_user("bob", "x", "2"), True)

    def test_relock_needs_one_unlock(self):
        db = with_key(UserLockDatabase)
        self.assertTrue(db.lock("ann", "k"))
        self.assertTrue(db.lock("ann", "k"))
        self.assertTrue(db.unlock("ann", "k"))
        self.assertIsNone(db.holder("k"))
        self.assertFalse(db.unlock("ann", "k"))

    def test_set_does_not_lock(self):
        db = UserLockDatabase()
        db.set_by_user("ann", "k", "1")
        self.assertIsNone(db.holder("k"))

    def test_locks_are_per_key(self):
        db = with_key(UserLockDatabase, "a")
        db.set_by_user("ann", "b", "1")
        db.lock("ann", "a")
        self.assertTrue(db.lock("bob", "b"))
        self.assertEqual((db.holder("a"), db.holder("b")), ("ann", "bob"))

    def test_empty_value_is_a_record(self):
        db = with_key(UserLockDatabase, value="")
        self.assertEqual(db.get("k"), "")
        self.assertTrue(db.lock("ann", "k"))
        self.assertTrue(db.delete_by_user("ann", "k"))

    def test_invalid_arguments(self):
        db = with_key(UserLockDatabase)
        for bad in ("", None, 3):
            for call in (db.delete_by_user, db.lock, db.unlock):
                with self.assertRaises(ValueError):
                    call(bad, "k")
                with self.assertRaises(ValueError):
                    call("ann", bad)
            with self.assertRaises(ValueError):
                db.set_by_user(bad, "k", "w")
            with self.assertRaises(ValueError):
                db.set_by_user("ann", bad, "w")
            with self.assertRaises(ValueError):
                db.get(bad)
            with self.assertRaises(ValueError):
                db.holder(bad)
        for bad in (None, 3):
            with self.assertRaises(ValueError):
                db.set_by_user("ann", "k", bad)
        self.assertEqual(db.get("k"), "v")


class RandomTests(unittest.TestCase):
    def run_random(self, cls, seed, **model_args):
        rng = random.Random(seed)
        for _ in range(250):
            db, model = cls(), ModelDatabase(**model_args)
            for step in range(60):
                op = rng.choice(["set", "set", "delete", "lock", "lock", "unlock", "unlock"])
                user, key = rng.choice(["a", "b", "c"]), rng.choice(["x", "y"])
                extra = str(step) if op == "set" else None
                method = {"set": db.set_by_user, "delete": db.delete_by_user,
                          "lock": db.lock, "unlock": db.unlock}[op]
                got = method(user, key, extra) if op == "set" else method(user, key)
                self.assertEqual(got, model.call(op, user, key, extra), (seed, step, op))
                value, owner, line = model.state(key)
                self.assertEqual((db.get(key), db.holder(key)), (value, owner))
                if model.queued:
                    self.assertEqual(db.waiting(key), line)

    def test_base(self):
        self.run_random(UserLockDatabase, 1)

    def test_reentrant(self):
        self.run_random(ReentrantLockDatabase, 2, reentrant=True)

    def test_queued(self):
        self.run_random(QueuedLockDatabase, 3, queued=True)

    def test_expiring(self):
        rng = random.Random(4)
        for _ in range(400):
            db, records, locks, now = ExpiringLockDatabase(), {}, {}, -3
            for step in range(60):
                now += rng.choice([0, 0, 1, 2])
                op = rng.choice(["set", "delete", "lock", "unlock", "holder"])
                user, key = rng.choice("abc"), rng.choice("xy")
                # A lock is (owner, first time at which it is free).
                owner = locks[key][0] if key in locks and now < locks[key][1] else None
                free = owner in (None, user)
                if op == "set":
                    want = free
                    if want:
                        records[key] = str(step)
                    got = db.set_by_user(now, user, key, str(step))
                elif op == "delete":
                    want = free and key in records
                    if want:
                        del records[key]
                        locks.pop(key, None)
                    got = db.delete_by_user(now, user, key)
                elif op == "lock":
                    ttl = rng.randint(1, 4)
                    want = free and key in records
                    if want:
                        locks[key] = (user, now + ttl)
                    got = db.lock(now, user, key, ttl)
                elif op == "unlock":
                    want = owner == user
                    if want:
                        del locks[key]
                    got = db.unlock(now, user, key)
                else:
                    want, got = owner, db.holder(now, key)
                self.assertEqual(got, want, (step, op, now))
                self.assertEqual(db.get(key), records.get(key))


class VariantTests(unittest.TestCase):
    def test_reentrant_counts(self):
        db = with_key(ReentrantLockDatabase)
        self.assertTrue(db.lock("ann", "k"))
        self.assertTrue(db.lock("ann", "k"))
        self.assertTrue(db.unlock("ann", "k"))
        self.assertFalse(db.set_by_user("bob", "k", "2"))
        self.assertTrue(db.unlock("ann", "k"))
        self.assertTrue(db.set_by_user("bob", "k", "2"))

    def test_reentrant_delete_resets_count(self):
        db = with_key(ReentrantLockDatabase)
        db.lock("ann", "k")
        db.lock("ann", "k")
        db.delete_by_user("ann", "k")
        db.set_by_user("ann", "k", "v")
        db.lock("ann", "k")
        self.assertTrue(db.unlock("ann", "k"))
        self.assertIsNone(db.holder("k"))

    def test_queue_order_and_delete(self):
        db = with_key(QueuedLockDatabase)
        self.assertEqual(db.lock("ann", "k"), "locked")
        self.assertEqual(db.lock("bob", "k"), "waiting")
        self.assertEqual(db.lock("cat", "k"), "waiting")
        self.assertEqual(db.lock("bob", "k"), "waiting")
        self.assertEqual(db.waiting("k"), ["bob", "cat"])
        self.assertFalse(db.unlock("cat", "k"))
        self.assertEqual(db.waiting("k"), ["bob", "cat"])
        self.assertTrue(db.unlock("ann", "k"))
        self.assertEqual(db.holder("k"), "bob")
        self.assertTrue(db.delete_by_user("bob", "k"))
        self.assertEqual(db.waiting("k"), [])
        self.assertEqual(db.lock("cat", "k"), "missing")

    def test_expiry_boundary_and_renewal(self):
        db = ExpiringLockDatabase()
        db.set_by_user(1, "ann", "k", "v")
        self.assertTrue(db.lock(10, "ann", "k", 5))
        self.assertFalse(db.set_by_user(14, "bob", "k", "w"))
        self.assertEqual(db.holder(14, "k"), "ann")
        self.assertIsNone(db.holder(15, "k"))
        self.assertFalse(db.unlock(15, "ann", "k"))
        self.assertTrue(db.lock(20, "ann", "k", 5))
        self.assertTrue(db.lock(24, "ann", "k", 5))
        self.assertFalse(db.lock(28, "bob", "k", 5))
        self.assertTrue(db.lock(29, "bob", "k", 1))

    def test_expiry_invalid_arguments(self):
        db = ExpiringLockDatabase()
        db.set_by_user(5, "ann", "k", "v")
        for ttl in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                db.lock(6, "ann", "k", ttl)
        for stamp in (4, "7", 7.0, None):
            with self.assertRaises(ValueError):
                db.holder(stamp, "k")
        with self.assertRaises(ValueError):
            db.lock(100, "", "k", 1)
        with self.assertRaises(ValueError):
            db.set_by_user(100, "ann", "k", None)
        # A rejected call does not move the clock.
        self.assertIsNone(db.holder(5, "k"))


class ThreadTests(unittest.TestCase):
    def test_one_winner_per_key(self):
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for _ in range(30):
                db = with_key(ThreadSafeDatabase)
                wins, gate = [], threading.Barrier(8)

                def race(name):
                    gate.wait()
                    if db.lock(name, "k"):
                        wins.append(name)

                threads = [threading.Thread(target=race, args=(f"u{i}",)) for i in range(8)]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join()
                self.assertEqual(wins, [db.holder("k")])
        finally:
            sys.setswitchinterval(old)

    def test_same_rules_as_base(self):
        db = with_key(ThreadSafeDatabase)
        self.assertTrue(db.lock("ann", "k"))
        self.assertFalse(db.set_by_user("bob", "k", "2"))
        self.assertFalse(db.delete_by_user("bob", "k"))
        self.assertTrue(db.unlock("ann", "k"))
        self.assertTrue(db.delete_by_user("bob", "k"))
        self.assertIsNone(db.get("k"))


class AdversarialTests(unittest.TestCase):
    def test_look_alike_names_are_different_users(self):
        db = with_key(UserLockDatabase)
        self.assertTrue(db.lock("jos\u00e9", "k"))
        self.assertFalse(db.set_by_user("jose\u0301", "k", "w"))
        self.assertFalse(db.unlock("jose\u0301", "k"))
        with self.assertRaises(ValueError):
            db.lock(b"jose", "k")

    def test_recreated_key_keeps_no_old_waiters_or_expiry(self):
        queued = with_key(QueuedLockDatabase)
        queued.lock("ann", "k")
        queued.lock("bob", "k")
        queued.delete_by_user("ann", "k")
        queued.set_by_user("cat", "k", "v")
        queued.lock("cat", "k")
        queued.unlock("cat", "k")
        self.assertIsNone(queued.holder("k"))

        timed = ExpiringLockDatabase()
        timed.set_by_user(0, "ann", "k", "v")
        timed.lock(0, "ann", "k", 100)
        timed.lock(1, "ann", "k", 2)  # a renewal may shorten the lifetime
        self.assertIsNone(timed.holder(3, "k"))
        timed.lock(3, "ann", "k", 100)
        timed.delete_by_user(4, "ann", "k")
        timed.set_by_user(4, "bob", "k", "w")
        timed.lock(4, "bob", "k", 200)
        self.assertEqual(timed.holder(103, "k"), "bob")


if __name__ == "__main__":
    unittest.main()
