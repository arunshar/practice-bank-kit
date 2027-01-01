"""Run: python3 -m unittest test_scheduler_model"""
import random
import unittest

from scheduler_model import Scheduler


class Naive:
    """The same rules with plain scans over all tasks, used as the reference."""

    def __init__(self, lease_s, base_s, cap_s, aging_s):
        self.cfg = lease_s, base_s, cap_s, aging_s
        self.t = {}

    def submit(self, tid, now, queue, priority, run_at, parents, max_attempts):
        bad = any(self.t[p]["state"] == "failed" for p in parents)
        self.t[tid] = dict(n=len(self.t), q=queue, p=priority, ready=max(run_at, now), par=parents, max=max_attempts,
                           state="failed" if bad else "pending", att=0, tok=0, end=0,
                           err="parent_failed" if bad else None)

    def _open(self, t):
        return all(self.t[p]["state"] == "succeeded" for p in t["par"])

    def expire(self, now):
        late = [k for k, t in self.t.items() if t["state"] == "leased" and t["end"] <= now]
        for k in late:
            self._end(k, now, "lease_expired", True)
        return len(late)

    def lease(self, now, queues):
        self.expire(now)
        best = [(t["ready"] + t["p"] * self.cfg[3], t["n"], k) for k, t in self.t.items()
                if t["state"] == "pending" and t["q"] in queues and t["ready"] <= now and self._open(t)]
        if not best:
            return None
        k = min(best)[2]
        t = self.t[k]
        t.update(state="leased", att=t["att"] + 1, tok=t["tok"] + 1, end=now + self.cfg[0])
        return k, t["tok"]

    def holds(self, k, tok, now):
        t = self.t[k]
        return t["state"] == "leased" and t["tok"] == tok and now < t["end"]

    def heartbeat(self, k, tok, now):
        ok = self.holds(k, tok, now)
        if ok:
            self.t[k]["end"] = now + self.cfg[0]
        return ok

    def succeed(self, k, tok, now):
        ok = self.holds(k, tok, now)
        if ok:
            self.t[k]["state"] = "succeeded"
            for t in self.t.values():
                if k in t["par"] and t["state"] == "pending" and self._open(t):
                    t["ready"] = max(t["ready"], now)
        return ok

    def fail(self, k, tok, now, retryable):
        ok = self.holds(k, tok, now)
        if ok:
            self._end(k, now, "error", retryable)
        return ok

    def _end(self, k, now, err, retryable):
        t = self.t[k]
        t["err"] = err
        if retryable and t["att"] < t["max"]:
            t.update(state="pending", ready=now + min(self.cfg[2], self.cfg[1] * 2 ** (t["att"] - 1)))
            return
        t["state"] = "failed"
        again = True
        while again:
            again = False
            for c in self.t.values():
                if c["state"] == "pending" and any(self.t[p]["state"] == "failed" for p in c["par"]):
                    c.update(state="failed", err="parent_failed")
                    again = True


