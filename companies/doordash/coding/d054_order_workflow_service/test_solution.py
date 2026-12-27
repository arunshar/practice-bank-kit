import random
import unittest

from solution import OrderService, solve

NODES = [
    ("validate", "task", 0),
    ("charge", "task", 0),
    ("refund", "timeout_refund", 10),
    ("complete", "complete", 0),
]
EDGES = [("validate", "charge"), ("charge", "refund"), ("charge", "complete")]


def text_for(nodes, edges, order_id, start, ops):
    lines = [f"{len(nodes)} {len(edges)}"]
    lines += [f"{i} {t} {s}" for i, t, s in nodes]
    lines += [f"{a} {b}" for a, b in edges]
    lines += [f"{order_id} {start}", str(len(ops)), *ops]
    return "\n".join(lines) + "\n"


def make(nodes=NODES, edges=EDGES, start=100, waits=True):
    service = OrderService(waits)
    service.create_order("o", nodes, edges, start)
    return service


def done(service):
    return [i for i, s in service.node_statuses("o") if s == "SUCCEEDED"]


class SourceExample(unittest.TestCase):
    def test_source_example(self):
        text = text_for(NODES, EDGES, "order-1", 100, ["RUN 100", "GET", "RUN 111", "GET"])
        self.assertEqual(
            solve(text),
            "order-1 PROCESSING\n"
            "validate:SUCCEEDED charge:SUCCEEDED refund:PENDING complete:PENDING\n"
            "order-1 REFUNDED\n"
            "validate:SUCCEEDED charge:SUCCEEDED refund:SUCCEEDED complete:PENDING",
        )

    def test_second_example(self):
        text = text_for(NODES, EDGES, "order-2", 100, ["RUN 100", "RUN 110", "GET"])
        self.assertEqual(
            solve(text),
            "order-2 COMPLETED\n"
            "validate:SUCCEEDED charge:SUCCEEDED refund:PENDING complete:SUCCEEDED",
        )

    def test_written_rules_only_complete_in_the_first_run(self):
        text = text_for(NODES, EDGES, "order-1", 100, ["RUN 100", "GET", "RUN 111", "GET"])
        first = (
            "order-1 COMPLETED\n"
            "validate:SUCCEEDED charge:SUCCEEDED refund:PENDING complete:SUCCEEDED"
        )
        self.assertEqual(solve(text, False), first + "\n" + first)


