import asyncio
import logging
import queue
import random
import selectors
import threading
import time
import unittest

from solution import (
    FAILED,
    TIMEOUT_TEXT,
    AllCallsFailed,
    CallsTimedOut,
    NoSuccessError,
    first_success_async,
    first_success_blocking,
    parse_input,
    predict_first_success,
    run_program,
)


# --- A virtual clock, so that async tests are exact and take no real time. ---

class VirtualSelector(selectors.SelectSelector):
    """Moves a fake clock forward where a normal selector would sleep."""

    def __init__(self):
        super().__init__()
        self.now = 0.0

    def select(self, timeout=None):
        if timeout is None:
            raise RuntimeError("deadlock: nothing is scheduled")
        events = super().select(0)
        if not events and timeout > 0:
            self.now += timeout
        return events


class VirtualLoop(asyncio.SelectorEventLoop):
    def __init__(self):
        self.virtual = VirtualSelector()
        super().__init__(self.virtual)

    def time(self):
        return self.virtual.now


def run_virtual(make_coroutine):
    """Return (value or NoSuccessError, virtual seconds used)."""
    async def main():
        try:
            value = await make_coroutine()
        except NoSuccessError as exc:
            value = exc
        return value, asyncio.get_running_loop().time()

    with asyncio.Runner(loop_factory=VirtualLoop) as runner:
        return runner.run(main())


async def fake_backend(delay_ms, result):
    await asyncio.sleep(delay_ms / 1000)
    if result == FAILED:
        raise RuntimeError("fake backend failure")
    return result


def factories(calls):
    return [lambda d=d, r=r: fake_backend(d, r) for d, r in calls]


def to_text(calls, timeout):
    rows = [f"{len(calls)} {timeout}"] + [f"{d} {r}" for d, r in calls]
    return "\n".join(rows) + "\n"


def brute_force(calls, timeout):
    """Step through every millisecond and look at every call."""
    for now in range(timeout + 1):
        for delay, result in calls:
            if delay == now and result != -1:
                return result
    return None


EXAMPLES = [
    # (calls, timeout, expected)
    ([(50, 7), (20, -1), (30, 9)], 100, 9),
    ([(10, -1), (200, 5)], 100, None),
    ([(10, -1), (20, -1)], 100, None),
    ([(100, 4)], 100, 4),
    ([(30, 8), (30, 6)], 100, 8),
    ([(0, 0)], 1, 0),
]


