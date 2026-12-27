"""Tests for d003. The HTTP tests need permission to open a local port, and they skip without it."""
import random
import threading
import unittest
import urllib.error
import urllib.request

from solution import (
    Action, MockNotifier, MockRefundApi, Order, OrdersApp, RefundRejected, RefundsApp, WorkflowApp,
    WorkflowEngine, WorkflowError, decide_refund_percent, http_transport, make_server, parse_workflow,
    percent_of, resolve_claim,
)

# These two texts are copies of the examples in question.md, so the tests do not depend on constants.
SOURCE = """
node start  start                     -> next:late
node late   late_over minutes=0       -> yes:refund no:end
node refund issue_refund percent=100  -> done:end
node end    end
"""
TIERED = """
# More than 30 minutes late pays everything back. Any smaller delay pays half.
node start   start                    -> next:late
node late    late_over minutes=0      -> yes:very no:end
node very    late_over minutes=30     -> yes:full no:half
node full    issue_refund percent=100 -> done:tell
node half    issue_refund percent=50  -> done:tell
node tell    notify                   -> done:end
node end     end
"""


def order(late, paid=2000, order_id="o1"):
    return Order(order_id, paid, 100, 100 + late)


def engine(text, api=None, notifier=None, extra=None):
    return WorkflowEngine(parse_workflow(text), api or MockRefundApi(), notifier or MockNotifier(), extra)


def amounts(api, order_id="o1"):
    return [refund.amount_cents for refund in api.refunds_for(order_id)]


class LosesReply:
    """Forwards to a real refund mock, then drops the first reply, like a network timeout."""

    def __init__(self, inner):
        self.inner, self.calls = inner, 0

    def issue(self, *args):
        self.calls += 1
        refund = self.inner.issue(*args)
        if self.calls == 1:
            raise TimeoutError("no reply")
        return refund


class ParserTests(unittest.TestCase):
    def test_source_workflow(self):
        flow = parse_workflow(SOURCE)
        self.assertEqual(flow.start, "start")
        self.assertEqual(list(flow.nodes), ["start", "late", "refund", "end"])
        self.assertEqual(dict(flow.nodes["late"].edges), {"yes": "refund", "no": "end"})
        self.assertEqual(dict(flow.nodes["refund"].params), {"percent": 100})
        self.assertEqual(flow.nodes["refund"].action, "issue_refund")

    def test_comments_tabs_blank_lines_crlf_and_line_order(self):
        text = "node z end # last\r\n\r\n\t# note\r\nnode\ta  start -> next:z\r\n"
        self.assertEqual(engine(text).run(order(5)).path, ("a", "z"))

    def test_bad_lines(self):
        good = "node a start -> next:z\nnode z end\n"
        parse_workflow(good)
        for line in ("step b end", "node b", "node b! end", "node é end", "node b act x -> done:z",
                     "node b act x= -> done:z", "node b act x=-1 -> done:z", "node b act x=٣ -> done:z",
                     "node b act x=1.5 -> done:z", "node b act x=1 x=2 -> done:z", "node b act ->",
                     "node b act -> done", "node b act -> done:", "node b act -> done:z done:a",
                     "node b act -> done:z -> no:z", "node a end"):
            with self.subTest(line=line), self.assertRaises(WorkflowError):
                parse_workflow(good + line)

    def test_error_names_the_line(self):
        with self.assertRaisesRegex(WorkflowError, "line 3"):
            parse_workflow("node a start -> next:z\nnode z end\nbad line here")

    def test_bad_shapes(self):
        cases = {
            "empty": "",
            "no start": "node z end",
            "two starts": "node a start -> next:z\nnode b start -> next:z\nnode z end",
            "two starts in one chain": "node a start -> next:b\nnode b start -> next:z\nnode z end",
            "unknown target": "node a start -> next:q\nnode z end",
            "step without an edge": "node a start -> next:b\nnode b notify",
            "end with an edge": "node a start -> next:z\nnode z end -> next:y\nnode y end",
            "unreachable": "node a start -> next:z\nnode b notify -> done:z\nnode z end",
            "self loop": "node a start -> next:b\nnode b late_over minutes=0 -> yes:b no:z\nnode z end",
            "back to start": "node a start -> next:b\nnode b late_over minutes=0 -> yes:a no:z\nnode z end",
            "longer cycle": "node a start -> next:b\nnode b late_over minutes=0 -> yes:c no:z\n"
                            "node c notify -> done:b\nnode z end",
        }
        for name, text in cases.items():
            with self.subTest(name), self.assertRaises(WorkflowError):
                parse_workflow(text)

    def test_shared_node_is_not_a_cycle(self):
        self.assertEqual(engine(TIERED).run(order(10)).path, ("start", "late", "very", "half", "tell", "end"))

    def test_deep_chain(self):
        n = 5000
        lines = ["node s start -> next:n0"]
        lines += [f"node n{i} notify -> done:n{i + 1}" for i in range(n)] + [f"node n{n} end"]
        self.assertEqual(len(engine("\n".join(lines)).run(order(0)).path), n + 2)


