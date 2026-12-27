import asyncio
import contextlib
import random
import sys
import threading
import time
import unittest

from solution import AsyncSingleFlight, BurstFrontDoor, CachingSingleFlight, SingleFlight

LIMIT = 3.0  # seconds before a stuck test gives up


def wait_until(condition):
    deadline = time.monotonic() + LIMIT
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError("the expected state was not reached")
        time.sleep(0.0005)


class Caller:
    """Runs fn in a thread and keeps its result or its error."""

    def __init__(self, fn):
        self.value = None
        self.error = None
        self._fn = fn
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        try:
            self.value = self._fn()
        except BaseException as error:
            self.error = error

    def finish(self):
        self._thread.join(LIMIT)
        if self._thread.is_alive():
            raise AssertionError("a caller is stuck")
        return self


class Upstream:
    """A function whose end is decided by the test."""

    def __init__(self, value=None, error=None):
        self.started = threading.Event()
        self.release = threading.Event()
        self.runs = 0
        self._value = value
        self._error = error

    def __call__(self):
        self.runs += 1
        self.started.set()
        if not self.release.wait(LIMIT):
            raise AssertionError("the upstream call was never released")
        if self._error is not None:
            raise self._error
        return self._value


def not_called():
    raise AssertionError("this function must not run")


