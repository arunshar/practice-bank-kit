"""Tests for h013. No test really waits: the sleep and the clock are fakes."""
import asyncio
import random
import threading
import unittest

from solution import (
    AsyncRetryer,
    CircuitBreaker,
    CircuitOpenError,
    ExponentialBackoff,
    ExponentialJitterBackoff,
    FixedBackoff,
    Hook,
    LinearBackoff,
    Retryer,
    retry_on,
)


class FakeTime:
    """A clock that moves only when sleep() or advance() is called."""

    def __init__(self):
        self.now = 0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds

    async def async_sleep(self, seconds):
        self.sleep(seconds)

    def advance(self, seconds):
        self.now += seconds


class Script:
    """A callable that plays a list of outcomes. An exception is raised, the rest is returned."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def __call__(self):
        outcome = self.outcomes[self.calls]
        self.calls += 1
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


def async_script(script):
    async def run():
        return script()
    return run


def make_recorder():
    class Recorder(Hook):
        def __init__(self):
            self.events = []

        def on_attempt(self, attempt):
            self.events.append(("attempt", attempt))

        def on_success(self, attempt, result):
            self.events.append(("success", attempt, result))

        def on_failure(self, attempt, error, delay):
            self.events.append(("failure", attempt, error, delay))
    return Recorder()


class TestBase(unittest.TestCase):
    def test_example_1_success_after_two_failures(self):
        t, f = FakeTime(), Script(ConnectionError("a"), ConnectionError("b"), "ok")
        self.assertEqual(Retryer(3, FixedBackoff(2), sleep=t.sleep).call(f), "ok")
        self.assertEqual((f.calls, t.sleeps), (3, [2, 2]))

    def test_example_2_last_exception_object_is_raised(self):
        errors = [ConnectionError("a"), TimeoutError("b"), ConnectionError("c")]
        t, f = FakeTime(), Script(*errors, "never reached")
        with self.assertRaises(ConnectionError) as caught:
            Retryer(3, LinearBackoff(1), sleep=t.sleep).call(f)
        self.assertIs(caught.exception, errors[2])
        self.assertEqual((f.calls, t.sleeps), (3, [1, 2]))  # no wait after the last attempt

    def test_first_try_success_never_sleeps(self):
        t, f = FakeTime(), Script(None)
        self.assertIsNone(Retryer(5, FixedBackoff(1), sleep=t.sleep).call(f))
        self.assertEqual((f.calls, t.sleeps), (1, []))

    def test_one_attempt_means_no_retry(self):
        t, f = FakeTime(), Script(ValueError("x"), "ok")
        with self.assertRaises(ValueError):
            Retryer(1, FixedBackoff(1), sleep=t.sleep).call(f)
        self.assertEqual((f.calls, t.sleeps), (1, []))

    def test_arguments_and_wrap(self):
        t, seen = FakeTime(), []

        def join(func, *rest, sep):
            """Doc."""
            seen.append((func, rest, sep))
            if len(seen) < 2:
                raise OSError
            return sep.join((func,) + rest)
        wrapped = Retryer(2, FixedBackoff(0), sleep=t.sleep).wrap(join)
        self.assertEqual(wrapped("a", "b", sep="-"), "a-b")
        self.assertEqual(seen, [("a", ("b",), "-")] * 2)
        self.assertEqual((wrapped.__name__, wrapped.__doc__), ("join", "Doc."))

    def test_calls_do_not_share_the_attempt_count(self):
        t = FakeTime()
        r = Retryer(2, FixedBackoff(1), sleep=t.sleep)
        for _ in range(3):
            f = Script(OSError(), "ok")
            self.assertEqual(r.call(f), "ok")
            self.assertEqual(f.calls, 2)

    def test_exits_are_not_retried(self):
        for error in (KeyboardInterrupt(), SystemExit(1)):
            t, f, hook = FakeTime(), Script(error, "ok"), make_recorder()
            with self.assertRaises(type(error)):
                Retryer(3, FixedBackoff(1), hooks=[hook], sleep=t.sleep).call(f)
            self.assertEqual((f.calls, t.sleeps), (1, []))
            self.assertEqual(hook.events, [("attempt", 1)])

    def test_many_attempts_do_not_hit_the_recursion_limit(self):
        t, f = FakeTime(), Script(*[OSError()] * 4999, "ok")
        self.assertEqual(Retryer(5000, FixedBackoff(0), sleep=t.sleep).call(f), "ok")

    def test_bad_max_attempts(self):
        for bad in (0, -1, 2.0, True, None, "3"):
            with self.assertRaises(ValueError):
                Retryer(bad, FixedBackoff(1))

    def test_sync_retryer_refuses_a_coroutine_function(self):
        async def f():
            return 1

        class AsyncCallable:
            async def __call__(self):
                return 1
        for func in (f, AsyncCallable()):
            with self.assertRaises(TypeError):
                Retryer(3, FixedBackoff(1)).call(func)


class TestBackoff(unittest.TestCase):
    def test_example_3_tables(self):
        def table(policy):
            return [policy.delay(n) for n in range(1, 6)]
        self.assertEqual(table(FixedBackoff(3)), [3] * 5)
        self.assertEqual(table(LinearBackoff(3)), [3, 6, 9, 12, 15])
        self.assertEqual(table(ExponentialBackoff(1, cap=10)), [1, 2, 4, 8, 10])

    def test_jitter_formula(self):
        for rand, factor in ((0.0, 0.5), (0.5, 1.0), (0.75, 1.25)):
            policy = ExponentialJitterBackoff(1, cap=10, rand=lambda r=rand: r)
            self.assertEqual([policy.delay(n) for n in range(1, 6)],
                             [d * factor for d in (1, 2, 4, 8, 10)])

    def test_jitter_range_with_a_seed(self):
        policy = ExponentialJitterBackoff(2, cap=16, rand=random.Random(7).random)
        values = [policy.delay(9) for _ in range(500)]
        self.assertTrue(all(8 <= v < 24 for v in values))
        self.assertTrue(max(values) > 16 > min(values))  # the wait can pass the cap

    def test_huge_attempt_number(self):
        self.assertEqual(ExponentialBackoff(1, cap=30).delay(5000), 30)
        self.assertEqual(ExponentialBackoff(0, cap=30).delay(5000), 0)

    def test_bad_values(self):
        for bad in (-1, float("nan"), float("inf"), "1", True, 10**400):
            for build in (FixedBackoff, LinearBackoff, ExponentialBackoff,
                          ExponentialJitterBackoff, lambda v: ExponentialBackoff(1, cap=v)):
                with self.assertRaises(ValueError):
                    build(bad)
        for policy in (FixedBackoff(1), LinearBackoff(1), ExponentialBackoff(1),
                       ExponentialJitterBackoff(1)):
            for bad in (0, -1):
                with self.assertRaises(ValueError):
                    policy.delay(bad)

    def test_new_policy_plugs_in(self):
        class Fibonacci:
            def delay(self, attempt):
                a, b = 1, 1
                for _ in range(attempt - 1):
                    a, b = b, a + b
                return a
        t, f = FakeTime(), Script(*[OSError()] * 5, "ok")
        self.assertEqual(Retryer(6, Fibonacci(), sleep=t.sleep).call(f), "ok")
        self.assertEqual(t.sleeps, [1, 1, 2, 3, 5])

    def test_custom_policy_with_a_bad_delay(self):
        class Broken:
            def delay(self, attempt):
                return -1
        t = FakeTime()
        with self.assertRaises(ValueError):
            Retryer(3, Broken(), sleep=t.sleep).call(Script(OSError(), "ok"))
        self.assertEqual(t.sleeps, [])


class TestFilterAndHooks(unittest.TestCase):
    def test_example_4_filter(self):
        t = FakeTime()
        r = Retryer(5, FixedBackoff(1), is_retryable=retry_on(ConnectionError, TimeoutError),
                    sleep=t.sleep)
        f = Script(ConnectionResetError(), ValueError("bad request"), "ok")
        with self.assertRaises(ValueError):
            r.call(f)
        self.assertEqual((f.calls, t.sleeps), (2, [1]))

    def test_filter_can_read_the_error(self):
        t = FakeTime()
        r = Retryer(5, FixedBackoff(1), is_retryable=lambda e: e.args[0] >= 500, sleep=t.sleep)
        f = Script(OSError(503), OSError(500), OSError(404), "ok")
        with self.assertRaises(OSError) as caught:
            r.call(f)
        self.assertEqual((caught.exception.args[0], f.calls), (404, 3))

    def test_retry_on_edges(self):
        self.assertFalse(retry_on()(ValueError()))
        for bad in (KeyboardInterrupt, BaseException, "ValueError", 3):
            with self.assertRaises(ValueError):
                retry_on(bad)

    def test_example_5_hook_events(self):
        t, hook, e1, e2 = FakeTime(), make_recorder(), OSError("a"), OSError("b")
        r = Retryer(2, FixedBackoff(4), hooks=[hook], sleep=t.sleep)
        self.assertEqual(r.call(Script(e1, "ok")), "ok")
        self.assertEqual(hook.events, [("attempt", 1), ("failure", 1, e1, 4),
                                       ("attempt", 2), ("success", 2, "ok")])
        hook.events.clear()
        with self.assertRaises(OSError):
            r.call(Script(e1, e2))
        self.assertEqual(hook.events, [("attempt", 1), ("failure", 1, e1, 4),
                                       ("attempt", 2), ("failure", 2, e2, None)])

    def test_broken_hook_changes_nothing(self):
        class Broken(Hook):
            def on_attempt(self, attempt):
                raise RuntimeError("metrics are down")
            on_success = on_failure = lambda self, *args: 1 / 0
        t, good, f = FakeTime(), make_recorder(), Script(OSError(), "ok")
        r = Retryer(2, FixedBackoff(1), hooks=[Broken(), good], sleep=t.sleep)
        with self.assertLogs(level="ERROR") as logs:
            self.assertEqual(r.call(f), "ok")
        self.assertEqual((f.calls, len(good.events), len(logs.records)), (2, 4, 4))

    def test_partial_hook(self):
        class OnlySuccess(Hook):
            seen = None

            def on_success(self, attempt, result):
                self.seen = (attempt, result)
        hook, t = OnlySuccess(), FakeTime()
        Retryer(2, FixedBackoff(1), hooks=[hook], sleep=t.sleep).call(Script(OSError(), 7))
        self.assertEqual(hook.seen, (2, 7))


class TestBreaker(unittest.TestCase):
    def setUp(self):
        self.t = FakeTime()

    def make(self, attempts, threshold, reset, **kw):
        breaker = CircuitBreaker(threshold, reset, clock=self.t.clock)
        return breaker, Retryer(attempts, FixedBackoff(1), breaker=breaker,
                                sleep=self.t.sleep, **kw)

    def fail(self, retryer, times):
        script = Script(*[OSError() for _ in range(times)])
        with self.assertRaises(OSError):
            retryer.call(script)
        self.assertEqual(script.calls, times)

    def test_example_6_open_refuse_and_recover(self):
        breaker, r = self.make(attempts=2, threshold=3, reset=10)
        self.fail(r, 2)
        self.assertEqual((breaker.state, self.t.now), ("closed", 1))
        self.fail(r, 1)  # the third failure in a row opens it, so no second attempt is made
        self.assertEqual((breaker.state, self.t.now), ("open", 1))
        blocked = Script("ok")
        self.t.advance(9)
        with self.assertRaises(CircuitOpenError):
            r.call(blocked)
        self.assertEqual(blocked.calls, 0)
        self.t.advance(1)  # exactly reset_timeout has passed
        self.assertEqual(r.call(blocked), "ok")
        self.assertEqual(breaker.state, "closed")
        self.fail(r, 2)  # the count started again from zero
        self.assertEqual(breaker.state, "closed")

    def test_success_resets_the_count(self):
        breaker, r = self.make(attempts=2, threshold=3, reset=10)
        for _ in range(5):
            self.assertEqual(r.call(Script(OSError(), "ok")), "ok")
        self.fail(r, 2)
        self.assertEqual(breaker.state, "closed")

    def test_failed_trial_restarts_the_timer(self):
        breaker, r = self.make(attempts=5, threshold=1, reset=10)
        self.fail(r, 1)
        self.t.advance(10)
        self.fail(r, 1)
        self.t.advance(9)
        with self.assertRaises(CircuitOpenError):
            r.call(Script("ok"))
        self.t.advance(1)
        self.assertEqual(r.call(Script("ok")), "ok")

    def test_errors_outside_the_filter_are_neutral(self):
        breaker, r = self.make(attempts=1, threshold=2, reset=10, is_retryable=retry_on(OSError))
        self.fail(r, 1)
        for _ in range(5):
            with self.assertRaises(ValueError):
                r.call(Script(ValueError()))
        self.assertEqual(breaker.state, "closed")
        self.fail(r, 1)
        self.assertEqual(breaker.state, "open")

    def test_trial_without_a_verdict_does_not_block_later_calls(self):
        for error in (ValueError(), KeyboardInterrupt()):
            breaker, r = self.make(attempts=1, threshold=1, reset=10,
                                   is_retryable=retry_on(OSError))
            self.fail(r, 1)
            self.t.advance(10)
            with self.assertRaises(type(error)):
                r.call(Script(error))
            self.assertEqual(breaker.state, "open")
            self.assertEqual(r.call(Script("ok")), "ok")
            self.assertEqual(breaker.state, "closed")

    def test_only_one_trial_at_a_time(self):
        breaker, r = self.make(attempts=1, threshold=1, reset=0)
        self.fail(r, 1)

        def trial():
            self.assertEqual(breaker.state, "half_open")
            with self.assertRaises(CircuitOpenError):
                r.call(Script("ok"))
            return "trial"
        self.assertEqual(r.call(trial), "trial")

    def test_only_one_trial_among_threads(self):
        breaker, r = self.make(attempts=1, threshold=1, reset=0)
        self.fail(r, 1)
        runs, refused, lock = [], [], threading.Lock()
        all_refused, start = threading.Event(), threading.Barrier(8)

        def trial():
            runs.append(1)
            all_refused.wait(5)

        def worker():
            start.wait(5)
            try:
                r.call(trial)
            except CircuitOpenError:
                with lock:
                    refused.append(1)
                    if len(refused) == 7:
                        all_refused.set()
        threads = [threading.Thread(target=worker) for _ in range(8)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.assertEqual((len(runs), len(refused), breaker.state), (1, 7, "closed"))

    def test_late_result_from_before_the_opening_is_ignored(self):
        breaker, r = self.make(attempts=1, threshold=1, reset=10)

        def slow_success():
            self.fail(r, 1)  # another call opens the breaker while this one still runs
            return "late"
        self.assertEqual(r.call(slow_success), "late")
        self.assertEqual(breaker.state, "open")
        self.t.advance(10)

        def slow_failure():
            self.fail(r, 1)
            self.t.advance(6)
            raise OSError("late")
        r.call(Script("ok"))
        with self.assertRaises(OSError):
            r.call(slow_failure)
        self.t.advance(4)  # ten seconds after the opening, the late failure moved nothing
        self.assertEqual(r.call(Script("ok")), "ok")

    def test_late_success_does_not_soften_the_next_trial(self):
        breaker, r = self.make(attempts=1, threshold=2, reset=10)

        def slow_success():
            self.fail(r, 1)
            self.fail(r, 1)
            return "late"
        self.assertEqual(r.call(slow_success), "late")
        self.t.advance(10)
        self.fail(r, 1)  # one failed trial is enough to open it for another full period
        self.assertEqual(breaker.state, "open")
        self.t.advance(9)
        with self.assertRaises(CircuitOpenError):
            r.call(Script("ok"))

    def test_opened_by_another_call_during_the_wait(self):
        t = self.t
        breaker = CircuitBreaker(2, 100, clock=t.clock)
        other = Retryer(1, FixedBackoff(0), breaker=breaker, sleep=t.sleep)
        mine = OSError("mine")

        def sleep(seconds):
            t.sleep(seconds)
            with self.assertRaises(ConnectionError):
                other.call(Script(ConnectionError("theirs")))
        f = Script(mine, "ok")
        with self.assertRaises(OSError) as caught:
            Retryer(3, FixedBackoff(1), breaker=breaker, sleep=sleep).call(f)
        self.assertIs(caught.exception, mine)
        self.assertEqual(f.calls, 1)

    def test_falsy_error_is_still_the_one_raised(self):
        class EmptyError(Exception):
            def __len__(self):
                return 0
        breaker = CircuitBreaker(2, 100, clock=self.t.clock)
        other = Retryer(1, FixedBackoff(0), breaker=breaker, sleep=self.t.sleep)
        mine = EmptyError()
        self.assertFalse(mine)
        with self.assertRaises(EmptyError) as caught:
            Retryer(3, FixedBackoff(1), breaker=breaker,
                    sleep=lambda seconds: self.fail(other, 1)).call(Script(mine, "ok"))
        self.assertIs(caught.exception, mine)

    def test_bad_settings(self):
        for args in ((0, 1), (-1, 1), (1.5, 1), (True, 1), (1, -1), (1, float("nan"))):
            with self.assertRaises(ValueError):
                CircuitBreaker(*args)


class TestIdempotencyKey(unittest.TestCase):
    def test_same_key_on_every_attempt_and_a_new_key_per_call(self):
        t, seen, charged = FakeTime(), [], {}

        def charge(amount, *, idempotency_key):
            seen.append(idempotency_key)
            charged.setdefault(idempotency_key, amount)  # the server removes duplicates
            if len(seen) % 3:
                raise TimeoutError("the reply was lost after the charge")
            return charged[idempotency_key]
        r = Retryer(3, FixedBackoff(1), sleep=t.sleep)
        self.assertEqual(r.call_with_key(charge, 50), 50)
        self.assertEqual(r.call_with_key(charge, 70), 70)
        self.assertEqual((len(seen), len(set(seen))), (6, 2))
        self.assertEqual(sorted(charged.values()), [50, 70])

    def test_caller_key_wins(self):
        r = Retryer(1, FixedBackoff(1))
        self.assertEqual(r.call_with_key(lambda **kw: kw, idempotency_key="order-7"),
                         {"idempotency_key": "order-7"})

    def test_function_without_the_parameter_is_refused_before_it_runs(self):
        t, ran = FakeTime(), []
        with self.assertRaises(TypeError):
            Retryer(3, FixedBackoff(1), sleep=t.sleep).call_with_key(lambda: ran.append(1))
        self.assertEqual((ran, t.sleeps), ([], []))

    def test_function_with_no_readable_signature_is_refused(self):
        with self.assertRaises(TypeError):
            Retryer(1, FixedBackoff(1)).call_with_key(dict)


class TestAsync(unittest.TestCase):
    def test_success_after_failures(self):
        t, f, hook = FakeTime(), Script(OSError(), OSError(), "ok"), make_recorder()
        r = AsyncRetryer(3, LinearBackoff(1), hooks=[hook], sleep=t.async_sleep)
        self.assertEqual(asyncio.run(r.call(async_script(f))), "ok")
        self.assertEqual((f.calls, t.sleeps, len(hook.events)), (3, [1, 2], 6))

    def test_last_error_filter_and_breaker(self):
        t, last = FakeTime(), OSError("last")
        breaker = CircuitBreaker(2, 10, clock=t.clock)
        r = AsyncRetryer(5, FixedBackoff(1), breaker=breaker, is_retryable=retry_on(OSError),
                         sleep=t.async_sleep)
        with self.assertRaises(ValueError):
            asyncio.run(r.call(async_script(Script(ValueError()))))
        f = Script(OSError(), last, "ok")
        with self.assertRaises(OSError) as caught:
            asyncio.run(r.call(async_script(f)))
        self.assertIs(caught.exception, last)
        with self.assertRaises(CircuitOpenError):
            asyncio.run(r.call(async_script(Script("ok"))))

    def test_cancellation_is_not_retried(self):
        t, f = FakeTime(), Script(asyncio.CancelledError(), "ok")
        r = AsyncRetryer(3, FixedBackoff(1), sleep=t.async_sleep)
        with self.assertRaises(asyncio.CancelledError):
            asyncio.run(r.call(async_script(f)))
        self.assertEqual((f.calls, t.sleeps), (1, []))

    def test_other_tasks_run_during_the_wait(self):
        order = []

        async def main():
            async def flaky():
                order.append("try")
                if order.count("try") == 1:
                    raise OSError

            async def other():
                order.append("other")
            await asyncio.gather(AsyncRetryer(2, FixedBackoff(0.01)).call(flaky), other())
        asyncio.run(main())
        self.assertEqual(order, ["try", "other", "try"])


class TestRandomAgainstHistoryModel(unittest.TestCase):
    """The model keeps the full list of past attempts and works everything out from it."""

    def expected_call(self, outcomes, history, now, attempts, step, threshold, reset):
        """Return (what the caller sees, attempts made, sleeps) and append to history."""
        def streak():
            failures = []
            for when, kind in reversed(history):
                if kind == "ok":
                    break
                if kind == "retry":
                    failures.append(when)
            return failures
        sleeps = []
        for i in range(attempts):
            past = streak()
            if len(past) >= threshold and (i > 0 or now < past[0] + reset):
                return ("refused" if i == 0 else "retry"), i, sleeps
            history.append((now, outcomes[i]))
            if outcomes[i] != "retry":
                return outcomes[i], i + 1, sleeps
            if i + 1 < attempts and len(streak()) < threshold:
                sleeps.append(step * (i + 1))
                now += sleeps[-1]
        return "retry", attempts, sleeps

    def test_random_sequences(self):
        rng = random.Random(13)
        seen = set()
        for _ in range(1500):
            t, history = FakeTime(), []
            attempts, step = rng.randint(1, 4), rng.randint(0, 3)
            threshold, reset = rng.randint(1, 6), rng.randint(0, 8)
            breaker = CircuitBreaker(threshold, reset, clock=t.clock)
            r = Retryer(attempts, LinearBackoff(step), breaker=breaker,
                        is_retryable=retry_on(OSError), sleep=t.sleep)
            weights = rng.choice([(5, 4, 1), (1, 8, 1), (3, 3, 3)])
            for _ in range(12):
                t.advance(rng.randint(0, 5))
                kinds = rng.choices(["ok", "retry", "fatal"], weights, k=attempts)
                want = self.expected_call(kinds, history, t.now, attempts, step, threshold, reset)
                t.sleeps = []
                f = Script(*[{"ok": "ok", "retry": OSError(), "fatal": ValueError()}[k]
                             for k in kinds])
                try:
                    got = r.call(f)
                except OSError:
                    got = "retry"
                except ValueError:
                    got = "fatal"
                except CircuitOpenError:
                    got = "refused"
                self.assertEqual((got, f.calls, t.sleeps), want)
                seen.add(got)
        self.assertEqual(seen, {"ok", "retry", "fatal", "refused"})


if __name__ == "__main__":
    unittest.main()
