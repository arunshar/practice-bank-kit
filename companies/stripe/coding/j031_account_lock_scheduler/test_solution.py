import random
import tracemalloc
import unittest

from solution import (
    AccountScheduler,
    FixedLengthScheduler,
    ForwardTimeScheduler,
    LargePoolScheduler,
    LRUCache,
)

ANY_TIME = (AccountScheduler, LargePoolScheduler)
ALL_THREE = (AccountScheduler, LargePoolScheduler, ForwardTimeScheduler)


class SlowScheduler:
    """Brute force: plain dictionaries and a full scan for each question."""

    def __init__(self, accounts, locked_until=None):
        self.until = {a: (locked_until or {}).get(a, 0) for a in accounts}
        self.last_use = dict.fromkeys(accounts, 0)
        self.uses = 0
        self.t = 0

    def is_available(self, account, t):
        self.t = t
        return t >= self.until[account]

    def acquire(self, account=None, duration=None):
        free = [a for a in self.until if self.until[a] <= self.t]
        if account is None:
            if not free:
                return None
            # min keeps the first of equal values, which is the list order.
            account = min(free, key=lambda a: self.last_use[a])
        if account not in free:
            return None
        self.uses += 1
        self.last_use[account] = self.uses
        self.until[account] = self.t + duration
        return account

    def release(self, account):
        if self.until[account] <= self.t:
            return False
        self.until[account] = self.t
        return True

    def locked_accounts(self):
        return {a: u for a, u in self.until.items() if u > self.t}

    def next_free_time(self):
        return max(self.t, min(self.until.values())) if self.until else None


