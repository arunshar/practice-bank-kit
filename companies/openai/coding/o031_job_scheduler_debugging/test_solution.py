"""Tests for o031. Every wait has a timeout, so a scheduler that never runs a job fails and does not hang."""

import asyncio
import random
import threading
import time
import unittest

from solution import AsyncScheduler, InMemoryScheduler, Job, JobStatus

LIMIT = 3.0  # seconds that a test may wait for something that should happen quickly


class FakeClock:
    """A clock that moves only when the test moves it."""

    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


def run(coroutine):
    """Run one async test body with an overall limit."""

    async def limited():
        return await asyncio.wait_for(coroutine, 3 * LIMIT)

    return asyncio.run(limited())


def add(a, b=0):
    return a + b


async def add_later(a, b=0):
    await asyncio.sleep(0)
    return a + b


def fail(message):
    raise RuntimeError(message)


async def fail_later(message):
    await asyncio.sleep(0)
    raise RuntimeError(message)


def raise_system_exit():
    raise SystemExit(3)


def expected_batch(waiting, now):
    """Brute force: scan for the earliest due job again and again. The first one added wins a tie."""
    waiting, batch = list(waiting), []
    while True:
        best = None
        for job in waiting:
            if job.run_at <= now and (best is None or job.run_at < best.run_at):
                best = job
        if best is None:
            return batch
        waiting.remove(best)
        batch.append(best)


