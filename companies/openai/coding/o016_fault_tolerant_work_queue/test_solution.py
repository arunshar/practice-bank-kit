import random
import unittest

from solution import WorkQueue


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


def make(**options):
    clock = FakeClock()
    return clock, WorkQueue(clock=clock, **options)


class SlowModel:
    """Brute force: step time by 1 and look at every job at every step."""

    def __init__(self):
        self.now = 0
        self.jobs = {}
        self.dlq = []

    def order(self):
        return sorted(self.jobs, key=lambda j: (self.jobs[j]["born"], j))

    def move_to(self, now):
        while self.now < now:
            self.now += 1
            for j in self.order():
                job = self.jobs[j]
                if job["mode"] == "held" and job["until"] == self.now:
                    self.lose(j)
                elif job["mode"] == "cool" and job["until"] == self.now:
                    job["mode"] = "idle"

    def lose(self, j):
        job = self.jobs[j]
        job["losses"] += 1
        if job["losses"] == job["max_retry"] + 1:
            job["mode"] = "dead"
            self.dlq.append(j)
        else:
            job["mode"] = "idle"

    def status(self, j):
        job = self.jobs[j]
        if job["mode"] == "idle":
            done = all(self.jobs[d]["mode"] == "done" for d in job["deps"])
            return "ready" if done else "blocked"
        return {"held": "reserved", "cool": "cooling"}.get(job["mode"], job["mode"])

    def enqueue(self, j, timeout, max_retry, deps):
        self.jobs[j] = dict(born=self.now, timeout=timeout, max_retry=max_retry,
                            deps=list(deps), mode="idle", losses=0, count=0, until=None)

    def reserve(self, j):
        if self.status(j) != "ready":
            return None
        job = self.jobs[j]
        job.update(mode="held", until=self.now + job["timeout"], since=self.now)
        job["count"] += 1
        return job["count"]

    def reserve_next(self):
        for j in self.order():
            if self.status(j) == "ready":
                return j, self.reserve(j)
        return None

    def holds(self, j, receipt):
        job = self.jobs[j]
        return job["mode"] == "held" and receipt in (0, job["count"])

    def pass_(self, j, receipt):
        if not self.holds(j, receipt):
            return False
        self.jobs[j]["mode"] = "done"
        return True

    def fail(self, j, receipt):
        if not self.holds(j, receipt):
            return False
        self.lose(j)
        return True

    def preempt(self, j, cooldown, receipt, at):
        if not self.holds(j, receipt):
            return False
        until = at + cooldown
        self.jobs[j].update(mode="cool" if until > self.now else "idle", until=until)
        return True


