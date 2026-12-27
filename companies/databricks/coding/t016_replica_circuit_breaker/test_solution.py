import random
import threading
import unittest

from solution import (
    BLOCKED_MESSAGE,
    CLOSED,
    HALF_OPEN,
    NO_VALUE,
    OPEN,
    AllServersUnavailableError,
    BreakerMetrics,
    CircuitBreaker,
    CircuitOpenError,
    CountingMetrics,
    FallbackError,
    ReplicaRouter,
    SlidingWindowCircuitBreaker,
    call_with_fallback,
)

WAIT = 5  # Seconds before a stuck thread fails the test.


class FakeClock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


class ServiceError(Exception):
    pass


class BadRequest(Exception):
    pass


def fail():
    raise ServiceError("Service down")


def bad_request():
    raise BadRequest("bad input")


def ok():
    return "ok"


def attempt(breaker, operation):
    """Return "ok", "fail", "ignored" or "blocked" for one call."""
    try:
        breaker.call(operation)
        return "ok"
    except CircuitOpenError:
        return "blocked"
    except ServiceError:
        return "fail"
    except BadRequest:
        return "ignored"


class Background:
    """Starts a call in a thread and holds its operation until released."""

    def __init__(self, breaker, operation):
        self.outcome = None
        self._started = threading.Event()
        self._release = threading.Event()

        def held():
            self._started.set()
            self._release.wait(WAIT)
            return operation()

        def run():
            self.outcome = attempt(breaker, held)

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        if not self._started.wait(WAIT):
            raise AssertionError("the operation never started")

    def finish(self):
        self._release.set()
        self._thread.join(WAIT)
        return self.outcome


