"""Keep every reading in a plain list and rescan the live window with sum, max and min on every query."""
from __future__ import annotations

import math
import random
import unittest

SEED = 20261211
BIG = 10 ** 9


class CountModel:
    """List model of the count window: the window is the last n readings."""

    def __init__(self, n):
        if n < 1:
            raise ValueError("window size must be at least 1")
        self.n = n
        self.data = []

    def insert(self, t):
        self.data.append(t)

    def window(self):
        return self.data[-self.n:]

    def query(self, kind):
        w = self.window()
        if not w:
            raise ValueError("empty window")
        if kind == "avg":
            return sum(w) / len(w)
        if kind == "max":
            return max(w)
        return min(w)


class DayModel:
    """List model of the day window: a reading at time s is live while s > now - days."""

    def __init__(self, days):
        if days < 1:
            raise ValueError("days must be at least 1")
        self.days = days
        self.now = None
        self.data = []

    def insert(self, ts, t):
        self.now = ts
        self.data.append((ts, t))

    def query(self, kind, now=None):
        if now is not None:
            self.now = now
        if self.now is None:
            w = []
        else:
            w = [v for s, v in self.data if s > self.now - self.days]
        if not w:
            raise ValueError("empty window")
        if kind == "avg":
            return sum(w) / len(w)
        return max(w)


def oracle_run_ops(text):
    """Read 'N Q' and Q operations, and answer each query from the list model."""
    tokens = text.split()
    n, q = int(tokens[0]), int(tokens[1])
    model = CountModel(n)
    out = []
    pos = 2
    for _ in range(q):
        op = tokens[pos]
        pos += 1
        if op == "insert":
            model.insert(int(tokens[pos]))
            pos += 1
        elif op == "avg":
            out.append(f"{model.query('avg'):.2f}")
        elif op == "max":
            out.append(str(model.query("max")))
        else:
            raise ValueError(f"unknown operation: {op}")
    return out


def same_number(kind, got, want):
    if kind == "avg":
        return isinstance(got, (int, float)) and math.isclose(got, want, rel_tol=1e-12, abs_tol=1e-9)
    return got == want


class TemperatureWindowDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def run_count(n, ops):
            """ops holds ('ins', t) or ('avg',), ('max',), ('min',)."""
            nonlocal checked
            case = (n, ops)
            mon = solution.TemperatureMonitor(n)
            model = CountModel(n)
            getters = {
                "avg": mon.get_moving_average,
                "max": mon.get_max_temp,
                "min": mon.get_min_temp,
            }
            for step, op in enumerate(ops):
                if op[0] == "ins":
                    mon.insert(op[1])
                    model.insert(op[1])
                    continue
                kind = op[0]
                checked += 1
                try:
                    want = model.query(kind)
                except ValueError:
                    try:
                        getters[kind]()
                    except ValueError:
                        continue
                    self.fail(f"count {kind} on an empty window did not raise ValueError at step {step} "
                              f"seed {SEED} {case!r}")
                got = getters[kind]()
                if not same_number(kind, got, want):
                    self.fail(f"count {kind} got {got!r} want {want!r} at step {step} seed {SEED} {case!r}")

        def run_day(days, ops):
            """ops holds ('ins', ts, t), ('avg', now) or ('max', now), or ('back', ts, t) for a rejected insert."""
            nonlocal checked
            case = (days, ops)
            mon = solution.DayWindowMonitor(days)
            model = DayModel(days)
            for step, op in enumerate(ops):
                if op[0] == "ins":
                    mon.insert(op[1], op[2])
                    model.insert(op[1], op[2])
                    continue
                if op[0] == "back":
                    checked += 1
                    with self.assertRaises(ValueError, msg=f"day backwards insert at step {step} seed {SEED} {case!r}"):
                        mon.insert(op[1], op[2])
                    continue
                kind, now = op
                getter = mon.get_moving_average if kind == "avg" else mon.get_max_temp
                checked += 1
                try:
                    want = model.query(kind, now)
                except ValueError:
                    try:
                        getter() if now is None else getter(now=now)
                    except ValueError:
                        continue
                    self.fail(f"day {kind} on an empty window did not raise ValueError at step {step} "
                              f"seed {SEED} {case!r}")
                got = getter() if now is None else getter(now=now)
                if not same_number(kind, got, want):
                    self.fail(f"day {kind} got {got!r} want {want!r} at step {step} seed {SEED} {case!r}")

        def run_text(text):
            nonlocal checked
            checked += 1
            try:
                want = oracle_run_ops(text)
            except ValueError:
                with self.assertRaises(ValueError, msg=f"run_ops seed {SEED} {text!r}"):
                    solution.run_ops(text)
                return
            got = solution.run_ops(text)
            if list(got) != want:
                self.fail(f"run_ops got {got!r} want {want!r} seed {SEED} {text!r}")

        def all_queries(values):
            ops = [("avg",), ("max",), ("min",)]
            for t in values:
                ops.append(("ins", t))
                ops.extend([("avg",), ("max",), ("min",)])
            return ops

        # Hand-picked count-window samples: examples, N = 1, duplicates, expiry, negatives, extremes.
        count_samples = [
            (3, [10, 20, 5, 7, 1]),
            (1, [-4, 9]),
            (2, [8, 8, 3]),
            (5, [42]),
            (3, [100, 1, 2, 3]),
            (3, [5, 5, 5, 5, 4, 4, 4]),
            (4, [9, 7, 5, 3, 10]),
            (1, [3, 3, -3, 0]),
            (2, [-BIG, -BIG + 1, BIG, BIG]),
            (3, [-7, -2, -9, -1, -8]),
            (6, [4, 3, 2, 1, 0, -1, -2, -3]),
            (200000, [rng.choice([-BIG, BIG]) for _ in range(60)]),
        ]
        for n, values in count_samples:
            run_count(n, all_queries(values))
        for bad in (0, -1):
            checked += 1
            with self.assertRaises(ValueError, msg=f"TemperatureMonitor({bad}) seed {SEED}"):
                solution.TemperatureMonitor(bad)

        # Hand-picked day-window samples: expiry, same timestamp, half-open boundary, empty, backwards time.
        day_samples = [
            (3, [("ins", 1, 50), ("ins", 2, 10), ("ins", 3, 20), ("max", None),
                 ("ins", 4, 15), ("max", None), ("avg", None)]),
            (2, [("ins", 5, 7), ("ins", 5, 9), ("max", None), ("max", 7), ("avg", None)]),
            (3, [("ins", 0, 100), ("max", 2), ("avg", 2), ("max", 3), ("avg", None)]),
            (2, [("avg", None), ("max", None), ("ins", 0, 4), ("avg", None)]),
            (2, [("max", 4), ("ins", 4, -1), ("ins", 5, -3), ("avg", None), ("max", 6), ("max", 7)]),
            (1, [("ins", -3, BIG), ("ins", -3, -BIG), ("avg", None), ("max", None), ("max", -2)]),
            (4, [("ins", 1, 3), ("ins", 2, 3), ("ins", 6, 1), ("max", None), ("avg", 6), ("max", 9)]),
            (2, [("ins", 5, 1), ("back", 4, 1)]),
        ]
        for days, ops in day_samples:
            run_day(days, ops)
        for bad in (0, -2):
            checked += 1
            with self.assertRaises(ValueError, msg=f"DayWindowMonitor({bad}) seed {SEED}"):
                solution.DayWindowMonitor(bad)

        # Hand-picked driver samples: the three examples, extreme values, and unknown operations.
        for text in [
            "3 10\ninsert 10\nmax\ninsert 20\navg\ninsert 5\nmax\ninsert 7\navg\ninsert 1\nmax",
            "1 4 insert -4 max insert 9 avg",
            "2 4 insert 8 insert 8 insert 3 max",
            "2 4 insert -1000000000 insert -999999999 avg max",
            "3 3 insert 1000000000 insert 1000000000 avg",
            "2 1 median",
            "3 2 insert 4 mean",
        ]:
            run_text(text)

        pools = [
            lambda: rng.randint(-3, 3),
            lambda: rng.randint(-BIG, BIG),
            lambda: rng.choice([-BIG, -BIG + 1, -1, 0, 1, BIG - 1, BIG]),
        ]
        while checked < 500:
            draw = rng.choice(pools)

            # Count window: random inserts and queries, including queries before the first insert.
            n = rng.randint(1, 6)
            ops = []
            for _ in range(rng.randint(0, 20)):
                if rng.random() < 0.5:
                    ops.append(("ins", draw()))
                else:
                    ops.append((rng.choice(["avg", "max", "min"]),))
            run_count(n, ops)

            # Day window: time never goes backwards, and queries may move time forward.
            days = rng.randint(1, 5)
            cur = None
            last_insert = None
            start = rng.randint(-5, 5)
            ops = []
            for _ in range(rng.randint(0, 16)):
                base = start if cur is None else cur
                r = rng.random()
                if r < 0.5:
                    ts = base + rng.choice([0, 0, 1, 1, 2, 4])
                    ops.append(("ins", ts, draw()))
                    cur = last_insert = ts
                else:
                    kind = rng.choice(["avg", "max"])
                    if rng.random() < 0.5:
                        ops.append((kind, None))
                    else:
                        now = base + rng.randint(0, 4)
                        ops.append((kind, now))
                        cur = now
            if last_insert is not None and cur == last_insert and rng.random() < 0.3:
                ops.append(("back", cur - rng.randint(1, 3), draw()))
            run_day(days, ops)

            # Text driver: the first operation is an insert, as the practice format promises.
            n = rng.randint(1, 5)
            lines = [f"insert {draw()}"]
            for _ in range(rng.randint(0, 15)):
                r = rng.random()
                if r < 0.5:
                    lines.append(f"insert {draw()}")
                elif r < 0.75:
                    lines.append("avg")
                else:
                    lines.append("max")
            sep = rng.choice(["\n", " "])
            run_text(f"{n} {len(lines)}\n" + sep.join(lines) + rng.choice(["", "\n"]))


if __name__ == "__main__":
    unittest.main()
