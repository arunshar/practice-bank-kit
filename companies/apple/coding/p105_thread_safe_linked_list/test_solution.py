import random
import sys
import threading
import time
import unittest

from solution import OneLockList, SharedList

WAIT = 5.0


def start(fn):
    """Run fn in a daemon thread and keep its result or error."""
    box = {}

    def run():
        try:
            box["result"] = fn()
        except BaseException as exc:  # reported by finish()
            box["error"] = exc

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread, box


def finish(test, started):
    thread, box = started
    thread.join(WAIT)
    test.assertFalse(thread.is_alive(), "a call did not return")
    if "error" in box:
        raise box["error"]
    return box.get("result")


def bounded(test_method):
    """Run a test body in a thread, so a leaked lock fails and does not hang."""

    def wrapper(self):
        finish(self, start(lambda: test_method(self)))

    wrapper.__name__ = test_method.__name__
    return wrapper


class Gate:
    """A value whose first comparison waits until the test opens the gate."""

    def __init__(self, matches=False):
        self.matches = matches
        self.reached = threading.Event()
        self.release = threading.Event()

    def __eq__(self, other):
        self.reached.set()
        self.release.wait(WAIT)
        return self.matches

    __hash__ = object.__hash__


class Broken:
    def __eq__(self, other):
        raise KeyError("broken comparison")

    __hash__ = object.__hash__


class SlowInt:
    """An integer whose comparison pauses, which widens race windows."""

    def __init__(self, n):
        self.n = n

    def __eq__(self, other):
        time.sleep(0.0001)
        return isinstance(other, SlowInt) and self.n == other.n

    __hash__ = object.__hash__


def build(cls, values):
    lst = cls()
    for value in reversed(values):
        lst.insert(value)
    return lst


def model_apply(state, op):
    """Brute-force model: a tuple for the list. Return (new_state, result)."""
    items = list(state)
    if op[0] == "insert":
        if op[2] > len(items):
            return state, "IndexError"
        items.insert(op[2], op[1])
        return tuple(items), None
    if op[0] == "delete":
        if op[1] in items:
            items.remove(op[1])
            return tuple(items), True
        return state, False
    return state, items


def real_apply(lst, op):
    if op[0] == "insert":
        try:
            return lst.insert(op[1], op[2])
        except IndexError:
            return "IndexError"
    if op[0] == "delete":
        return lst.delete(op[1])
    return lst.read()


def random_op(rng, size):
    kind = rng.choice(["insert", "insert", "delete", "read"])
    if kind == "insert":
        return (kind, rng.randrange(4), rng.randrange(size + 2))
    if kind == "delete":
        return (kind, rng.randrange(4))
    return (kind,)


def explainable(history, initial, final):
    """Is there a one-at-a-time order that respects real time and all results?"""
    seen = set()

    def search(done, state):
        if len(done) == len(history):
            return state == final
        if (done, state) in seen:
            return False
        seen.add((done, state))
        first_end = min(h[1] for i, h in enumerate(history) if i not in done)
        for i, (begin, _end, op, result) in enumerate(history):
            if i in done or begin > first_end:
                continue
            new_state, expected = model_apply(state, op)
            if expected == result and search(done | {i}, new_state):
                return True
        return False

    return search(frozenset(), initial)


