"""Tests for g032. Run with: practicebank test g032 --target solution"""

import random
import unittest
from typing import Dict, List, Optional, Tuple

from solution import (
    LifoLockerSystem,
    LockerError,
    LockerSystem,
    SizedLockerSystem,
    parse_and_run,
    process_operations,
)


# ---------- brute-force references ----------

def brute_smallest(n: int, ops: List[Tuple[str, str]]) -> List[int]:
    """Scan an occupancy array for the first empty locker on every STORE."""
    occupied: List[Optional[str]] = [None] * (n + 1)
    where: Dict[str, int] = {}
    out = []
    for op, user in ops:
        if op == "STORE":
            k = next(i for i in range(1, n + 1) if occupied[i] is None)
            occupied[k] = user
            where[user] = k
            out.append(k)
        else:
            k = where.pop(user)
            occupied[k] = None
            out.append(k)
    return out


def brute_lifo(n: int, ops: List[Tuple[str, str]]) -> List[int]:
    """Track a timestamp of the latest free event per locker and pick the newest."""
    freed_at: Dict[int, int] = {}  # locker -> time it was freed
    used = set()
    where: Dict[str, int] = {}
    out = []
    for t, (op, user) in enumerate(ops):
        if op == "STORE":
            if freed_at:
                k = max(freed_at, key=lambda x: freed_at[x])
                del freed_at[k]
            else:
                k = min(i for i in range(1, n + 1) if i not in used)
            used.add(k)
            where[user] = k
            out.append(k)
        else:
            k = where.pop(user)
            freed_at[k] = t
            out.append(k)
    return out


def brute_sized(sizes: List[int], ops: List[Tuple[str, str, int]]) -> List[int]:
    """Sort candidate lockers by (size class, number) on every STORE."""
    free = set(range(1, len(sizes) + 1))
    where: Dict[str, int] = {}
    out = []
    for op, user, s in ops:
        if op == "STORE":
            cands = [k for k in free if sizes[k - 1] >= s]
            if not cands:
                out.append(-1)
                continue
            k = min(cands, key=lambda x: (sizes[x - 1], x))
            free.remove(k)
            where[user] = k
            out.append(k)
        else:
            k = where.pop(user)
            free.add(k)
            out.append(k)
    return out


def random_ops(rng: random.Random, n: int, q: int) -> List[Tuple[str, str]]:
    """Make a valid op sequence: STORE only when a locker is free, PICKUP only from holders."""
    holders: List[str] = []
    ops = []
    uid = 0
    for _ in range(q):
        if holders and (len(holders) == n or rng.random() < 0.45):
            u = holders.pop(rng.randrange(len(holders)))
            ops.append(("PICKUP", u))
        else:
            u = f"u{uid}"
            uid += 1
            holders.append(u)
            ops.append(("STORE", u))
    return ops


# ---------- base problem ----------

class TestBase(unittest.TestCase):
    def test_reference_example(self):
        ops = [("STORE", "alice"), ("STORE", "bob"), ("PICKUP", "alice"),
               ("STORE", "carol"), ("PICKUP", "bob"), ("STORE", "dave")]
        self.assertEqual(process_operations(3, ops), [1, 2, 1, 1, 2, 2])

    def test_reference_example_text_format(self):
        text = "3 6\nSTORE alice\nSTORE bob\nPICKUP alice\nSTORE carol\nPICKUP bob\nSTORE dave\n"
        self.assertEqual(parse_and_run(text), [1, 2, 1, 1, 2, 2])

    def test_empty(self):
        self.assertEqual(process_operations(5, []), [])
        self.assertEqual(parse_and_run(""), [])
        self.assertEqual(parse_and_run("4 0"), [])

    def test_single_locker(self):
        ops = [("STORE", "a"), ("PICKUP", "a"), ("STORE", "b"), ("PICKUP", "b")]
        self.assertEqual(process_operations(1, ops), [1, 1, 1, 1])

    def test_smallest_wins_among_several_freed(self):
        s = LockerSystem(5)
        for u in "abcde":
            s.store(u)
        s.pickup("d")
        s.pickup("b")
        s.pickup("e")
        self.assertEqual(s.store("x"), 2)
        self.assertEqual(s.store("y"), 4)
        self.assertEqual(s.store("z"), 5)

    def test_freed_beats_fresh(self):
        s = LockerSystem(10)
        s.store("a")
        s.store("b")
        s.pickup("a")
        self.assertEqual(s.store("c"), 1)
        self.assertEqual(s.store("d"), 3)

    def test_user_can_store_again(self):
        s = LockerSystem(3)
        s.store("a")
        s.store("b")
        s.pickup("a")
        self.assertEqual(s.store("a"), 1)

    def test_errors(self):
        s = LockerSystem(1)
        s.store("a")
        with self.assertRaises(LockerError):
            s.store("a")
        with self.assertRaises(LockerError):
            s.store("b")
        with self.assertRaises(LockerError):
            s.pickup("nobody")
        with self.assertRaises(ValueError):
            process_operations(1, [("OPEN", "a")])
        with self.assertRaises(ValueError):
            LockerSystem(-1)

    def test_holder_and_free_count(self):
        s = LockerSystem(3)
        s.store("a")
        s.store("b")
        self.assertEqual(s.holder(2), "b")
        self.assertIsNone(s.holder(3))
        self.assertEqual(s.free_count(), 1)
        s.pickup("b")
        self.assertIsNone(s.holder(2))
        self.assertEqual(s.free_count(), 2)

    def test_huge_n_lazy(self):
        s = LockerSystem(10 ** 9)
        self.assertEqual(s.store("a"), 1)
        self.assertEqual(s.store("b"), 2)
        self.assertEqual(s.free_count(), 10 ** 9 - 2)

    def test_large_sequential(self):
        n = 200_000
        ops = [("STORE", f"u{i}") for i in range(n)]
        self.assertEqual(process_operations(n, ops), list(range(1, n + 1)))

    def test_randomized_vs_brute(self):
        rng = random.Random(32)
        for _ in range(300):
            n = rng.randint(1, 12)
            ops = random_ops(rng, n, rng.randint(0, 40))
            self.assertEqual(process_operations(n, ops), brute_smallest(n, ops))