class SingleFlightTest(unittest.TestCase):
    def setUp(self):
        self.flight = SingleFlight()

    def share(self, upstream, followers, key="k"):
        """Start one running call and the given number of callers that share it."""
        first = Caller(lambda: self.flight.do(key, upstream))
        self.assertTrue(upstream.started.wait(LIMIT))
        rest = [Caller(lambda: self.flight.do(key, not_called)) for _ in range(followers)]
        wait_until(lambda: self.flight.waiters(key) == followers)
        return first, rest

    def test_example_burst_shares_one_call(self):
        upstream = Upstream("Paris")
        first, rest = self.share(upstream, 4)
        upstream.release.set()
        self.assertEqual([c.finish().value for c in [first, *rest]], ["Paris"] * 5)
        self.assertEqual(upstream.runs, 1)
        self.assertEqual(self.flight.waiters("k"), 0)

    def test_later_call_runs_again(self):
        self.assertEqual(self.flight.do("k", lambda: 1), 1)
        self.assertEqual(self.flight.do("k", lambda: 2), 2)

    def test_none_is_a_normal_result(self):
        upstream = Upstream(None)
        first, rest = self.share(upstream, 2)
        upstream.release.set()
        for caller in [first, *rest]:
            self.assertIsNone(caller.finish().error)
            self.assertIsNone(caller.value)

    def test_different_keys_do_not_wait_for_each_other(self):
        slow = Upstream("slow")
        first, _ = self.share(slow, 0, key="a")
        fast = Caller(lambda: self.flight.do("b", lambda: "fast")).finish()
        self.assertEqual(fast.value, "fast")
        slow.release.set()
        self.assertEqual(first.finish().value, "slow")

    def test_error_reaches_everybody_and_is_not_kept(self):
        upstream = Upstream(error=ConnectionError("down"))
        first, rest = self.share(upstream, 3)
        upstream.release.set()
        for caller in [first, *rest]:
            self.assertIsInstance(caller.finish().error, ConnectionError)
        self.assertEqual(self.flight.do("k", lambda: "ok"), "ok")

    def test_stopped_first_caller_does_not_strand_the_others(self):
        upstream = Upstream(error=SystemExit(1))
        first, rest = self.share(upstream, 2)
        upstream.release.set()
        self.assertIsInstance(first.finish().error, SystemExit)
        for caller in rest:
            self.assertIsInstance(caller.finish().error, RuntimeError)
        self.assertEqual(self.flight.do("k", lambda: "ok"), "ok")

    def test_timeout_of_one_waiter_leaves_the_rest_alone(self):
        upstream = Upstream("late")
        first, rest = self.share(upstream, 1)
        for timeout in (0, 0.01):
            with self.assertRaises(TimeoutError):
                self.flight.do("k", not_called, timeout=timeout)
        self.assertEqual(self.flight.waiters("k"), 1)
        upstream.release.set()
        self.assertEqual([c.finish().value for c in [first, *rest]], ["late"] * 2)

    def test_timeout_does_not_limit_the_running_caller(self):
        def slow():
            time.sleep(0.02)
            return "own"

        self.assertEqual(self.flight.do("k", slow, timeout=0), "own")

    def test_bad_timeouts(self):
        for timeout in (-1, -0.001, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.flight.do("k", not_called, timeout=timeout)

    def test_unhashable_key(self):
        with self.assertRaises(TypeError):
            self.flight.do(["k"], not_called)

    def test_nested_same_key_is_refused_and_other_key_is_fine(self):
        def refused():
            return self.flight.do("k", lambda: self.flight.do("k", not_called))

        self.assertIsInstance(Caller(refused).finish().error, RuntimeError)
        self.assertEqual(self.flight.do("k", lambda: self.flight.do("j", lambda: 7)), 7)

    def test_forget_starts_a_new_call_and_the_old_one_does_not_remove_it(self):
        old, new = Upstream("old"), Upstream("new")
        old_first, old_rest = self.share(old, 1)
        self.flight.forget("k")
        self.assertEqual(self.flight.waiters("k"), 0)
        new_first, _ = self.share(new, 0)
        old.release.set()
        self.assertEqual([c.finish().value for c in [old_first, *old_rest]], ["old"] * 2)
        late = Caller(lambda: self.flight.do("k", not_called))
        wait_until(lambda: self.flight.waiters("k") == 1 or late.error)
        new.release.set()
        self.assertEqual([new_first.finish().value, late.finish().value], ["new"] * 2)
        self.flight.forget("missing")

    def test_a_caller_after_the_answer_never_gets_the_old_answer(self):
        # Whoever got an answer asks again at once and must reach a call that started later.
        started = 0
        lock = threading.Lock()

        def upstream():
            nonlocal started
            with lock:
                started += 1
                number = started
            time.sleep(0.0002)
            return number

        def loop():
            last = 0
            for _ in range(60):
                answer = self.flight.do("k", upstream)
                if answer <= last:
                    raise AssertionError("got an old answer")
                last = answer
            return "ok"

        for caller in [Caller(loop) for _ in range(6)]:
            self.assertEqual(caller.finish().value, "ok", caller.error)

    def test_random_schedules_match_a_simple_model(self):
        rng = random.Random(86)
        for _ in range(60):
            flight = SingleFlight()
            running = {}  # key -> (upstream, callers), as a one-event-at-a-time model
            forgotten = []
            number = 0
            for _ in range(25):
                key = rng.randrange(3)
                event = rng.choice(["arrive", "arrive", "arrive", "finish", "forget"])
                if event == "arrive" and key in running:
                    callers = running[key][1]
                    callers.append(Caller(lambda k=key: flight.do(k, not_called)))
                    wait_until(lambda: flight.waiters(key) == len(callers) - 1)
                elif event == "arrive":
                    number += 1
                    upstream = Upstream(number)
                    caller = Caller(lambda k=key, u=upstream: flight.do(k, u))
                    self.assertTrue(upstream.started.wait(LIMIT))
                    running[key] = (upstream, [caller])
                elif event == "finish" and key in running:
                    self.check_finish(*running.pop(key))
                elif event == "forget":
                    flight.forget(key)
                    if key in running:
                        forgotten.append(running.pop(key))
            for upstream, callers in [*forgotten, *running.values()]:
                self.check_finish(upstream, callers)

    def check_finish(self, upstream, callers):
        upstream.release.set()
        expected = upstream._value
        self.assertEqual([c.finish().value for c in callers], [expected] * len(callers))
        self.assertEqual(upstream.runs, 1)


@contextlib.contextmanager
def opened(*args, **kwargs):
    """A front door that is closed at the end, with a limit on how long closing may take."""
    door = BurstFrontDoor(*args, **kwargs)
    try:
        yield door
    finally:
        closed = Caller(door.close).finish()
    if closed.error is not None:
        raise closed.error


class BatchLog:
    """An upstream batch function that records every batch."""

    def __init__(self, answer=str.upper, hold=False):
        self.batches = []
        self.started = threading.Semaphore(0)
        self.release = threading.Event()
        if not hold:
            self.release.set()
        self._answer = answer

    def __call__(self, requests):
        self.batches.append(list(requests))
        self.started.release()
        if not self.release.wait(LIMIT):
            raise AssertionError("the upstream call was never released")
        return [self._answer(r) for r in requests]


class BurstFrontDoorTest(unittest.TestCase):
    def queue_up(self, door, requests):
        """Start callers one after another, so that the arrival order is known."""
        callers = []
        for request in requests:
            callers.append(Caller(lambda r=request: door.ask(r)))
            wait_until(lambda: door.waiters(request) == requests[: len(callers)].count(request))
        return callers

    def test_example_full_batch_and_the_rest(self):
        log = BatchLog()
        door = BurstFrontDoor(log, max_batch=3, max_wait=60)
        callers = self.queue_up(door, ["a", "b", "a"])
        self.assertEqual(log.batches, [])
        self.assertEqual(door.pending(), 2)
        callers.append(Caller(lambda: door.ask("c")))
        self.assertEqual([c.finish().value for c in callers], ["A", "B", "A", "C"])
        self.assertEqual(log.batches, [["a", "b", "c"]])
        last = self.queue_up(door, ["d"])
        Caller(door.close).finish()
        self.assertEqual(last[0].finish().value, "D")
        self.assertEqual(log.batches, [["a", "b", "c"], ["d"]])

    def test_lonely_request_leaves_after_max_wait(self):
        with opened(BatchLog(), max_batch=100, max_wait=0.05) as door:
            start = time.monotonic()
            self.assertEqual(door.ask("a", timeout=LIMIT), "A")
            self.assertGreaterEqual(time.monotonic() - start, 0.05)

    def test_joining_does_not_restart_the_wait(self):
        with opened(BatchLog(), max_batch=1000, max_wait=0.15) as door:
            first = Caller(lambda: door.ask("a"))
            deadline = time.monotonic() + LIMIT
            number = 0
            while first.value is None and time.monotonic() < deadline:
                number += 1
                Caller(lambda n=number: door.ask(f"x{n}"))
                time.sleep(0.02)
            self.assertEqual(first.value, "A")

    def test_zero_wait_and_batch_of_one(self):
        log = BatchLog()
        with opened(log, max_batch=1, max_wait=0) as door:
            self.assertEqual([door.ask("a"), door.ask("b"), door.ask("a")], ["A", "B", "A"])
        self.assertEqual(log.batches, [["a"], ["b"], ["a"]])

    def test_equal_request_joins_a_batch_that_is_already_running(self):
        log = BatchLog(hold=True)
        with opened(log, max_batch=1, max_wait=0) as door:
            first = Caller(lambda: door.ask("a"))
            self.assertTrue(log.started.acquire(timeout=LIMIT))
            second = Caller(lambda: door.ask("a"))
            wait_until(lambda: door.waiters("a") == 2)
            self.assertEqual(door.pending(), 0)
            log.release.set()
            self.assertEqual([first.finish().value, second.finish().value], ["A", "A"])
        self.assertEqual(log.batches, [["a"]])

    def test_parallel_batches(self):
        for parallel in (1, 2):
            log = BatchLog(hold=True)
            with opened(log, max_batch=1, max_wait=0, max_parallel=parallel) as door:
                callers = [Caller(lambda r=r: door.ask(r)) for r in "abc"]
                wait_until(lambda: door.pending() == 3 - parallel)
                time.sleep(0.02)
                self.assertEqual(len(log.batches), parallel)
                log.release.set()
                self.assertEqual([c.finish().value for c in callers], ["A", "B", "C"])

    def test_upstream_error_reaches_the_whole_batch_and_the_door_survives(self):
        for error in (ConnectionError("down"), SystemExit(1)):
            broken = [True]

            def upstream(requests):
                if broken.pop() if broken else False:
                    raise error
                return requests

            with opened(upstream, max_batch=2, max_wait=60) as door:
                wanted = ConnectionError if isinstance(error, Exception) else RuntimeError
                for caller in [Caller(lambda r=r: door.ask(r)) for r in "ab"]:
                    self.assertIsInstance(caller.finish().error, wanted)
                again = [Caller(lambda r=r: door.ask(r)) for r in "ab"]
                self.assertEqual([c.finish().value for c in again], ["a", "b"])

    def test_one_bad_answer_fails_only_its_request(self):
        def answer(request):
            return ValueError("too long") if request == "b" else request * 2

        with opened(BatchLog(answer), max_batch=3, max_wait=60) as door:
            a, b, c = [Caller(lambda r=r: door.ask(r)) for r in "abc"]
            self.assertEqual([a.finish().value, c.finish().value], ["aa", "cc"])
            self.assertIsInstance(b.finish().error, ValueError)

    def test_malformed_upstream_result(self):
        cases = [([], ValueError), ([1, 2, 3], ValueError), ("xy", TypeError), (None, TypeError)]
        for result, wanted in cases:
            with opened(lambda requests: result, max_batch=2, max_wait=60) as door:
                for caller in [Caller(lambda r=r: door.ask(r)) for r in "ab"]:
                    self.assertIsInstance(caller.finish().error, wanted)

    def test_abandoned_request_is_not_sent(self):
        log = BatchLog()
        door = BurstFrontDoor(log, max_batch=10, max_wait=60)
        kept = self.queue_up(door, ["a", "b"])
        for request in ("a", "gone"):
            with self.assertRaises(TimeoutError):
                door.ask(request, timeout=0.01)
        self.assertEqual(door.pending(), 2)
        self.assertEqual((door.waiters("a"), door.waiters("gone")), (1, 0))
        Caller(door.close).finish()
        self.assertEqual([c.finish().value for c in kept], ["A", "B"])
        self.assertEqual(log.batches, [["a", "b"]])

    def test_timeout_after_sending_keeps_the_slot(self):
        log = BatchLog(hold=True)
        with opened(log, max_batch=1, max_wait=0) as door:
            first = Caller(lambda: door.ask("a", timeout=0.3))
            self.assertTrue(log.started.acquire(timeout=LIMIT))
            self.assertIsInstance(first.finish().error, TimeoutError)
            second = Caller(lambda: door.ask("a"))
            wait_until(lambda: door.waiters("a") == 1)
            log.release.set()
            self.assertEqual(second.finish().value, "A")
        self.assertEqual(log.batches, [["a"]])

    def test_key_of_decides_what_is_equal(self):
        log = BatchLog(lambda r: r["prompt"])
        door = BurstFrontDoor(log, 10, 60, key_of=lambda r: (r["tenant"], r["prompt"]))
        requests = [
            {"tenant": 1, "prompt": "hi", "trace": "x"},
            {"tenant": 1, "prompt": "hi", "trace": "y"},
            {"tenant": 2, "prompt": "hi", "trace": "z"},
        ]
        callers = [Caller(lambda r=r: door.ask(r)) for r in requests]
        wait_until(lambda: door.waiters(requests[0]) == 2 and door.waiters(requests[2]) == 1)
        self.assertEqual(door.pending(), 2)
        Caller(door.close).finish()
        self.assertEqual([c.finish().value for c in callers], ["hi"] * 3)
        self.assertEqual([len(b) for b in log.batches], [2])

    def test_close_flushes_in_batches_and_refuses_new_requests(self):
        log = BatchLog(hold=True)
        door = BurstFrontDoor(log, max_batch=2, max_wait=60)
        callers = self.queue_up(door, ["a", "b"])
        self.assertTrue(log.started.acquire(timeout=LIMIT))
        callers += self.queue_up(door, ["c", "d", "e"])
        closer = Caller(door.close)
        log.release.set()
        closer.finish()
        self.assertEqual([c.finish().value for c in callers], list("ABCDE"))
        self.assertEqual(log.batches, [["a", "b"], ["c", "d"], ["e"]])
        Caller(door.close).finish()
        with self.assertRaises(RuntimeError):
            door.ask("f")

    def test_with_statement_closes_the_door(self):
        def use():
            with BurstFrontDoor(BatchLog(), max_batch=1, max_wait=0) as door:
                answer = door.ask("a")
            return door, answer

        door, answer = Caller(use).finish().value
        self.assertEqual(answer, "A")
        with self.assertRaises(RuntimeError):
            door.ask("b")

    def test_bad_arguments(self):
        good = {"max_batch": 2, "max_wait": 0.1, "max_parallel": 1}
        bad = [("max_batch", v) for v in (0, -1, 1.5, True)]
        bad += [("max_parallel", v) for v in (0, -1)]
        bad += [("max_wait", v) for v in (-0.1, float("nan"), float("inf"))]
        for name, value in bad:
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                BurstFrontDoor(list, **{**good, name: value})
        with opened(list, **good) as door:
            with self.assertRaises(ValueError):
                door.ask("a", timeout=-1)
            with self.assertRaises(TypeError):
                door.ask(["unhashable"])
            self.assertEqual(door.pending(), 0)

    def test_random_bursts_match_one_call_per_request(self):
        rng = random.Random(1986)

        def direct(request):  # the brute force: one upstream call per question
            return ValueError(request) if request % 7 == 3 else request * request + 1

        for _ in range(15):
            max_batch, parallel = rng.randint(1, 5), rng.randint(1, 3)
            lock = threading.Lock()
            active, sizes, problems = set(), [], []

            def upstream(requests):
                with lock:
                    sizes.append(len(requests))
                    if len(set(requests)) != len(requests) or active & set(requests):
                        problems.append(list(requests))
                    active.update(requests)
                time.sleep(0.0005)
                with lock:
                    active.difference_update(requests)
                return [direct(r) for r in requests]

            def client(questions):
                wrong = []
                for question in questions:
                    try:
                        answer = door.ask(question)
                    except ValueError as error:
                        answer = error
                    if repr(answer) != repr(direct(question)):
                        wrong.append((question, answer))
                return wrong

            with opened(upstream, max_batch, 0.001, parallel) as door:
                plans = [[rng.randrange(12) for _ in range(10)] for _ in range(12)]
                clients = [Caller(lambda p=p: client(p)) for p in plans]
                self.assertEqual([c.finish().value for c in clients], [[]] * 12)
            self.assertEqual(problems, [])
            self.assertLessEqual(max(sizes), max_batch)
            self.assertLessEqual(sum(sizes), 120)


class CachingSingleFlightTest(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.flight = CachingSingleFlight(ttl=10, clock=lambda: self.now)

    def test_kept_until_exactly_ttl(self):
        self.assertEqual(self.flight.do("k", lambda: 1), 1)
        self.now += 9.5
        self.assertEqual(self.flight.do("k", not_called), 1)
        self.now += 0.5
        self.assertEqual(self.flight.do("k", lambda: 2), 2)

    def test_age_counts_from_the_end_of_the_call(self):
        def slow():
            self.now += 50
            return "slow"

        self.flight.do("k", slow)
        self.now += 9
        self.assertEqual(self.flight.do("k", not_called), "slow")

    def test_none_is_kept_and_errors_are_not(self):
        with self.assertRaises(AssertionError):
            self.flight.do("k", not_called)
        self.assertEqual(self.flight.size(), 0)
        self.assertIsNone(self.flight.do("k", lambda: None))
        self.assertIsNone(self.flight.do("k", not_called))

    def test_expired_results_are_dropped(self):
        for key in range(5):
            self.flight.do(key, lambda: key)
            self.now += 3
        self.assertEqual(self.flight.size(), 3)
        self.now += 100
        self.assertEqual(self.flight.size(), 0)

    def test_a_burst_runs_once(self):
        upstream = Upstream("x")
        callers = [Caller(lambda: self.flight.do("k", upstream)) for _ in range(20)]
        self.assertTrue(upstream.started.wait(LIMIT))
        upstream.release.set()
        self.assertEqual([c.finish().value for c in callers], ["x"] * 20)
        self.assertEqual(upstream.runs, 1)

    def test_quick_calls_still_run_once_per_key(self):
        # A caller may miss the kept result just before another caller stores it.
        runs = []
        barrier = threading.Barrier(8)

        def client():
            for key in range(300):
                barrier.wait(LIMIT)
                self.flight.do(key, lambda: runs.append(key))
            return "ok"

        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for caller in [Caller(client) for _ in range(8)]:
                self.assertEqual(caller.finish().value, "ok", caller.error)
        finally:
            sys.setswitchinterval(old)
        self.assertEqual(sorted(runs), list(range(300)))

    def test_bad_ttl(self):
        for ttl in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                CachingSingleFlight(ttl)


class AsyncSingleFlightTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.flight = AsyncSingleFlight()
        self.runs = 0
        self.stopped = 0
        self.gate = asyncio.Event()

    async def upstream(self):
        self.runs += 1
        number = self.runs
        try:
            await self.gate.wait()
        except asyncio.CancelledError:
            self.stopped += 1
            raise
        return number

    async def start(self, count):
        tasks = [asyncio.create_task(self.flight.do("k", self.upstream)) for _ in range(count)]
        for _ in range(5):
            await asyncio.sleep(0)
        return tasks

    async def test_burst_shares_and_later_call_runs_again(self):
        tasks = await self.start(5)
        self.gate.set()
        self.assertEqual(await asyncio.gather(*tasks), [1] * 5)
        self.assertEqual(await self.flight.do("k", self.upstream), 2)

    async def test_error_is_shared_and_not_kept(self):
        async def broken():
            await self.gate.wait()
            raise ConnectionError("down")

        tasks = [asyncio.create_task(self.flight.do("k", broken)) for _ in range(3)]
        await asyncio.sleep(0)
        self.gate.set()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        self.assertEqual([type(r) for r in results], [ConnectionError] * 3)
        self.assertEqual(await self.flight.do("k", self.upstream), 1)

    async def test_cancelling_the_first_caller_does_not_hurt_the_others(self):
        tasks = await self.start(3)
        tasks[0].cancel()
        await asyncio.sleep(0)
        self.gate.set()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        self.assertIsInstance(results[0], asyncio.CancelledError)
        self.assertEqual(results[1:], [1, 1])
        self.assertEqual((self.runs, self.stopped), (1, 0))

    async def test_when_everybody_leaves_the_call_is_cancelled(self):
        tasks = await self.start(2)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        fresh = await self.start(1)
        self.assertEqual((self.runs, self.stopped), (2, 1))
        self.gate.set()
        self.assertEqual(await fresh[0], 2)

    async def test_nested_same_key(self):
        async def nested():
            return await self.flight.do("k", self.upstream)

        with self.assertRaises(RuntimeError):
            await asyncio.wait_for(self.flight.do("k", nested), LIMIT)



class AdversarialTest(unittest.TestCase):
    def test_times_that_are_not_numbers(self):
        for bad in ("1", True, [1], 10**400):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    SingleFlight().do("k", not_called, timeout=bad)
                with self.assertRaises(ValueError):
                    CachingSingleFlight(bad)
                with self.assertRaises(ValueError):
                    BurstFrontDoor(list, max_batch=1, max_wait=bad)

    def test_equal_keys_of_different_types_share(self):
        # 1, 1.0 and True are equal and have the same hash, so they are one key.
        flight, upstream = SingleFlight(), Upstream("one")
        first = Caller(lambda: flight.do(1, upstream))
        self.assertTrue(upstream.started.wait(LIMIT))
        rest = [Caller(lambda k=k: flight.do(k, not_called)) for k in (1.0, True)]
        wait_until(lambda: flight.waiters(1) == 2)
        upstream.release.set()
        self.assertEqual([c.finish().value for c in [first, *rest]], ["one"] * 3)

    def test_dropped_request_can_be_asked_again_and_goes_to_the_back(self):
        log = BatchLog()
        door = BurstFrontDoor(log, max_batch=3, max_wait=60)
        with self.assertRaises(TimeoutError):
            door.ask("a", timeout=0)
        self.assertEqual(door.pending(), 0)
        callers = []
        for count, request in enumerate("bac", start=1):
            callers.append(Caller(lambda r=request: door.ask(r)))
            if count < 3:
                wait_until(lambda: door.pending() == count)
        self.assertEqual([c.finish().value for c in callers], ["B", "A", "C"])
        Caller(door.close).finish()
        self.assertEqual(log.batches, [["b", "a", "c"]])


if __name__ == "__main__":
    unittest.main()
