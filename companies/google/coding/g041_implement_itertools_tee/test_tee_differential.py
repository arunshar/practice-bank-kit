"""Replays random next and copy calls against a list model that keeps every value read and one index per iterator, cross-checked with itertools.tee."""
from __future__ import annotations

import copy
import itertools
import random
import threading
import time
import unittest

SEED = 20261211

KINDS = ("tee_queues", "tee", "tee_locked", "tee_indexed", "SharedBufferTee")
COPYABLE = ("tee", "tee_locked")
POOL = [-3, -1, 0, 0, 2, 2, 7, None, "a", 10**30, -(10**30)]
BAD_N = [-1, -5, 1.5, 2.0, True, False, "2", None]
_MISSING = object()


class SourceError(RuntimeError):
    """The error a scripted source raises. Its only argument is the call number."""


class ScriptedSource:
    """An iterator that plays a fixed script of values, errors and stops, and counts every call.

    Each call to next uses the next script entry. Past the end of the script every call stops.
    A script may hold values after a stop, which models a source that is not well behaved.
    """

    def __init__(self, script):
        self.script = script
        self.calls = 0

    def __iter__(self):
        return self

    def __next__(self):
        k = self.calls
        self.calls += 1
        if k >= len(self.script):
            raise StopIteration
        kind, value = self.script[k]
        if kind == "value":
            return value
        if kind == "error":
            raise SourceError(k)
        raise StopIteration


class SlowSource(ScriptedSource):
    """A scripted source that sleeps inside every call.

    Sleeping lets other threads run while one thread is inside the source, so a tee
    without a lock lets two threads read the source for the same position and loses a value.
    """

    def __init__(self, script, pause):
        super().__init__(script)
        self.pause = pause

    def __next__(self):
        time.sleep(self.pause)
        return super().__next__()


class TeeModel:
    """A slow tee written from question.md.

    The model keeps a plain list of every value read so far and one list index per iterator.
    It reads the script only when an iterator asks past the end of that list, and after the
    first stop it never reads the script again. An error reaches the caller and changes nothing.
    """

    def __init__(self, script, n):
        self.script = script
        self.calls = 0
        self.done = False
        self.values = []
        self.cursor = [0] * n

    def step(self, i):
        c = self.cursor[i]
        if c < len(self.values):
            self.cursor[i] = c + 1
            return ("value", self.values[c])
        if self.done:
            return ("stop", None)
        k = self.calls
        self.calls += 1
        kind, value = self.script[k] if k < len(self.script) else ("stop", None)
        if kind == "value":
            self.values.append(value)
            self.cursor[i] = c + 1
            return ("value", value)
        if kind == "error":
            return ("error", k)
        self.done = True
        return ("stop", None)

    def copy(self, i):
        self.cursor.append(self.cursor[i])

    def buffered(self):
        """Values that some iterator has not seen yet: from the slowest index to the end."""
        return len(self.values) - min(self.cursor) if self.cursor else 0


def clean_prefix(script):
    """The values that a well-behaved source gives: every value before the first stop."""
    out = []
    for kind, value in script:
        if kind == "stop":
            break
        if kind == "value":
            out.append(value)
    return out


def oracle_n_error(n):
    """The exception type that question.md and the tests ask for, or None when n is valid."""
    if type(n) is not int:
        return TypeError
    if n < 0:
        return ValueError
    return None


def observe(it):
    try:
        return ("value", next(it))
    except StopIteration:
        return ("stop", None)
    except SourceError as exc:
        return ("error", exc.args[0])
    except Exception as exc:  # any other error is a mismatch, reported with the input
        return ("raised", f"{type(exc).__name__}: {exc}")


def same(got, want):
    if got[0] != want[0]:
        return False
    if got[0] == "value":
        return got[1] is want[1]
    return got[1] == want[1]


def build(sol, kind, iterable, n):
    """Call one design. Return (iterators, the SharedBufferTee object or None)."""
    if kind == "tee_queues":
        return sol.tee_queues(iterable, n), None
    if kind == "tee":
        return sol.tee(iterable, n), None
    if kind == "tee_locked":
        return sol.tee(iterable, n, thread_safe=True), None
    if kind == "tee_indexed":
        return sol.tee_indexed(iterable, n), None
    st = sol.SharedBufferTee(iterable, n)
    return st.iterators(), st