class Rules(unittest.TestCase):
    def test_elapsed_equal_to_timeout_does_not_refund(self):
        for now, expected in ((110, "COMPLETED"), (111, "REFUNDED")):
            service = make()
            service.run("o", 100)
            service.run("o", now)
            self.assertEqual(service.order_status("o"), expected)

    def test_clock_starts_at_task_completion_not_at_start_time(self):
        service = make(start=0)
        service.run("o", 500)
        self.assertEqual(service.order_status("o"), "PROCESSING")
        service.run("o", 510)
        self.assertEqual(service.order_status("o"), "COMPLETED")

    def test_zero_timeout(self):
        nodes = [("a", "task", 0), ("r", "timeout_refund", 0), ("c", "complete", 0)]
        edges = [("a", "r"), ("a", "c")]
        for now, expected in ((100, "COMPLETED"), (101, "REFUNDED")):
            service = make(nodes, edges)
            service.run("o", 100)
            self.assertEqual(service.order_status("o"), "PROCESSING")
            service.run("o", now)
            self.assertEqual(service.order_status("o"), expected)

    def test_complete_without_predecessor(self):
        nodes = [("c", "complete", 0), ("a", "task", 0), ("r", "timeout_refund", 1)]
        service = make(nodes, [("a", "r")])
        service.run("o", 100)
        self.assertEqual(service.order_status("o"), "COMPLETED")
        self.assertEqual(done(service), ["c", "a"])

    def test_tasks_after_the_winner_run_and_loser_tasks_do_not(self):
        nodes = NODES + [("mail", "task", 0), ("thank", "task", 0), ("log", "task", 0)]
        edges = EDGES + [("refund", "mail"), ("complete", "thank"), ("mail", "log")]
        service = make(nodes, edges)
        service.run("o", 100)
        service.run("o", 200)
        self.assertEqual(done(service), ["validate", "charge", "refund", "mail", "log"])
        service = make(nodes, edges)
        service.run("o", 100)
        service.run("o", 101)
        service.run("o", 900)
        self.assertEqual(service.order_status("o"), "COMPLETED")
        self.assertEqual(done(service), ["validate", "charge", "complete", "thank"])

    def test_nothing_runs_before_a_run(self):
        service = make()
        self.assertEqual(service.order_status("o"), "PROCESSING")
        self.assertEqual(done(service), [])

    def test_two_orders_are_independent(self):
        service = OrderService()
        service.create_order("x", NODES, EDGES, 0)
        service.create_order("y", NODES, EDGES, 0)
        service.run("x", 0)
        service.run("x", 50)
        self.assertEqual(service.order_status("x"), "REFUNDED")
        self.assertEqual(service.order_status("y"), "PROCESSING")

    def test_repeated_edge_counts_once(self):
        service = make(edges=EDGES + EDGES)
        service.run("o", 100)
        self.assertEqual(done(service), ["validate", "charge"])

    def test_long_chain(self):
        size = 5000
        nodes = [(f"t{i}", "task", 0) for i in range(size)]
        nodes += [("r", "timeout_refund", 5), ("c", "complete", 0)]
        edges = [(f"t{i}", f"t{i + 1}") for i in range(size - 1)]
        edges += [(f"t{size - 1}", "r"), (f"t{size - 1}", "c")]
        service = make(nodes, edges)
        service.run("o", 100)
        service.run("o", 106)
        self.assertEqual(service.order_status("o"), "REFUNDED")


