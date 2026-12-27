"""Dictionary models that scan for the smallest free locker, the latest freed locker, or the smallest fitting class."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
ERROR = "error"
USERS = ["a", "A", "bob", "Bob", "u7", "7", "x_y", "STORE"]


class OracleRejected(Exception):
    """The model rejects an operation, so the class under test must raise LockerError."""


class SmallestModel:
    """Base rule: a STORE scans upward from locker 1 for the first empty locker."""

    def __init__(self, n):
        self.n = n
        self.held = {}  # locker number -> user

    def _locker_of(self, user):
        for locker, holder in self.held.items():
            if holder == user:
                return locker
        return None

    def store(self, user):
        if self._locker_of(user) is not None:
            raise OracleRejected
        locker = 1
        while locker in self.held:
            locker += 1
        if locker > self.n:
            raise OracleRejected
        self.held[locker] = user
        return locker

    def pickup(self, user):
        locker = self._locker_of(user)
        if locker is None:
            raise OracleRejected
        del self.held[locker]
        return locker

    def holder(self, locker):
        return self.held.get(locker)

    def free_count(self):
        return self.n - len(self.held)


class RecentModel:
    """Variant 2: reuse the free locker with the latest free time, else the smallest never-used one."""

    def __init__(self, n):
        self.n = n
        self.held = {}  # user -> locker
        self.ever_used = set()
        self.freed_at = {}  # used locker that is free now -> time it was freed
        self.clock = 0

    def store(self, user):
        if user in self.held:
            raise OracleRejected
        if self.freed_at:
            locker = max(self.freed_at, key=lambda k: self.freed_at[k])
            del self.freed_at[locker]
        else:
            locker = 1
            while locker in self.ever_used:
                locker += 1
            if locker > self.n:
                raise OracleRejected
        self.ever_used.add(locker)
        self.held[user] = locker
        return locker

    def pickup(self, user):
        if user not in self.held:
            raise OracleRejected
        locker = self.held.pop(user)
        self.clock += 1
        self.freed_at[locker] = self.clock
        return locker


class SizedModel:
    """Variant 3: among free lockers whose class is at least the item size, take the least (class, number)."""

    def __init__(self, sizes):
        self.sizes = list(sizes)
        self.free = set(range(1, len(sizes) + 1))
        self.held = {}  # user -> locker

    def store(self, user, item_size):
        if user in self.held:
            raise OracleRejected
        fits = [k for k in self.free if self.sizes[k - 1] >= item_size]
        if not fits:
            raise OracleRejected
        locker = min(fits, key=lambda k: (self.sizes[k - 1], k))
        self.free.remove(locker)
        self.held[user] = locker
        return locker

    def pickup(self, user):
        if user not in self.held:
            raise OracleRejected
        locker = self.held.pop(user)
        self.free.add(locker)
        return locker


def probes_for(n):
    """Lockers whose holder is read after every step: all of them when n is small."""
    probes = list(range(1, min(n, 8) + 1))
    if n > 8:
        probes.append(n)
    return probes


def oracle_base_trace(n, ops):
    model = SmallestModel(n)
    probes = probes_for(n)
    trace = []
    for op, user in ops:
        try:
            out = model.store(user) if op == "STORE" else model.pickup(user)
        except OracleRejected:
            out = ERROR
        trace.append((out, [model.holder(k) for k in probes], model.free_count()))
    return trace


def oracle_outputs(n, ops):
    model = SmallestModel(n)
    return [model.store(u) if op == "STORE" else model.pickup(u) for op, u in ops]


def oracle_recent_trace(n, ops):
    model = RecentModel(n)
    trace = []
    for op, user in ops:
        try:
            trace.append(model.store(user) if op == "STORE" else model.pickup(user))
        except OracleRejected:
            trace.append(ERROR)
    return trace


def oracle_sized_trace(sizes, ops):
    model = SizedModel(sizes)
    trace = []
    for op, user, size in ops:
        try:
            trace.append(model.store(user, size) if op == "STORE" else model.pickup(user))
        except OracleRejected:
            trace.append(ERROR)
    return trace


def valid_ops(rng, n, q):
    """A sequence that keeps the input guarantees: STORE only when a locker is free and the user holds none."""
    holders = []
    ops = []
    for _ in range(q):
        idle = [u for u in USERS if u not in holders]
        can_store = len(holders) < n and idle
        if holders and (not can_store or rng.random() < 0.45):
            user = holders.pop(rng.randrange(len(holders)))
            ops.append(("PICKUP", user))
        else:
            user = rng.choice(idle)
            holders.append(user)
            ops.append(("STORE", user))
    return ops


def any_ops(rng, q):
    """A sequence that may hold a double STORE, an unknown PICKUP, or a STORE into a full building."""
    return [(rng.choice(("STORE", "PICKUP")), rng.choice(USERS[:5])) for _ in range(q)]


def as_text(n, ops, trailing_newline):
    lines = [f"{n} {len(ops)}"] + [f"{op} {user}" for op, user in ops]
    return "\n".join(lines) + ("\n" if trailing_newline else "")


class LockerDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def base_trace(n, ops):
            system = solution.LockerSystem(n)
            probes = probes_for(n)
            trace = []
            for op, user in ops:
                try:
                    out = system.store(user) if op == "STORE" else system.pickup(user)
                except solution.LockerError:
                    out = ERROR
                trace.append((out, [system.holder(k) for k in probes], system.free_count()))
            return trace

        def recent_trace(n, ops):
            system = solution.LifoLockerSystem(n)
            trace = []
            for op, user in ops:
                try:
                    trace.append(system.store(user) if op == "STORE" else system.pickup(user))
                except solution.LockerError:
                    trace.append(ERROR)
            return trace

        def sized_trace(sizes, ops):
            system = solution.SizedLockerSystem(list(sizes))
            trace = []
            for op, user, size in ops:
                try:
                    trace.append(system.store(user, size) if op == "STORE" else system.pickup(user))
                except solution.LockerError:
                    trace.append(ERROR)
            return trace

        def check_base(n, ops, label):
            nonlocal checked
            if base_trace(n, ops) != oracle_base_trace(n, ops):
                self.fail(f"LockerSystem {label} seed {SEED} {(n, ops)!r}")
            checked += 1

        def check_recent(n, ops, label):
            nonlocal checked
            if recent_trace(n, ops) != oracle_recent_trace(n, ops):
                self.fail(f"LifoLockerSystem {label} seed {SEED} {(n, ops)!r}")
            checked += 1

        def check_sized(sizes, ops, label):
            nonlocal checked
            if sized_trace(sizes, ops) != oracle_sized_trace(sizes, ops):
                self.fail(f"SizedLockerSystem {label} seed {SEED} {(sizes, ops)!r}")
            checked += 1

        def check_batch(n, ops, label, one_pass):
            nonlocal checked
            want = oracle_outputs(n, ops)
            source = iter(list(ops)) if one_pass else list(ops)
            if solution.process_operations(n, source) != want:
                self.fail(f"process_operations {label} seed {SEED} {(n, ops)!r}")
            text = as_text(n, ops, trailing_newline=not one_pass)
            if solution.parse_and_run(text) != want:
                self.fail(f"parse_and_run {label} seed {SEED} {text!r}")
            checked += 2

        # Hand-picked edge samples.
        example = [("STORE", "alice"), ("STORE", "bob"), ("PICKUP", "alice"),
                   ("STORE", "carol"), ("PICKUP", "bob"), ("STORE", "dave")]
        check_batch(3, example, "example", one_pass=False)
        check_base(3, example, "example")
        check_recent(3, example, "example")
        one_locker = [("STORE", "a"), ("PICKUP", "a"), ("STORE", "b"), ("PICKUP", "b")]
        check_batch(1, one_locker, "one locker", one_pass=True)
        check_recent(1, one_locker, "one locker")
        separating = [("STORE", "a"), ("STORE", "b"), ("STORE", "c"), ("PICKUP", "a"),
                      ("PICKUP", "c"), ("STORE", "x"), ("STORE", "y")]
        check_base(3, separating, "rules differ")
        check_recent(3, separating, "rules differ")
        rejected = [("STORE", "a"), ("STORE", "a"), ("STORE", "b"), ("PICKUP", "nobody"),
                    ("PICKUP", "a"), ("PICKUP", "a"), ("STORE", "b"), ("STORE", "A")]
        check_base(1, rejected, "rejected ops")
        check_recent(1, rejected, "rejected ops")
        case_sensitive = [("STORE", "a"), ("STORE", "A"), ("PICKUP", "a"), ("STORE", "a"),
                          ("PICKUP", "A"), ("STORE", "Bob"), ("STORE", "bob")]
        check_base(4, case_sensitive, "case-sensitive users")
        check_recent(4, case_sensitive, "case-sensitive users")
        check_batch(4, case_sensitive, "case-sensitive users", one_pass=False)
        big = [("STORE", "a"), ("STORE", "b"), ("STORE", "c"), ("PICKUP", "b"),
               ("PICKUP", "a"), ("STORE", "d"), ("STORE", "e"), ("STORE", "f")]
        for n in (200_000, 10 ** 9):
            check_base(n, big, "large n")
        check_recent(200_000, big, "large n")
        check_batch(200_000, big, "large n", one_pass=False)
        for n in (1, 5):
            check_batch(n, [], "empty", one_pass=False)
            check_base(n, [], "empty")
        self.assertEqual(solution.parse_and_run(""), [], f"parse_and_run seed {SEED} ''")
        self.assertEqual(solution.parse_and_run("4 0"), [], f"parse_and_run seed {SEED} '4 0'")
        checked += 2
        with self.assertRaises(ValueError, msg=f"LockerSystem seed {SEED} n=-1"):
            solution.LockerSystem(-1)
        with self.assertRaises(ValueError, msg=f"process_operations seed {SEED} unknown op"):
            solution.process_operations(2, [("STORE", "a"), ("OPEN", "b")])
        with self.assertRaises(ValueError, msg=f"SizedLockerSystem seed {SEED} class 0"):
            solution.SizedLockerSystem([0, 1])
        checked += 3
        check_sized([], [("STORE", "a", 1), ("PICKUP", "a", 0)], "empty building")
        check_sized([3, 1, 2, 1, 3],
                    [("STORE", "a", 1), ("STORE", "b", 1), ("STORE", "c", 1), ("STORE", "d", 3),
                     ("STORE", "e", 2), ("STORE", "f", 1), ("PICKUP", "b", 0), ("STORE", "f", 1),
                     ("STORE", "f", 1), ("PICKUP", "q", 0)],
                    "classes in turn")
        check_sized([1, 2], [("STORE", "a", 3), ("STORE", "a", 2), ("STORE", "b", 2)], "too big")
        check_sized([5, 5, 1, 5], [("STORE", "a", 2), ("STORE", "b", 2), ("PICKUP", "a", 0),
                                   ("STORE", "c", 4), ("STORE", "d", 1), ("STORE", "e", 1)],
                    "gap in classes")
        medium_rng = random.Random(SEED + 1)
        medium = valid_ops(medium_rng, 300, 600)
        check_batch(300, medium, "medium", one_pass=False)

        # Random small inputs.
        while checked < 500:
            n = rng.randint(1, 6)
            q = rng.randint(0, 18)
            if rng.random() < 0.5:
                ops = valid_ops(rng, n, q)
                check_batch(n, ops, "random valid", one_pass=rng.random() < 0.5)
            else:
                ops = any_ops(rng, q)
            check_base(n, ops, "random")
            check_recent(n, ops, "random")
            k = rng.randint(0, 6)
            sizes = [rng.choice((1, 1, 2, 3, 3, 5)) for _ in range(k)]
            sized_ops = []
            for _ in range(rng.randint(0, 14)):
                if rng.random() < 0.4:
                    sized_ops.append(("PICKUP", rng.choice(USERS[:5]), 0))
                else:
                    sized_ops.append(("STORE", rng.choice(USERS[:5]), rng.randint(1, 6)))
            check_sized(sizes, sized_ops, "random")


if __name__ == "__main__":
    unittest.main()