def walk(sol, kind, script, n, ops):
    """Run ops on one design and on the model. Return None when they agree, else a message."""
    src = ScriptedSource(script)
    model = TeeModel(script, n)
    ref = list(itertools.tee(iter(clean_prefix(script)), n))
    try:
        its, st = build(sol, kind, src, n)
    except Exception as exc:  # a lazy design does not read the source while it is built
        return f"construction raised {type(exc).__name__}: {exc} after {src.calls} source calls"
    if not isinstance(its, tuple) or len(its) != n:
        return f"returned {its!r}, wanted a tuple of {n} iterators"
    its = list(its)
    for t in its:
        if iter(t) is not t:
            return f"returned {t!r}, which is not an iterator"
    if src.calls != 0:
        return f"read the source {src.calls} times before any next call"
    if st is not None and st.buffered_count() != 0:
        return f"buffered_count {st.buffered_count()} before any next call, wanted 0"
    # A generator-based design may end after a source error, so this test stops using it.
    retire = kind not in COPYABLE
    retired = set()
    for step, (op, i) in enumerate(ops):
        if i in retired:
            continue
        if op == "copy":
            its.append(copy.copy(its[i]))
            model.copy(i)
            ref.append(copy.copy(ref[i]))
        else:
            want = model.step(i)
            got = observe(its[i])
            if not same(got, want):
                return f"step {step} iterator {i}: got {got!r}, wanted {want!r}"
            if want[0] == "value":
                if next(ref[i], _MISSING) is not want[1]:
                    return f"oracle disagrees with itertools.tee at step {step}"
            elif want[0] == "stop":
                if next(ref[i], _MISSING) is not _MISSING:
                    return f"oracle disagrees with itertools.tee at step {step}"
            elif retire:
                retired.add(i)
        if src.calls != model.calls:
            return f"step {step}: the source was called {src.calls} times, wanted {model.calls}"
        if st is not None and not retired and st.buffered_count() != model.buffered():
            return f"step {step}: buffered_count {st.buffered_count()}, wanted {model.buffered()}"
    return None


def stdlib_compare(sol, kind, factory, n, ops):
    """Run ops on one design and on itertools.tee over two fresh copies of the same source."""
    mine, _ = build(sol, kind, factory(), n)
    ref = itertools.tee(factory(), n)
    if not isinstance(mine, tuple) or len(mine) != n:
        return f"returned {mine!r}, wanted a tuple of {n} iterators"
    for step, (op, i) in enumerate(ops):
        if op == "next":
            got, want = observe(mine[i]), observe(ref[i])
            if got != want:
                return f"step {step} iterator {i}: got {got!r}, wanted {want!r}"
        else:
            got, want = list(mine[i]), list(ref[i])
            if got != want:
                return f"step {step} list of iterator {i}: got {got!r}, wanted {want!r}"
    return None


def threaded_run(sol, size, k, pause=0.0):
    """k threads each drain their own iterator from one thread-safe tee."""
    data = list(range(size))
    script = [("value", v) for v in data] + [("stop", None)]
    src = SlowSource(script, pause) if pause else ScriptedSource(script)
    ts = sol.tee(src, k, thread_safe=True)
    results = [None] * k

    def work(i):
        results[i] = list(ts[i])

    threads = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(k)]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=5)
    if any(th.is_alive() for th in threads):
        return "a consumer thread was still running after 5 seconds"
    for i, r in enumerate(results):
        if r != data:
            head = None if r is None else r[:10]
            return f"thread {i} got {head!r} (first ten), wanted range({size})"
    if src.calls != size + 1:
        return f"the source was called {src.calls} times, wanted {size + 1}"
    return None


def random_script(rng):
    script = []
    for _ in range(rng.randint(0, 7)):
        r = rng.random()
        if r < 0.15:
            value = [rng.randint(-2, 2)]  # a fresh object, so the identity check matters
        elif r < 0.2:
            value = float("nan")
        else:
            value = rng.choice(POOL)
        script.append(("value", value))
    for _ in range(rng.choice([0, 0, 0, 1, 2])):
        script.insert(rng.randint(0, len(script)), ("error", None))
    script.append(("stop", None))
    if rng.random() < 0.3:
        script += [("value", rng.choice(POOL)) for _ in range(rng.randint(1, 3))]
    return script


