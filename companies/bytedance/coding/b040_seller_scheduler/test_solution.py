"""Tests for b040. The reference model below scans plain lists and shares no code with solution.py."""

import random
import unittest

from solution import (
    CancellableScheduler,
    HeapSellerTaskScheduler,
    LateTurnEndScheduler,
    SellerTaskScheduler,
)

# These three classes must behave the same on every input of the base problem.
BASE_CLASSES = (SellerTaskScheduler, HeapSellerTaskScheduler, CancellableScheduler)
ALL_CLASSES = BASE_CLASSES + (LateTurnEndScheduler,)


def make_task(task_id, seller_id, tier, priority):
    return {"task_id": task_id, "seller_id": seller_id, "tier": tier, "priority": priority}


def run_script(scheduler, script):
    """A tuple adds a task, and a number n makes n process calls. Return all results."""
    results = []
    for step in script:
        if isinstance(step, tuple):
            scheduler.receive_task(make_task(*step))
        else:
            results.extend(scheduler.process_next_task() for _ in range(step))
    return results


class BruteForce:
    """Every choice is a scan. A join stamp per seller stands in for the rotation."""

    def __init__(self, late=False, quotas=None):
        self.late = late
        self.quotas = quotas or {"VIP": 2, "STANDARD": 1}
        self.tasks = []  # [task_id, seller_id, priority] in arrival order
        self.stamp = {}
        self.tier = {}
        self.clock = 0
        self.current = None  # the seller in an open turn, in a list so that None is a valid ID
        self.used = 0
        self.limit = 0

    def _has_work(self, seller_id):
        return any(seller == seller_id for _, seller, _ in self.tasks)

    def _join(self, seller_id):
        self.clock += 1
        self.stamp[seller_id] = self.clock

    def _close_turn_if_over(self):
        if self.current is None:
            return
        seller_id = self.current[0]
        if not self._has_work(seller_id):
            del self.stamp[seller_id]
            self.current = None
        elif self.used == self.limit:
            self._join(seller_id)
            self.current = None

    def receive_task(self, task):
        seller_id = task["seller_id"]
        if seller_id not in self.stamp:
            self._join(seller_id)
        self.tier[seller_id] = task["tier"]
        self.tasks.append([task["task_id"], seller_id, task["priority"]])

    def cancel_task(self, task_id):
        for index, (stored, seller_id, _) in enumerate(self.tasks):
            if stored == task_id:
                del self.tasks[index]
                if not self._has_work(seller_id):
                    del self.stamp[seller_id]
                    if self.current == [seller_id]:
                        self.current = None
                return True
        return False

    def process_next_task(self):
        if self.late:
            self._close_turn_if_over()
        if not self.tasks:
            return None
        if self.current is None:
            self.current = [min(self.stamp, key=self.stamp.get)]
            self.used = 0
            self.limit = self.quotas[self.tier[self.current[0]]]
        seller_id = self.current[0]
        # min keeps the first of equal priorities, and the list is in arrival order.
        best = min((t for t in self.tasks if t[1] == seller_id), key=lambda t: t[2])
        self.tasks.remove(best)
        self.used += 1
        if not self.late:
            self._close_turn_if_over()
        return seller_id, best[0]


# The examples of question.md as scripts.
EXAMPLE_1 = [
    ("a1", "A", "VIP", 3), ("b1", "B", "STANDARD", 2), ("a2", "A", "VIP", 1),
    ("a3", "A", "VIP", 1), ("b2", "B", "STANDARD", 1), 6,
]
EXAMPLE_2 = [
    ("a1", "A", "VIP", 2), ("b1", "B", "STANDARD", 2), ("b2", "B", "STANDARD", 2), 1,
    ("a2", "A", "VIP", 1), 4,
]
EXAMPLE_3 = [
    ("a1", "A", "VIP", 1), ("a2", "A", "VIP", 1), ("a3", "A", "VIP", 1), 2,
    ("b1", "B", "STANDARD", 1), 3,
]
EXAMPLE_4 = [
    ("a1", "A", "VIP", 1), ("a2", "A", "VIP", 1), ("a3", "A", "VIP", 1),
    ("b1", "B", "STANDARD", 1), ("b2", "B", "STANDARD", 1), 1,
    ("a4", "A", "STANDARD", 1), 6,
]