class PredictTests(unittest.TestCase):
    def test_examples(self):
        for calls, timeout, expected in EXAMPLES:
            with self.subTest(calls=calls):
                self.assertEqual(predict_first_success(calls, timeout), expected)

    def test_timeout_boundary(self):
        self.assertEqual(predict_first_success([(9, 1)], 10), 1)
        self.assertEqual(predict_first_success([(10, 1)], 10), 1)
        self.assertIsNone(predict_first_success([(11, 1)], 10))

    def test_failure_tied_with_success_is_ignored(self):
        self.assertEqual(predict_first_success([(5, -1), (5, 3)], 10), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(3000):
            calls = [
                (rng.randint(0, 12), rng.choice([-1, -1, rng.randint(0, 9)]))
                for _ in range(rng.randint(1, 7))
            ]
            timeout = rng.randint(1, 12)
            self.assertEqual(
                predict_first_success(calls, timeout), brute_force(calls, timeout)
            )

    def test_largest_values(self):
        calls = [(10**6, FAILED)] * 9999 + [(10**6, 10**9)]
        self.assertEqual(predict_first_success(calls, 10**6), 10**9)

    def test_invalid_input(self):
        bad = [
            ([], 5), ([(1, 1)], 0), ([(1, 1)], -3), ([(-1, 1)], 5),
            ([(1, -2)], 5), ([(True, 1)], 5), ([(1, 1.5)], 5), ([(1, 1)], 2.5),
        ]
        for calls, timeout in bad:
            with self.subTest(calls=calls, timeout=timeout):
                with self.assertRaises(ValueError):
                    predict_first_success(calls, timeout)


class ParseTests(unittest.TestCase):
    def test_round_trip(self):
        for calls, timeout, _ in EXAMPLES:
            self.assertEqual(parse_input(to_text(calls, timeout)), (calls, timeout))

    def test_blank_lines_are_skipped(self):
        self.assertEqual(parse_input("\n1 5\n\n 2  3 \n\n"), ([(2, 3)], 5))

    def test_malformed(self):
        bad = [
            "", "1", "2 10\n1 1\n", "1 10\n1 1\n2 2\n", "1 10\n1\n",
            "1 10\n1 2 3\n", "1 10\nx 1\n", "1 10\n1 -2\n", "1 10\n-1 2\n",
            "1 0\n1 1\n", "0 10\n", "1 10\n1 \u0663\n", "1 10\n1_0 1\n",
            "1 10\n1 -\n", "1 10\n1 +1\n", "1 10\n\u00b2 1\n",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_input(text)


class AsyncTests(unittest.TestCase):
    def race(self, calls, timeout_ms):
        return run_virtual(
            lambda: first_success_async(factories(calls), timeout_ms / 1000)
        )

    def test_returns_at_the_first_success(self):
        value, elapsed = self.race([(50, 7), (20, -1), (30, 9)], 100)
        self.assertEqual(value, 9)
        self.assertAlmostEqual(elapsed, 0.030)

    def test_times_out_at_the_deadline_despite_earlier_failures(self):
        value, elapsed = self.race([(60, -1), (90, -1), (500, 5)], 100)
        self.assertIsInstance(value, CallsTimedOut)
        self.assertAlmostEqual(elapsed, 0.100)

    def test_all_failed_ends_early_with_ordered_errors(self):
        async def fail(delay, name):
            await asyncio.sleep(delay)
            raise RuntimeError(name)

        value, elapsed = run_virtual(lambda: first_success_async(
            [lambda: fail(0.03, "a"), lambda: fail(0.01, "b")], 9
        ))
        self.assertIsInstance(value, AllCallsFailed)
        self.assertEqual([str(e) for e in value.errors], ["a", "b"])
        self.assertAlmostEqual(elapsed, 0.03)

    def test_falsy_values_are_successes(self):
        async def give(value):
            return value

        for expected in (None, 0, "", False):
            value, _ = run_virtual(
                lambda: first_success_async([lambda: give(expected)], 1)
            )
            self.assertIs(value, expected)

    def test_factory_that_raises_and_self_cancelled_call_are_failures(self):
        def broken():
            raise OSError("no socket")

        async def cancels_itself():
            raise asyncio.CancelledError

        value, _ = run_virtual(lambda: first_success_async(
            [broken, cancels_itself, lambda: fake_backend(5, 4)], 1
        ))
        self.assertEqual(value, 4)
        value, _ = run_virtual(
            lambda: first_success_async([broken, cancels_itself], 1)
        )
        self.assertIsInstance(value, AllCallsFailed)
        self.assertIsInstance(value.errors[0], OSError)
        self.assertIsInstance(value.errors[1], asyncio.CancelledError)

    def test_losers_finish_cleanup_before_return(self):
        events = []

        async def loser():
            try:
                await asyncio.sleep(50)
            finally:
                await asyncio.sleep(0)
                events.append("cleaned")

        for quick, timeout in (((5, 1), 1), ((5, -1), 1)):
            events.clear()

            async def main():
                try:
                    await first_success_async([loser, *factories([quick])], timeout)
                except CallsTimedOut:
                    pass
                self.assertEqual(events, ["cleaned"])
                self.assertEqual(len(asyncio.all_tasks()), 1)

            run_virtual(main)

    def test_cancelling_the_caller_cancels_the_calls(self):
        events = []

        async def slow():
            try:
                await asyncio.sleep(50)
            except asyncio.CancelledError:
                events.append("cancelled")
                raise

        async def main():
            outer = asyncio.create_task(first_success_async([slow, slow], 99))
            await asyncio.sleep(1)
            outer.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await outer

        run_virtual(main)
        self.assertEqual(events, ["cancelled", "cancelled"])

    def test_losing_failures_are_not_logged(self):
        # The success and both failures end at the same virtual instant.
        with self.assertNoLogs("asyncio", level=logging.ERROR):
            value, _ = self.race([(5, 1), (5, -1), (5, -1)], 50)
        self.assertEqual(value, 1)

    def test_late_end_of_a_call_that_blocks_the_loop_is_a_timeout(self):
        async def main(fails):
            loop = asyncio.get_running_loop()

            async def blocks():
                loop.virtual.now += 0.3  # Acts like time.sleep inside a coroutine.
                if fails:
                    raise OSError("late")
                return "late"

            return await first_success_async([blocks], 0.05)

        for fails in (False, True):
            with self.subTest(fails=fails):
                value, _ = run_virtual(lambda: main(fails))
                self.assertIsInstance(value, CallsTimedOut)

    def test_burst_of_failures_with_one_success_at_the_same_instant(self):
        for position in (0, 25, 50):
            calls = [(5, -1)] * 50
            calls.insert(position, (5, 0))
            value, elapsed = self.race(calls, 6)
            self.assertEqual(value, 0)
            self.assertAlmostEqual(elapsed, 0.005)

    def test_success_just_inside_and_just_outside_the_timeout(self):
        self.assertEqual(self.race([(99, 3), (1, -1)], 100)[0], 3)
        value, elapsed = self.race([(101, 3), (1, -1)], 100)
        self.assertIsInstance(value, CallsTimedOut)
        self.assertAlmostEqual(elapsed, 0.100)

    def test_invalid_input(self):
        ok = factories([(1, 1)])
        for calls, timeout in [
            ([], 1), (ok, 0), (ok, -1), (ok, float("nan")), (ok, float("inf")),
            (ok, True),
        ]:
            with self.subTest(timeout=timeout):
                with self.assertRaises(ValueError):
                    asyncio.run(first_success_async(calls, timeout))
                with self.assertRaises(ValueError):
                    first_success_blocking([lambda stop: 1] if calls else [], timeout)

    def test_program_on_random_inputs(self):
        # Delays are even and the timeout is odd, so no delay equals it. A tie
        # between successes may return any tied value.
        rng = random.Random(97)
        for _ in range(400):
            calls = [
                (2 * rng.randint(0, 8), rng.choice([-1, -1, rng.randint(0, 9)]))
                for _ in range(rng.randint(1, 6))
            ]
            timeout = 2 * rng.randint(0, 8) + 1
            output, elapsed = run_virtual(
                lambda: run_program(to_text(calls, timeout))
            )
            in_time = [d for d, r in calls if r != -1 and d <= timeout]
            if in_time:
                best = min(in_time)
                allowed = {str(r) for d, r in calls if d == best and r != -1}
                self.assertIn(output, allowed)
                self.assertAlmostEqual(elapsed, best / 1000)
            else:
                self.assertEqual(output, TIMEOUT_TEXT)
                last = max(d for d, _ in calls)
                self.assertAlmostEqual(elapsed, min(last, timeout) / 1000)

    def test_ten_thousand_calls(self):
        calls = [(i, FAILED) for i in range(9999)] + [(20000, 42)]
        started = time.perf_counter()
        output, elapsed = run_virtual(lambda: run_program(to_text(calls, 10**6)))
        self.assertEqual(output, "42")
        self.assertAlmostEqual(elapsed, 20.0)
        self.assertLess(time.perf_counter() - started, 5)

    def test_real_clock(self):
        started = time.perf_counter()
        output = asyncio.run(run_program("3 2000\n1500 1\n5 -1\n40 2\n"))
        self.assertEqual(output, "2")
        self.assertLess(time.perf_counter() - started, 1.2)


class BlockingTests(unittest.TestCase):
    """These use real threads, with wide gaps between the times."""

    @staticmethod
    def wait_then(delay, value=None, error=None, log=None):
        def call(stop):
            if stop.wait(delay):
                if log is not None:
                    log.put("stopped")
                raise RuntimeError("stopped early")
            if error is not None:
                raise error
            return value
        return call

    def test_first_success_wins_and_losers_are_told_to_stop(self):
        log = queue.Queue()
        started = time.perf_counter()
        value = first_success_blocking([
            self.wait_then(5, "slow", log=log),
            self.wait_then(0.01, error=OSError("down")),
            self.wait_then(0.05, "fast"),
        ], 4)
        self.assertEqual(value, "fast")
        self.assertLess(time.perf_counter() - started, 2)
        self.assertEqual(log.get(timeout=2), "stopped")

    def test_calls_overlap(self):
        # Every call blocks until all three are running together.
        barrier = threading.Barrier(3)

        def call(stop):
            barrier.wait(timeout=2)
            return "met"

        self.assertEqual(first_success_blocking([call] * 3, 4), "met")

    def test_timeout_does_not_wait_for_a_stubborn_call(self):
        release = threading.Event()
        started = time.perf_counter()
        with self.assertRaises(CallsTimedOut):
            first_success_blocking([lambda stop: release.wait(5)], 0.05)
        elapsed = time.perf_counter() - started
        release.set()
        self.assertGreaterEqual(elapsed, 0.045)
        self.assertLess(elapsed, 2)

    def test_timeout_is_global_across_failures(self):
        calls = [
            self.wait_then(0.1 * i, error=OSError()) for i in range(1, 12)
        ]
        started = time.perf_counter()
        with self.assertRaises(CallsTimedOut):
            first_success_blocking(calls, 0.35)
        self.assertLess(time.perf_counter() - started, 0.9)

    def test_a_failure_does_not_restart_the_timeout(self):
        started = time.perf_counter()
        with self.assertRaises(CallsTimedOut):
            first_success_blocking(
                [self.wait_then(0.6, error=OSError()), self.wait_then(6, 1)], 0.8
            )
        self.assertLess(time.perf_counter() - started, 1.2)

    def test_late_success_is_rejected_when_the_launcher_is_delayed(self):
        class SlowToLaunch(list):
            def __iter__(self):
                yield from super().__iter__()
                time.sleep(0.4)  # The only call finishes during this pause.

        def late(stop):
            time.sleep(0.2)
            return "late"

        with self.assertRaises(CallsTimedOut):
            first_success_blocking(SlowToLaunch([late]), 0.05)

    def test_all_failed(self):
        started = time.perf_counter()
        with self.assertRaises(AllCallsFailed) as caught:
            first_success_blocking([
                self.wait_then(0.05, error=OSError("a")),
                self.wait_then(0, error=KeyError("b")),
                self.wait_then(0, error=SystemExit("c")),
            ], 5)
        self.assertLess(time.perf_counter() - started, 2)
        self.assertEqual(
            [type(e) for e in caught.exception.errors],
            [OSError, KeyError, SystemExit],
        )

    def test_none_is_a_success(self):
        self.assertIsNone(first_success_blocking([lambda stop: None], 2))


if __name__ == "__main__":
    unittest.main()