class EngineTests(unittest.TestCase):
    def test_source_late_order_gets_refund(self):
        api = MockRefundApi()
        result = engine(SOURCE, api).run(order(10))
        self.assertEqual((result.status, result.path, result.refund_cents, result.error),
                         ("completed", ("start", "late", "refund", "end"), 2000, None))
        self.assertEqual(amounts(api), [2000])

    def test_source_on_time_order_never_reaches_refund(self):
        for late in (0, -15):
            api = MockRefundApi()
            result = engine(SOURCE, api).run(order(late))
            self.assertEqual((result.path, result.refund_cents), (("start", "late", "end"), 0))
            self.assertEqual(amounts(api), [])

    def test_tier_boundaries(self):
        for late, expected in ((0, 0), (1, 1000), (30, 1000), (31, 2000)):
            api, notes = MockRefundApi(), MockNotifier()
            result = engine(TIERED, api, notes).run(order(late))
            self.assertEqual(result.refund_cents, expected, late)
            self.assertEqual(sum(amounts(api)), expected)
            self.assertEqual(notes.messages(), [f"Order o1: refund of {expected} cents"] if expected else [])

    def test_rounding_and_free_order(self):
        self.assertEqual([percent_of(c, 50) for c in (0, 1, 2, 3, 999)], [0, 1, 1, 2, 500])
        self.assertEqual([percent_of(149, 1), percent_of(150, 1), percent_of(777, 100)], [1, 2, 777])
        api = MockRefundApi()
        self.assertEqual(engine(SOURCE, api).run(order(10, paid=0)).status, "completed")
        self.assertEqual(amounts(api), [])

    def test_second_run_adds_no_refund_and_no_message(self):
        api, notes = MockRefundApi(), MockNotifier()
        flow = engine(TIERED, api, notes)
        self.assertEqual(flow.run(order(10)), flow.run(order(10)))
        self.assertEqual(amounts(api), [1000])
        self.assertEqual(len(notes.messages()), 1)

    def test_lost_reply_then_retry_pays_once(self):
        api, notes = MockRefundApi(), MockNotifier()
        flow = engine(TIERED, LosesReply(api), notes)
        first = flow.run(order(45))
        self.assertEqual((first.status, first.path[-1], first.refund_cents), ("failed", "full", 0))
        self.assertIn("TimeoutError", first.error)
        self.assertEqual(notes.messages(), [])
        self.assertEqual(flow.run(order(45)).status, "completed")
        self.assertEqual(amounts(api), [2000])

    def test_lost_reply_on_one_of_two_refunds(self):
        text = """node s start -> next:x
        node x issue_refund percent=30 -> done:y
        node y issue_refund percent=30 -> done:z
        node z end"""
        api = MockRefundApi()
        flow = engine(text, LosesReply(api))
        self.assertEqual((flow.run(order(5)).path, amounts(api)), (("s", "x"), [600]))
        # Equal amounts are still two refunds, so the retry must add the second one only.
        self.assertEqual((flow.run(order(5)).refund_cents, amounts(api)), (1200, [600, 600]))

    def test_two_orders_do_not_share_a_refund(self):
        api = MockRefundApi()
        flow = engine(SOURCE, api)
        flow.run(order(5, order_id="a"))
        flow.run(order(5, order_id="b"))
        self.assertEqual((amounts(api, "a"), amounts(api, "b")), ([2000], [2000]))

    def test_refunds_on_one_path_stay_within_paid_amount(self):
        text = """node s start -> next:x
        node x issue_refund percent=60 -> done:y
        node y issue_refund percent={} -> done:z
        node z end"""
        api = MockRefundApi()
        self.assertEqual(engine(text.format(40), api).run(order(5)).refund_cents, 2000)
        self.assertEqual(amounts(api), [1200, 800])
        api = MockRefundApi()
        result = engine(text.format(41), api).run(order(5))
        self.assertEqual((result.status, result.refund_cents, amounts(api)), ("failed", 1200, [1200]))

    def test_node_contract_is_checked_before_any_run(self):
        frame = "node a start -> next:b\nnode b {}\nnode y end\nnode z end"
        for body in ("teleport -> yes:y no:z", "late_over minutes=0 -> yes:y maybe:z",
                     "late_over -> yes:y no:z", "late_over minutes=0 percent=5 -> yes:y no:z",
                     "late_over minutes=0 -> yes:y no:z other:z"):
            with self.subTest(body), self.assertRaises(WorkflowError):
                engine(frame.format(body))
        for percent, ok in ((0, False), (1, True), (100, True), (101, False)):
            text = SOURCE.replace("percent=100", f"percent={percent}")
            if ok:
                engine(text)
            else:
                with self.assertRaises(WorkflowError):
                    engine(text)
        with self.assertRaises(WorkflowError):  # the late branch was forgotten
            engine("node a start -> next:b\nnode b late_over minutes=0 -> no:z\nnode z end")
        with self.assertRaises(WorkflowError):
            engine("node a start -> next:z\nnode z end minutes=1")

    def test_extra_action_and_uniform_errors(self):
        text = "node a start -> next:b\nnode b big_order -> yes:z no:z\nnode z end"

        def crash(ctx, params):
            raise KeyError("x")

        def run_with(handler):
            return engine(text, extra={"big_order": Action(handler, ("yes", "no"))}).run(order(0))

        self.assertEqual(run_with(lambda ctx, params: "yes").status, "completed")
        bad = run_with(crash)
        self.assertEqual((bad.status, bad.path), ("failed", ("a", "b")))
        self.assertIn("KeyError", bad.error)
        self.assertEqual(run_with(lambda ctx, params: "perhaps").status, "failed")

    def test_order_validation(self):
        for args in (("", 1, 0, 0), ("a/b", 1, 0, 0), (7, 1, 0, 0), ("a", -1, 0, 0), ("a", 1.5, 0, 0),
                     ("a", True, 0, 0), ("a", 1, None, 0), ("a", 1, 0, "9")):
            with self.subTest(args), self.assertRaises(ValueError):
                Order(*args)