class BaseProblemTests(unittest.TestCase):
    def check(self, script, expected, classes=BASE_CLASSES):
        for cls in classes:
            with self.subTest(cls=cls.__name__):
                self.assertEqual(run_script(cls(), script), expected)

    def test_example_1_two_tiers_and_equal_priorities(self):
        expected = [("A", "a2"), ("A", "a3"), ("B", "b2"), ("A", "a1"), ("B", "b1"), None]
        self.check(EXAMPLE_1, expected, ALL_CLASSES)

    def test_example_2_seller_that_ran_out_rejoins_at_the_back(self):
        self.check(EXAMPLE_2, [("A", "a1"), ("B", "b1"), ("A", "a2"), ("B", "b2"), None])

    def test_example_3_sole_seller_rejoins_before_a_newcomer(self):
        self.check(EXAMPLE_3, [("A", "a1"), ("A", "a2"), ("A", "a3"), ("B", "b1"), None])

    def test_example_4_tier_change_counts_from_the_next_turn(self):
        expected = [("A", "a1"), ("A", "a2"), ("B", "b1"), ("A", "a3"), ("B", "b2"), ("A", "a4"), None]
        self.check(EXAMPLE_4, expected, ALL_CLASSES)

    def test_empty_scheduler_returns_none_again_and_again(self):
        self.check([3], [None] * 3, ALL_CLASSES)

    def test_work_after_none(self):
        script = [1, ("a1", "A", "VIP", 1), 2, ("a2", "A", "VIP", 1), 2]
        self.check(script, [None, ("A", "a1"), None, ("A", "a2"), None], ALL_CLASSES)

    def test_unused_quota_does_not_pass_to_the_next_seller(self):
        # A uses one of two. B must still get exactly one task before C.
        script = [
            ("a1", "A", "VIP", 1), ("b1", "B", "STANDARD", 1), ("b2", "B", "STANDARD", 1),
            ("c1", "C", "STANDARD", 1), 4,
        ]
        self.check(script, [("A", "a1"), ("B", "b1"), ("C", "c1"), ("B", "b2")], ALL_CLASSES)

    def test_leftover_quota_does_not_shorten_the_next_vip_turn(self):
        script = [
            ("a1", "A", "VIP", 1), ("b1", "B", "VIP", 1), ("b2", "B", "VIP", 1),
            ("b3", "B", "VIP", 1), ("c1", "C", "STANDARD", 1), 5,
        ]
        expected = [("A", "a1"), ("B", "b1"), ("B", "b2"), ("C", "c1"), ("B", "b3")]
        self.check(script, expected, ALL_CLASSES)

    def test_upgrade_before_the_turn_starts_counts_at_once(self):
        # The turn of A starts at its first process call, so the VIP tier already counts.
        script = [
            ("a1", "A", "STANDARD", 1), ("b1", "B", "STANDARD", 1), ("a2", "A", "VIP", 1), 3,
        ]
        self.check(script, [("A", "a1"), ("A", "a2"), ("B", "b1")], ALL_CLASSES)

    def test_new_high_priority_task_is_used_inside_the_open_turn(self):
        script = [
            ("a1", "A", "VIP", 2), ("a2", "A", "VIP", 2), ("b1", "B", "STANDARD", 1), 1,
            ("a3", "A", "VIP", 1), 3,
        ]
        self.check(script, [("A", "a1"), ("A", "a3"), ("B", "b1"), ("A", "a2")], ALL_CLASSES)

    def test_downgrade_after_the_quota_counts_in_the_next_turn(self):
        # A used its VIP turn. The new tier must shorten the very next turn of A.
        script = [
            ("a1", "A", "VIP", 1), ("a2", "A", "VIP", 1), ("a3", "A", "VIP", 1),
            ("b1", "B", "STANDARD", 1), ("b2", "B", "STANDARD", 1), 2,
            ("a4", "A", "STANDARD", 1), 5,
        ]
        expected = [("A", "a1"), ("A", "a2"), ("B", "b1"), ("A", "a3"), ("B", "b2"), ("A", "a4"), None]
        self.check(script, expected, ALL_CLASSES)

    def test_seller_priority_does_not_change_the_rotation(self):
        script = [("a1", "A", "STANDARD", 3), ("b1", "B", "VIP", 1), 2]
        self.check(script, [("A", "a1"), ("B", "b1")], ALL_CLASSES)

    def test_ids_that_cannot_be_compared(self):
        script = [(7, None, "VIP", 1), ("x", None, "VIP", 1), ((1, 2), 0, "VIP", 1), 4]
        self.check(script, [(None, 7), (None, "x"), (0, (1, 2)), None], ALL_CLASSES)

    def test_an_id_can_be_reused_after_processing(self):
        script = [("t", "A", "VIP", 1), 1, ("t", "B", "VIP", 1), 2]
        self.check(script, [("A", "t"), ("B", "t"), None], ALL_CLASSES)

    def test_many_tasks_of_one_seller(self):
        n = 30_000
        script = [(i, "A", "VIP", i % 3 + 1) for i in range(n)] + [n + 1]
        expected = [("A", i) for i in sorted(range(n), key=lambda i: i % 3)] + [None]
        self.check(script, expected, ALL_CLASSES)