class Errors(unittest.TestCase):
    def test_bad_workflows(self):
        cases = {
            "repeated id": (NODES + [("charge", "task", 0)], EDGES),
            "unknown type": (NODES + [("x", "other", 0)], EDGES),
            "negative timeout": (NODES + [("x", "task", -1)], EDGES),
            "two complete": (NODES + [("x", "complete", 0)], EDGES),
            "two refund": (NODES + [("x", "timeout_refund", 0)], EDGES + [("charge", "x")]),
            "no complete": (NODES[:3], EDGES[:2]),
            "unknown source": (NODES, EDGES + [("nope", "charge")]),
            "unknown target": (NODES, EDGES + [("charge", "nope")]),
            "cycle": (NODES, EDGES + [("charge", "validate")]),
            "complete after refund": (NODES, EDGES + [("refund", "complete")]),
            "refund after complete": (NODES, EDGES + [("complete", "refund")]),
            "refund with two parents": (NODES, EDGES + [("validate", "refund")]),
            "refund with no parent": (NODES, [EDGES[0], EDGES[2]]),
            "refund task below complete": (
                NODES + [("x", "task", 0)],
                [EDGES[0], EDGES[2], ("complete", "x"), ("x", "refund")],
            ),
            "indirect dependency": (
                NODES + [("x", "task", 0)],
                EDGES + [("refund", "x"), ("x", "complete")],
            ),
        }
        for name, (nodes, edges) in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                make(nodes, edges)
        with self.assertRaises(ValueError):
            make(start=-1)

    def test_order_ids(self):
        service = make()
        with self.assertRaises(ValueError):
            service.create_order("o", NODES, EDGES, 0)
        with self.assertRaises(ValueError):
            service.run("missing", 200)
        with self.assertRaises(ValueError):
            service.describe("missing")

    def test_time_must_not_go_back(self):
        service = make()
        with self.assertRaises(ValueError):
            service.run("o", 99)
        service.run("o", 105)
        with self.assertRaises(ValueError):
            service.run("o", 104)

    def test_malformed_text(self):
        good = text_for(NODES, EDGES, "o", 100, ["GET"])
        self.assertTrue(solve(good).startswith("o PROCESSING"))
        arabic_one = "\u0661"
        for bad in (
            "",
            good.replace("GET", "STOP"),
            good + "GET",
            good.replace("\n1\nGET", "\n2\nGET"),
            good.replace("o 100", "o -100"),
            good.replace("o 100", f"o {arabic_one}00"),
            good.replace("4 3", "-4 3"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                solve(bad)


class Adversarial(unittest.TestCase):
    def test_same_time_twice_counts_as_two_runs(self):
        service = make()
        service.run("o", 100)
        self.assertEqual(service.order_status("o"), "PROCESSING")
        service.run("o", 100)
        self.assertEqual(service.order_status("o"), "COMPLETED")

    def test_huge_counts_with_short_input_fail_fast(self):
        for text in ("1000000000 0\na task 0", "4 1000000000", "0 0\no 0\n0"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_no_operations_and_non_ascii_ids(self):
        nodes = [("\u00e9:1", "task", 0), ("r", "timeout_refund", 0), ("c", "complete", 0)]
        edges = [("\u00e9:1", "r")]
        self.assertEqual(solve(text_for(nodes, edges, "o", 0, [])), "")
        self.assertIn("\u00e9:1:SUCCEEDED", solve(text_for(nodes, edges, "o", 0, ["RUN 0", "GET"])))


def brute(nodes, edges, times, waits):
    """Rescan every node until nothing changes."""
    kind = {i: t for i, t, _ in nodes}
    timeout = {i: s for i, _, s in nodes}
    before = {i: [a for a, b in edges if b == i] for i in kind}
    refund = next(i for i in kind if kind[i] == "timeout_refund")
    complete = next(i for i in kind if kind[i] == "complete")
    finished, status, snapshots = {}, "PROCESSING", []

    def ready(node):
        return node not in finished and all(p in finished for p in before[node])

    def tasks(now):
        changed = True
        while changed:
            changed = False
            for node in kind:
                if kind[node] == "task" and ready(node):
                    finished[node] = now
                    changed = True

    for now in times:
        old = set(finished)
        tasks(now)
        if status == "PROCESSING":
            if ready(refund) and now - finished[before[refund][0]] > timeout[refund]:
                finished[refund], status = now, "REFUNDED"
            elif ready(complete) and (not waits or all(p in old for p in before[complete])):
                finished[complete], status = now, "COMPLETED"
            tasks(now)
        snapshots.append(
            (status, [(i, "SUCCEEDED" if i in finished else "PENDING") for i in kind])
        )
    return snapshots


def random_workflow(rng):
    main = [f"t{i}" for i in range(rng.randint(1, 6))]
    nodes = [(t, "task", 0) for t in main]
    edges = [(main[i], main[j]) for j in range(len(main)) for i in range(j) if rng.random() < 0.4]
    nodes += [("r", "timeout_refund", rng.randint(0, 4)), ("c", "complete", 0)]
    edges.append((rng.choice(main), "r"))
    edges += [(t, "c") for t in main if rng.random() < 0.4]
    for i in range(rng.randint(0, 3)):
        nodes.append((f"after{i}", "task", 0))
        edges.append((rng.choice(["r", "c"]), f"after{i}"))
    rng.shuffle(nodes)
    rng.shuffle(edges)
    return nodes, edges


class Randomized(unittest.TestCase):
    def test_against_rescanning(self):
        rng = random.Random(54)
        outcomes = set()
        for trial in range(2000):
            nodes, edges = random_workflow(rng)
            waits = trial % 4 != 0
            times, now = [], 0
            for _ in range(rng.randint(1, 6)):
                now += rng.randint(0, 4)
                times.append(now)
            service = make(nodes, edges, 0, waits)
            got = []
            for t in times:
                service.run("o", t)
                got.append((service.order_status("o"), service.node_statuses("o")))
            self.assertEqual(got, brute(nodes, edges, times, waits), (nodes, edges, times))
            outcomes.add((waits, got[-1][0]))
        self.assertIn((True, "REFUNDED"), outcomes)
        self.assertIn((True, "COMPLETED"), outcomes)
        self.assertNotIn((False, "REFUNDED"), outcomes)


if __name__ == "__main__":
    unittest.main()