class SourceExamples(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_example_1_blocks_fourth_call(self):
        breaker = CircuitBreaker(3, 5, self.clock)
        for _ in range(3):
            with self.assertRaisesRegex(ServiceError, "Service down"):
                breaker.call(fail)
        ran = []
        with self.assertRaises(CircuitOpenError) as caught:
            breaker.call(lambda: ran.append(1))
        self.assertEqual(str(caught.exception), "Circuit is OPEN. Request blocked.")
        self.assertEqual(BLOCKED_MESSAGE, "Circuit is OPEN. Request blocked.")
        self.assertEqual(ran, [])

    def test_example_2_recovers(self):
        breaker = CircuitBreaker(2, 2, self.clock)
        attempt(breaker, fail)
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), OPEN)
        self.clock.now = 2.1
        self.assertEqual(breaker.call(lambda: 42), 42)
        self.assertEqual(breaker.get_state(), CLOSED)

    def test_example_3_failed_recovery(self):
        breaker = CircuitBreaker(1, 1, self.clock)
        attempt(breaker, fail)
        self.clock.now = 1.1
        self.assertEqual(attempt(breaker, fail), "fail")
        self.assertEqual(breaker.get_state(), "OPEN")

    def test_success_keeps_closed(self):
        breaker = CircuitBreaker(3, 5, self.clock)
        self.assertEqual(breaker.call(lambda: "success"), "success")
        self.assertEqual(breaker.get_state(), "CLOSED")

    def test_success_resets_count(self):
        breaker = CircuitBreaker(3, 5, self.clock)
        for operation in (fail, fail, ok, fail, fail):
            attempt(breaker, operation)
        self.assertEqual(breaker.get_state(), CLOSED)
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), OPEN)

    def test_ten_threads(self):
        breaker = CircuitBreaker(5, 1, self.clock)
        outcomes = []

        def work(number):
            outcomes.append(attempt(breaker, fail if number % 3 == 0 else ok))

        threads = [threading.Thread(target=work, args=(i,)) for i in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(WAIT)
        self.assertEqual(sorted(outcomes), ["fail"] * 4 + ["ok"] * 6)
        self.assertEqual(breaker.get_state(), CLOSED)


class BreakerRules(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_exact_timeout_boundary(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        attempt(breaker, fail)
        self.clock.now = 9
        self.assertEqual(attempt(breaker, ok), "blocked")
        self.clock.now = 10
        self.assertEqual(attempt(breaker, ok), "ok")

    def test_failed_trial_restarts_the_wait(self):
        breaker = CircuitBreaker(3, 10, self.clock)
        for _ in range(3):
            attempt(breaker, fail)
        self.clock.now = 15
        self.assertEqual(attempt(breaker, fail), "fail")
        self.assertEqual(breaker.get_state(), OPEN)
        self.clock.now = 24
        self.assertEqual(attempt(breaker, ok), "blocked")
        self.clock.now = 25
        self.assertEqual(attempt(breaker, ok), "ok")

    def test_wait_starts_when_the_failure_is_recorded(self):
        breaker = CircuitBreaker(1, 10, self.clock)

        def slow_failure():
            self.clock.now += 7
            fail()

        attempt(breaker, slow_failure)
        self.clock.now = 16
        self.assertEqual(attempt(breaker, ok), "blocked")
        self.clock.now = 17
        self.assertEqual(attempt(breaker, ok), "ok")

    def test_blocked_calls_do_not_extend_the_wait(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        attempt(breaker, fail)
        for second in range(10):
            self.clock.now = second
            self.assertEqual(attempt(breaker, ok), "blocked")
        self.clock.now = 10
        self.assertEqual(attempt(breaker, ok), "ok")

    def test_count_is_fresh_after_recovery(self):
        breaker = CircuitBreaker(2, 10, self.clock)
        attempt(breaker, fail)
        attempt(breaker, fail)
        self.clock.now = 10
        attempt(breaker, ok)
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), CLOSED)

    def test_state_reports_open_until_a_trial_starts(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        attempt(breaker, fail)
        self.clock.now = 1000
        self.assertEqual(breaker.get_state(), OPEN)
        self.assertEqual(breaker.call(breaker.get_state), HALF_OPEN)

    def test_same_error_object_reaches_caller(self):
        error = ServiceError("x")

        def operation():
            raise error

        with self.assertRaises(ServiceError) as caught:
            CircuitBreaker(1, 1, self.clock).call(operation)
        self.assertIs(caught.exception, error)

    def test_none_is_a_normal_result(self):
        self.assertIsNone(CircuitBreaker(1, 1, self.clock).call(lambda: None))

    def test_settings(self):
        for threshold in (0, -1, 101, 1.5, True, "3"):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                CircuitBreaker(threshold, 1)
        for timeout in (0, -1, 0.0009, 3600.1, float("nan"), float("inf")):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                CircuitBreaker(1, timeout)
        CircuitBreaker(1, 0.001)
        CircuitBreaker(100, 3600)

    def test_works_with_the_real_clock(self):
        breaker = CircuitBreaker(1, 3600)
        attempt(breaker, fail)
        self.assertEqual(attempt(breaker, ok), "blocked")


class ErrorFilter(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.breaker = CircuitBreaker(
            2, 10, self.clock, lambda e: not isinstance(e, BadRequest)
        )

    def test_uncounted_error_changes_nothing(self):
        for _ in range(5):
            self.assertEqual(attempt(self.breaker, bad_request), "ignored")
        self.assertEqual(self.breaker.get_state(), CLOSED)
        # It does not reset the run of failures either.
        for operation in (fail, bad_request, fail):
            attempt(self.breaker, operation)
        self.assertEqual(self.breaker.get_state(), OPEN)

    def test_uncounted_trial_leaves_room_for_the_next_trial(self):
        attempt(self.breaker, fail)
        attempt(self.breaker, fail)
        self.clock.now = 10
        self.assertEqual(attempt(self.breaker, bad_request), "ignored")
        self.assertEqual(self.breaker.get_state(), HALF_OPEN)
        self.assertEqual(attempt(self.breaker, ok), "ok")
        self.assertEqual(self.breaker.get_state(), CLOSED)

    def test_interrupted_trial_leaves_room_for_the_next_trial(self):
        attempt(self.breaker, fail)
        attempt(self.breaker, fail)
        self.clock.now = 10

        def interrupted():
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.breaker.call(interrupted)
        self.assertEqual(attempt(self.breaker, ok), "ok")


class Concurrency(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_only_one_trial_at_a_time(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        attempt(breaker, fail)
        self.clock.now = 10
        trial = Background(breaker, ok)
        self.assertEqual(breaker.get_state(), HALF_OPEN)
        self.clock.now = 100
        for _ in range(5):
            self.assertEqual(attempt(breaker, ok), "blocked")
        self.assertEqual(trial.finish(), "ok")
        self.assertEqual(attempt(breaker, ok), "ok")

    def test_race_for_the_trial_has_one_winner(self):
        for _ in range(20):
            clock = FakeClock()
            breaker = CircuitBreaker(1, 10, clock)
            attempt(breaker, fail)
            clock.now = 10
            barrier = threading.Barrier(8)
            others_done = threading.Semaphore(0)
            outcomes = []

            def operation():
                for _ in range(7):
                    others_done.acquire(timeout=WAIT)

            def work():
                barrier.wait(WAIT)
                outcome = attempt(breaker, operation)
                outcomes.append(outcome)
                others_done.release()

            threads = [threading.Thread(target=work, daemon=True) for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(WAIT)
            self.assertEqual(sorted(outcomes), ["blocked"] * 7 + ["ok"])

    def test_closed_calls_overlap(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        slow = Background(breaker, ok)
        done = []
        other = threading.Thread(
            target=lambda: done.append(attempt(breaker, ok)), daemon=True
        )
        other.start()
        other.join(1)
        self.assertEqual(done, ["ok"])
        self.assertEqual(slow.finish(), "ok")

    def test_late_failure_does_not_extend_the_wait(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        late = Background(breaker, fail)
        attempt(breaker, fail)
        self.clock.now = 9
        self.assertEqual(late.finish(), "fail")
        self.clock.now = 10
        self.assertEqual(attempt(breaker, ok), "ok")

    def test_late_success_does_not_close_during_a_trial(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        late = Background(breaker, ok)
        attempt(breaker, fail)
        self.clock.now = 10
        trial = Background(breaker, fail)
        self.assertEqual(late.finish(), "ok")
        self.assertEqual(breaker.get_state(), HALF_OPEN)
        self.assertEqual(attempt(breaker, ok), "blocked")
        trial.finish()
        self.assertEqual(breaker.get_state(), OPEN)

    def test_late_failure_does_not_count_after_recovery(self):
        breaker = CircuitBreaker(1, 10, self.clock)
        late = Background(breaker, fail)
        attempt(breaker, fail)
        self.clock.now = 10
        attempt(breaker, ok)
        self.assertEqual(late.finish(), "fail")
        self.assertEqual(breaker.get_state(), CLOSED)


class SlidingWindow(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_five_of_ten(self):
        breaker = SlidingWindowCircuitBreaker(10, 5, 5, self.clock)
        for operation in [ok, fail] * 4 + [ok]:
            attempt(breaker, operation)
        self.assertEqual(breaker.get_state(), CLOSED)
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), OPEN)

    def test_window_must_be_full(self):
        breaker = SlidingWindowCircuitBreaker(4, 2, 5, self.clock)
        for _ in range(3):
            attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), CLOSED)
        # A success fills the window but never opens the circuit itself.
        attempt(breaker, ok)
        self.assertEqual(breaker.get_state(), CLOSED)
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), OPEN)

    def test_old_results_leave(self):
        breaker = SlidingWindowCircuitBreaker(3, 2, 5, self.clock)
        for operation in (fail, ok, ok, fail, ok, ok, fail):
            attempt(breaker, operation)
        self.assertEqual(breaker.get_state(), CLOSED)

    def test_trial_failure_reopens_and_success_clears(self):
        breaker = SlidingWindowCircuitBreaker(3, 2, 5, self.clock)
        for operation in (ok, fail, fail):
            attempt(breaker, operation)
        self.clock.now = 5
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), OPEN)
        self.clock.now = 10
        attempt(breaker, ok)
        attempt(breaker, fail)
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), CLOSED)
        attempt(breaker, fail)
        self.assertEqual(breaker.get_state(), OPEN)

    def test_settings(self):
        for window, threshold in ((0, 1), (-1, 1), (3, 4), (3, 0), (2.5, 1), (200, 101)):
            with self.subTest(window=window), self.assertRaises(ValueError):
                SlidingWindowCircuitBreaker(window, threshold, 1)


class Router(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.router = ReplicaRouter(recovery_timeout=10, clock=self.clock)
        self.down = set()
        self.tried = []

    def operation(self, server):
        self.tried.append(server)
        if server in self.down:
            raise ServiceError(server)
        return "from " + server

    def send(self):
        """Return (result, servers tried)."""
        self.tried = []
        try:
            result = self.router.execute(self.operation)
        except AllServersUnavailableError:
            result = "unavailable"
        return result, self.tried

    def states(self):
        names = ("primary", "secondary_1", "secondary_2")
        return [self.router.get_state(name) for name in names]

    def test_primary_success(self):
        self.assertEqual(self.send(), ("from primary", ["primary"]))

    def test_failover_then_skip_then_recover(self):
        self.down = {"primary"}
        for _ in range(2):
            self.assertEqual(
                self.send(), ("from secondary_1", ["primary", "secondary_1"])
            )
        self.assertEqual(self.states(), [OPEN, CLOSED, CLOSED])
        self.assertEqual(self.send(), ("from secondary_1", ["secondary_1"]))
        self.down = set()
        self.clock.now = 9
        self.assertEqual(self.send(), ("from secondary_1", ["secondary_1"]))
        self.clock.now = 10
        self.assertEqual(self.send(), ("from primary", ["primary"]))
        self.assertEqual(self.states(), [CLOSED] * 3)

    def test_all_servers_fail(self):
        self.down = {"primary", "secondary_1", "secondary_2"}
        with self.assertRaises(AllServersUnavailableError) as caught:
            self.router.execute(self.operation)
        errors = caught.exception.errors
        self.assertEqual(list(errors), ["primary", "secondary_1", "secondary_2"])
        self.assertTrue(all(isinstance(e, ServiceError) for e in errors.values()))
        self.send()
        self.assertEqual(self.states(), [OPEN] * 3)
        self.assertEqual(self.send(), ("unavailable", []))

    def test_counters_are_independent(self):
        self.down = {"primary"}
        self.send()
        self.down = {"primary", "secondary_1"}
        self.send()
        self.assertEqual(self.states(), [OPEN, CLOSED, CLOSED])
        self.down = {"secondary_1"}
        self.assertEqual(self.send()[0], "from secondary_2")
        self.assertEqual(self.states(), [OPEN, OPEN, CLOSED])

    def test_success_resets_only_that_server(self):
        self.down = {"primary", "secondary_1"}
        self.send()
        self.down = set()
        self.send()  # Only the primary succeeds here.
        self.down = {"primary", "secondary_1"}
        self.send()
        self.assertEqual(self.states(), [CLOSED, OPEN, CLOSED])

    def test_none_is_a_success(self):
        self.assertIsNone(self.router.execute(lambda server: None))

    def test_uncounted_error_stops_the_search(self):
        router = ReplicaRouter(
            clock=self.clock, counts_as_failure=lambda e: isinstance(e, ServiceError)
        )
        tried = []

        def operation(server):
            tried.append(server)
            raise BadRequest

        for _ in range(3):
            with self.assertRaises(BadRequest):
                router.execute(operation)
        self.assertEqual(tried, ["primary"] * 3)
        self.assertEqual(router.get_state("primary"), CLOSED)

    def test_uncounted_circuit_open_error_from_the_operation(self):
        # The operation may use a breaker of its own. Its error is not a skip.
        router = ReplicaRouter(
            clock=self.clock, counts_as_failure=lambda e: isinstance(e, ServiceError)
        )
        tried = []

        def operation(server):
            tried.append(server)
            raise CircuitOpenError("inner breaker")

        with self.assertRaisesRegex(CircuitOpenError, "inner breaker"):
            router.execute(operation)
        self.assertEqual(tried, ["primary"])

    def test_counted_circuit_open_error_from_the_operation(self):
        def operation(server):
            if server == "primary":
                raise CircuitOpenError("inner breaker")
            return server

        for _ in range(2):
            self.assertEqual(self.router.execute(operation), "secondary_1")
        self.assertEqual(self.states(), [OPEN, CLOSED, CLOSED])

    def test_settings(self):
        with self.assertRaises(ValueError):
            ReplicaRouter([])
        with self.assertRaises(ValueError):
            ReplicaRouter(["a", "a"])
        with self.assertRaises(ValueError):
            ReplicaRouter(["a"], failure_threshold=0)
        with self.assertRaises(ValueError):
            self.router.get_state("nobody")


class Fallbacks(unittest.TestCase):
    def setUp(self):
        self.breaker = CircuitBreaker(1, 10, FakeClock())

    def test_no_fallback_needed(self):
        self.assertEqual(call_with_fallback(self.breaker, ok, [lambda e: "x"]), "ok")

    def test_chain_for_error_and_rejection(self):
        seen = []

        def cache(error):
            seen.append(type(error))
            return NO_VALUE

        def secondary(error):
            raise ServiceError

        chain = [cache, secondary, lambda e: "default", lambda e: "unused"]
        for _ in range(2):
            self.assertEqual(call_with_fallback(self.breaker, fail, chain), "default")
        self.assertEqual(seen, [ServiceError, CircuitOpenError])

    def test_none_is_a_value(self):
        self.assertIsNone(call_with_fallback(self.breaker, fail, [lambda e: None]))

    def test_nothing_left(self):
        with self.assertRaises(FallbackError) as caught:
            call_with_fallback(self.breaker, fail, [lambda e: NO_VALUE])
        self.assertIsInstance(caught.exception.__cause__, ServiceError)


class Metrics(unittest.TestCase):
    def test_summary(self):
        clock, metrics = FakeClock(), CountingMetrics()
        breaker = CircuitBreaker(1, 10, clock, metrics=metrics)
        self.assertEqual(metrics.summary()["success_rate"], 0.0)

        def slow():
            clock.now += 4

        breaker.call(slow)
        attempt(breaker, fail)
        attempt(breaker, ok)
        attempt(breaker, ok)
        clock.now = 14
        attempt(breaker, ok)
        attempt(breaker, ok)
        self.assertEqual(
            metrics.summary(),
            {
                "successes": 3,
                "failures": 1,
                "rejections": 2,
                "transitions": [(CLOSED, OPEN), (OPEN, HALF_OPEN), (HALF_OPEN, CLOSED)],
                "success_rate": 3 / 4,
                "failure_rate": 1 / 4,
                "rejection_rate": 2 / 6,
                "average_duration": 1.0,
            },
        )

    def test_uncounted_errors_still_reach_metrics(self):
        metrics = CountingMetrics()
        breaker = CircuitBreaker(
            1, 10, FakeClock(), counts_as_failure=lambda e: False, metrics=metrics
        )
        attempt(breaker, bad_request)
        self.assertEqual(metrics.summary()["failures"], 1)
        self.assertEqual(metrics.summary()["transitions"], [])

    def test_falsy_metrics_object_is_used(self):
        class EventList(list, BreakerMetrics):
            def record_success(self, duration):
                self.append("success")

        events = EventList()  # An empty list is falsy.
        CircuitBreaker(1, 10, FakeClock(), metrics=events).call(ok)
        self.assertEqual(events, ["success"])

    def test_broken_metrics_do_not_break_calls(self):
        class Broken(BreakerMetrics):
            def record_success(self, duration):
                raise RuntimeError

            record_failure = record_rejection = record_success
            record_state_transition = record_success

        clock = FakeClock()
        breaker = CircuitBreaker(1, 10, clock, metrics=Broken())
        self.assertEqual(attempt(breaker, fail), "fail")
        self.assertEqual(attempt(breaker, ok), "blocked")
        clock.now = 10
        self.assertEqual(attempt(breaker, ok), "ok")
        self.assertEqual(breaker.get_state(), CLOSED)


def replay(log, timeout, should_open):
    """Brute force: rebuild the state from the whole log of admitted calls.

    The log holds (time, outcome) pairs. Returns (state, opened_at).
    """
    state, opened_at, results = CLOSED, None, []
    for when, outcome in log:
        if state == OPEN:
            assert when - opened_at >= timeout
            state = HALF_OPEN
        if outcome == "ignored":
            continue
        if state == HALF_OPEN:
            state, results = (CLOSED if outcome == "ok" else OPEN), []
        else:
            results.append(outcome)
            if should_open(results):
                state = OPEN
        if state == OPEN:
            opened_at = when
    return state, opened_at


def expected_admission(log, now, timeout, should_open):
    state, opened_at = replay(log, timeout, should_open)
    return state != OPEN or now - opened_at >= timeout


def consecutive_rule(threshold):
    return lambda r: len(r) >= threshold and set(r[-threshold:]) == {"fail"}


def window_rule(size, threshold):
    return lambda r: (
        len(r) >= size and r[-1] == "fail" and r[-size:].count("fail") >= threshold
    )


class Randomized(unittest.TestCase):
    OPERATIONS = {"ok": ok, "fail": fail, "ignored": bad_request}

    def check(self, rng, clock, breaker, timeout, rule):
        log = []
        for _ in range(60):
            clock.now += rng.choice((0, 0, 1, 1, 2, timeout))
            wanted = rng.choices(("ok", "fail", "ignored"), (4, 5, 1))[0]
            admitted = expected_admission(log, clock.now, timeout, rule)
            actual = attempt(breaker, self.OPERATIONS[wanted])
            self.assertEqual(actual, wanted if admitted else "blocked")
            if admitted:
                log.append((clock.now, wanted))
            self.assertEqual(breaker.get_state(), replay(log, timeout, rule)[0])

    def test_breakers_match_replay(self):
        rng = random.Random(16)
        counts = lambda e: not isinstance(e, BadRequest)
        for _ in range(150):
            timeout, threshold = rng.randint(1, 6), rng.randint(1, 4)
            clock = FakeClock()
            breaker = CircuitBreaker(threshold, timeout, clock, counts)
            self.check(rng, clock, breaker, timeout, consecutive_rule(threshold))
            size = rng.randint(threshold, 7)
            clock = FakeClock()
            breaker = SlidingWindowCircuitBreaker(
                size, threshold, timeout, clock, counts
            )
            self.check(rng, clock, breaker, timeout, window_rule(size, threshold))

    def test_router_matches_replay(self):
        rng = random.Random(61)
        names = ("primary", "secondary_1", "secondary_2")
        rule = consecutive_rule(2)
        for _ in range(100):
            timeout = rng.randint(1, 6)
            clock = FakeClock()
            router = ReplicaRouter(recovery_timeout=timeout, clock=clock)
            logs = {name: [] for name in names}
            for _ in range(50):
                clock.now += rng.choice((0, 1, 1, 2))
                down = {name for name in names if rng.random() < 0.6}
                expected_tried, expected = [], "unavailable"
                for name in names:
                    if not expected_admission(logs[name], clock.now, timeout, rule):
                        continue
                    expected_tried.append(name)
                    failed = name in down
                    logs[name].append((clock.now, "fail" if failed else "ok"))
                    if not failed:
                        expected = name
                        break
                tried = []

                def operation(server):
                    tried.append(server)
                    if server in down:
                        raise ServiceError
                    return server

                try:
                    actual = router.execute(operation)
                except AllServersUnavailableError:
                    actual = "unavailable"
                self.assertEqual((actual, tried), (expected, expected_tried))
                for name in names:
                    self.assertEqual(
                        router.get_state(name), replay(logs[name], timeout, rule)[0]
                    )


if __name__ == "__main__":
    unittest.main()
