import random
import tracemalloc
import unittest

from solution import AccountScheduler, FixedLengthScheduler


class SlowScheduler:
    """Brute force: plain dictionaries and a full scan for each question."""

    def __init__(self, accounts):
        self.until = {}
        self.last_use = {}
        self.uses = 0
        for account in accounts:
            self.add_account(account)

    def add_account(self, account):
        self.until[account] = 0
        self.last_use[account] = 0

    def lock(self, account, until):
        self.until[account] = until

    def is_locked(self, account, now):
        return now < self.until[account]

    def locked_accounts(self, now):
        return {a: u for a, u in self.until.items() if now < u}

    def acquire(self, account, now, duration):
        if self.is_locked(account, now):
            return False
        self.uses += 1
        self.last_use[account] = self.uses
        self.until[account] = now + duration
        return True

    def acquire_any(self, now, duration):
        best = None
        for account in self.until:  # the order in which accounts were added
            if self.is_locked(account, now):
                continue
            if best is None or self.last_use[account] < self.last_use[best]:
                best = account
        if best is not None:
            self.acquire(best, now, duration)
        return best

    def release(self, account, now):
        if not self.is_locked(account, now):
            return False
        self.until[account] = now
        return True

    def next_free_time(self, now):
        if not self.until:
            return None
        return max(now, min(self.until.values()))


class TestLocks(unittest.TestCase):
    def test_example_1(self):
        s = AccountScheduler(["a", "b"])
        self.assertIsNone(s.lock("a", 10))
        self.assertIs(s.is_locked("a", 9), True)
        self.assertEqual(s.locked_accounts(9), {"a": 10})
        self.assertIs(s.is_locked("a", 10), False)
        self.assertEqual(s.locked_accounts(10), {})

    def test_new_accounts_are_free_at_time_zero(self):
        s = AccountScheduler(["a"])
        self.assertFalse(s.is_locked("a", 0))
        self.assertEqual(s.locked_accounts(0), {})

    def test_latest_lock_wins(self):
        s = AccountScheduler(["a"])
        s.lock("a", 10)
        s.lock("a", 4)
        self.assertEqual(s.locked_accounts(3), {"a": 4})
        self.assertFalse(s.is_locked("a", 4))
        s.lock("a", 20)
        self.assertTrue(s.is_locked("a", 19))

    def test_lock_that_already_ended_leaves_account_free(self):
        s = AccountScheduler(["a"])
        s.lock("a", 50)
        self.assertTrue(s.is_locked("a", 30))
        s.lock("a", 7)
        self.assertFalse(s.is_locked("a", 30))
        self.assertEqual(s.acquire_any(30, 1), "a")


class TestAcquire(unittest.TestCase):
    def test_example_2(self):
        s = AccountScheduler(["a", "b"])
        self.assertIs(s.acquire("b", 0, 5), True)
        self.assertIs(s.acquire("b", 4, 5), False)
        self.assertIs(s.acquire("b", 5, 5), True)
        self.assertEqual(s.locked_accounts(6), {"b": 10})

    def test_acquire_respects_direct_lock(self):
        s = AccountScheduler(["a"])
        s.lock("a", 8)
        self.assertFalse(s.acquire("a", 7, 1))
        self.assertTrue(s.acquire("a", 8, 1))


class TestAcquireAny(unittest.TestCase):
    def test_example_3(self):
        s = AccountScheduler(["a", "b", "c"])
        self.assertEqual(s.acquire_any(0, 10), "a")
        self.assertEqual(s.acquire_any(1, 2), "b")
        self.assertEqual(s.acquire_any(2, 20), "c")
        self.assertEqual(s.acquire_any(3, 1), "b")
        self.assertIsNone(s.acquire_any(3, 1))
        self.assertEqual(s.acquire_any(10, 5), "a")

    def test_no_accounts(self):
        s = AccountScheduler([])
        self.assertIsNone(s.acquire_any(0, 1))
        self.assertIsNone(AccountScheduler().acquire_any(0, 1))

    def test_unused_accounts_follow_added_order_not_name_order(self):
        s = AccountScheduler(["z", "m", "a"])
        self.assertEqual([s.acquire_any(0, 9) for _ in range(4)], ["z", "m", "a", None])

    def test_named_acquire_counts_as_a_use(self):
        s = AccountScheduler(["a", "b"])
        s.acquire("a", 0, 1)
        self.assertEqual(s.acquire_any(5, 1), "b")
        self.assertEqual(s.acquire_any(6, 1), "a")

    def test_uses_at_the_same_time_keep_call_order(self):
        s = AccountScheduler(["a", "b", "c"])
        for account in ["c", "a", "b"]:
            s.acquire(account, 0, 1)
        self.assertEqual([s.acquire_any(1, 5) for _ in range(3)], ["c", "a", "b"])

    def test_direct_lock_refusal_and_release_are_not_uses(self):
        s = AccountScheduler(["a", "b"])
        s.acquire("a", 0, 5)
        s.acquire("b", 1, 1)
        self.assertFalse(s.acquire("a", 2, 5))
        s.lock("a", 6)
        self.assertTrue(s.release("a", 3))
        self.assertEqual(s.acquire_any(3, 1), "a")

    def test_locked_unused_account_keeps_its_place(self):
        s = AccountScheduler(["a", "b"])
        s.lock("a", 5)
        self.assertEqual(s.acquire_any(0, 1), "b")
        self.assertIsNone(s.acquire_any(0, 1))
        self.assertEqual(s.acquire_any(5, 1), "a")

    def test_account_added_late_comes_before_used_ones(self):
        s = AccountScheduler(["a"])
        s.acquire_any(0, 1)
        s.add_account("b")
        self.assertEqual(s.acquire_any(5, 1), "b")
        self.assertEqual(s.acquire_any(5, 1), "a")


