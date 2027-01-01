"""Tests for p047. Time is simulated, so no test sleeps."""
import random
import unittest

from solution import CallDropped, debounce, debounce_result


class FakeTimers:
    """A hand-driven clock. Timers due at the same time run in creation order."""

    def __init__(self):
        self.now = 0
        self._next_id = 0
        self._waiting = {}

    def set_timeout(self, callback, delay):
        handle = self._next_id  # The first handle is 0 on purpose, so it is falsy.
        self._next_id += 1
        self._waiting[handle] = (self.now + delay, callback)
        return handle

    def clear_timeout(self, handle):
        self._waiting.pop(handle, None)

    def advance_to(self, when):
        while True:
            due = [(at, h) for h, (at, _) in self._waiting.items() if at <= when]
            if not due:
                break
            at, handle = self._choose(due)
            callback = self._waiting.pop(handle)[1]
            self.now = at
            callback()
        self.now = when

    def _choose(self, due):
        return min(due)

    def active(self):
        return len(self._waiting)


class NewestFirstTimers(FakeTimers):
    """Timers due at the same time run in the reverse of their creation order."""

    def _choose(self, due):
        return min(due, key=lambda entry: (entry[0], -entry[1]))


def run_script(script, wait, timers=None, **options):
    """Play (time, op, value) steps and return the list of (time, value) runs."""
    timers = FakeTimers() if timers is None else timers
    runs = []
    wrapped = debounce(lambda value: runs.append((timers.now, value)), wait, timers, **options)
    for when, op, value in script:
        timers.advance_to(when)
        if op == "call":
            wrapped(value)
        elif op == "cancel":
            wrapped.cancel()
        else:
            wrapped.flush()
    timers.advance_to(timers.now + 10_000)
    if timers.active():
        raise AssertionError("a timer was left behind")
    return runs


def brute_force(script, wait, leading=False, trailing=True, max_wait=None):
    """Check the written rules once per millisecond, with no timers at all."""
    runs, unrun = [], []  # unrun holds (time, value) of the waiting calls
    last_call = None      # None means that no burst is open
    end = script[-1][0] + wait + 1 if script else 0
    for now in range(end + 1):
        if last_call is not None:
            quiet = now - last_call >= wait
            limit = max_wait is not None and unrun and now - unrun[0][0] >= max_wait
            if unrun and (quiet or limit):
                runs.append((now, unrun[-1][1]))
                unrun = []
            if quiet:
                last_call = None
        for when, op, value in script:
            if when != now:
                continue
            if op == "call":
                if last_call is None and leading:
                    runs.append((now, value))
                elif trailing:
                    unrun.append((now, value))
                last_call = now
            elif op == "cancel":
                unrun, last_call = [], None
            elif unrun:
                runs.append((now, unrun[-1][1]))
                unrun, last_call = [], None
    return runs


def calls(*pairs):
    return [(when, "call", value) for when, value in pairs]


class SourceExampleTests(unittest.TestCase):
    def test_only_the_last_of_three_quick_calls_prints(self):
        self.assertEqual(run_script(calls((0, "a"), (0, "b"), (0, "c")), 300), [(300, "c")])
        self.assertEqual(run_script(calls((0, "a"), (10, "b"), (20, "c")), 300), [(320, "c")])

    def test_a_later_call_runs_again(self):
        self.assertEqual(run_script(calls((0, 1), (0, 2), (0, 3), (200, 4)), 100),
                         [(100, 3), (300, 4)])


class ExampleTests(unittest.TestCase):
    SCRIPT = calls((0, "a"), (50, "b"), (120, "c"), (300, "d"))

    def test_example_1_trailing(self):
        self.assertEqual(run_script(self.SCRIPT, 100), [(220, "c"), (400, "d")])

    def test_example_2_leading_only(self):
        self.assertEqual(run_script(self.SCRIPT, 100, leading=True, trailing=False),
                         [(0, "a"), (300, "d")])

    def test_example_3_both_edges(self):
        self.assertEqual(run_script(self.SCRIPT, 100, leading=True),
                         [(0, "a"), (220, "c"), (300, "d")])

    def test_example_4_gap_equal_to_wait(self):
        self.assertEqual(run_script(calls((0, "a"), (100, "b")), 100), [(100, "a"), (200, "b")])
        self.assertEqual(run_script(calls((0, "a"), (99, "b")), 100), [(199, "b")])

    def test_example_5_cancel(self):
        script = [(0, "call", "a"), (30, "call", "b"), (40, "cancel", None), (50, "call", "c")]
        self.assertEqual(run_script(script, 100), [(150, "c")])
        self.assertEqual(run_script(script, 100, leading=True), [(0, "a"), (50, "c")])

    def test_example_6_max_wait(self):
        script = calls(*((60 * i, letter) for i, letter in enumerate("abcdef")))
        self.assertEqual(run_script(script, 100), [(400, "f")])
        self.assertEqual(run_script(script, 100, max_wait=250), [(250, "e"), (400, "f")])