class QuestionExamples(unittest.TestCase):
    def test_example_1_retry_then_dead_letter(self):
        clock, q = make()
        q.enqueue("a", 10, 1)
        self.assertEqual(q.reserve("a"), 1)
        self.assertTrue(q.fail("a"))
        self.assertEqual(q.get_dlq(), [])
        self.assertEqual(q.reserve("a"), 2)
        self.assertTrue(q.fail("a"))
        self.assertEqual(q.get_dlq(), ["a"])
        self.assertFalse(q.fail("a"))
        self.assertIsNone(q.reserve("a"))
        self.assertEqual(q.get_dlq(), ["a"])

    def test_example_2_late_pass_is_rejected(self):
        clock, q = make()
        q.enqueue("a", 10, 1)
        first = q.reserve("a")
        clock.now = 9
        self.assertIsNone(q.reserve("a"))
        clock.now = 10
        second = q.reserve("a")
        self.assertEqual((first, second), (1, 2))
        clock.now = 12
        self.assertFalse(q.pass_("a", first))
        self.assertEqual(q.status("a"), "reserved")
        self.assertTrue(q.pass_("a", second))
        self.assertEqual(q.get_dlq(), [])

    def test_example_3_diamond(self):
        clock, q = make()
        q.enqueue("root", 10, 0)
        q.enqueue("left", 10, 1, ["root"])
        q.enqueue("right", 10, 1, ["root"])
        q.enqueue("join", 10, 0, ["left", "right"])
        for name in ("left", "right", "join"):
            self.assertIsNone(q.reserve(name))
        q.reserve("root")
        self.assertTrue(q.pass_("root"))
        q.reserve("left")
        q.reserve("right")
        self.assertTrue(q.pass_("left"))
        self.assertFalse(q.pass_("left"))
        self.assertEqual(q.status("join"), "blocked")
        self.assertTrue(q.fail("right"))
        self.assertIsNone(q.reserve("join"))
        q.reserve("right")
        self.assertTrue(q.pass_("right"))
        self.assertEqual(q.reserve("join"), 1)

    def test_example_4_cooldown_and_original_order(self):
        clock, q = make()
        q.enqueue("a", 100, 0)
        clock.now = 1
        q.enqueue("b", 100, 0)
        clock.now = 2
        q.enqueue("c", 100, 0)
        self.assertEqual(q.reserve_next(), ("a", 1))
        clock.now = 5
        self.assertTrue(q.preempt("a", 3))
        clock.now = 7
        self.assertEqual(q.reserve_next(), ("b", 1))
        clock.now = 8
        self.assertEqual(q.reserve_next(), ("a", 2))
        self.assertEqual(q.reserve_next(), ("c", 1))
        self.assertIsNone(q.reserve_next())