class ValidationTests(unittest.TestCase):
    def assert_rejected(self, cls, task, error=ValueError):
        """The bad task raises, and the scheduler then behaves as if it never came."""
        scheduler = cls()
        scheduler.receive_task(make_task("a1", "A", "VIP", 2))
        with self.assertRaises(error):
            scheduler.receive_task(task)
        self.assertEqual(run_script(scheduler, [2]), [("A", "a1"), None])

    def test_bad_priorities(self):
        for cls in (SellerTaskScheduler, LateTurnEndScheduler, CancellableScheduler):
            for priority in (0, -1, 4, True, 1.0, "1", None):
                with self.subTest(cls=cls.__name__, priority=priority):
                    self.assert_rejected(cls, make_task("z", "Z", "VIP", priority))

    def test_bad_priorities_of_the_heap_variant(self):
        for priority in (True, 1.5, float("nan"), "1", None):
            with self.subTest(priority=priority):
                self.assert_rejected(HeapSellerTaskScheduler, make_task("z", "Z", "VIP", priority))

    def test_bad_tiers(self):
        for cls in ALL_CLASSES:
            for tier in ("vip", "GOLD", "", None, ["VIP"]):
                with self.subTest(cls=cls.__name__, tier=tier):
                    self.assert_rejected(cls, make_task("z", "Z", tier, 1))

    def test_missing_keys(self):
        for cls in ALL_CLASSES:
            for key in ("task_id", "seller_id", "tier", "priority"):
                with self.subTest(cls=cls.__name__, key=key):
                    task = make_task("z", "Z", "VIP", 1)
                    del task[key]
                    self.assert_rejected(cls, task)

    def test_a_queued_id_is_rejected_for_the_same_and_another_seller(self):
        for cls in ALL_CLASSES:
            for seller_id in ("A", "B"):
                with self.subTest(cls=cls.__name__, seller_id=seller_id):
                    self.assert_rejected(cls, make_task("a1", seller_id, "STANDARD", 1))

    def test_a_rejected_task_does_not_change_the_tier(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                scheduler = cls()
                run_script(scheduler, [
                    ("a1", "A", "VIP", 1), ("a2", "A", "VIP", 1), ("b1", "B", "STANDARD", 1)])
                with self.assertRaises(ValueError):
                    scheduler.receive_task(make_task("a1", "A", "STANDARD", 1))
                self.assertEqual(run_script(scheduler, [3]), [("A", "a1"), ("A", "a2"), ("B", "b1")])

    def test_unhashable_ids(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                # A set needs its own case, because `{1} in some_set` raises no error.
                for bad in ([1], {1}, {"k": 1}):
                    self.assert_rejected(cls, make_task(bad, "Z", "VIP", 1), TypeError)
                    self.assert_rejected(cls, make_task("z", bad, "VIP", 1), TypeError)
                    self.assert_rejected(cls, make_task(bad, "A", "VIP", 1), TypeError)

    def test_bad_quota_tables(self):
        for cls in ALL_CLASSES:
            for quotas in ({}, {"VIP": 0}, {"VIP": -1}, {"VIP": True}, {"VIP": 1.5}):
                with self.subTest(cls=cls.__name__, quotas=quotas):
                    with self.assertRaises(ValueError):
                        cls(quotas)


class VariantTests(unittest.TestCase):
    def test_custom_quotas(self):
        quotas = {"GOLD": 3, "BASIC": 1}
        script = [(f"g{i}", "G", "GOLD", 1) for i in range(4)]
        script += [(f"b{i}", "B", "BASIC", 1) for i in range(2)] + [7]
        expected = [("G", "g0"), ("G", "g1"), ("G", "g2"), ("B", "b0"), ("G", "g3"), ("B", "b1"), None]
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                scheduler = cls(quotas)
                quotas_before = dict(quotas)
                self.assertEqual(run_script(scheduler, script), expected)
                self.assertEqual(quotas, quotas_before)
                with self.assertRaises(ValueError):
                    scheduler.receive_task(make_task("v", "V", "VIP", 1))

    def test_heap_variant_takes_any_integer(self):
        script = [("a", "A", "VIP", 10**12), ("b", "A", "VIP", 0), ("c", "A", "VIP", -5),
                  ("d", "A", "VIP", 0), 5]
        self.assertEqual(run_script(HeapSellerTaskScheduler(), script),
                         [("A", "c"), ("A", "b"), ("A", "d"), ("A", "a"), None])

    def test_late_end_keeps_the_rest_of_the_quota(self):
        self.assertEqual(run_script(LateTurnEndScheduler(), EXAMPLE_2),
                         [("A", "a1"), ("A", "a2"), ("B", "b1"), ("B", "b2"), None])

    def test_late_end_puts_the_newcomer_first(self):
        self.assertEqual(run_script(LateTurnEndScheduler(), EXAMPLE_3),
                         [("A", "a1"), ("A", "a2"), ("B", "b1"), ("A", "a3"), None])

    def test_late_end_when_the_quota_and_the_tasks_end_together(self):
        script = [("a1", "A", "STANDARD", 1), 1, ("a2", "A", "STANDARD", 1),
                  ("b1", "B", "STANDARD", 1), 3]
        self.assertEqual(run_script(LateTurnEndScheduler(), script),
                         [("A", "a1"), ("B", "b1"), ("A", "a2"), None])
        self.assertEqual(run_script(SellerTaskScheduler(), script),
                         [("A", "a1"), ("A", "a2"), ("B", "b1"), None])

    def test_example_5_cancel(self):
        scheduler = CancellableScheduler()
        run_script(scheduler, [("a1", "A", "VIP", 1), ("a2", "A", "VIP", 1),
                               ("b1", "B", "VIP", 1), ("b2", "B", "VIP", 1), ("b3", "B", "VIP", 1)])
        self.assertEqual(scheduler.process_next_task(), ("A", "a1"))
        self.assertTrue(scheduler.cancel_task("a2"))  # A runs out inside its turn
        self.assertFalse(scheduler.cancel_task("a2"))
        self.assertFalse(scheduler.cancel_task("a1"))  # it was already processed
        run_script(scheduler, [("a3", "A", "VIP", 1)])  # A rejoins behind B
        self.assertEqual(run_script(scheduler, [5]),
                         [("B", "b1"), ("B", "b2"), ("A", "a3"), ("B", "b3"), None])

    def test_cancel_does_not_use_quota(self):
        scheduler = CancellableScheduler()
        run_script(scheduler, [("a1", "A", "VIP", 1), ("a2", "A", "VIP", 1),
                               ("a3", "A", "VIP", 1), ("b1", "B", "STANDARD", 1), 1])
        self.assertTrue(scheduler.cancel_task("a2"))
        self.assertEqual(run_script(scheduler, [3]), [("A", "a3"), ("B", "b1"), None])

    def test_cancel_of_a_waiting_seller_keeps_the_open_turn(self):
        scheduler = CancellableScheduler()
        run_script(scheduler, [("a1", "A", "VIP", 1), ("a2", "A", "VIP", 1), ("a3", "A", "VIP", 1),
                               ("b1", "B", "STANDARD", 1), ("c1", "C", "STANDARD", 1), 1])
        self.assertTrue(scheduler.cancel_task("b1"))
        self.assertEqual(run_script(scheduler, [4]),
                         [("A", "a2"), ("C", "c1"), ("A", "a3"), None])

    def test_cancel_with_falsy_ids_resets_the_turn(self):
        # Seller 0 leaves in the middle of its turn, so the VIP seller "" gets a full turn.
        scheduler = CancellableScheduler()
        run_script(scheduler, [(0, 0, "VIP", 1), (None, 0, "VIP", 1), ("", "", "VIP", 1),
                               ("x", "", "VIP", 1), ("y", "", "VIP", 1),
                               ("z", None, "STANDARD", 1), 1])
        self.assertTrue(scheduler.cancel_task(None))
        self.assertEqual(run_script(scheduler, [5]),
                         [("", ""), ("", "x"), (None, "z"), ("", "y"), None])

    def test_cancel_before_the_turn_starts(self):
        scheduler = CancellableScheduler()
        run_script(scheduler, [("a1", "A", "VIP", 1), ("b1", "B", "VIP", 3),
                               ("b2", "B", "VIP", 2), ("a2", "A", "VIP", 1)])
        self.assertTrue(scheduler.cancel_task("a1"))
        self.assertTrue(scheduler.cancel_task("a2"))
        self.assertEqual(run_script(scheduler, [("a3", "A", "STANDARD", 1), 4]),
                         [("B", "b2"), ("B", "b1"), ("A", "a3"), None])

    def test_cancelled_id_can_be_reused(self):
        scheduler = CancellableScheduler()
        run_script(scheduler, [("t", "A", "VIP", 1)])
        self.assertTrue(scheduler.cancel_task("t"))
        self.assertEqual(run_script(scheduler, [1, ("t", "B", "VIP", 3), 2]), [None, ("B", "t"), None])


class RandomTests(unittest.TestCase):
    def run_pair(self, rng, scheduler, model, tiers, steps, with_cancel=False):
        """Few sellers and a low backlog make sellers run out and come back often."""
        sellers = ["S%d" % i for i in range(rng.randint(1, 4))]
        fixed = {seller: rng.choice(tiers) for seller in sellers}
        changing = rng.random() < 0.5
        receive_share = rng.choice((0.35, 0.5, 0.65))
        next_id = 0
        for _ in range(steps):
            roll = rng.random()
            if with_cancel and roll < 0.15 and next_id:
                task_id = rng.randrange(max(0, next_id - 6), next_id)
                self.assertEqual(scheduler.cancel_task(task_id), model.cancel_task(task_id))
            elif rng.random() < receive_share:
                seller = rng.choice(sellers)
                tier = rng.choice(tiers) if changing else fixed[seller]
                task = make_task(next_id, seller, tier, rng.randint(1, 3))
                next_id += 1
                scheduler.receive_task(task)
                model.receive_task(task)
            else:
                self.assertEqual(scheduler.process_next_task(), model.process_next_task())
        while True:
            expected = model.process_next_task()
            self.assertEqual(scheduler.process_next_task(), expected)
            if expected is None:
                return

    def test_base_classes_match_brute_force(self):
        rng = random.Random(40)
        for _ in range(250):
            for cls in BASE_CLASSES:
                self.run_pair(rng, cls(), BruteForce(), ["VIP", "STANDARD"], rng.randint(1, 50))

    def test_late_variant_matches_brute_force(self):
        rng = random.Random(41)
        for _ in range(400):
            self.run_pair(rng, LateTurnEndScheduler(), BruteForce(late=True),
                          ["VIP", "STANDARD"], rng.randint(1, 50))

    def test_cancel_matches_brute_force(self):
        rng = random.Random(42)
        for _ in range(500):
            self.run_pair(rng, CancellableScheduler(), BruteForce(),
                          ["VIP", "STANDARD"], rng.randint(1, 60), with_cancel=True)

    def test_custom_quotas_match_brute_force(self):
        rng = random.Random(43)
        for _ in range(150):
            quotas = {"X": rng.randint(1, 4), "Y": rng.randint(1, 4), "Z": rng.randint(1, 4)}
            for cls in ALL_CLASSES:
                model = BruteForce(cls is LateTurnEndScheduler, quotas)
                self.run_pair(rng, cls(quotas), model, ["X", "Y", "Z"], rng.randint(1, 50))

    def test_a_joining_seller_waits_at_most_one_turn_per_seller_ahead(self):
        rng = random.Random(44)
        for _ in range(200):
            scheduler = SellerTaskScheduler()
            ahead = rng.randint(0, 5)
            next_id = 0
            for seller in range(ahead):
                for _ in range(rng.randint(1, 5)):
                    tier = "VIP" if seller % 2 else "STANDARD"
                    scheduler.receive_task(make_task(next_id, seller, tier, rng.randint(1, 3)))
                    next_id += 1
            scheduler.receive_task(make_task("late", "new", "STANDARD", 3))
            results = []
            while ("new", "late") not in results:
                results.append(scheduler.process_next_task())
                # Sellers ahead keep getting urgent work, and it must not hold the newcomer back.
                if ahead:
                    seller = rng.randrange(ahead)
                    scheduler.receive_task(
                        make_task(next_id, seller, "VIP" if seller % 2 else "STANDARD", 1))
                    next_id += 1
                self.assertLessEqual(len(results), 2 * ahead + 1)


if __name__ == "__main__":
    unittest.main()