class BehaviorTests(unittest.TestCase):
    def setUp(self):
        self.timers = FakeTimers()
        self.runs = []

    def record(self, *args, **kwargs):
        self.runs.append((self.timers.now, args, kwargs))

    def test_all_arguments_of_the_newest_call(self):
        wrapped = debounce(self.record, 10, self.timers)
        self.assertIsNone(wrapped(1, 2, key="old"))
        self.assertIsNone(wrapped(3, other="new"))
        self.timers.advance_to(10)
        self.assertEqual(self.runs, [(10, (3,), {"other": "new"})])

    def test_call_without_arguments(self):
        wrapped = debounce(self.record, 10, self.timers)
        wrapped()
        self.assertTrue(wrapped.pending())
        self.timers.advance_to(10)
        self.assertEqual(self.runs, [(10, (), {})])

    def test_nothing_runs_before_the_wait(self):
        wrapped = debounce(self.record, 10, self.timers)
        wrapped()
        self.timers.advance_to(9)
        self.assertEqual(self.runs, [])

    def test_zero_wait_still_waits_for_the_timer(self):
        wrapped = debounce(self.record, 0, self.timers)
        wrapped("a")
        wrapped("b")
        self.assertEqual(self.runs, [])
        self.timers.advance_to(0)
        self.assertEqual(self.runs, [(0, ("b",), {})])

    def test_leading_only_extends_the_burst(self):
        script = calls((0, "a"), (80, "b"), (160, "c"), (240, "d"), (340, "e"))
        self.assertEqual(run_script(script, 100, leading=True, trailing=False),
                         [(0, "a"), (340, "e")])

    def test_cancel_when_idle_and_twice(self):
        wrapped = debounce(self.record, 10, self.timers)
        wrapped.cancel()
        wrapped("a")
        wrapped.cancel()
        wrapped.cancel()
        self.assertEqual(self.timers.active(), 0)
        self.timers.advance_to(100)
        self.assertEqual(self.runs, [])

    def test_cancel_after_a_run_changes_nothing(self):
        wrapped = debounce(self.record, 10, self.timers)
        wrapped("a")
        self.timers.advance_to(10)
        wrapped.cancel()
        self.assertEqual(self.runs, [(10, ("a",), {})])

    def test_flush(self):
        wrapped = debounce(self.record, 10, self.timers)
        self.assertIs(wrapped.flush(), False)
        wrapped("a")
        self.timers.advance_to(4)
        self.assertIs(wrapped.flush(), True)
        self.assertIs(wrapped.flush(), False)
        self.timers.advance_to(50)
        self.assertEqual(self.runs, [(4, ("a",), {})])

    def test_flush_with_nothing_held_keeps_the_burst_open(self):
        wrapped = debounce(self.record, 10, self.timers, leading=True)
        wrapped("a")
        self.assertIs(wrapped.flush(), False)
        self.timers.advance_to(5)
        wrapped("b")
        self.assertEqual(self.runs, [(0, ("a",), {})])
        self.timers.advance_to(15)
        self.assertEqual(self.runs[1:], [(15, ("b",), {})])

    def test_pending(self):
        wrapped = debounce(self.record, 10, self.timers, leading=True)
        self.assertIs(wrapped.pending(), False)
        wrapped("a")
        self.assertIs(wrapped.pending(), False)
        wrapped("b")
        self.assertIs(wrapped.pending(), True)
        self.timers.advance_to(10)
        self.assertIs(wrapped.pending(), False)

    def test_wrappers_do_not_share_state(self):
        first = debounce(self.record, 10, self.timers)
        second = debounce(self.record, 10, self.timers)
        first("a")
        second("b")
        first.cancel()
        self.timers.advance_to(10)
        self.assertEqual(self.runs, [(10, ("b",), {})])

    def test_fn_may_call_the_wrapper_from_a_trailing_run(self):
        def again(value):
            self.runs.append((self.timers.now, value))
            if value < 3:
                wrapped(value + 1)

        wrapped = debounce(again, 10, self.timers)
        wrapped(1)
        self.timers.advance_to(100)
        self.assertEqual(self.runs, [(10, 1), (20, 2), (30, 3)])

    def test_fn_may_call_the_wrapper_from_a_leading_run(self):
        def again(value):
            self.runs.append((self.timers.now, value))
            if value < 2:
                wrapped(value + 1)

        wrapped = debounce(again, 10, self.timers, leading=True)
        wrapped(1)
        self.timers.advance_to(100)
        self.assertEqual(self.runs, [(0, 1), (10, 2)])

    def test_an_error_in_fn_leaves_a_usable_wrapper(self):
        def picky(value):
            if value == "bad":
                raise RuntimeError("bad value")
            self.runs.append((self.timers.now, value))

        wrapped = debounce(picky, 10, self.timers)
        wrapped("bad")
        with self.assertRaises(RuntimeError):
            self.timers.advance_to(10)
        self.assertFalse(wrapped.pending())
        wrapped("good")
        self.timers.advance_to(20)
        self.assertEqual(self.runs, [(20, "good")])

    def test_an_error_in_a_leading_run_keeps_the_burst_open(self):
        def picky(value):
            if value == "bad":
                raise RuntimeError("bad value")
            self.runs.append((self.timers.now, value))

        wrapped = debounce(picky, 10, self.timers, leading=True)
        with self.assertRaises(RuntimeError):
            wrapped("bad")
        self.timers.advance_to(4)
        wrapped("good")
        self.timers.advance_to(50)
        self.assertEqual(self.runs, [(14, "good")])

    def test_fn_may_call_the_wrapper_from_a_run_at_the_limit(self):
        def again(value):
            self.runs.append((self.timers.now, value))
            if value == "c":
                wrapped("nested")

        wrapped = debounce(again, 10, self.timers, max_wait=15)
        for when, value in ((0, "a"), (7, "b"), (14, "c")):
            self.timers.advance_to(when)
            wrapped(value)
        self.timers.advance_to(100)
        self.assertEqual(self.runs, [(15, "c"), (25, "nested")])
        self.assertEqual(self.timers.active(), 0)

    def test_cancel_inside_fn_stops_a_nested_call(self):
        def again(value):
            self.runs.append((self.timers.now, value))
            wrapped("nested")
            wrapped.cancel()

        wrapped = debounce(again, 10, self.timers)
        wrapped("a")
        self.timers.advance_to(100)
        self.assertEqual(self.runs, [(10, "a")])

    def test_max_wait_equal_to_wait_runs_once(self):
        self.assertEqual(run_script(calls((0, "a")), 100, max_wait=100), [(100, "a")])

    def test_max_wait_starts_at_the_oldest_waiting_call(self):
        # "a" runs at once, so the limit counts from "b" at 50.
        script = calls((0, "a"), (50, "b"), (100, "c"), (150, "d"), (200, "e"))
        self.assertEqual(run_script(script, 60, leading=True, max_wait=120),
                         [(0, "a"), (170, "d"), (260, "e")])