class SchedulerTest(unittest.TestCase):
    def test_crash_recovery_and_stale_worker(self):
        s = Scheduler(lease_s=30, base_s=10)
        self.assertTrue(s.submit("a", "work", 0, run_at=100))
        self.assertIsNone(s.lease("w1", 99))                       # It never starts early.
        self.assertEqual(s.lease("w1", 100), ("a", 1, "work", 130))
        self.assertIsNone(s.lease("w2", 129))
        self.assertIsNone(s.lease("w2", 130))                      # The lease ended, so the wait begins.
        self.assertEqual(s.status("a")["error"], "lease_expired")
        self.assertIsNone(s.lease("w2", 139))
        self.assertEqual(s.lease("w2", 140), ("a", 2, "work", 170))
        self.assertFalse(s.succeed("a", 1, 141))                   # Worker 1 wakes and is refused.
        self.assertTrue(s.succeed("a", 2, 141))
        self.assertFalse(s.succeed("a", 2, 142))

    def test_lease_end_is_exclusive(self):
        s = Scheduler(lease_s=30)
        s.submit("a", 1, 0)
        s.lease("w", 0)
        self.assertTrue(s.heartbeat("a", 1, 29))
        self.assertEqual(s.expire(30), 0)
        self.assertTrue(s.heartbeat("a", 1, 58))
        self.assertFalse(s.heartbeat("a", 1, 88))
        self.assertFalse(s.fail("a", 1, 88))
        self.assertEqual(s.expire(88), 1)

    def test_dependencies(self):
        s = Scheduler()
        for name, parents in [("a", []), ("b", []), ("c", ["a", "b", "a"]), ("d", ["c"])]:
            s.submit(name, name, 0, depends_on=parents)
        first, second = s.lease("w", 0), s.lease("w", 0)
        self.assertEqual((first.task_id, second.task_id), ("a", "b"))
        self.assertIsNone(s.lease("w", 1))
        s.succeed("a", 1, 2)
        self.assertEqual(s.status("c")["blockers"], 1)
        self.assertIsNone(s.lease("w", 3))
        s.succeed("b", 1, 4)
        self.assertEqual(s.lease("w", 4).task_id, "c")
        s.fail("c", 1, 5, retryable=False)
        self.assertEqual((s.status("d")["state"], s.status("d")["error"]), ("failed", "parent_failed"))
        s.submit("e", 0, 6, depends_on=["a"])                      # A finished parent does not block.
        self.assertEqual(s.lease("w", 6).task_id, "e")
        s.submit("f", 0, 6, depends_on=["d"])
        self.assertEqual(s.status("f")["state"], "failed")

    def test_poison_task_stops_after_its_attempts(self):
        s = Scheduler(lease_s=30, base_s=10, cap_s=15)
        s.submit("bad", 0, 0, max_attempts=3)
        starts, now = [], 0
        while s.status("bad")["state"] != "failed":
            if s.lease("w", now):
                starts.append(now)                                 # Every worker dies and says nothing.
            now += 1
        self.assertEqual(starts, [0, 40, 85])                      # 30 + 10, and then 30 + 15 with the cap.
        self.assertEqual((now - 1, s.status("bad")["attempt"]), (115, 3))

    def test_priority_and_aging(self):
        s = Scheduler(aging_s=60)
        s.submit("low", 0, 0, priority=5)
        s.submit("urgent", 0, 299, priority=0)
        s.submit("late", 0, 300, priority=0)                       # Same order key as "low".
        s.submit("later", 0, 301, priority=0)
        self.assertEqual([s.lease("w", 301).task_id for _ in range(4)], ["urgent", "low", "late", "later"])

    def test_queues_keep_worker_types_apart(self):
        s = Scheduler()
        s.submit("g", 0, 0, queue="gpu")
        s.submit("c", 0, 0, queue="cpu")
        self.assertIsNone(s.lease("w", 0))
        self.assertEqual(s.lease("w", 0, ["cpu"]).task_id, "c")
        self.assertIsNone(s.lease("w", 0, ["cpu"]))
        self.assertEqual(s.lease("w", 0, ["cpu", "gpu"]).task_id, "g")

    def test_repeated_and_invalid_requests(self):
        s = Scheduler()
        self.assertTrue(s.submit("a", 1, 0))
        self.assertFalse(s.submit("a", 1, 50))
        for call in (lambda: s.submit("a", 2, 0), lambda: s.submit("b", 1, 0, priority=10),
                     lambda: s.submit("b", 1, 0, priority=-1), lambda: s.submit("b", 1, 0, max_attempts=0),
                     lambda: s.submit("b", 1, 0, depends_on=["x"]), lambda: s.submit("b", 1, 0, depends_on=["b"])):
            with self.assertRaises(ValueError):
                call()
        self.assertTrue(s.submit("b", 1, 0, priority=9))           # A refused request leaves no task.

    def test_long_chain_fails_without_recursion(self):
        s = Scheduler()
        s.submit("t0", 0, 0)
        for i in range(1, 5000):
            s.submit(f"t{i}", 0, 0, depends_on=[f"t{i - 1}"])
        s.lease("w", 0)
        s.fail("t0", 1, 1, retryable=False)
        self.assertEqual(s.status("t4999")["state"], "failed")

    def test_random_against_scans(self):
        rng = random.Random(11)
        for _ in range(150):
            cfg = rng.choice([5, 12]), rng.choice([1, 4]), 9, rng.choice([0, 3, 10])
            a, b = Scheduler(*cfg), Naive(*cfg)
            now, held = 0, []
            for _ in range(70):
                now += rng.choice([0, 0, 1, 1, 2, 6])
                op = rng.random()
                if op < 0.35:
                    tid = f"t{len(b.t)}"
                    args = dict(queue=rng.choice("xy"), priority=rng.randint(0, 3), run_at=now + rng.randint(-3, 6),
                                max_attempts=rng.randint(1, 3))
                    par = tuple(rng.sample(sorted(b.t), min(len(b.t), rng.choice([0, 0, 1, 2]))))
                    a.submit(tid, tid, now, depends_on=par, **args)
                    b.submit(tid, now, args["queue"], args["priority"], args["run_at"], par, args["max_attempts"])
                elif op < 0.65:
                    qs = rng.choice([["x"], ["y"], ["x", "y"]])
                    got = a.lease("w", now, qs)
                    self.assertEqual(got and got[:2], b.lease(now, qs))
                    if got:
                        held.append(got[:2])
                elif held:
                    tid, tok = rng.choice(held)
                    if op < 0.75:
                        self.assertEqual(a.heartbeat(tid, tok, now), b.heartbeat(tid, tok, now))
                    elif op < 0.9:
                        self.assertEqual(a.succeed(tid, tok, now), b.succeed(tid, tok, now))
                    else:
                        again = rng.random() < 0.6
                        self.assertEqual(a.fail(tid, tok, now, retryable=again), b.fail(tid, tok, now, again))
                if op > 0.95:
                    self.assertEqual(a.expire(now), b.expire(now))
                for k, t in b.t.items():
                    st = a.status(k)
                    self.assertEqual((st["state"], st["attempt"], st["error"]), (t["state"], t["att"], t["err"]), k)


if __name__ == "__main__":
    unittest.main()