class Contract:
    """Tests that both designs must pass."""

    cls = None

    @bounded
    def test_example_1(self):
        lst = self.cls()
        self.assertEqual(lst.read(), [])
        self.assertIsNone(lst.insert("b"))
        lst.insert("a")
        lst.insert("c", 2)
        lst.insert("b", 3)
        self.assertEqual(lst.read(), ["a", "b", "c", "b"])
        self.assertIs(lst.delete("b"), True)
        self.assertIs(lst.delete("z"), False)
        with self.assertRaises(IndexError):
            lst.insert("x", 5)
        self.assertEqual(lst.read(), ["a", "c", "b"])

    def test_example_2(self):
        lst = self.cls()
        threads = [
            start(lambda t=t: [lst.insert((t, i)) for i in range(500)])
            for t in range(4)
        ]
        for item in threads:
            finish(self, item)
        values = lst.read()
        self.assertEqual(len(values), 2000)
        self.assertEqual(len(set(values)), 2000)
        for t in range(4):
            mine = [i for owner, i in values if owner == t]
            self.assertEqual(mine, list(range(499, -1, -1)))

    @bounded
    def test_edges(self):
        lst = self.cls()
        self.assertFalse(lst.delete(None))
        with self.assertRaises(IndexError):
            lst.insert(1, 1)
        lst.insert(None, 0)
        self.assertEqual(lst.read(), [None])
        self.assertTrue(lst.delete(None))
        self.assertEqual(lst.read(), [])
        lst.insert(1, 0)
        lst.insert(2, 1)  # exactly at the back
        with self.assertRaises(IndexError):
            lst.insert(3, 3)  # one past the back
        self.assertTrue(lst.delete(2))  # last item
        lst.insert(4, 1)
        self.assertEqual(lst.read(), [1, 4])

    @bounded
    def test_bad_index(self):
        lst = build(self.cls, [1, 2])
        for bad in (-1, -3, True, False, 1.0, "0", None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                lst.insert(9, bad)
        self.assertEqual(lst.read(), [1, 2])

    @bounded
    def test_match_rule(self):
        nan = float("nan")
        lst = build(self.cls, [1.0, nan])
        self.assertFalse(lst.delete(float("nan")))
        self.assertTrue(lst.delete(nan))
        self.assertTrue(lst.delete(1))
        self.assertEqual(lst.read(), [])

    def test_read_returns_a_copy(self):
        lst = build(self.cls, [1, 2])
        lst.read().append(3)
        self.assertEqual(lst.read(), [1, 2])

    @bounded
    def test_failed_calls_leave_the_list_usable(self):
        broken = Broken()
        lst = build(self.cls, ["a", "b", broken, "c"])
        with self.assertRaises(KeyError):
            lst.delete("c")
        with self.assertRaises(IndexError):
            lst.insert("x", 9)
        calls = start(lambda: (lst.insert("f"), lst.insert("e", 5), lst.read()))
        values = finish(self, calls)[2]
        self.assertEqual(values, ["f", "a", "b", broken, "c", "e"])
        self.assertTrue(finish(self, start(lambda: lst.delete("b"))))

    def test_insert_during_a_paused_delete_is_kept(self):
        # The inserts target the spots just before and just after the victim.
        for index, expected in ((2, ["a", "b", "x", "c"]), (3, ["a", "b", "c", "x"])):
            gate = Gate(matches=True)
            lst = build(self.cls, ["a", "b", gate, "c"])
            deleter = start(lambda: lst.delete("victim"))
            self.assertTrue(gate.reached.wait(WAIT))
            inserter = start(lambda: lst.insert("x", index))
            inserter[0].join(0.05)
            gate.release.set()
            self.assertTrue(finish(self, deleter))
            finish(self, inserter)
            self.assertEqual(lst.read(), expected)

    def test_delete_of_the_node_before_a_paused_delete(self):
        gate = Gate(matches=True)
        lst = build(self.cls, ["a", "b", gate, "c"])
        first = start(lambda: lst.delete("victim"))
        self.assertTrue(gate.reached.wait(WAIT))
        second = start(lambda: lst.delete("b"))
        second[0].join(0.05)
        gate.release.set()
        self.assertTrue(finish(self, first))
        self.assertTrue(finish(self, second))
        self.assertEqual(finish(self, start(lst.read)), ["a", "c"])

    def test_racing_deletes_remove_each_duplicate_once(self):
        lst = build(self.cls, [SlowInt(1)] * 3 + [SlowInt(7)] * 60 + [SlowInt(8)])

        def worker():
            return sum(lst.delete(SlowInt(7)) for _ in range(30))

        threads = [start(worker) for _ in range(4)]
        self.assertEqual(sum(finish(self, item) for item in threads), 60)
        self.assertEqual([v.n for v in finish(self, start(lst.read))], [1, 1, 1, 8])

    def test_append_while_the_last_item_is_being_deleted(self):
        gate = Gate(matches=True)
        lst = build(self.cls, ["a", "b", gate])
        deleter = start(lambda: lst.delete("victim"))
        self.assertTrue(gate.reached.wait(WAIT))
        appender = start(lambda: lst.insert("x", 3))
        appender[0].join(0.05)
        gate.release.set()
        self.assertTrue(finish(self, deleter))
        # Either order of the two calls is legal, and each has its own result.
        appender[0].join(WAIT)
        self.assertFalse(appender[0].is_alive(), "a call did not return")
        values = finish(self, start(lst.read))
        if "error" in appender[1]:
            self.assertIsInstance(appender[1]["error"], IndexError)
            self.assertEqual(values, ["a", "b"])
        else:
            self.assertEqual(values, ["a", "b", "x"])

    @bounded
    def test_sequential_random_against_model(self):
        rng = random.Random(105)
        for _ in range(200):
            lst, state = self.cls(), ()
            for _ in range(40):
                op = random_op(rng, len(state))
                state, expected = model_apply(state, op)
                self.assertEqual(real_apply(lst, op), expected, op)
            self.assertEqual(tuple(lst.read()), state)

    def test_concurrent_histories_are_explainable(self):
        rng = random.Random(2026)
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for trial in range(150):
                initial = (0, 1, 2)
                lst = build(self.cls, list(initial))
                plans = [[random_op(rng, 3) for _ in range(3)] for _ in range(3)]
                history, barrier = [], threading.Barrier(3)
                ticks, tick_guard = [0], threading.Lock()

                def tick():
                    with tick_guard:
                        ticks[0] += 1
                        return ticks[0]

                def worker(plan):
                    barrier.wait(WAIT)
                    for op in plan:
                        begin = tick()
                        result = real_apply(lst, op)
                        history.append((begin, tick(), op, result))

                threads = [start(lambda p=p: worker(p)) for p in plans]
                for item in threads:
                    finish(self, item)
                self.assertTrue(
                    explainable(history, initial, tuple(lst.read())),
                    f"trial {trial}: {sorted(history)}",
                )
        finally:
            sys.setswitchinterval(old)

    def test_reads_show_one_moment(self):
        # The writer keeps a sliding window of consecutive numbers.
        width, lst, stop, bad = 20, self.cls(), threading.Event(), []
        for i in range(width):
            lst.insert(i)

        def reader():
            while not stop.is_set():
                seen = lst.read()
                run = list(range(seen[0], seen[0] - len(seen), -1))
                if seen != run or len(seen) not in (width, width + 1):
                    bad.append(seen)
                    return

        readers = [start(reader) for _ in range(3)]
        for i in range(width, width + 600):
            lst.insert(i)
            self.assertTrue(lst.delete(i - width))
        stop.set()
        for item in readers:
            finish(self, item)
        self.assertEqual(bad, [])

    def test_stress_with_slow_comparisons(self):
        lst, workers, rounds = self.cls(), 4, 40

        def worker(w):
            rng = random.Random(w)
            kept = set()
            for i in range(rounds):
                n = w * 1000 + i
                try:
                    lst.insert(SlowInt(n), rng.randrange(4))
                except IndexError:
                    lst.insert(SlowInt(n))
                kept.add(n)
                if i % 2:
                    victim = rng.choice(sorted(kept))
                    self.assertTrue(lst.delete(SlowInt(victim)))
                    kept.remove(victim)
                if i % 10 == 0:
                    seen = [v.n for v in lst.read()]
                    self.assertEqual(len(seen), len(set(seen)))
            return kept

        threads = [start(lambda w=w: worker(w)) for w in range(workers)]
        expected = set()
        for item in threads:
            expected |= finish(self, item)
        self.assertEqual(sorted(v.n for v in lst.read()), sorted(expected))


class SharedListTest(Contract, unittest.TestCase):
    cls = SharedList

    def test_work_before_a_stuck_delete_still_finishes(self):
        gate = Gate()
        lst = build(SharedList, ["a", "b", "c", gate, "d"])  # gate at k = 3
        stuck = start(lambda: lst.delete("d"))
        self.assertTrue(gate.reached.wait(WAIT))
        try:
            for index in (0, 1, 2):
                thread, box = start(lambda: lst.insert("x", index))
                thread.join(1.0)
                self.assertFalse(thread.is_alive(), f"insert at {index} waited")
                self.assertNotIn("error", box)
                self.assertTrue(finish(self, start(lambda: lst.delete("x"))))
        finally:
            gate.release.set()
        self.assertTrue(finish(self, stuck))
        self.assertEqual(lst.read(), ["a", "b", "c", gate])


class OneLockListTest(Contract, unittest.TestCase):
    cls = OneLockList

    def test_no_call_runs_while_another_is_inside(self):
        gate = Gate()
        lst = build(OneLockList, ["a", "b", "c", gate, "d"])
        stuck = start(lambda: lst.delete("d"))
        self.assertTrue(gate.reached.wait(WAIT))
        later = start(lambda: lst.insert("x", 0))
        later[0].join(0.1)
        waited = later[0].is_alive()
        gate.release.set()
        self.assertTrue(waited)
        self.assertTrue(finish(self, stuck))
        finish(self, later)
        self.assertEqual(lst.read(), ["x", "a", "b", "c", gate])


if __name__ == "__main__":
    unittest.main()
