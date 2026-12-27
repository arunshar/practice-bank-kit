"""Lists the 0 1 0 2 ... 0 n output with a plain loop that names the printing thread, and checks seeded real-thread runs against it."""
from __future__ import annotations

import itertools
import random
import threading
import time
import unittest

SEED = 20261211
DEADLINE = 3.0  # seconds; a correct run needs a few milliseconds, so this only catches a hang
ROLES = ("zero", "even", "odd")


def oracle_pairs(n):
    """The (thread role, value) pairs in print order, written straight from question.md."""
    out = []
    for i in range(1, n + 1):
        out.append(("zero", 0))
        out.append(("odd" if i % 2 == 1 else "even", i))
    return out


def oracle_string(n):
    return "".join(str(value) for _, value in oracle_pairs(n))


def oracle_odd_even(n):
    """Two threads take turns, the odd thread first, and each prints its next number."""
    nxt = {"odd": 1, "even": 2}
    out = []
    turn = "odd"
    while len(out) < n:
        out.append(nxt[turn])
        nxt[turn] += 2
        turn = "even" if turn == "odd" else "odd"
    return out


def oracle_round_robin(n, k):
    """A turn passes around workers 1..k, and worker w prints w, w + k, w + 2k and so on."""
    nxt = {w: w for w in range(1, k + 1)}
    out = []
    w = 1
    while len(out) < n:
        if nxt[w] <= n:
            out.append(nxt[w])
            nxt[w] += k
        w = w % k + 1
    return out


class Hung(AssertionError):
    """A call or a worker thread was still running after DEADLINE seconds."""


def guarded(fn, *args, **kwargs):
    """Call fn on a helper thread, so a hung implementation fails the test and never blocks it."""
    box = {}

    def work():
        try:
            box["value"] = fn(*args, **kwargs)
        except BaseException as exc:  # handed back to the caller below
            box["error"] = exc

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(DEADLINE)
    if t.is_alive():
        raise Hung(f"{getattr(fn, '__name__', fn)}{args!r} still running after {DEADLINE} s")
    if "error" in box:
        raise box["error"]
    return box["value"]


def run_objects(jobs, order, start_delays, pre, post):
    """Run zero, even and odd of every object on their own threads.

    jobs is a list of (object, record list). Each object gets its own sink, so its
    record holds the (role, value) pairs it printed in call order. pre and post are
    sleep lists used before and after a value is recorded. Return None when every
    thread ended cleanly, else a message.
    """
    lock = threading.Lock()
    errors = []
    calls = [0]
    go = threading.Event()  # every thread waits here, so all of them start at about the same moment

    def make_sink(role, record):
        def sink(x):
            with lock:
                c = calls[0]
                calls[0] += 1
            if pre:
                time.sleep(pre[c % len(pre)])
            with lock:
                record.append((role, x))
            if post:
                time.sleep(post[c % len(post)])
        return sink

    def target(obj, record, role, delay):
        try:
            go.wait(DEADLINE)
            if delay:
                time.sleep(delay)
            getattr(obj, role)(make_sink(role, record))
        except BaseException as exc:  # reported as a mismatch with the input
            with lock:
                errors.append(f"{role} raised {type(exc).__name__}: {exc}")

    threads = []
    for obj, record in jobs:
        for role in order:
            threads.append(threading.Thread(target=target, args=(obj, record, role, start_delays[role]),
                                            daemon=True))
    for t in threads:
        t.start()
    go.set()
    end = time.monotonic() + DEADLINE
    for t in threads:
        t.join(max(0.0, end - time.monotonic()))
    if any(t.is_alive() for t in threads):
        return f"a worker thread was still running after {DEADLINE} s"
    if errors:
        return "; ".join(errors)
    return None


def run_class(cls, n, order, start_delays=None, pre=(), post=()):
    """Return (pairs printed, problem message or None) for one object of cls."""
    obj = cls(n)
    record = []
    msg = run_objects([(obj, record)], order, start_delays or dict.fromkeys(ROLES, 0.0), pre, post)
    return record, msg