class TestVariants(unittest.TestCase):
    def test_release(self):
        s = AccountScheduler(["a"])
        self.assertIs(s.release("a", 0), False)
        s.acquire("a", 0, 10)
        self.assertIs(s.release("a", 3), True)
        self.assertIs(s.release("a", 3), False)
        self.assertTrue(s.acquire("a", 3, 1))
        self.assertFalse(s.release("a", 4))

    def test_next_free_time(self):
        self.assertIsNone(AccountScheduler([]).next_free_time(0))
        s = AccountScheduler(["a", "b"])
        self.assertEqual(s.next_free_time(2), 2)
        s.acquire("a", 2, 10)
        self.assertEqual(s.next_free_time(3), 3)
        s.acquire("b", 3, 4)
        self.assertEqual(s.next_free_time(3), 7)
        s.lock("b", 30)
        self.assertEqual(s.next_free_time(4), 12)
        self.assertEqual(s.next_free_time(12), 12)

    def test_next_free_time_does_not_use_an_account(self):
        s = AccountScheduler(["a", "b"])
        s.next_free_time(0)
        self.assertEqual(s.acquire_any(0, 1), "a")

    def test_fixed_length(self):
        s = FixedLengthScheduler(["a", "b"], 5)
        self.assertIs(s.acquire("a", 0), True)
        self.assertIs(s.acquire("a", 4), False)
        self.assertEqual(s.acquire_any(4), "b")
        self.assertIsNone(s.acquire_any(4))
        self.assertEqual(s.acquire_any(5), "a")
        self.assertIsNone(s.acquire_any(8))
        self.assertEqual(s.acquire_any(9), "b")
        self.assertIsNone(FixedLengthScheduler([], 5).acquire_any(0))


class TestBadInput(unittest.TestCase):
    def test_bad_ids(self):
        for bad in ["", "  ", None, 3]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    AccountScheduler([bad])
                with self.assertRaises(ValueError):
                    FixedLengthScheduler([bad], 1)
        with self.assertRaises(ValueError):
            AccountScheduler(["a", "a"])
        with self.assertRaises(ValueError):
            FixedLengthScheduler(["a", "a"], 1)
        with self.assertRaises(ValueError):
            AccountScheduler(["a"]).add_account("a")

    def test_unknown_account(self):
        s = AccountScheduler(["a"])
        for call in [
            lambda: s.lock("A", 1),
            lambda: s.is_locked("b", 0),
            lambda: s.acquire("b", 0, 1),
            lambda: s.release("b", 0),
            lambda: s.acquire(["a"], 0, 1),
            lambda: FixedLengthScheduler(["a"], 1).acquire("b", 0),
        ]:
            with self.assertRaises(ValueError):
                call()

    def test_bad_numbers(self):
        s = AccountScheduler(["a"])
        for bad in [-1, 1.0, "1", True, None]:
            with self.subTest(bad=bad):
                for call in [
                    lambda: s.lock("a", bad),
                    lambda: s.is_locked("a", bad),
                    lambda: s.locked_accounts(bad),
                    lambda: s.acquire("a", bad, 1),
                    lambda: s.acquire("a", 0, bad),
                    lambda: s.acquire_any(bad, 1),
                    lambda: s.acquire_any(0, bad),
                    lambda: s.next_free_time(bad),
                    lambda: FixedLengthScheduler(["a"], bad),
                    lambda: FixedLengthScheduler(["a"], 1).acquire_any(bad),
                ]:
                    with self.assertRaises(ValueError):
                        call()

    def test_zero_duration(self):
        s = AccountScheduler(["a"])
        with self.assertRaises(ValueError):
            s.acquire("a", 0, 0)
        with self.assertRaises(ValueError):
            s.acquire_any(0, 0)
        with self.assertRaises(ValueError):
            FixedLengthScheduler(["a"], 0)

    def test_time_must_not_go_back(self):
        s = AccountScheduler(["a"])
        s.acquire_any(5, 10)
        self.assertIsNone(s.acquire_any(8, 1))
        for call in [
            lambda: s.is_locked("a", 7),
            lambda: s.locked_accounts(7),
            lambda: s.acquire("a", 7, 1),
            lambda: s.acquire_any(7, 1),
            lambda: s.release("a", 7),
            lambda: s.next_free_time(7),
        ]:
            with self.assertRaises(ValueError):
                call()
        self.assertTrue(s.is_locked("a", 8))
        f = FixedLengthScheduler(["a"], 1)
        f.acquire("a", 3)
        with self.assertRaises(ValueError):
            f.acquire_any(2)

    def test_refused_call_changes_nothing(self):
        s = AccountScheduler(["a"])
        with self.assertRaises(ValueError):
            s.acquire("a", 100, 0)
        with self.assertRaises(ValueError):
            s.acquire("b", 100, 1)
        # The clock did not move to 100, and the account is still free.
        self.assertEqual(s.acquire_any(0, 1), "a")