class ValidationTests(unittest.TestCase):
    def make(self, fn=print, wait=10, **options):
        return debounce(fn, wait, FakeTimers(), **options)

    def test_bad_durations(self):
        for bad in (-1, -0.5, float("nan"), float("inf"), True, "10", None):
            with self.subTest(wait=bad), self.assertRaises(ValueError):
                self.make(wait=bad)
        for bad in (-1, 9, float("nan"), float("inf"), "20"):
            with self.subTest(max_wait=bad), self.assertRaises(ValueError):
                self.make(max_wait=bad)

    def test_huge_integer_durations_are_finite(self):
        huge = 10**400
        self.assertFalse(self.make(wait=huge).pending())
        self.assertFalse(self.make(wait=5, max_wait=huge).pending())
        with self.assertRaises(ValueError):
            self.make(wait=-huge)

    def test_bad_options(self):
        with self.assertRaises(ValueError):
            self.make(leading=False, trailing=False)
        with self.assertRaises(ValueError):
            self.make(leading=True, trailing=False, max_wait=20)

    def test_fn_must_be_callable(self):
        with self.assertRaises(TypeError):
            self.make(fn=None)


class AdversarialTests(unittest.TestCase):
    def test_quiet_timer_and_limit_timer_due_together(self):
        # In each script, both timers are due at the time of the last waiting run.
        burst = calls((0, "a"), (5, "b"), (10, "c"))
        cases = [
            (burst, {}, [(20, "c")]),
            (burst + calls((20, "d")), {}, [(20, "c"), (30, "d")]),
            # The burst has ended at 25, so "e" runs at once.
            (calls((0, "a"), (5, "b"), (10, "c"), (15, "d"), (25, "e")), {"leading": True},
             [(0, "a"), (25, "d"), (25, "e")]),
        ]
        for script, options, expected in cases:
            for timers in (FakeTimers(), NewestFirstTimers()):
                with self.subTest(script=script, timers=type(timers).__name__):
                    self.assertEqual(
                        run_script(script, 10, timers, max_wait=20, **options), expected)

    def test_a_long_burst_keeps_few_timers(self):
        for options in ({}, {"leading": True}, {"max_wait": 50}):
            with self.subTest(options=options):
                timers, runs = FakeTimers(), []
                wrapped = debounce(runs.append, 10, timers, **options)
                for when in range(2000):
                    timers.advance_to(when)
                    wrapped(when)
                    self.assertLessEqual(timers.active(), 3)
                timers.advance_to(5000)
                self.assertEqual(runs[-1], 1999)
                self.assertEqual(timers.active(), 0)


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(47)
        for trial in range(3000):
            wait = rng.randint(1, 8)
            leading, trailing = rng.choice([(False, True), (True, False), (True, True)])
            max_wait = wait + rng.randint(0, 10) if trailing and rng.random() < 0.5 else None
            now, script = 0, []
            for value in range(rng.randint(0, 14)):
                now += rng.randint(0, wait + 2)
                op = rng.choices(["call", "cancel", "flush"], [8, 1, 1])[0]
                script.append((now, op, value))
            options = {"leading": leading, "trailing": trailing, "max_wait": max_wait}
            with self.subTest(trial=trial, wait=wait, script=script, **options):
                self.assertEqual(run_script(script, wait, **options),
                                 brute_force(script, wait, **options))



