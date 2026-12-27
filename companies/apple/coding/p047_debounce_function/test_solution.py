"""Tests for p047. Time is simulated, so no test sleeps."""
import random
import unittest

from solution import debounce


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
        if handle is None:
            raise AssertionError("cleared a timer that was never set")
        self._waiting.pop(handle, None)

    def advance_to(self, when):
        while True:
            due = [(at, h) for h, (at, _) in self._waiting.items() if at <= when]
            if not due:
                break
            at, handle = min(due)
            callback = self._waiting.pop(handle)[1]
            self.now = at
            callback()
        self.now = when

    def active(self):
        return len(self._waiting)


def run_script(script, delay, **options):
    """Play (time, op, value) steps and return the list of (time, value) runs."""
    timers = FakeTimers()
    runs = []
    wrapped = debounce(lambda value: runs.append((timers.now, value)), delay, timers, **options)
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


def brute_force(script, delay, leading=False, trailing=True, max_wait=None):
    """Check the written rules once per millisecond, with no timers at all."""
    runs, unrun = [], []  # unrun holds (time, value) of the waiting calls
    last_call = None      # None means that no burst is open
    end = script[-1][0] + delay + 1 if script else 0
    for now in range(end + 1):
        if last_call is not None:
            quiet = now - last_call >= delay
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

    def test_example_4_gap_equal_to_delay(self):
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

    def test_nothing_runs_before_the_delay(self):
        wrapped = debounce(self.record, 10, self.timers)
        wrapped()
        self.timers.advance_to(9)
        self.assertEqual(self.runs, [])

    def test_zero_delay_still_waits_for_the_timer(self):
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

    def test_max_wait_equal_to_delay_runs_once(self):
        self.assertEqual(run_script(calls((0, "a")), 100, max_wait=100), [(100, "a")])

    def test_max_wait_starts_at_the_oldest_waiting_call(self):
        # "a" runs at once, so the limit counts from "b" at 50.
        script = calls((0, "a"), (50, "b"), (100, "c"), (150, "d"), (200, "e"))
        self.assertEqual(run_script(script, 60, leading=True, max_wait=120),
                         [(0, "a"), (170, "d"), (260, "e")])


class ValidationTests(unittest.TestCase):
    def make(self, fn=print, delay=10, **options):
        return debounce(fn, delay, FakeTimers(), **options)

    def test_bad_durations(self):
        for bad in (-1, -0.5, float("nan"), float("inf"), True, "10", None):
            with self.subTest(delay=bad), self.assertRaises(ValueError):
                self.make(delay=bad)
        for bad in (-1, 9, float("nan"), float("inf"), "20"):
            with self.subTest(max_wait=bad), self.assertRaises(ValueError):
                self.make(max_wait=bad)

    def test_huge_integer_durations_are_finite(self):
        huge = 10**400
        self.assertFalse(self.make(delay=huge).pending())
        self.assertFalse(self.make(delay=5, max_wait=huge).pending())
        with self.assertRaises(ValueError):
            self.make(delay=-huge)

    def test_bad_options(self):
        with self.assertRaises(ValueError):
            self.make(leading=False, trailing=False)
        with self.assertRaises(ValueError):
            self.make(leading=True, trailing=False, max_wait=20)

    def test_fn_must_be_callable(self):
        with self.assertRaises(TypeError):
            self.make(fn=None)


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(47)
        for trial in range(3000):
            delay = rng.randint(1, 8)
            leading, trailing = rng.choice([(False, True), (True, False), (True, True)])
            max_wait = delay + rng.randint(0, 10) if trailing and rng.random() < 0.5 else None
            now, script = 0, []
            for value in range(rng.randint(0, 14)):
                now += rng.randint(0, delay + 2)
                op = rng.choices(["call", "cancel", "flush"], [8, 1, 1])[0]
                script.append((now, op, value))
            options = {"leading": leading, "trailing": trailing, "max_wait": max_wait}
            with self.subTest(trial=trial, delay=delay, script=script, **options):
                self.assertEqual(run_script(script, delay, **options),
                                 brute_force(script, delay, **options))


if __name__ == "__main__":
    unittest.main()