class Leases(unittest.TestCase):
    def test_pass_just_before_and_at_the_deadline(self):
        for moment, accepted in ((9.5, True), (10, False), (11, False)):
            clock, q = make()
            q.enqueue("a", 10, 3)
            q.reserve("a")
            clock.now = moment
            self.assertEqual(q.pass_("a"), accepted, moment)
            self.assertEqual(q.status("a"), "done" if accepted else "ready")

    def test_timeout_costs_one_try(self):
        clock, q = make()
        q.enqueue("a", 5, 1)
        q.reserve("a")
        clock.now = 5
        q.reserve("a")
        clock.now = 9
        self.assertEqual(q.get_dlq(), [])
        clock.now = 10
        self.assertEqual(q.get_dlq(), ["a"])
        clock.now = 1000
        self.assertEqual(q.get_dlq(), ["a"])

    def test_old_lease_does_not_end_the_new_one(self):
        clock, q = make()
        q.enqueue("a", 10, 1)
        q.reserve("a")
        clock.now = 6
        q.fail("a")
        q.reserve("a")
        clock.now = 10
        self.assertEqual(q.status("a"), "reserved")
        clock.now = 15
        self.assertEqual(q.status("a"), "reserved")
        clock.now = 16
        self.assertEqual(q.status("a"), "dead")

    def test_old_lease_does_not_touch_a_done_job(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        q.reserve("a")
        q.pass_("a")
        clock.now = 50
        self.assertEqual(q.status("a"), "done")
        self.assertEqual(q.get_dlq(), [])

    def test_stale_fail_does_not_cost_the_new_worker_a_try(self):
        clock, q = make()
        q.enqueue("a", 10, 1)
        first = q.reserve("a")
        clock.now = 10
        second = q.reserve("a")
        self.assertFalse(q.fail("a", first))
        self.assertTrue(q.pass_("a", second))

    def test_none_receipt_is_rejected(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        q.reserve("a")
        lost = q.reserve("a")
        self.assertIsNone(lost)
        self.assertFalse(q.pass_("a", lost))
        self.assertFalse(q.fail("a", lost))
        self.assertFalse(q.preempt("a", 1, lost))
        self.assertEqual(q.status("a"), "reserved")

    def test_calls_without_a_reservation(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        self.assertFalse(q.pass_("a"))
        self.assertFalse(q.fail("a"))
        self.assertFalse(q.preempt("a", 1))
        self.assertEqual(q.status("a"), "ready")

    def test_dlq_order_follows_the_time_of_death(self):
        clock, q = make()
        q.enqueue("a", 9, 0)
        q.enqueue("d", 4, 0)
        q.enqueue("c", 4, 0)
        for name in "adc":
            q.reserve(name)
        clock.now = 100
        self.assertEqual(q.get_dlq(), ["c", "d", "a"])

    def test_get_dlq_returns_a_copy(self):
        clock, q = make()
        q.get_dlq().append("x")
        self.assertEqual(q.get_dlq(), [])


class RetryBudget(unittest.TestCase):
    def tries_until_dead(self, max_retry, **options):
        clock, q = make(**options)
        q.enqueue("a", 1, max_retry)
        tries = 0
        while q.reserve("a") is not None:
            tries += 1
            q.fail("a")
        self.assertEqual(q.get_dlq(), ["a"])
        return tries

    def test_retries_after_the_first_try(self):
        self.assertEqual([self.tries_until_dead(n) for n in (0, 1, 3)], [1, 2, 4])

    def test_total_tries_variant(self):
        got = [self.tries_until_dead(n, max_retry_is_total=True) for n in (1, 2, 3)]
        self.assertEqual(got, [1, 2, 3])
        clock, q = make(max_retry_is_total=True)
        with self.assertRaises(ValueError):
            q.enqueue("a", 1, 0)

    def test_complete_is_the_same_as_pass(self):
        clock, q = make()
        q.enqueue("a", 1, 0)
        q.enqueue("b", 1, 0, ["a"])
        receipt = q.reserve("a")
        self.assertFalse(q.complete("a", receipt + 1))
        self.assertTrue(q.complete("a", receipt))
        self.assertEqual(q.status("b"), "ready")


class Order(unittest.TestCase):
    def test_equal_enqueue_time_uses_the_job_id(self):
        clock, q = make()
        for name in ("b", "c", "a"):
            q.enqueue(name, 10, 0)
        self.assertEqual([q.reserve_next()[0] for _ in range(3)], ["a", "b", "c"])

    def test_failed_and_timed_out_jobs_keep_their_place(self):
        clock, q = make()
        for t, name in enumerate(("z", "y", "x")):
            clock.now = t
            q.enqueue(name, 5, 5)
        q.reserve("z")
        q.reserve("y")
        q.fail("y")
        clock.now = 7
        self.assertEqual([q.reserve_next()[0] for _ in range(3)], ["z", "y", "x"])

    def test_reserve_by_name_is_skipped_by_reserve_next(self):
        clock, q = make()
        q.enqueue("a", 10, 9)
        q.enqueue("b", 10, 9)
        for _ in range(3):
            q.reserve("a")
            q.fail("a")
        self.assertEqual(q.reserve_next(), ("a", 4))
        self.assertEqual(q.reserve_next(), ("b", 1))
        self.assertIsNone(q.reserve_next())

    def test_unblocked_job_uses_its_own_enqueue_time(self):
        clock, q = make()
        q.enqueue("root", 10, 0)
        clock.now = 1
        q.enqueue("child", 10, 0, ["root"])
        clock.now = 2
        q.enqueue("other", 10, 0)
        q.reserve_next()
        q.pass_("root")
        self.assertEqual(q.reserve_next()[0], "child")


class Preemption(unittest.TestCase):
    def test_no_retry_is_used(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        for _ in range(5):
            self.assertIsNotNone(q.reserve("a"))
            self.assertTrue(q.preempt("a", 0))
        self.assertEqual(q.get_dlq(), [])
        self.assertEqual(q.status("a"), "ready")

    def test_cooldown_boundary_and_old_lease(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        receipt = q.reserve("a")
        clock.now = 4
        q.preempt("a", 20)
        self.assertFalse(q.pass_("a", receipt))
        clock.now = 10  # the old lease would have ended here
        self.assertEqual(q.status("a"), "cooling")
        clock.now = 23
        self.assertIsNone(q.reserve("a"))
        clock.now = 24
        self.assertEqual(q.reserve("a"), 2)

    def test_cooldown_starts_at_the_preempt_timestamp(self):
        clock, q = make()
        q.enqueue("a", 100, 0)
        clock.now = 2
        q.reserve("a")
        clock.now = 9
        self.assertTrue(q.preempt("a", 5, preempted_at=6))
        clock.now = 10
        self.assertEqual(q.status("a"), "cooling")
        clock.now = 11
        self.assertEqual(q.reserve("a"), 2)
        clock.now = 20
        self.assertTrue(q.preempt("a", 5, preempted_at=15))
        self.assertEqual(q.status("a"), "ready")

    def test_bad_preempt_arguments(self):
        clock, q = make()
        q.enqueue("a", 100, 0)
        clock.now = 2
        q.reserve("a")
        clock.now = 5
        for at in (1, 6, float("nan")):
            with self.assertRaises(ValueError):
                q.preempt("a", 1, preempted_at=at)
        for cooldown in (-1, 10**400, float("inf"), float("nan"), "3", True):
            with self.assertRaises(ValueError):
                q.preempt("a", cooldown)
        self.assertEqual(q.status("a"), "reserved")
        self.assertTrue(q.preempt("a", 1, preempted_at=2))


    def test_two_old_timers_do_not_end_a_new_cooldown(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        q.reserve("a")  # this lease would end at 10
        clock.now = 1
        q.preempt("a", 4)  # this cooldown ends at 5
        clock.now = 5
        self.assertEqual(q.reserve("a"), 2)  # this lease would end at 15
        clock.now = 6
        q.preempt("a", 14)  # this cooldown ends at 20
        for moment, state in ((10, "cooling"), (15, "cooling"), (19, "cooling"), (20, "ready")):
            clock.now = moment
            self.assertEqual(q.status("a"), state, moment)
        self.assertEqual(q.get_dlq(), [])

    def test_preempt_after_the_deadline_is_too_late(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        q.reserve("a")
        clock.now = 10
        self.assertFalse(q.preempt("a", 5, preempted_at=9))
        self.assertEqual(q.get_dlq(), ["a"])


class Dependencies(unittest.TestCase):
    def test_timeout_and_retry_of_one_parent_keep_the_child_blocked(self):
        clock, q = make()
        q.enqueue("a", 5, 1)
        q.enqueue("b", 5, 1)
        q.enqueue("c", 5, 0, ["a", "b"])
        q.reserve("a")
        first = q.reserve("b")
        q.pass_("a")
        clock.now = 5  # b timed out
        self.assertFalse(q.pass_("b", first))
        self.assertEqual(q.status("c"), "blocked")
        self.assertTrue(q.pass_("b", q.reserve("b")))
        self.assertEqual(q.reserve_next(), ("c", 1))

    def test_dead_prerequisite_never_unlocks(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        q.enqueue("b", 10, 0, ["a"])
        q.reserve("a")
        q.fail("a")
        q.enqueue("c", 10, 0, ["a"])
        clock.now = 999
        self.assertEqual([q.status(j) for j in "abc"], ["dead", "blocked", "blocked"])
        self.assertIsNone(q.reserve_next())
        self.assertEqual(q.get_dlq(), ["a"])

    def test_done_and_repeated_prerequisites(self):
        clock, q = make()
        q.enqueue("a", 10, 0)
        q.enqueue("b", 10, 0, ["a", "a"])
        q.reserve("a")
        q.pass_("a")
        self.assertEqual(q.status("b"), "ready")
        q.enqueue("c", 10, 0, ["a"])
        self.assertEqual(q.status("c"), "ready")

    def test_long_chain(self):
        clock, q = make()
        q.enqueue("j0", 10, 0)
        for i in range(1, 5000):
            q.enqueue(f"j{i}", 10, 0, [f"j{i - 1}"])
        for i in range(5000):
            self.assertEqual(q.reserve_next(), (f"j{i}", 1))
            self.assertTrue(q.pass_(f"j{i}"))
        self.assertIsNone(q.reserve_next())


class Validation(unittest.TestCase):
    def test_bad_enqueue_changes_nothing(self):
        clock, q = make()
        q.enqueue("a", 1, 0)
        bad = [
            ("a", 1, 0, []),
            ("", 1, 0, []),
            (7, 1, 0, []),
            ("n", 0, 0, []),
            ("n", -1, 0, []),
            ("n", float("inf"), 0, []),
            ("n", float("nan"), 0, []),
            ("n", True, 0, []),
            ("n", 10**400, 0, []),
            ("n", "5", 0, []),
            ("n", 1, -1, []),
            ("n", 1, 1.5, []),
            ("n", 1, True, []),
            ("n", 1, 0, ["a", "missing"]),
            ("n", 1, 0, ["n"]),
            ("n", 1, 0, "a"),
        ]
        for arguments in bad:
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                q.enqueue(*arguments)
        q.enqueue("n", 1, 0)
        q.reserve("a")
        q.pass_("a")
        self.assertEqual(q.reserve_next(), ("n", 1))
        with self.assertRaises(ValueError):
            q.enqueue("a", 1, 0)  # an id stays used after the job is done

    def test_unknown_job(self):
        clock, q = make()
        for call in (q.reserve, q.pass_, q.complete, q.fail, q.status):
            with self.assertRaises(KeyError):
                call("x")
        with self.assertRaises(KeyError):
            q.preempt("x", 1)

    def test_clock_must_not_go_backward(self):
        clock, q = make()
        clock.now = 5
        q.enqueue("a", 1, 0)
        clock.now = 4
        with self.assertRaises(ValueError):
            q.get_dlq()

    def test_empty_queue_and_default_clock(self):
        q = WorkQueue()
        self.assertIsNone(q.reserve_next())
        self.assertEqual(q.get_dlq(), [])
        q.enqueue("a", 1000, 0)
        self.assertEqual(q.reserve_next(), ("a", 1))


class RandomAgainstBruteForce(unittest.TestCase):
    def test_random_histories(self):
        rng = random.Random(16)
        seen = set()
        for _ in range(500):
            clock, q = make()
            model = SlowModel()
            names = [str(i) for i in range(8)]
            rng.shuffle(names)
            for _ in range(60):
                clock.now += rng.choice((0, 0, 0, 1, 1, 2, 5))
                model.move_to(clock.now)
                known = list(model.jobs)
                action = rng.randrange(8)
                if names and (action == 0 or not known):
                    j = names.pop()
                    deps = rng.sample(known, min(len(known), rng.choice((0, 0, 1, 2))))
                    spec = (j, rng.randint(1, 6), rng.randint(0, 2), deps)
                    q.enqueue(*spec)
                    model.enqueue(*spec)
                elif action <= 2:
                    self.assertEqual(q.reserve_next(), model.reserve_next())
                else:
                    j = rng.choice(known)
                    count = model.jobs[j]["count"]
                    receipt = rng.choice((0, None, count or None, max(1, count - 1)))
                    if action == 3:
                        self.assertEqual(q.reserve(j), model.reserve(j))
                    elif action == 4:
                        self.assertEqual(q.pass_(j, receipt), model.pass_(j, receipt))
                    elif action == 5:
                        self.assertEqual(q.fail(j, receipt), model.fail(j, receipt))
                    elif action == 6:
                        since = model.jobs[j].get("since", 0)
                        at = rng.randint(since, clock.now)
                        cooldown = rng.randint(0, 6)
                        self.assertEqual(
                            q.preempt(j, cooldown, receipt, at),
                            model.preempt(j, cooldown, receipt, at),
                        )
                self.assertEqual(q.get_dlq(), model.dlq)
                states = {j: model.status(j) for j in model.jobs}
                self.assertEqual({j: q.status(j) for j in states}, states)
                seen.update(states.values())
        self.assertEqual(
            seen, {"blocked", "ready", "reserved", "cooling", "done", "dead"}
        )


if __name__ == "__main__":
    unittest.main()