class BaseTests(unittest.TestCase):
    def test_example_1(self):
        for cls in ANY_TIME:
            with self.subTest(cls=cls.__name__):
                s = cls([1, 2, 3, 4], {1: 10, 2: 5, 3: 0, 4: 20})
                self.assertIs(s.is_available(1, 8), False)
                self.assertIs(s.is_available(2, 8), True)
                self.assertIs(s.is_available(3, 1), True)
                self.assertIs(s.is_available(4, 21), True)

    def test_lock_covers_the_start_and_not_the_end(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a"], {"a": 10})
                self.assertIs(s.is_available("a", 9), False)
                self.assertIs(s.is_available("a", 10), True)

    def test_account_without_a_given_lock_is_unlocked(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                self.assertTrue(cls(["a", "b"], {"b": 3}).is_available("a", 0))
                self.assertTrue(cls(["a"]).is_available("a", 0))

    def test_caller_dictionary_is_not_changed(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                locks = {1: 0}
                s = cls([1], locks)
                self.assertEqual(s.acquire(1, 5), 1)
                self.assertEqual(locks, {1: 0})
                locks[1] = 99
                self.assertTrue(s.is_available(1, 5))


class AcquireTests(unittest.TestCase):
    def test_example_2(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls([1, 2, 3, 4], {1: 10, 2: 5, 3: 0, 4: 20})
                self.assertTrue(s.is_available(2, 8))
                self.assertEqual(s.acquire(2, 4), 2)
                self.assertFalse(s.is_available(2, 11))
                self.assertIsNone(s.acquire(2, 50))
                self.assertTrue(s.is_available(2, 12))

    def test_example_3(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls([1, 2, 3, 4], {1: 10, 2: 5, 3: 0, 4: 20})
                self.assertFalse(s.is_available(1, 8))
                self.assertEqual(s.acquire(duration=4), 2)
                self.assertEqual(s.acquire(duration=1), 3)
                self.assertIsNone(s.acquire(duration=1))
                self.assertFalse(s.is_available(4, 12))
                self.assertEqual(s.acquire(duration=30), 1)
                self.assertEqual(s.acquire(duration=30), 2)
                self.assertEqual(s.acquire(duration=30), 3)
                self.assertIsNone(s.acquire(duration=30))

    def test_time_starts_at_zero(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"], {"a": 1})
                self.assertIsNone(s.acquire("a", 5))
                self.assertEqual(s.acquire("b", 5), "b")
                self.assertFalse(s.is_available("b", 4))
                self.assertTrue(s.is_available("b", 5))

    def test_all_available_follows_the_list_order(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["z", 7, "a"])
                self.assertEqual(
                    [s.acquire(duration=9) for _ in range(4)], ["z", 7, "a", None]
                )

    def test_no_accounts(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                self.assertIsNone(cls([]).acquire(duration=1))
        self.assertIsNone(FixedLengthScheduler([], 1).acquire())

    def test_id_zero_is_a_normal_account(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls([0, 1])
                self.assertEqual(s.acquire(duration=5), 0)
                self.assertIsNone(s.acquire(0, 5))
                self.assertTrue(s.is_available(1, 0))

    def test_named_acquire_is_a_use_and_a_query_is_not(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b", "c"])
                s.acquire("a", 1)
                s.is_available("b", 5)
                self.assertEqual(s.acquire(duration=1), "b")
                self.assertEqual(s.acquire(duration=1), "c")
                self.assertEqual(s.acquire(duration=1), "a")

    def test_refused_acquire_is_not_a_use(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"])
                s.acquire("a", 5)
                s.acquire("b", 1)
                self.assertIsNone(s.acquire("a", 5))
                s.is_available("a", 5)
                self.assertEqual(s.acquire(duration=1), "a")

    def test_last_use_decides_and_not_the_end_of_the_lock(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"])
                s.acquire("a", 10)
                s.acquire("b", 1)
                s.is_available("a", 10)
                self.assertEqual(s.acquire(duration=1), "a")

    def test_uses_at_the_same_time_keep_call_order(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b", "c"])
                for account in ["c", "a", "b"]:
                    s.acquire(account, 1)
                s.is_available("a", 1)
                self.assertEqual([s.acquire(duration=5) for _ in range(3)], ["c", "a", "b"])

    def test_equal_ends_with_mixed_id_types(self):
        # A heap that compares ids on a tie would fail on an int and a string.
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["b", 2, "a", 1], {"b": 4, 2: 4, "a": 4, 1: 4})
                s.is_available(1, 4)
                self.assertEqual(
                    [s.acquire(duration=3) for _ in range(5)], ["b", 2, "a", 1, None]
                )

    def test_named_use_moves_an_account_that_was_already_free(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b", "c"])
                self.assertEqual(s.acquire(duration=1), "a")
                self.assertEqual(s.acquire("b", 1), "b")
                s.is_available("a", 1)
                self.assertEqual(s.acquire("a", 1), "a")
                s.is_available("a", 2)
                self.assertEqual([s.acquire(duration=9) for _ in range(4)], ["c", "b", "a", None])

    def test_time_may_go_back(self):
        for cls in ANY_TIME:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"], {"a": 6, "b": 3})
                s.is_available("a", 9)
                self.assertEqual(s.acquire("b", 1), "b")
                self.assertFalse(s.is_available("b", 2))
                self.assertIsNone(s.acquire(duration=1))
                self.assertTrue(s.is_available("a", 6))
                self.assertEqual(s.acquire(duration=1), "a")
                self.assertTrue(s.is_available("a", 9))


class VariantTests(unittest.TestCase):
    def test_release(self):
        for cls in ANY_TIME:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"])
                self.assertIs(s.release("a"), False)
                s.acquire("a", 10)
                s.acquire("b", 1)
                s.is_available("a", 3)
                self.assertIs(s.release("a"), True)
                self.assertIs(s.release("a"), False)
                # A release is not a use, so a still has the older use.
                self.assertEqual(s.acquire(duration=1), "a")
                s.is_available("a", 4)
                self.assertIs(s.release("a"), False)

    def test_locked_accounts(self):
        for cls in ANY_TIME:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"], {"a": 10})
                self.assertEqual(s.locked_accounts(), {"a": 10})
                s.is_available("a", 9)
                s.acquire("b", 5)
                self.assertEqual(s.locked_accounts(), {"a": 10, "b": 14})
                s.is_available("a", 10)
                self.assertEqual(s.locked_accounts(), {"b": 14})

    def test_next_free_time(self):
        for cls in ANY_TIME:
            with self.subTest(cls=cls.__name__):
                self.assertIsNone(cls([]).next_free_time())
                s = cls(["a", "b"], {"a": 12})
                s.is_available("a", 3)
                self.assertEqual(s.next_free_time(), 3)
                s.acquire("b", 4)
                self.assertEqual(s.next_free_time(), 7)
                s.is_available("a", 7)
                s.acquire("b", 30)
                self.assertEqual(s.next_free_time(), 12)
                s.is_available("a", 12)
                self.assertEqual(s.next_free_time(), 12)

    def test_fixed_length(self):
        s = FixedLengthScheduler(["a", "b"], 5)
        self.assertEqual(s.acquire("a"), "a")
        self.assertIs(s.is_available("a", 4), False)
        self.assertIsNone(s.acquire("a"))
        self.assertEqual(s.acquire(), "b")
        self.assertIsNone(s.acquire())
        self.assertIs(s.is_available("a", 5), True)
        self.assertEqual(s.acquire(), "a")
        self.assertIs(s.is_available("b", 8), False)
        self.assertIsNone(s.acquire())
        self.assertIs(s.is_available("b", 9), True)
        self.assertEqual(s.acquire(), "b")

    def test_time_must_not_go_back_in_variants_2_and_4(self):
        for s in (ForwardTimeScheduler(["a"]), FixedLengthScheduler(["a"], 1)):
            s.is_available("a", 5)
            self.assertTrue(s.is_available("a", 5))
            with self.assertRaises(ValueError):
                s.is_available("a", 4)


class CacheTests(unittest.TestCase):
    def test_get_counts_as_a_use(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertEqual(cache.get("a"), 1)
        cache.put("c", 3)
        self.assertEqual([cache.get(k) for k in "abc"], [1, -1, 3])

    def test_put_on_a_known_key_updates_and_counts_as_a_use(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("a", 9)
        cache.put("c", 3)
        self.assertEqual([cache.get(k) for k in "abc"], [9, -1, 3])

    def test_capacity_one(self):
        cache = LRUCache(1)
        self.assertEqual(cache.get("a"), -1)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertEqual([cache.get("a"), cache.get("b")], [-1, 2])

    def test_bad_capacity(self):
        for bad in (0, -1, 1.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                LRUCache(bad)

    def test_matches_a_plain_list(self):
        rng = random.Random(33)
        for _ in range(200):
            capacity = rng.randint(1, 4)
            cache, pairs = LRUCache(capacity), []  # pairs run from oldest to newest
            for step in range(60):
                key = rng.randrange(6)
                old = [p for p in pairs if p[0] == key]
                rest = [p for p in pairs if p[0] != key]
                if rng.random() < 0.5:
                    self.assertEqual(cache.get(key), old[0][1] if old else -1)
                    pairs = rest + old
                else:
                    cache.put(key, step)
                    pairs = (rest + [(key, step)])[-capacity:]


class BadInputTests(unittest.TestCase):
    def test_bad_accounts_and_locks(self):
        for cls in ALL_THREE:
            for args in (
                ([""],), (["  "],), ([None],), ([True],), ([1.0],), ([("a",)],),
                ([1, 1],), (["a"], {"b": 1}), (["a"], {"a": -1}), (["a"], {"a": 1.0}),
                (["a"], {"a": None}), ([1], {"1": 5}),
            ):
                with self.subTest(cls=cls.__name__, args=args), self.assertRaises(ValueError):
                    cls(*args)

    def test_unknown_account(self):
        schedulers = [cls([1, "a"]) for cls in ALL_THREE]
        schedulers.append(FixedLengthScheduler([1, "a"], 1))
        for s in schedulers:
            for bad in ("A", "1", 2, True, 1.0, ["a"]):
                with self.subTest(s=type(s).__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        s.is_available(bad, 0)
                    with self.assertRaises(ValueError):
                        if isinstance(s, FixedLengthScheduler):
                            s.acquire(bad)
                        else:
                            s.acquire(bad, 1)

    def test_bad_numbers(self):
        for cls in ALL_THREE:
            s = cls(["a"])
            for bad in (-1, 1.0, "1", True, None):
                with self.subTest(cls=cls.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        s.is_available("a", bad)
                    with self.assertRaises(ValueError):
                        s.acquire("a", bad)
                    with self.assertRaises(ValueError):
                        s.acquire(None, bad)
            for call in (lambda: s.acquire("a", 0), lambda: s.acquire("a"), s.acquire):
                with self.assertRaises(ValueError):
                    call()
            self.assertEqual(s.acquire(duration=1), "a")
        with self.assertRaises(ValueError):
            FixedLengthScheduler(["a"], 0)

    def test_refused_query_does_not_move_the_time(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a"], {"a": 50})
                with self.assertRaises(ValueError):
                    s.is_available("b", 100)
                self.assertIsNone(s.acquire("a", 1))


class RandomTests(unittest.TestCase):
    def compare(self, seed, classes, time_goes_back, extra):
        rng = random.Random(seed)
        for _ in range(250):
            names = [f"acct{i}" for i in range(rng.randint(1, 6))]
            rng.shuffle(names)
            locks = {n: rng.randint(0, 12) for n in names if rng.random() < 0.5}
            fast = [cls(names, locks) for cls in classes]
            slow = SlowScheduler(names, locks)
            t = 0
            for _ in range(100):
                t += rng.choice([0, 1, 1, 2, 5])
                if time_goes_back and rng.random() < 0.3:
                    t = rng.randint(0, t)
                account, duration = rng.choice(names), rng.randint(1, 12)
                method, args = rng.choice(
                    [
                        ("is_available", (account, t)),
                        ("is_available", (account, t)),
                        ("acquire", (account, duration)),
                        ("acquire", (None, duration)),
                        ("acquire", (None, duration)),
                    ]
                    + extra(account)
                )
                expected = getattr(slow, method)(*args)
                if method != "is_available":
                    t = slow.t
                for s in fast:
                    self.assertEqual(
                        getattr(s, method)(*args), expected, (type(s).__name__, method, args)
                    )

    def test_any_time_order_matches_brute_force(self):
        self.compare(
            31, ANY_TIME, True,
            lambda a: [("release", (a,)), ("locked_accounts", ()), ("next_free_time", ())],
        )

    def test_forward_time_matches_brute_force(self):
        self.compare(32, (ForwardTimeScheduler,), False, lambda a: [])

    def test_fixed_length_matches_brute_force(self):
        rng = random.Random(34)
        for _ in range(300):
            names = [f"acct{i}" for i in range(rng.randint(1, 6))]
            duration = rng.randint(1, 8)
            fixed, slow = FixedLengthScheduler(names, duration), SlowScheduler(names)
            t = 0
            for _ in range(80):
                t += rng.choice([0, 0, 1, 2, 4])
                account = rng.choice(names)
                self.assertEqual(fixed.is_available(account, t), slow.is_available(account, t))
                choice = rng.choice([account, None])
                self.assertEqual(fixed.acquire(choice), slow.acquire(choice, duration))

    def test_memory_does_not_grow_with_the_number_of_calls(self):
        for cls in ALL_THREE:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"])
                tracemalloc.start()
                try:
                    for t in range(10_000):
                        s.is_available("b", t)
                        self.assertEqual(s.acquire("b", 1), "b")
                    size, _ = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(size, 100_000)
                s.is_available("b", 10_000)
                self.assertEqual(s.acquire(duration=1), "a")

    def test_far_future_times_stay_exact(self):
        # As floats, 10**17 and 10**17 + 1 are equal.
        for cls in ANY_TIME:
            with self.subTest(cls=cls.__name__):
                s = cls(["a", "b"], {"a": 10**17 + 2, "b": 10**17 + 1})
                s.is_available("a", 10**17)
                self.assertEqual(s.next_free_time(), 10**17 + 1)
                self.assertIsNone(s.acquire(duration=1))
                s.is_available("a", 10**17 + 1)
                self.assertEqual(s.acquire(duration=1), "b")

    def test_large_pool(self):
        # The first 19,999 accounts are locked, so a scan from the oldest use is slow here.
        n = 20_000
        names = list(range(n))
        for cls in (LargePoolScheduler, ForwardTimeScheduler):
            with self.subTest(cls=cls.__name__):
                s = cls(names, {i: 10**9 for i in range(n - 1)})
                for t in range(n):
                    s.is_available(0, t)
                    self.assertEqual(s.acquire(duration=1), n - 1)


if __name__ == "__main__":
    unittest.main()