class TestReportOneThreadFailure(unittest.TestCase):
    """Bug report 1: a job whose function raises stays PENDING."""

    def setUp(self):
        # A broken scheduler lets the exception escape, and this keeps the output readable.
        old = threading.excepthook
        threading.excepthook = lambda args: None
        self.addCleanup(setattr, threading, "excepthook", old)

    def test_raising_job_becomes_failed(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        job = Job(fail, args=("boom",))
        scheduler.submit(job)
        scheduler.run_pending()
        self.assertTrue(scheduler.wait(job, 0.5))
        self.assertIs(job.status, JobStatus.FAILED)
        self.assertIsInstance(job.error, RuntimeError)
        self.assertEqual(str(job.error), "boom")
        self.assertIsNone(job.result)

    def test_system_exit_also_becomes_failed(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        job = Job(raise_system_exit)
        scheduler.submit(job)
        scheduler.run_pending()
        self.assertTrue(scheduler.wait(job, 0.5))
        self.assertIs(job.status, JobStatus.FAILED)
        self.assertIsInstance(job.error, SystemExit)

    def test_bad_arguments_become_failed(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        job = Job(add, args=(1, 2, 3))
        scheduler.submit(job)
        scheduler.run_pending()
        self.assertTrue(scheduler.wait(job, 0.5))
        self.assertIsInstance(job.error, TypeError)

    def test_background_scheduler_survives_a_failure(self):
        scheduler = InMemoryScheduler()
        scheduler.start()
        self.addCleanup(scheduler.stop)
        bad, good = Job(fail, args=("boom",)), Job(add, args=(1, 2))
        scheduler.submit(bad)
        self.assertTrue(scheduler.wait(bad, 0.5))
        scheduler.submit(good)
        self.assertTrue(scheduler.wait(good, LIMIT))
        self.assertEqual((bad.status, good.status), (JobStatus.FAILED, JobStatus.COMPLETED))


class TestThreadScheduler(unittest.TestCase):
    def test_successful_job(self):
        clock = FakeClock(10)
        scheduler = InMemoryScheduler(clock=clock)
        job = Job(add, args=(2,), kwargs={"b": 3}, run_at=10.5)
        scheduler.submit(job)
        self.assertEqual(scheduler.run_pending(), [])
        self.assertIs(job.status, JobStatus.PENDING)
        clock.now = 10.5  # exactly the run time counts as due
        self.assertEqual(scheduler.run_pending(), [job])
        self.assertTrue(scheduler.wait(job, LIMIT))
        self.assertEqual((job.status, job.result, job.error), (JobStatus.COMPLETED, 5, None))
        self.assertEqual(scheduler.run_pending(), [])

    def test_order_and_ties(self):
        scheduler = InMemoryScheduler(clock=FakeClock(5))
        jobs = [Job(add, args=(i,), run_at=t) for i, t in enumerate([3, 1, 3, -2, 1])]
        for job in jobs:
            scheduler.submit(job)
        self.assertEqual([jobs.index(j) for j in scheduler.run_pending()], [3, 1, 4, 0, 2])

    def test_wait_times_out(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        job = Job(add, args=(1,), run_at=1)
        scheduler.submit(job)
        self.assertFalse(scheduler.wait(job, 0.01))
        self.assertFalse(scheduler.wait(job, 0))

    def test_rejected_input(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        for bad in (float("nan"), float("inf"), 10**400, -(10**400), "3", None, True):
            with self.subTest(run_at=bad), self.assertRaises(ValueError):
                scheduler.submit(Job(add, run_at=bad))
        with self.assertRaises(TypeError):
            scheduler.submit(Job(None))
        with self.assertRaises(ValueError):
            scheduler.wait(Job(add), 0)
        self.assertEqual(scheduler.run_pending(), [])

    def test_a_job_is_accepted_once(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        release = threading.Event()
        job = Job(release.wait, args=(LIMIT,))
        scheduler.submit(job)
        with self.assertRaises(ValueError):
            scheduler.submit(job)
        scheduler.run_pending()
        with self.assertRaises(ValueError):  # it is running now
            scheduler.submit(job)
        release.set()
        self.assertTrue(scheduler.wait(job, LIMIT))
        with self.assertRaises(ValueError):
            scheduler.submit(job)

    def test_two_due_jobs_overlap(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        meeting = threading.Barrier(2, timeout=LIMIT / 3)
        jobs = [Job(meeting.wait) for _ in range(2)]
        for job in jobs:
            scheduler.submit(job)
        scheduler.run_pending()
        for job in jobs:
            self.assertTrue(scheduler.wait(job, LIMIT))
            self.assertIs(job.status, JobStatus.COMPLETED)

    def test_slow_job_does_not_block_submit(self):
        scheduler = InMemoryScheduler(clock=FakeClock())
        started, release = threading.Event(), threading.Event()

        def slow():
            started.set()
            return release.wait(LIMIT / 3)

        first = Job(slow)
        scheduler.submit(first)
        scheduler.run_pending()
        self.assertTrue(started.wait(LIMIT))
        scheduler.submit(Job(add, args=(1,)))
        release.set()
        self.assertTrue(scheduler.wait(first, LIMIT))
        self.assertIs(first.result, True)  # False means that submit waited for the slow job

    def test_job_can_submit_a_job(self):
        scheduler = InMemoryScheduler()
        scheduler.start()
        self.addCleanup(scheduler.stop)
        child = Job(add, args=(4, 5))
        parent = Job(scheduler.submit, args=(child,))
        scheduler.submit(parent)
        self.assertTrue(scheduler.wait(parent, LIMIT))
        self.assertTrue(scheduler.wait(child, LIMIT))
        self.assertEqual(child.result, 9)

    def test_background_never_starts_early(self):
        scheduler = InMemoryScheduler()
        scheduler.start()
        self.addCleanup(scheduler.stop)
        job = Job(time.monotonic, run_at=time.monotonic() + 0.05)
        scheduler.submit(job)
        self.assertTrue(scheduler.wait(job, LIMIT))
        self.assertGreaterEqual(job.result, job.run_at)

    def test_earlier_job_wakes_a_sleeping_scheduler(self):
        for far_away in (60, 1e15):
            with self.subTest(far_away=far_away):
                scheduler = InMemoryScheduler()
                late = Job(add, args=(1,), run_at=time.monotonic() + far_away)
                scheduler.submit(late)
                scheduler.start()
                self.addCleanup(scheduler.stop)
                time.sleep(0.05)  # let the background thread fall asleep
                soon = Job(add, args=(2,), run_at=time.monotonic() + 0.02)
                scheduler.submit(soon)
                self.assertTrue(scheduler.wait(soon, 1.0))
                self.assertIs(late.status, JobStatus.PENDING)

    def test_stop_and_restart(self):
        scheduler = InMemoryScheduler()
        scheduler.stop()  # stopping an idle scheduler does nothing
        scheduler.start()
        scheduler.start()
        scheduler.stop()
        job = Job(add, args=(1, 1))
        scheduler.submit(job)
        self.assertFalse(scheduler.wait(job, 0.05))
        scheduler.start()
        self.addCleanup(scheduler.stop)
        self.assertTrue(scheduler.wait(job, LIMIT))

    def test_many_threads_submit(self):
        scheduler = InMemoryScheduler()
        scheduler.start()
        self.addCleanup(scheduler.stop)
        lock, ran = threading.Lock(), []

        def record(number):
            with lock:
                ran.append(number)

        jobs = [Job(record, args=(i,)) for i in range(200)]
        clients = [threading.Thread(target=lambda part=jobs[k::8]: [scheduler.submit(j) for j in part])
                   for k in range(8)]
        for client in clients:
            client.start()
        for client in clients:
            client.join(LIMIT)
        for job in jobs:
            self.assertTrue(scheduler.wait(job, LIMIT))
        self.assertEqual(sorted(ran), list(range(200)))

    def test_random_against_scan(self):
        rng = random.Random(31)
        for _ in range(60):
            clock = FakeClock()
            scheduler = InMemoryScheduler(clock=clock)
            waiting = []
            for _ in range(12):
                for _ in range(rng.randrange(3)):
                    func = rng.choice([add, fail])
                    job = Job(func, args=(rng.randrange(100),), run_at=clock.now + rng.randint(-1, 4))
                    scheduler.submit(job)
                    waiting.append(job)
                clock.now += rng.choice([0, 0.5, 1, 2])
                batch = expected_batch(waiting, clock.now)
                self.assertEqual(scheduler.run_pending(), batch)
                for job in batch:
                    waiting.remove(job)
                    self.assertTrue(scheduler.wait(job, 0.5))
                    if job.func is add:
                        self.assertEqual((job.status, job.result), (JobStatus.COMPLETED, job.args[0]))
                    else:
                        self.assertEqual((job.status, str(job.error)), (JobStatus.FAILED, str(job.args[0])))
            self.assertTrue(all(job.status is JobStatus.PENDING for job in waiting))


class TestReportTwoAsyncNeverRuns(unittest.TestCase):
    """Bug report 2: jobs submitted to the async scheduler appear never to run."""

    def test_job_submitted_before_start(self):
        async def body():
            scheduler = AsyncScheduler()
            job = Job(add_later, args=(1, 2))
            scheduler.submit(job)
            scheduler.start()
            self.assertTrue(await scheduler.wait(job, 0.5))
            self.assertEqual((job.status, job.result), (JobStatus.COMPLETED, 3))
            await scheduler.stop()

        run(body())

    def test_job_submitted_to_an_idle_scheduler(self):
        async def body():
            scheduler = AsyncScheduler()
            scheduler.start()
            await asyncio.sleep(0.02)  # let the worker fall asleep with nothing to do
            job = Job(add_later, args=(1, 2))
            scheduler.submit(job)
            self.assertTrue(await scheduler.wait(job, 0.5))
            await scheduler.stop()

        run(body())

    def test_body_of_the_coroutine_runs(self):
        async def body():
            seen = []

            async def record():
                await asyncio.sleep(0)
                seen.append("ran")
                return "value"

            scheduler = AsyncScheduler(clock=FakeClock())
            job = Job(record)
            scheduler.submit(job)
            self.assertEqual(scheduler.run_pending(), [job])
            self.assertTrue(await scheduler.wait(job, 0.5))
            self.assertEqual((seen, job.result), (["ran"], "value"))

        run(body())


class TestAsyncScheduler(unittest.TestCase):
    def test_failure_becomes_failed(self):
        async def body():
            scheduler = AsyncScheduler(clock=FakeClock())
            for func in (fail, fail_later):
                job = Job(func, args=("boom",))
                scheduler.submit(job)
                scheduler.run_pending()
                self.assertTrue(await scheduler.wait(job, 0.5))
                self.assertEqual((job.status, str(job.error)), (JobStatus.FAILED, "boom"))

        run(body())

    def test_plain_function(self):
        async def body():
            scheduler = AsyncScheduler(clock=FakeClock())
            job = Job(add, args=(1,), kwargs={"b": 6})
            scheduler.submit(job)
            scheduler.run_pending()
            self.assertTrue(await scheduler.wait(job, 0.5))
            self.assertEqual(job.result, 7)

        run(body())

    def test_cancelled_job_is_failed(self):
        jobs = []

        async def body():
            scheduler = AsyncScheduler(clock=FakeClock())
            jobs.append(Job(asyncio.sleep, args=(60,)))
            scheduler.submit(jobs[0])
            scheduler.run_pending()
            await asyncio.sleep(0.01)

        run(body())  # asyncio.run cancels whatever is left when the body returns
        self.assertIs(jobs[0].status, JobStatus.FAILED)
        self.assertIsInstance(jobs[0].error, asyncio.CancelledError)

    def test_job_cancelled_before_its_first_step_is_failed(self):
        async def body():
            scheduler = AsyncScheduler(clock=FakeClock())
            job = Job(add_later, args=(1,))
            scheduler.submit(job)
            before = asyncio.all_tasks()
            scheduler.run_pending()
            for task in asyncio.all_tasks() - before:
                task.cancel()  # the loop has not run the new task yet
            self.assertTrue(await scheduler.wait(job, 0.5))
            self.assertIs(job.status, JobStatus.FAILED)
            self.assertIsInstance(job.error, asyncio.CancelledError)

        run(body())

    def test_system_exit_is_recorded_and_leaves_the_loop(self):
        jobs = []

        async def body():
            scheduler = AsyncScheduler(clock=FakeClock())
            jobs.append(Job(raise_system_exit))
            scheduler.submit(jobs[0])
            scheduler.run_pending()
            await scheduler.wait(jobs[0], 0.5)

        with self.assertRaises(SystemExit):
            run(body())
        self.assertIs(jobs[0].status, JobStatus.FAILED)

    def test_two_due_jobs_overlap(self):
        async def body():
            scheduler = AsyncScheduler()
            scheduler.start()
            ping, pong = asyncio.Event(), asyncio.Event()

            async def meet(mine, other):
                mine.set()
                await other.wait()

            jobs = [Job(meet, args=(ping, pong)), Job(meet, args=(pong, ping))]
            for job in jobs:
                scheduler.submit(job)
            for job in jobs:
                self.assertTrue(await scheduler.wait(job, 0.5))
            await scheduler.stop()

        run(body())

    def test_earlier_job_wakes_a_sleeping_scheduler(self):
        async def body():
            scheduler = AsyncScheduler()
            late = Job(add_later, args=(1,), run_at=time.monotonic() + 1e15)
            scheduler.submit(late)
            scheduler.start()
            await asyncio.sleep(0.02)
            soon = Job(time.monotonic, run_at=time.monotonic() + 0.03)
            scheduler.submit(soon)
            self.assertTrue(await scheduler.wait(soon, 1.0))
            self.assertGreaterEqual(soon.result, soon.run_at)
            self.assertIs(late.status, JobStatus.PENDING)
            await scheduler.stop()

        run(body())

    def test_submit_from_another_thread_through_the_loop(self):
        async def body():
            scheduler = AsyncScheduler()
            scheduler.start()
            await asyncio.sleep(0.02)
            ran = asyncio.Event()

            async def mark():
                ran.set()

            loop = asyncio.get_running_loop()
            job = Job(mark)
            client = threading.Thread(target=loop.call_soon_threadsafe, args=(scheduler.submit, job))
            client.start()
            await asyncio.wait_for(ran.wait(), LIMIT)
            client.join(LIMIT)
            await scheduler.stop()

        run(body())

    def test_stop_and_restart(self):
        async def body():
            scheduler = AsyncScheduler()
            await scheduler.stop()
            scheduler.start()
            scheduler.start()
            await scheduler.stop()
            child = Job(add_later, args=(1, 1))
            parent = Job(scheduler.submit, args=(child,))
            scheduler.submit(parent)
            self.assertFalse(await scheduler.wait(parent, 0.03))
            scheduler.start()
            self.assertTrue(await scheduler.wait(parent, LIMIT))
            self.assertTrue(await scheduler.wait(child, LIMIT))
            await scheduler.stop()

        run(body())

    def test_rejected_input(self):
        async def body():
            scheduler = AsyncScheduler(clock=FakeClock())
            for bad in (float("nan"), float("-inf"), 10**400, "3", None, False):
                with self.subTest(run_at=bad), self.assertRaises(ValueError):
                    scheduler.submit(Job(add_later, run_at=bad))
            with self.assertRaises(TypeError):
                scheduler.submit(Job(None))
            with self.assertRaises(ValueError):
                await scheduler.wait(Job(add_later), 0)
            job = Job(add_later, args=(1,))
            scheduler.submit(job)
            with self.assertRaises(ValueError):
                scheduler.submit(job)
            scheduler.run_pending()
            self.assertTrue(await scheduler.wait(job, 0.5))
            with self.assertRaises(ValueError):
                scheduler.submit(job)

        run(body())

    def test_random_against_scan(self):
        async def body():
            rng = random.Random(32)
            for _ in range(100):
                clock = FakeClock()
                scheduler = AsyncScheduler(clock=clock)
                waiting = []
                for _ in range(12):
                    for _ in range(rng.randrange(3)):
                        func = rng.choice([add, add_later, fail, fail_later])
                        job = Job(func, args=(rng.randrange(100),), run_at=clock.now + rng.randint(-1, 4))
                        scheduler.submit(job)
                        waiting.append(job)
                    clock.now += rng.choice([0, 0.5, 1, 2])
                    batch = expected_batch(waiting, clock.now)
                    self.assertEqual(scheduler.run_pending(), batch)
                    for job in batch:
                        waiting.remove(job)
                        self.assertTrue(await scheduler.wait(job, 0.5))
                        good = job.func in (add, add_later)
                        self.assertIs(job.status, JobStatus.COMPLETED if good else JobStatus.FAILED)
                        self.assertEqual(job.result, job.args[0] if good else None)
                self.assertTrue(all(job.status is JobStatus.PENDING for job in waiting))

        run(body())


if __name__ == "__main__":
    unittest.main()