class ZeroEvenOddDifferential(unittest.TestCase):
    def check_class(self, cls, n, order, start_delays=None, pre=(), post=()):
        got, msg = run_class(cls, n, order, start_delays, pre, post)
        case = (cls.__name__, n, order, start_delays, pre, post)
        if msg:
            self.fail(f"{msg}, seed {SEED} {case!r}")
        want = oracle_pairs(n)
        if got != want:
            self.fail(f"printed {got[:12]!r} (first twelve), wanted {want[:12]!r}, seed {SEED} {case!r}")

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        classes = (solution.ZeroEvenOdd, solution.ZeroEvenOddCondition)
        checked = 0

        # The target string, including multi-digit numbers and the largest n.
        for n in list(range(0, 41)) + [99, 100, 101, 999, 1000]:
            got = solution.expected_sequence(n)
            if got != oracle_string(n):
                self.fail(f"expected_sequence returned {got[:40]!r}, seed {SEED} n={n}")
            checked += 1

        # Every start order, with no delays, on small n and on n where the numbers get a second digit.
        for cls in classes:
            for order in itertools.permutations(ROLES):
                for n in (0, 1, 2, 3, 10, 11):
                    self.check_class(cls, n, order)
                    checked += 1

        # One thread starts long after the other two.
        for cls in classes:
            for late in ROLES:
                for n in (1, 4):
                    delays = dict.fromkeys(ROLES, 0.0)
                    delays[late] = 0.01
                    self.check_class(cls, n, ("zero", "odd", "even"), delays)
                    checked += 1

        # A slow callback before the value is recorded exposes a hand-off that comes before the print.
        for cls in classes:
            for n in (2, 5):
                self.check_class(cls, n, ("even", "odd", "zero"), pre=(0.002, 0.0, 0.001))
                checked += 1

        # The largest n from question.md, on real threads.
        for cls in classes:
            self.check_class(cls, 1000, tuple(rng.sample(ROLES, 3)))
            checked += 1

        # Two objects of the same or different classes run at the same time and must not share state.
        # A short sleep after each print keeps both objects busy at once.
        for cls_a, cls_b, n_a, n_b in [
            (classes[0], classes[0], 5, 7),
            (classes[0], classes[0], 8, 8),
            (classes[1], classes[1], 8, 8),
            (classes[1], classes[1], 3, 6),
            (classes[0], classes[1], 6, 3),
            (classes[1], classes[0], 0, 4),
        ]:
            rec_a, rec_b = [], []
            order = tuple(rng.sample(ROLES, 3))
            msg = run_objects([(cls_a(n_a), rec_a), (cls_b(n_b), rec_b)], order,
                              dict.fromkeys(ROLES, 0.0), (), (0.0003, 0.0))
            case = (cls_a.__name__, cls_b.__name__, n_a, n_b, order)
            if msg:
                self.fail(f"{msg}, seed {SEED} {case!r}")
            if rec_a != oracle_pairs(n_a) or rec_b != oracle_pairs(n_b):
                self.fail(f"two objects printed {rec_a!r} and {rec_b!r}, seed {SEED} {case!r}")
            checked += 1

        # The runner returns the joined string for both versions.
        for n in (0, 1, 2, 3, 9, 10, 11, 1000):
            for cond in (False, True):
                got = guarded(solution.run_zero_even_odd, n, cond)
                if got != oracle_string(n):
                    self.fail(f"run_zero_even_odd returned {got[:40]!r}, seed {SEED} {(n, cond)!r}")
                checked += 1
        got = guarded(solution.run_zero_even_odd, 7, use_condition=True, timeout=2.0)
        self.assertEqual(got, oracle_string(7), f"keyword arguments, seed {SEED} (7, True, 2.0)")
        checked += 1

        # Variant 2: two threads print 1..n in order.
        for n in (0, 1, 2, 3, 10, 101, 1000):
            got = guarded(solution.run_odd_even, n)
            if got != oracle_odd_even(n):
                self.fail(f"run_odd_even returned {got[:20]!r}, seed {SEED} n={n}")
            checked += 1

        # Variant 3: k threads in a ring, including more threads than numbers.
        for k in range(1, 9):
            for n in sorted({0, 1, max(0, k - 1), k, k + 1, 3 * k + 1, 50}):
                got = guarded(solution.run_round_robin, n, k)
                if got != oracle_round_robin(n, k):
                    self.fail(f"run_round_robin returned {got[:20]!r}, seed {SEED} {(n, k)!r}")
                checked += 1
        for n, k in ((3, 6), (1, 8), (0, 3)):
            self.assertEqual(guarded(solution.run_round_robin, n, k), oracle_round_robin(n, k),
                             f"seed {SEED} {(n, k)!r}")
            checked += 1
        # test_solution pins ValueError for k = 0 with numbers to print. question.md gives no
        # rule for a negative k, or for k = 0 when n = 0, so the differential does not test those.
        for n, k in ((5, 0), (1, 0), (12, 0)):
            with self.assertRaises(ValueError, msg=f"run_round_robin seed {SEED} {(n, k)!r}"):
                guarded(solution.run_round_robin, n, k)
            checked += 1

        # Random sizes, start orders, start delays and callback delays.
        while checked < 500:
            kind = rng.random()
            if kind < 0.55:
                cls = classes[rng.randrange(2)]
                jitter = rng.random() < 0.3
                n = rng.randint(0, 12) if jitter else rng.choice([rng.randint(0, 6), rng.randint(0, 25),
                                                                  rng.randint(25, 60)])
                order = tuple(rng.sample(ROLES, 3))
                delays = {r: rng.choice([0.0, 0.0, 0.0, 0.0002, 0.001]) for r in ROLES}
                pre = post = ()
                if jitter:
                    sleeps = [rng.choice([0.0, 0.0, 0.0, 0.0001, 0.0003]) for _ in range(5)]
                    if rng.random() < 0.5:
                        pre = tuple(sleeps)
                    else:
                        post = tuple(sleeps)
                self.check_class(cls, n, order, delays, pre, post)
            elif kind < 0.7:
                n, cond = rng.randint(0, 40), rng.random() < 0.5
                got = guarded(solution.run_zero_even_odd, n, cond)
                if got != oracle_string(n):
                    self.fail(f"run_zero_even_odd returned {got[:40]!r}, seed {SEED} {(n, cond)!r}")
            elif kind < 0.85:
                n = rng.randint(0, 40)
                got = guarded(solution.run_odd_even, n)
                if got != oracle_odd_even(n):
                    self.fail(f"run_odd_even returned {got[:20]!r}, seed {SEED} n={n}")
            else:
                n, k = rng.randint(0, 40), rng.randint(1, 8)
                got = guarded(solution.run_round_robin, n, k)
                if got != oracle_round_robin(n, k):
                    self.fail(f"run_round_robin returned {got[:20]!r}, seed {SEED} {(n, k)!r}")
            checked += 1


if __name__ == "__main__":
    unittest.main()