class RefundApiTests(unittest.TestCase):
    def test_same_key(self):
        api = MockRefundApi()
        self.assertEqual(api.issue("k", "o1", 5, 10), api.issue("k", "o1", 5, 10))
        for args in (("k", "o1", 6, 10), ("k", "o2", 5, 10), ("k", "o1", 5, 11)):
            with self.assertRaises(RefundRejected):
                api.issue(*args)
        self.assertEqual(amounts(api), [5])

    def test_limit_and_bad_values(self):
        api = MockRefundApi()
        api.issue("a", "o1", 6, 10)
        with self.assertRaises(RefundRejected):
            api.issue("b", "o1", 5, 10)
        api.issue("b", "o1", 4, 10)  # a refused request does not use up its key
        for args in (("c", "o2", 0, 10), ("c", "o2", -5, 10), ("c", "o2", 1.0, 10), ("c", "o2", True, 10),
                     ("", "o2", 1, 10), (None, "o2", 1, 10), ("c", "", 1, 10)):
            with self.subTest(args), self.assertRaises(RefundRejected):
                api.issue(*args)
        self.assertEqual((amounts(api), amounts(api, "o2")), ([6, 4], []))

    def test_threads_cannot_pass_the_limit(self):
        api, refused = MockRefundApi(), []

        def ask(i):
            try:
                api.issue(f"k{i % 25}", "o1", 10, 100)
            except RefundRejected:
                refused.append(i)

        threads = [threading.Thread(target=ask, args=(i,)) for i in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(amounts(api), [10] * 10)
        self.assertEqual(len(refused), 30)


class VariantTests(unittest.TestCase):
    def test_rules(self):
        rules = [(30, 100), (0, 50)]
        self.assertEqual([decide_refund_percent(rules, m) for m in (-5, 0, 1, 30, 31)], [0, 0, 50, 50, 100])
        self.assertEqual(decide_refund_percent([(0, 50), (30, 100)], 60), 50)  # the first match wins
        self.assertEqual(decide_refund_percent([], 60), 0)
        self.assertEqual(decide_refund_percent(iter(rules), 31), 100)
        for rule in ((-1, 50), (0, 101), (0, -1)):
            with self.assertRaises(ValueError):
                decide_refund_percent([(0, 50), rule], 60)

    def test_claims(self):
        items = {"soup": 700, "rice": 300, "tea": 200}
        self.assertEqual(resolve_claim(1500, items, "never_arrived"), 1500)
        self.assertEqual(resolve_claim(1500, items, "missing_items", ["rice", "tea"]), 500)
        self.assertEqual(resolve_claim(1500, items, "missing_items", ["rice", "tea", "soup"]), 1500)
        self.assertEqual(resolve_claim(600, items, "missing_items", ["soup"]), 600)  # a discounted order
        self.assertEqual([resolve_claim(1500, items, "late", minutes_late=m) for m in (0, 1, 30, 31)],
                         [0, 750, 750, 1500])

    def test_bad_claims(self):
        for args in ((1500, {"a": 5}, "cold"), (1500, {"a": 5}, "missing_items"),
                     (1500, {"a": 5}, "missing_items", ["b"]), (1500, {"a": 5, "b": 5}, "missing_items", ["a", "a"]),
                     (1500, {"a": 5}, "late", ["a"]), (-1, {}, "never_arrived"), (5, {"a": -1}, "never_arrived")):
            with self.subTest(args), self.assertRaises(ValueError):
                resolve_claim(*args)


class RandomTests(unittest.TestCase):
    def test_random_dags_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(400):
            n = rng.randint(1, 8)
            steps, reached = [], {0}
            for i in range(n):  # edges only go to larger numbers, and node n is the end
                kind = rng.choice(["late", "refund"])
                value = rng.randint(0, 4) if kind == "late" else rng.randint(1, 60)
                targets = [rng.randint(i + 1, n) for _ in range(2 if kind == "late" else 1)]
                steps.append((kind, value, targets))
                if i in reached:
                    reached.update(targets)
            lines = ["node s start -> next:n0", f"node n{n} end"]
            for i, (kind, value, targets) in enumerate(steps):
                if i in reached and kind == "late":
                    lines.append(f"node n{i} late_over minutes={value} -> yes:n{targets[0]} no:n{targets[1]}")
                elif i in reached:
                    lines.append(f"node n{i} issue_refund percent={value} -> done:n{targets[0]}")
            rng.shuffle(lines)
            flow_text, late, paid = "\n".join(lines), rng.randint(-1, 5), rng.randint(0, 500)

            # Brute force: list every root-to-end path, then keep the one whose tests all hold.
            def paths(i):
                if i == n:
                    return [[]]
                kind, value, targets = steps[i]
                if kind == "refund":
                    return [[(i, None)] + rest for rest in paths(targets[0])]
                return ([[(i, True)] + rest for rest in paths(targets[0])]
                        + [[(i, False)] + rest for rest in paths(targets[1])])

            valid = [p for p in paths(0) if all(a is None or a == (late > steps[i][1]) for i, a in p)]
            self.assertEqual(len(valid), 1)
            expected_path, paid_out, status = ["s"], [], "completed"
            for i, answer in valid[0]:
                expected_path.append(f"n{i}")
                if answer is None:
                    amount = int(paid * steps[i][1] / 100 + 0.5)
                    if sum(paid_out) + amount > paid:
                        status = "failed"
                        break
                    if amount:
                        paid_out.append(amount)
            else:
                expected_path.append(f"n{n}")
            api = MockRefundApi()
            flow = engine(flow_text, api)
            for _ in range(2):  # the second run is a retry
                result = flow.run(order(late, paid))
                self.assertEqual((result.status, list(result.path), result.refund_cents),
                                 (status, expected_path, sum(paid_out)))
                self.assertEqual(amounts(api), paid_out)

    def test_rules_agree_with_tiered_workflow(self):
        for late in range(-5, 50):
            percent = decide_refund_percent([(30, 100), (0, 50)], late)
            self.assertEqual(engine(TIERED).run(order(late, paid=333)).refund_cents, percent_of(333, percent))


class ServiceTests(unittest.TestCase):
    """The three services wired together by direct calls, so no port is needed."""

    def setUp(self):
        self.orders = OrdersApp([order(0, order_id="ontime"), order(10, order_id="late")])
        self.refunds = RefundsApp()
        self.app = WorkflowApp(parse_workflow(TIERED), self.orders.handle, self.refunds.handle)

    def refunded(self, order_id):
        return [r["amount_cents"] for r in self.refunds.handle("GET", f"/refunds/{order_id}", None)[1]["refunds"]]

    def test_process_and_status(self):
        self.assertEqual(self.app.handle("GET", "/orders/late/status", None)[0], 404)
        for _ in range(2):
            status, body = self.app.handle("POST", "/orders/late/process", None)
            self.assertEqual((status, body["status"], body["refund_cents"]), (200, "completed", 1000))
        self.assertEqual(self.app.handle("GET", "/orders/late/status", None), (200, body))
        self.assertEqual(self.refunded("late"), [1000])
        self.assertEqual(self.app.handle("POST", "/orders/ontime/process", None)[1]["refund_cents"], 0)
        self.assertEqual(self.refunded("ontime"), [])

    def test_unknown_orders_and_routes(self):
        self.assertEqual(self.app.handle("POST", "/orders/nobody/process", None)[0], 404)
        self.assertEqual(self.app.handle("POST", "/orders/a?b/process", None)[0], 400)
        self.assertEqual(self.app.handle("GET", "/orders/late/process", None)[0], 404)
        self.assertEqual(self.orders.handle("POST", "/orders/late", None)[0], 404)

    def test_refund_route_checks_its_body(self):
        good = {"key": "k", "order_id": "x", "amount_cents": 5, "limit_cents": 5}
        self.assertEqual(self.refunds.handle("POST", "/refunds", good)[0], 200)
        self.assertEqual(self.refunds.handle("POST", "/refunds", {**good, "amount_cents": 4})[0], 409)
        for body in (None, [], {}, {**good, "extra": 1}):
            self.assertEqual(self.refunds.handle("POST", "/refunds", body)[0], 400)

    def test_refund_service_outage_then_retry(self):
        down = [True]

        def refunds(method, path, body):
            reply = self.refunds.handle(method, path, body)
            if down[0]:
                raise TimeoutError("reply lost")
            return reply

        app = WorkflowApp(parse_workflow(TIERED), self.orders.handle, refunds)
        self.assertEqual(app.handle("POST", "/orders/late/process", None)[0], 502)
        self.assertEqual(app.handle("GET", "/orders/late/status", None)[1]["status"], "failed")
        down[0] = False
        self.assertEqual(app.handle("POST", "/orders/late/process", None)[0], 200)
        self.assertEqual(app.handle("GET", "/orders/late/status", None)[1]["status"], "completed")
        self.assertEqual(self.refunded("late"), [1000])

    def test_order_service_outage(self):
        def orders(method, path, body):
            raise ConnectionError("refused")

        app = WorkflowApp(parse_workflow(TIERED), orders, self.refunds.handle)
        self.assertEqual(app.handle("POST", "/orders/late/process", None)[0], 503)


class HttpTests(unittest.TestCase):
    def launch(self, app):
        try:
            server = make_server(app)
        except PermissionError:
            self.skipTest("this machine does not allow local ports")
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_port}"
        return http_transport(self.url)

    def test_bodies_that_cannot_be_read_get_400(self):
        self.launch(RefundsApp())
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for body in (b"{", b"\xff", b"[" * 200_000):
            with self.subTest(body[:3]), self.assertRaises(urllib.error.HTTPError) as caught:
                opener.open(self.url + "/refunds", data=body, timeout=5)
            self.assertEqual(caught.exception.code, 400)
            caught.exception.close()

    def test_three_services_on_three_ports(self):
        orders = self.launch(OrdersApp([order(45, order_id="late")]))
        refunds = self.launch(RefundsApp())
        call = self.launch(WorkflowApp(parse_workflow(TIERED), orders, refunds))
        for _ in range(2):
            status, body = call("POST", "/orders/late/process", None)
            self.assertEqual((status, body["refund_cents"]), (200, 2000))
        self.assertEqual(call("GET", "/orders/late/status", None)[1]["status"], "completed")
        self.assertEqual(len(refunds("GET", "/refunds/late", None)[1]["refunds"]), 1)
        self.assertEqual(call("POST", "/orders/nobody/process", None)[0], 404)


if __name__ == "__main__":
    unittest.main()