# ---------- Variant 2 ----------

class TestLifo(unittest.TestCase):
    def test_example_under_lifo(self):
        s = LifoLockerSystem(3)
        out = [s.store("alice"), s.store("bob"), s.pickup("alice"),
               s.store("carol"), s.pickup("bob"), s.store("dave")]
        self.assertEqual(out, [1, 2, 1, 1, 2, 2])

    def test_lifo_differs_from_smallest(self):
        s = LifoLockerSystem(3)
        for u in "abc":
            s.store(u)
        s.pickup("a")
        s.pickup("c")
        self.assertEqual(s.store("x"), 3)  # smallest-free would give 1
        self.assertEqual(s.store("y"), 1)

    def test_errors(self):
        s = LifoLockerSystem(1)
        s.store("a")
        with self.assertRaises(LockerError):
            s.store("b")
        with self.assertRaises(LockerError):
            s.store("a")
        with self.assertRaises(LockerError):
            s.pickup("z")

    def test_randomized_vs_brute(self):
        rng = random.Random(2)
        for _ in range(300):
            n = rng.randint(1, 10)
            ops = random_ops(rng, n, rng.randint(0, 40))
            s = LifoLockerSystem(n)
            got = [s.store(u) if op == "STORE" else s.pickup(u) for op, u in ops]
            self.assertEqual(got, brute_lifo(n, ops))


# ---------- Variant 3 ----------

class TestSized(unittest.TestCase):
    def test_smallest_class_that_fits(self):
        s = SizedLockerSystem([3, 1, 2, 1, 3])
        self.assertEqual(s.store("a", 1), 2)
        self.assertEqual(s.store("b", 1), 4)
        self.assertEqual(s.store("c", 1), 3)  # small class empty, medium next
        self.assertEqual(s.store("d", 3), 1)
        self.assertEqual(s.store("e", 2), 5)
        with self.assertRaises(LockerError):
            s.store("f", 1)
        self.assertEqual(s.pickup("b"), 4)
        self.assertEqual(s.store("f", 1), 4)

    def test_item_too_big(self):
        s = SizedLockerSystem([1, 2])
        with self.assertRaises(LockerError):
            s.store("a", 3)

    def test_errors(self):
        with self.assertRaises(ValueError):
            SizedLockerSystem([0, 1])
        s = SizedLockerSystem([1])
        s.store("a", 1)
        with self.assertRaises(LockerError):
            s.store("a", 1)
        with self.assertRaises(LockerError):
            s.pickup("q")

    def test_empty_building(self):
        s = SizedLockerSystem([])
        with self.assertRaises(LockerError):
            s.store("a", 1)

    def test_randomized_vs_brute(self):
        rng = random.Random(7)
        for _ in range(200):
            n = rng.randint(1, 10)
            sizes = [rng.randint(1, 3) for _ in range(n)]
            s = SizedLockerSystem(sizes)
            holders: List[str] = []
            ops: List[Tuple[str, str, int]] = []
            got: List[int] = []
            for i in range(rng.randint(0, 40)):
                if holders and rng.random() < 0.4:
                    u = holders.pop(rng.randrange(len(holders)))
                    ops.append(("PICKUP", u, 0))
                    got.append(s.pickup(u))
                else:
                    u, size = f"u{i}", rng.randint(1, 3)
                    ops.append(("STORE", u, size))
                    try:
                        got.append(s.store(u, size))
                        holders.append(u)
                    except LockerError:
                        got.append(-1)
            self.assertEqual(got, brute_sized(sizes, ops))


class TestAdversarial(unittest.TestCase):
    def test_free_all_then_refill_in_ascending_order(self):
        n = 50_000
        ops = [("STORE", f"u{i}") for i in range(n)]
        ops += [("PICKUP", f"u{i}") for i in reversed(range(n))]
        ops += [("STORE", f"v{i}") for i in range(n)]
        out = process_operations(n, ops)
        self.assertEqual(out[2 * n:], list(range(1, n + 1)))

    def test_freed_below_counter_with_fresh_left(self):
        # Lockers 4 and 5 are never used, but freed locker 2 must win over 4.
        s = LockerSystem(5)
        for u in "abc":
            s.store(u)
        s.pickup("b")
        self.assertEqual(s.store("d"), 2)
        self.assertEqual(s.store("e"), 4)

    def test_medium_random_vs_brute(self):
        rng = random.Random(3232)
        n = 300
        ops = random_ops(rng, n, 3000)
        self.assertEqual(process_operations(n, ops), brute_smallest(n, ops))


if __name__ == "__main__":
    unittest.main()