def random_ops(rng, n, length, can_copy):
    ops = []
    m = n
    if m == 0:
        return ops
    favorite = rng.randrange(m)
    bias = rng.choice([0.0, 0.0, 0.5, 0.8])
    for _ in range(rng.randint(0, 3 * (length + 2) * n)):
        if can_copy and m < 7 and rng.random() < 0.08:
            ops.append(("copy", rng.randrange(m)))
            m += 1
        elif rng.random() < bias:
            ops.append(("next", favorite))
        else:
            ops.append(("next", rng.randrange(m)))
    return ops


def nexts(*pairs):
    """Expand (iterator, count) pairs into a list of next operations."""
    return [("next", i) for i, count in pairs for _ in range(count)]


class TeeDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # Invalid and zero n, against the contract and, where they agree, against itertools.tee.
        for n in BAD_N:
            want = oracle_n_error(n)
            if type(n) is not bool:
                with self.assertRaises(want, msg=f"stdlib n={n!r}"):
                    itertools.tee([1], n)
            for kind in KINDS:
                src = ScriptedSource([("value", 1), ("stop", None)])
                try:
                    build(solution, kind, src, n)
                except want:
                    pass
                except Exception as exc:
                    self.fail(f"{kind} seed {SEED} n={n!r}: raised {type(exc).__name__}: {exc}, "
                              f"wanted {want.__name__}")
                else:
                    self.fail(f"{kind} seed {SEED} n={n!r}: raised nothing, wanted {want.__name__}")
                self.assertEqual(src.calls, 0, f"{kind} seed {SEED} n={n!r} read the source")
                checked += 1
        for kind in KINDS:
            its, st = build(solution, kind, ScriptedSource([("value", 1)]), 0)
            self.assertEqual(its, (), f"{kind} seed {SEED} n=0")
            if st is not None:
                self.assertEqual(st.buffered_count(), 0, f"{kind} seed {SEED} n=0 buffer")
            checked += 1

        # The default n is 2.
        defaults = {
            "tee_queues": lambda it: solution.tee_queues(it),
            "tee": lambda it: solution.tee(it),
            "tee_locked": lambda it: solution.tee(it, thread_safe=True),
            "tee_indexed": lambda it: solution.tee_indexed(it),
            "SharedBufferTee": lambda it: solution.SharedBufferTee(it).iterators(),
        }
        for kind, make in defaults.items():
            pair = make(iter([4, 5]))
            self.assertEqual(len(pair), 2, f"{kind} seed {SEED} default n")
            self.assertEqual([list(t) for t in pair], [[4, 5], [4, 5]], f"{kind} seed {SEED} default n")
            checked += 1

        # Hand-picked inputs compared with itertools.tee on a second fresh copy of the source.
        stdlib_samples = [
            (lambda: iter([1, 2, 3]), 2, [("next", 0), ("next", 0), ("next", 1), ("list", 0), ("list", 1)]),
            (lambda: range(5), 3, [("list", 2), ("list", 1), ("list", 0)]),
            (lambda: iter([]), 2, nexts((0, 1), (1, 1), (0, 1))),
            (lambda: "abc", 1, [("list", 0), ("next", 0)]),
            (lambda: [7, 7, 7, 10**30, -(10**30), None, 7], 2, [("list", 1), ("list", 0)]),
            (lambda: [1], 2, [("list", 0), ("list", 0), ("list", 1), ("next", 1)]),
            (lambda: [-2, -2, -1], 4, nexts((3, 2), (0, 4), (1, 1), (2, 3), (3, 2), (1, 3))),
            (itertools.count, 2, nexts((0, 3), (1, 1), (0, 50), (1, 70), (0, 30))),
            (lambda: (x * x for x in range(6)), 3, nexts((2, 6), (0, 2), (1, 7), (0, 5), (2, 1))),
        ]
        for factory, n, ops in stdlib_samples:
            for kind in KINDS:
                msg = stdlib_compare(solution, kind, factory, n, ops)
                if msg:
                    self.fail(f"{kind} seed {SEED} {(factory(), n, ops)!r}: {msg}")
                checked += 1

        # A tee whose source is another iterator from the same design.
        for kind in KINDS:
            a, b = build(solution, kind, iter("abc"), 2)[0]
            c, d = build(solution, kind, a, 2)[0]
            ra, rb = itertools.tee(iter("abc"), 2)
            rc, rd = itertools.tee(ra, 2)
            got = (next(c), list(b), list(d), list(c))
            want = (next(rc), list(rb), list(rd), list(rc))
            self.assertEqual(got, want, f"{kind} seed {SEED} tee of tee")
            checked += 1

        # An infinite source keeps only the values that the slow iterator has not seen.
        st = solution.SharedBufferTee(itertools.count(), 2)
        fast, slow = st.iterators()
        self.assertEqual([next(fast) for _ in range(3)], [0, 1, 2], f"seed {SEED} infinite fast")
        self.assertEqual(next(slow), 0, f"seed {SEED} infinite slow")
        self.assertEqual(st.buffered_count(), 2, f"seed {SEED} infinite buffer")
        checked += 1

        # Copies start at the position of the iterator they copy.
        for kind in COPYABLE:
            a, _ = build(solution, kind, range(5), 2)[0]
            next(a)
            c = copy.copy(a)
            label = f"{kind} seed {SEED} source range(5), n=2, copy after one next"
            self.assertIsInstance(c, solution.TeeIterator, f"{label}: copy type")
            self.assertEqual((list(c), list(a)), ([1, 2, 3, 4], [1, 2, 3, 4]), label)
            checked += 1

        # Hand-picked scripted walks: errors, a source that restarts after a stop, large gaps.
        values = [("value", v) for v in range(1500)] + [("stop", None)]
        scripted_samples = [
            ([("error", None), ("value", 1), ("stop", None)], 2, nexts((0, 2), (1, 2), (0, 1))),
            ([("value", 1), ("error", None), ("value", 3), ("value", 4), ("stop", None)], 2,
             nexts((0, 1), (0, 1), (0, 3), (1, 4))),
            ([("value", 1), ("value", 2), ("error", None), ("stop", None)], 3,
             nexts((0, 2), (1, 3), (2, 1), (0, 2), (1, 2), (2, 3))),
            ([("value", 1), ("stop", None), ("value", 2), ("value", 3)], 2, nexts((0, 3), (1, 3), (0, 1))),
            ([("stop", None), ("value", 9)], 3, nexts((2, 2), (0, 1), (1, 1))),
            (values, 2, nexts((0, 1000), (1, 1500), (0, 501), (1, 1))),
            (values, 3, [("next", i % 3) for i in range(600)]),
        ]
        for script, n, ops in scripted_samples:
            for kind in KINDS:
                msg = walk(solution, kind, script, n, ops)
                if msg:
                    shown = script if len(script) < 20 else f"{len(script)} entries"
                    self.fail(f"{kind} seed {SEED} {(shown, n, ops if len(ops) < 40 else len(ops))!r}: {msg}")
                checked += 1

        # Several threads drain a thread-safe tee at the same time.
        # The last case uses a source that sleeps on every call, which makes a missing lock show up.
        for size, k, pause in ((0, 2, 0.0), (1, 3, 0.0), (300, 3, 0.0), (500, 4, 0.0), (40, 3, 0.001)):
            msg = threaded_run(solution, size, k, pause)
            if msg:
                self.fail(f"tee thread_safe seed {SEED} {(size, k, pause)!r}: {msg}")
            checked += 1

        # Random scripts and random call orders.
        while checked < 500:
            script = random_script(rng)
            n = rng.choice([0, 1, 1, 2, 2, 2, 3, 3, 4])
            for kind in KINDS:
                ops = random_ops(rng, n, len(script), kind in COPYABLE)
                msg = walk(solution, kind, script, n, ops)
                if msg:
                    self.fail(f"{kind} seed {SEED} {(script, n, ops)!r}: {msg}")
                checked += 1


if __name__ == "__main__":
    unittest.main()