class TestRandom(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = random.Random(31)
        for _ in range(400):
            names = [f"acct{i}" for i in range(rng.randint(0, 6))]
            rng.shuffle(names)
            fast, slow = AccountScheduler(names), SlowScheduler(names)
            now = 0
            for step in range(120):
                now += rng.choice([0, 0, 1, 1, 2, 5])
                if not names or rng.random() < 0.01:
                    name = f"new{step}"
                    names.append(name)
                    fast.add_account(name)
                    slow.add_account(name)
                    continue
                account = rng.choice(names)
                method, args = rng.choice(
                    [
                        ("lock", (account, max(0, now + rng.randint(-3, 12)))),
                        ("is_locked", (account, now)),
                        ("locked_accounts", (now,)),
                        ("acquire", (account, now, rng.randint(1, 12))),
                        ("acquire_any", (now, rng.randint(1, 12))),
                        ("acquire_any", (now, rng.randint(1, 12))),
                        ("release", (account, now)),
                        ("next_free_time", (now,)),
                    ]
                )
                self.assertEqual(
                    getattr(fast, method)(*args), getattr(slow, method)(*args), (method, args)
                )

    def test_fixed_length_matches_general_class(self):
        rng = random.Random(32)
        for _ in range(300):
            names = [f"acct{i}" for i in range(rng.randint(1, 6))]
            duration = rng.randint(1, 8)
            fixed, slow = FixedLengthScheduler(names, duration), SlowScheduler(names)
            now = 0
            for _ in range(80):
                now += rng.choice([0, 0, 1, 2, 4])
                if rng.random() < 0.4:
                    account = rng.choice(names)
                    self.assertEqual(
                        fixed.acquire(account, now), slow.acquire(account, now, duration)
                    )
                else:
                    self.assertEqual(fixed.acquire_any(now), slow.acquire_any(now, duration))

    def test_long_run_of_named_calls_keeps_every_account(self):
        # Many calls on two accounts must not lose or reorder the others.
        for calls in range(1, 90):
            names = ["a", "b", "c", "d", "e"]
            fast, slow = AccountScheduler(names), SlowScheduler(names)
            for s in (fast, slow):
                s.acquire("d", 0, 1)
                s.acquire("c", 0, 1)
                s.lock("e", 2 * calls + 50)
                for i in range(calls):
                    s.acquire("a", 2 * i + 1, 1)
                    s.lock("b", 2 * i + 2)
            now = 2 * calls
            for _ in range(6):
                self.assertEqual(fast.next_free_time(now), slow.next_free_time(now))
                self.assertEqual(fast.acquire_any(now, 100), slow.acquire_any(now, 100))
            self.assertEqual(fast.acquire_any(now + 50, 1), "e")

    def test_memory_does_not_grow_with_the_number_of_calls(self):
        s = AccountScheduler(["a", "b"])
        tracemalloc.start()
        try:
            for now in range(20_000):
                s.lock("a", 10**9 + now)
                self.assertTrue(s.acquire("b", now, 1))
            size, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(size, 200_000)
        self.assertIsNone(s.acquire_any(19_999, 1))
        self.assertEqual(s.acquire_any(20_000, 1), "b")

    def test_far_future_times_stay_exact(self):
        # As floats, 10**17 and 10**17 + 1 are equal.
        s = AccountScheduler(["a", "b"])
        s.lock("a", 10**17 + 1)
        s.lock("b", 10**17 + 2)
        self.assertEqual(s.next_free_time(10**17), 10**17 + 1)
        self.assertIsNone(s.acquire_any(10**17, 1))
        self.assertEqual(s.acquire_any(10**17 + 1, 1), "a")

    def test_early_end_then_new_lock_with_the_old_end(self):
        # The account gets the same end twice, so two equal entries may exist.
        s = AccountScheduler(["a", "b"])
        s.lock("a", 10)
        self.assertTrue(s.release("a", 2))
        s.lock("a", 10)
        self.assertEqual(s.acquire_any(3, 50), "b")
        self.assertIsNone(s.acquire_any(9, 1))
        self.assertEqual(s.acquire_any(10, 5), "a")
        self.assertIsNone(s.acquire_any(10, 5))

    def test_large_pool(self):
        n = 50_000
        names = [f"acct{i}" for i in range(n)]
        s = AccountScheduler(names)
        self.assertEqual([s.acquire_any(0, n) for _ in range(n)], names)
        # Every account is locked, so each of these calls must return quickly.
        self.assertTrue(all(s.acquire_any(1, 1) is None for _ in range(n)))
        self.assertEqual(s.acquire_any(n, 1), names[0])


if __name__ == "__main__":
    unittest.main()