def state(future):
    """Describe a future as pending, dropped, ("value", x) or ("error", text)."""
    if not future.done():
        return "pending"
    error = future.exception(timeout=0)
    if error is None:
        return ("value", future.result(timeout=0))
    return "dropped" if isinstance(error, CallDropped) else ("error", str(error))


def expected_state(script, index, wait, replaced):
    """Follow one call through the later steps of a (time, op, value) script."""
    last = index
    for k in range(index + 1, len(script)):
        when, op, _ = script[k]
        if when - script[last][0] >= wait:
            break
        if op == "cancel":
            return "pending" if replaced == "pending" else "dropped"
        last = k
    if last == index or replaced == "later":
        return ("value", script[last][2] * 10)
    return "dropped" if replaced == "reject" else "pending"


class ResultTests(unittest.TestCase):
    def setUp(self):
        self.timers = FakeTimers()

    def test_example_7_replaced_calls(self):
        for replaced, first in (("later", ("value", "B")), ("reject", "dropped"),
                                ("pending", "pending")):
            with self.subTest(replaced=replaced):
                timers = FakeTimers()
                wrapped = debounce_result(str.upper, 100, timers, replaced=replaced)
                a = wrapped("a")
                timers.advance_to(50)
                b = wrapped("b")
                self.assertEqual(state(a), "dropped" if replaced == "reject" else "pending")
                timers.advance_to(149)
                self.assertEqual(state(b), "pending")
                timers.advance_to(150)
                self.assertEqual((state(a), state(b)), (first, ("value", "B")))

    def test_default_shares_the_later_result(self):
        wrapped = debounce_result(str.upper, 10, self.timers)
        a, b = wrapped("a"), wrapped("b")
        self.timers.advance_to(10)
        self.assertEqual((state(a), state(b)), (("value", "B"), ("value", "B")))

    def test_bursts_have_separate_results(self):
        wrapped = debounce_result(str.upper, 10, self.timers)
        a = wrapped("a")
        self.timers.advance_to(10)
        b = wrapped("b")
        self.assertEqual((state(a), state(b)), (("value", "A"), "pending"))
        self.timers.advance_to(20)
        self.assertEqual((state(a), state(b)), (("value", "A"), ("value", "B")))

    def test_error_of_fn_goes_to_the_future(self):
        def fail(text, *, tail):
            raise RuntimeError(text + tail)

        wrapped = debounce_result(fail, 10, self.timers)
        future = wrapped("bad", tail="!")
        self.timers.advance_to(10)
        self.assertEqual(state(future), ("error", "bad!"))
        again = wrapped("worse", tail="?")
        self.timers.advance_to(20)
        self.assertEqual(state(again), ("error", "worse?"))

    def test_cancel(self):
        for replaced in ("later", "reject", "pending"):
            with self.subTest(replaced=replaced):
                timers = FakeTimers()
                wrapped = debounce_result(str.upper, 10, timers, replaced=replaced)
                wrapped.cancel()
                future = wrapped("a")
                wrapped.cancel()
                wrapped.cancel()
                self.assertEqual(timers.active(), 0)
                timers.advance_to(50)
                self.assertEqual(state(future),
                                 "pending" if replaced == "pending" else "dropped")

    def test_fn_may_call_the_wrapper(self):
        inner = []

        def again(value):
            if value < 3:
                inner.append(wrapped(value + 1))
            return value

        wrapped = debounce_result(again, 10, self.timers)
        first = wrapped(1)
        self.timers.advance_to(100)
        self.assertEqual([state(f) for f in [first] + inner],
                         [("value", 1), ("value", 2), ("value", 3)])

    def test_a_dropped_call_may_call_the_wrapper(self):
        wrapped = debounce_result(str.upper, 10, self.timers, replaced="reject")
        extra = []
        wrapped("a").add_done_callback(lambda _: extra.append(wrapped("extra")))
        b = wrapped("b")
        self.timers.advance_to(10)
        self.assertEqual((state(b), state(extra[0])), ("dropped", ("value", "EXTRA")))

    def test_caller_cannot_cancel_the_future(self):
        wrapped = debounce_result(str.upper, 10, self.timers)
        future = wrapped("a")
        self.assertIs(future.cancel(), False)
        self.timers.advance_to(10)
        self.assertEqual(state(future), ("value", "A"))

    def test_bad_arguments(self):
        with self.assertRaises(TypeError):
            debounce_result(None, 10, self.timers)
        for bad in (-1, float("nan"), True, "10"):
            with self.subTest(wait=bad), self.assertRaises(ValueError):
                debounce_result(print, bad, self.timers)
        for bad in ("Later", "", None):
            with self.subTest(replaced=bad), self.assertRaises(ValueError):
                debounce_result(print, 10, self.timers, replaced=bad)

    def test_random_scripts_follow_the_written_rules(self):
        rng = random.Random(74)
        for trial in range(1500):
            wait = rng.randint(1, 6)
            replaced = rng.choice(["later", "reject", "pending"])
            timers, now, script, futures = FakeTimers(), 0, [], []
            wrapped = debounce_result(lambda v: v * 10, wait, timers, replaced=replaced)
            for value in range(rng.randint(1, 10)):
                now += rng.randint(0, wait + 2)
                timers.advance_to(now)
                op = rng.choices(["call", "cancel"], [5, 1])[0]
                script.append((now, op, value))
                futures.append(wrapped(value) if op == "call" else wrapped.cancel())
            timers.advance_to(now + wait)
            with self.subTest(trial=trial, wait=wait, replaced=replaced, script=script):
                for i, (_, op, _) in enumerate(script):
                    if op == "call":
                        self.assertEqual(state(futures[i]),
                                         expected_state(script, i, wait, replaced))


if __name__ == "__main__":
    unittest.main()
