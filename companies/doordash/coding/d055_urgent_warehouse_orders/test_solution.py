"""Tests for d055. They import only from the module `solution`."""
import contextlib
import io
import random
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from solution import PackPlan, main, pack_first, pack_first_serial, pack_first_within_deadline, solve


def as_input(warehouse, rows):
    return "\n".join([warehouse, str(len(rows))] + [f"{i} {e}" for i, e in rows]) + "\n"


def brute(rows, limit=2):
    """Sort everything by the ranking rule, then cut."""
    ranked = sorted((eta, order_id) for order_id, eta in rows if eta != -1)
    return [order_id for _, order_id in ranked[:limit]]


def table(etas):
    """list_orders and fetch_eta over a dict. An exception value is raised."""
    def fetch(order_id):
        value = etas[order_id]
        if isinstance(value, Exception):
            raise value
        return value
    return (lambda warehouse: list(etas)), fetch


SOURCE_ROWS = [("A", 30), ("B", 10), ("C", 20), ("D", 40), ("E", 15)]


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve("W1\n5\nA 30\nB 10\nC 20\nD 40\nE 15\n"), "B E")
        self.assertEqual(pack_first(SOURCE_ROWS), ["B", "E"])

    def test_own_examples(self):
        self.assertEqual(solve("W2\n4\no9 12\no10 12\no1 -1\no3 50"), "o10 o9")
        self.assertEqual(solve("W3\n2\nA -1\nB 0\n"), "B")
        self.assertEqual(solve("W4\n1\nA -1\n"), "")

    def test_ties_use_code_point_order(self):
        self.assertEqual(pack_first([("a", 5), ("Z", 5), ("b", 5)]), ["Z", "a"])
        self.assertEqual(pack_first([("A2", 1), ("A10", 1)]), ["A10", "A2"])

    def test_tie_for_second_place(self):
        self.assertEqual(pack_first([("c", 9), ("a", 1), ("b", 9)]), ["a", "b"])

    def test_eta_bounds_are_inclusive(self):
        self.assertEqual(pack_first([("x", 10**6), ("y", 0)]), ["y", "x"])
        for bad in (-2, 10**6 + 1, 1.0, True, None, "3"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pack_first([("x", bad)])

    def test_limit(self):
        self.assertEqual(pack_first(SOURCE_ROWS, 1), ["B"])
        self.assertEqual(pack_first(SOURCE_ROWS, 9), ["B", "E", "C", "A", "D"])
        self.assertEqual(pack_first([]), [])
        for bad in (0, -1, True, 2.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pack_first(SOURCE_ROWS, bad)

    def test_bad_ids(self):
        for rows in ([("A", 1), ("A", 2)], [("A", -1), ("A", 2)], [("", 1)], [("a b", 1)], [(7, 1)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                pack_first(rows)

    def test_malformed_input(self):
        bad = ["", "W1", "\n1\nA 1", "W1\n0\n", "W1\nx\nA 1", "W1\n-1\n", "W1\n2\nA 1",
               "W1\n1\nA 1\nB 2", "W1\n1\nA", "W1\n1\nA 1 2", "W1\n1\nA -2", "W1\n1\nA 1.5",
               "W1\n1\nA +3", "W1\n1\nA 1_0", "W1\n1\nA \u0663", "W1\n\u0661\nA 1",
               "W1\n1\nA 1000001"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_windows_line_ends_and_trailing_blanks(self):
        self.assertEqual(solve("W1\r\n2\r\nA 2\r\nB 1\r\n\r\n\r\n"), "B A")

    def test_largest_count(self):
        rows = [(f"o{i:06d}", 10**6 - i) for i in range(10**5)]
        self.assertEqual(solve(as_input("W", rows)), "o099999 o099998")
        with self.assertRaises(ValueError):
            solve(as_input("W", rows + [("extra", 1)]))

    def test_main_prints_one_line(self):
        for text, expected in (("W\n1\nA 4\n", "A\n"), ("W\n1\nA -1\n", "\n")):
            out = io.StringIO()
            with mock.patch.object(sys, "stdin", io.StringIO(text)), contextlib.redirect_stdout(out):
                main()
            self.assertEqual(out.getvalue(), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(1500):
            ids = rng.sample(["a", "b", "A", "B", "a1", "a10", "a2", "z", "_", "9"], rng.randint(1, 8))
            rows = [(order_id, rng.choice([-1, 0, 1, 2, 10**6])) for order_id in ids]
            limit = rng.randint(1, 4)
            self.assertEqual(pack_first(rows, limit), brute(rows, limit), rows)
            self.assertEqual(solve(as_input("W", rows)), " ".join(brute(rows)), rows)


class ServiceTests(unittest.TestCase):
    ETAS = {"A": 30, "F": RuntimeError("down"), "B": 10, "M": -1, "N": None, "X": -5,
            "S": "7", "T": True, "E": 15, "H": 10**6 + 1}
    EXPECTED = PackPlan(["B", "E"], ["F", "M", "N", "X", "S", "T", "H"])

    def setUp(self):
        self.pool = ThreadPoolExecutor(max_workers=8)
        self.release = threading.Event()  # lets stuck lookups finish at the end
        self.addCleanup(self.pool.shutdown)
        self.addCleanup(self.release.set)  # cleanups run last-in, first-out

    def run_both(self, list_orders, fetch, **kwargs):
        serial = pack_first_serial("W", list_orders, fetch, **kwargs)
        parallel = pack_first_within_deadline("W", list_orders, fetch, self.pool, 5.0, 3, **kwargs)
        self.assertEqual(serial, parallel)
        return serial

    def test_failures_are_reported_in_listed_order(self):
        self.assertEqual(self.run_both(*table(self.ETAS)), self.EXPECTED)

    def test_limit_and_empty_warehouse(self):
        self.assertEqual(self.run_both(*table({"A": 2, "B": 1}), limit=1).order_ids, ["B"])
        self.assertEqual(self.run_both(*table({})), PackPlan([], []))

    def test_warehouse_id_is_passed_on(self):
        seen = []
        def list_orders(warehouse):
            seen.append(warehouse)
            return []
        self.run_both(list_orders, lambda order_id: 1)
        self.assertEqual(seen, ["W", "W"])

    def test_list_failure_and_repeated_id_raise(self):
        def broken(warehouse):
            raise ConnectionError("no list")
        for list_orders, error in ((broken, ConnectionError), (lambda w: ["A", "A"], ValueError)):
            with self.assertRaises(error):
                pack_first_serial("W", list_orders, lambda o: 1)
            with self.assertRaises(error):
                pack_first_within_deadline("W", list_orders, lambda o: 1, self.pool, 1.0, 2)

    def test_bad_settings(self):
        list_orders, fetch = table({"A": 1})
        for deadline, in_flight, limit in ((0, 1, 2), (-1.0, 1, 2), (float("nan"), 1, 2),
                                           (1.0, 0, 2), (1.0, 1.5, 2), (1.0, 1, 0)):
            with self.subTest(settings=(deadline, in_flight, limit)), self.assertRaises(ValueError):
                pack_first_within_deadline("W", list_orders, fetch, self.pool,
                                           deadline, in_flight, limit)
        with self.assertRaises(ValueError):
            pack_first_serial("W", list_orders, fetch, 0)

    def test_lookups_overlap_up_to_the_limit(self):
        barrier = threading.Barrier(3, timeout=2.0)  # opens only if 3 run together
        lock = threading.Lock()
        active, peak = 0, 0
        def fetch(order_id):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
            try:
                barrier.wait()
                time.sleep(0.01)
                return int(order_id)
            finally:
                with lock:
                    active -= 1
        ids = [str(i) for i in range(9)]
        plan = pack_first_within_deadline("W", lambda w: ids, fetch, self.pool, 5.0, 3)
        self.assertEqual(plan, PackPlan(["0", "1"], []))
        self.assertEqual(peak, 3)

    def test_slow_lookup_is_dropped_at_the_deadline(self):
        started = []
        def fetch(order_id):
            started.append(order_id)
            if order_id.startswith("slow"):
                self.release.wait(5.0)
                return 0
            return {"A": 8, "B": 9}[order_id]
        ids = ["slow1", "A", "B", "slow2", "never"]
        begin = time.monotonic()
        plan = pack_first_within_deadline("W", lambda w: ids, fetch, self.pool, 0.2, 2)
        self.assertLess(time.monotonic() - begin, 2.0)
        self.assertEqual(plan, PackPlan(["A", "B"], ["slow1", "slow2", "never"]))
        self.assertNotIn("never", started)

    def test_queued_lookups_are_cancelled(self):
        started = []
        def fetch(order_id):
            started.append(order_id)
            self.release.wait(5.0)
            return 1
        small = ThreadPoolExecutor(max_workers=1)
        plan = pack_first_within_deadline("W", lambda w: ["A", "B", "C"], fetch, small, 0.1, 3)
        self.assertEqual(plan, PackPlan([], ["A", "B", "C"]))
        self.release.set()
        small.shutdown()
        self.assertEqual(started, ["A"])

    def test_huge_and_infinite_deadlines(self):
        def fetch(order_id):
            time.sleep(0.02)  # forces a real wait, which is where overflow happens
            return 1
        for deadline in (float("inf"), 1e300):
            with self.subTest(deadline=deadline):
                plan = pack_first_within_deadline(
                    "W", lambda w: ["B", "A"], fetch, self.pool, deadline, 2)
                self.assertEqual(plan, PackPlan(["A", "B"], []))

    def test_eta_zero_is_a_real_answer(self):
        self.assertEqual(self.run_both(*table({"B": 1, "A": 0, "C": 0})),
                         PackPlan(["A", "C"], []))

    def test_random_against_brute_force(self):
        rng = random.Random(550)
        for _ in range(100):
            ids = rng.sample("abcdefgh", rng.randint(0, 8))
            etas = {i: rng.choice([-1, 0, 1, 2, 3]) for i in ids}
            plan = self.run_both(*table(etas))
            self.assertEqual(plan.order_ids, brute(etas.items()))
            self.assertEqual(plan.unknown_ids, [i for i in ids if etas[i] == -1])


if __name__ == "__main__":
    unittest.main()
