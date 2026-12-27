"""Tests for n005. A strict fake model stands in for the API, so nothing here uses the network."""
import json
import random
import threading
import unittest
from fractions import Fraction

from solution import (AgentResult, PlanError, Tool, ToolError, evaluate_agent, execute_plan,
                      make_batch_price_tool, make_price_tool, run_agent, run_one_turn)

BOOK = {
    "ACME": {"2026-10-01": 15000, "2026-10-02": 15300, "2026-10-05": 14900},
    "BOLT": {"2026-10-01": 8000, "2026-10-02": 8400, "2026-10-05": 8820},
    "CRUX": {"2026-10-01": 22000, "2026-10-02": 21500},
}
D1, D2, D5 = "2026-10-01", "2026-10-02", "2026-10-05"
SCHEMA = {
    "type": "object",
    "properties": {"ticker": {"type": "string"}, "date": {"type": "string"}},
    "required": ["ticker", "date"],
    "additionalProperties": False,
}


def lookup(ticker, date):
    if ticker not in BOOK or date not in BOOK[ticker]:
        raise ToolError(f"no data for {ticker} {date}")
    return {"close_cents": BOOK[ticker][date]}


def price_tool(run=lookup, name="get_stock_price"):
    return Tool(name, "Get one close in cents.", SCHEMA, run)


def text(value):
    return {"type": "text", "text": value}


def call(call_id, ticker="ACME", date=D1, name="get_stock_price"):
    return {"type": "tool_use", "id": call_id, "name": name, "input": {"ticker": ticker, "date": date}}


def reply(reason, *content):
    return {"stop_reason": reason, "content": list(content)}


def check_transcript(messages):
    """Apply the rules that the real API enforces on tool blocks."""
    assert messages[0]["role"] == "user", "the first message must be a user message"
    for i, message in enumerate(messages):
        content = message["content"]
        blocks = content if isinstance(content, list) else []
        asked = [b["id"] for b in blocks if b["type"] == "tool_use"]
        answered = [b["tool_use_id"] for b in blocks if b["type"] == "tool_result"]
        if asked:
            assert message["role"] == "assistant"
            assert i + 1 < len(messages), "a tool_use has no result"
            after = messages[i + 1]
            assert after["role"] == "user"
            assert [b["tool_use_id"] for b in after["content"]] == asked, "results do not match the calls"
        if answered:
            assert message["role"] == "user"
            before = [b["id"] for b in messages[i - 1]["content"] if b["type"] == "tool_use"]
            assert answered == before, "a result has no matching call"


class Scripted:
    """A fake model that gives fixed replies and checks each request."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def __call__(self, request):
        check_transcript(request["messages"])
        self.requests.append(request)
        return self.replies[len(self.requests) - 1]


def results_of(message):
    return [(b["content"], b.get("is_error", False)) for b in message["content"]]


class TestLoop(unittest.TestCase):
    def test_example_1_single_call(self):
        model = Scripted(reply("tool_use", call("t1", "ACME", D2)),
                         reply("end_turn", text("ACME closed at 15300 cents.")))
        r = run_agent("What did ACME close at on 2026-10-02?", model, [price_tool()], system="S")
        self.assertEqual((r.answer, r.status, r.turns, r.tool_calls),
                         ("ACME closed at 15300 cents.", "done", 2, 1))
        first = model.requests[0]
        self.assertEqual(first["system"], "S")
        self.assertEqual(first["messages"],
                         [{"role": "user", "content": "What did ACME close at on 2026-10-02?"}])
        self.assertEqual(first["tools"], [{"name": "get_stock_price", "description": "Get one close in cents.",
                                           "input_schema": SCHEMA}])
        self.assertEqual([m["role"] for m in r.messages], ["user", "assistant", "user", "assistant"])
        self.assertEqual(json.loads(r.messages[2]["content"][0]["content"]), {"close_cents": 15300})

    def test_example_2_dependent_calls(self):
        model = Scripted(
            reply("tool_use", call("a", "ACME", D1), call("b", "ACME", D5),
                  call("c", "BOLT", D1), call("d", "BOLT", D5)),
            reply("tool_use", text("BOLT rose more."), call("e", "BOLT", D2)),
            reply("end_turn", text("BOLT rose more, and it closed at 8400 cents.")))
        r = run_agent("Which rose more?", model, [price_tool()])
        self.assertEqual((r.status, r.turns, r.tool_calls), ("done", 3, 5))
        self.assertEqual([json.loads(c)["close_cents"] for c, _ in results_of(r.messages[2])],
                         [15000, 14900, 8000, 8820])

    def test_example_3_error_then_repair(self):
        model = Scripted(reply("tool_use", call("a", "ACNE", D1)),
                         reply("tool_use", call("b", "ACME", D1)),
                         reply("end_turn", text("15000 cents.")))
        r = run_agent("ACNE price?", model, [price_tool()])
        self.assertEqual(results_of(r.messages[2]), [("no data for ACNE " + D1, True)])
        self.assertEqual((r.status, r.turns, r.tool_calls), ("done", 3, 2))

    def test_no_tool_needed(self):
        r = run_agent("Hi", Scripted(reply("end_turn", text("Hel"), text("lo"))), [])
        self.assertEqual((r.answer, r.status, r.turns, r.tool_calls), ("Hello", "done", 1, 0))
        r = run_agent("Hi", Scripted(reply("stop_sequence", text("Hello"))), [])
        self.assertEqual(r.status, "done")

    def test_whole_content_is_kept(self):
        content = [{"type": "thinking", "thinking": "", "signature": "sig"}, text("Checking."), call("a")]
        model = Scripted(reply("tool_use", *content), reply("end_turn", text("ok")))
        run_agent("q", model, [price_tool()])
        self.assertEqual(model.requests[1]["messages"][1], {"role": "assistant", "content": content})

    def test_requests_are_not_edited_later(self):
        model = Scripted(reply("tool_use", call("a")), reply("end_turn", text("ok")))
        run_agent("q", model, [price_tool()])
        self.assertEqual([len(r["messages"]) for r in model.requests], [1, 3])

    def test_one_failure_does_not_lose_the_others(self):
        def run(ticker, date):
            if ticker == "BOOM":
                raise KeyError("secret path")
            return lookup(ticker, date)
        bad_type = {"type": "tool_use", "id": "d", "name": "get_stock_price", "input": {"ticker": 5, "date": D1}}
        missing = {"type": "tool_use", "id": "e", "name": "get_stock_price", "input": {"ticker": "ACME"}}
        extra = {"type": "tool_use", "id": "f", "name": "get_stock_price",
                 "input": {"ticker": "ACME", "date": D1, "x": 1}}
        not_dict = {"type": "tool_use", "id": "g", "name": "get_stock_price", "input": "ACME"}
        model = Scripted(reply("tool_use", call("a"), call("b", "BOOM"), call("c", name="nope"),
                               bad_type, missing, extra, not_dict, call("h", "BOLT")),
                         reply("end_turn", text("ok")))
        r = run_agent("q", model, [price_tool(run)])
        rows = results_of(r.messages[2])
        self.assertEqual([e for _, e in rows], [False, True, True, True, True, True, True, False])
        self.assertNotIn("secret", rows[1][0])
        self.assertIn("KeyError", rows[1][0])
        self.assertIn("get_stock_price", rows[2][0])
        self.assertIn("ticker", rows[3][0])
        self.assertIn("date", rows[4][0])
        self.assertIn("x", rows[5][0])
        self.assertEqual(r.tool_calls, 8)

    def test_a_boolean_is_not_an_integer(self):
        schema = {"type": "object", "properties": {"days": {"type": "integer"}}, "required": ["days"]}
        tool = Tool("wait", "Count days.", schema, lambda days: days)
        calls = [{"type": "tool_use", "id": str(i), "name": "wait", "input": {"days": v}}
                 for i, v in enumerate([3, True, "3", 3.5])]
        r = run_agent("q", Scripted(reply("tool_use", *calls), reply("end_turn", text("ok"))), [tool])
        self.assertEqual([e for _, e in results_of(r.messages[2])], [False, True, True, True])

    def test_every_json_type_name_in_a_schema(self):
        """A schema that uses number, null or a list of types must not crash the loop."""
        for kind, good, bad in (("number", 1.5, True), ("number", 2, "2"), ("null", None, 0),
                                (["string", "null"], None, 3), (["array", "null"], [1], "x")):
            schema = {"type": "object", "properties": {"v": {"type": kind}}, "required": ["v"]}
            tool = Tool("echo", "Echo.", schema, lambda v: "ok")
            calls = [{"type": "tool_use", "id": str(i), "name": "echo", "input": {"v": v}}
                     for i, v in enumerate([good, bad])]
            r = run_agent("q", Scripted(reply("tool_use", *calls), reply("end_turn", text("ok"))), [tool])
            self.assertEqual([e for _, e in results_of(r.messages[2])], [False, True], kind)

    def test_tool_name_that_is_not_text(self):
        model = Scripted(reply("tool_use", call("a", name=["x"]), call("b")), reply("end_turn", text("ok")))
        r = run_agent("q", model, [price_tool()])
        self.assertEqual([e for _, e in results_of(r.messages[2])], [True, False])

    def test_pause_with_an_open_call_or_no_content(self):
        for response in (reply("pause_turn", text("x"), call("a")), reply("pause_turn")):
            r = run_agent("q", Scripted(response), [price_tool()])
            self.assertEqual((r.status, r.turns, r.tool_calls, len(r.messages)), ("bad_response", 1, 0, 1))

    def test_result_text(self):
        for value, content, is_error in (("plain", "plain", False), ([1, 2], "[1, 2]", False),
                                         (float("nan"), None, True), (object(), None, True)):
            model = Scripted(reply("tool_use", call("a")), reply("end_turn", text("ok")))
            r = run_agent("q", model, [price_tool(lambda ticker, date, v=value: v)])
            got = results_of(r.messages[2])[0]
            self.assertEqual(got[1], is_error)
            if content is not None:
                self.assertEqual(got[0], content)

    def test_calls_of_one_response_overlap(self):
        gate = threading.Barrier(3, timeout=3)

        def run(ticker, date):
            gate.wait()  # This passes only when three calls run at the same time.
            return lookup(ticker, date)
        model = Scripted(reply("tool_use", call("a", "ACME"), call("b", "BOLT"), call("c", "CRUX")),
                         reply("end_turn", text("ok")))
        r = run_agent("q", model, [price_tool(run)])
        self.assertEqual([json.loads(c)["close_cents"] for c, _ in results_of(r.messages[2])],
                         [15000, 8000, 22000])

    def test_turn_limit(self):
        ran = []

        def run(ticker, date):
            ran.append(ticker)
            return "1"
        model = Scripted(*[reply("tool_use", call(f"t{i}")) for i in range(9)])
        r = run_agent("q", model, [price_tool(run)], max_turns=3)
        self.assertEqual((r.answer, r.status, r.turns, r.tool_calls), ("", "max_turns", 3, 2))
        self.assertEqual((len(model.requests), len(ran)), (3, 2))
        check_transcript(r.messages)
        self.assertTrue(results_of(r.messages[-1])[0][1])

    def test_answer_on_the_last_allowed_turn(self):
        model = Scripted(reply("tool_use", call("a")), reply("end_turn", text("ok")))
        self.assertEqual(run_agent("q", model, [price_tool()], max_turns=2).status, "done")
        self.assertEqual(run_agent("q", Scripted(reply("end_turn", text("ok"))), [], max_turns=1).status, "done")

    def test_cut_off_response_runs_nothing(self):
        def run(ticker, date):
            self.fail("a cut-off call must not run")
        r = run_agent("q", Scripted(reply("max_tokens", text("The pri"), call("a"))), [price_tool(run)])
        self.assertEqual((r.answer, r.status, r.turns, r.tool_calls), ("The pri", "truncated", 1, 0))
        self.assertEqual(r.messages, [{"role": "user", "content": "q"}])

    def test_refusal_and_bad_responses(self):
        def run(ticker, date):
            self.fail("this call must not run")
        cases = [
            (reply("refusal", text("no"), call("a")), "refused"),
            (reply("tool_use", text("I will look it up.")), "bad_response"),
            (reply("tool_use", call("a"), call("a")), "bad_response"),
            (reply("tool_use", call("")), "bad_response"),
            (reply("end_turn"), "bad_response"),
            (reply("end_turn", text("done"), call("a")), "bad_response"),
            (reply("something_new", text("x")), "bad_response"),
        ]
        for response, status in cases:
            r = run_agent("q", Scripted(response), [price_tool(run)])
            self.assertEqual((r.answer, r.status, r.turns, r.tool_calls), ("", status, 1, 0))
            self.assertEqual(len(r.messages), 1)

    def test_pause_turn_continues_and_counts(self):
        model = Scripted(reply("pause_turn", text("searching")), reply("end_turn", text("ok")))
        r = run_agent("q", model, [])
        self.assertEqual((r.answer, r.status, r.turns), ("ok", "done", 2))
        self.assertEqual(model.requests[1]["messages"][-1], {"role": "assistant", "content": [text("searching")]})
        r = run_agent("q", Scripted(reply("pause_turn", text("searching"))), [], max_turns=1)
        self.assertEqual((r.status, r.turns), ("max_turns", 1))

    def test_bad_arguments(self):
        model = Scripted(reply("end_turn", text("ok")))
        for bad in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                run_agent("q", model, [], max_turns=bad)
        for question in ("", "  "):
            with self.assertRaises(ValueError):
                run_agent(question, model, [])
        with self.assertRaises(ValueError):
            run_agent("q", model, [price_tool(), price_tool()])
        self.assertEqual(model.requests, [])

    def test_model_failure_is_passed_on(self):
        def model(request):
            raise ConnectionError("down")
        with self.assertRaises(ConnectionError):
            run_agent("q", model, [])

    def test_random_runs_against_direct_sums(self):
        """A fake model splits the needed calls into random turns and adds up what it gets back."""
        rng = random.Random(5)
        pairs = [(t, d) for t in BOOK for d in BOOK[t]]
        for _ in range(200):
            needed = [rng.choice(pairs) for _ in range(rng.randint(0, 9))]
            noise = rng.randint(0, 3)
            jobs = needed + [("NONE", D1)] * noise
            rng.shuffle(jobs)
            groups = []
            while jobs:
                k = rng.randint(1, len(jobs))
                groups.append(jobs[:k])
                jobs = jobs[k:]
            state = {"turn": 0}

            def model(request):
                check_transcript(request["messages"])
                turn = state["turn"]
                state["turn"] += 1
                if turn < len(groups):
                    return reply("tool_use", *[call(f"{turn}_{i}", t, d) for i, (t, d) in enumerate(groups[turn])])
                total = 0
                for message in request["messages"]:
                    if message["role"] == "user" and isinstance(message["content"], list):
                        total += sum(json.loads(c)["close_cents"] for c, bad in results_of(message) if not bad)
                return reply("end_turn", text(str(total)))

            limit = rng.randint(1, 12)
            r = run_agent("sum", model, [price_tool()], max_turns=limit)
            check_transcript(r.messages)
            if len(groups) + 1 <= limit:
                self.assertEqual((r.status, r.answer), ("done", str(sum(BOOK[t][d] for t, d in needed))))
                self.assertEqual((r.turns, r.tool_calls), (len(groups) + 1, len(needed) + noise))
            else:
                self.assertEqual((r.status, r.turns), ("max_turns", limit))
                self.assertEqual(r.tool_calls, sum(len(g) for g in groups[:limit - 1]))


class TestPriceTools(unittest.TestCase):
    def test_single(self):
        tool = make_price_tool(BOOK)
        self.assertEqual(tool.name, "get_stock_price")
        want = {"ticker": "ACME", "date": D2, "close_cents": 15300}
        self.assertEqual(tool.run(ticker="ACME", date=D2), want)
        self.assertEqual(tool.run(ticker="acme", date=D2), want)

    def test_errors_say_how_to_recover(self):
        tool = make_price_tool(BOOK)
        for ticker, date, part in (("ACNE", D1, "ACME, BOLT, CRUX"), ("ACME", "2026-10-04", D2),
                                   ("ACME", "2026-09-30", "no earlier"), ("ACME", "20261001", "YYYY-MM-DD"),
                                   ("ACME", "2026-02-30", "valid"), ("ACME", "\u0662026-10-01", "valid")):
            with self.assertRaises(ToolError) as caught:
                tool.run(ticker=ticker, date=date)
            self.assertIn(part, str(caught.exception))

    def test_batch(self):
        tool = make_batch_price_tool(BOOK)
        self.assertEqual(tool.name, "get_stock_prices")
        rows = tool.run(queries=[{"ticker": "BOLT", "date": D5}, {"ticker": "NOPE", "date": D1},
                                 {"ticker": "ACME", "date": D1}])
        self.assertEqual(rows[0]["close_cents"], 8820)
        self.assertEqual((rows[1]["ticker"], rows[1]["date"]), ("NOPE", D1))
        self.assertIn("error", rows[1])
        self.assertNotIn("close_cents", rows[1])
        self.assertEqual(rows[2]["close_cents"], 15000)

    def test_batch_size(self):
        tool = make_batch_price_tool(BOOK)
        query = {"ticker": "ACME", "date": D1}
        self.assertEqual(len(tool.run(queries=[query] * 50)), 50)
        for n in (0, 51):
            with self.assertRaises(ToolError):
                tool.run(queries=[query] * n)

    def test_bad_books(self):
        for book in ({"acme": {}}, {"": {}}, {"A": {"2026-13-01": 1}}, {"A": {D1: 0}},
                     {"A": {D1: -5}}, {"A": {D1: 1.5}}, {"A": {D1: True}}):
            for make in (make_price_tool, make_batch_price_tool):
                with self.assertRaises(ValueError):
                    make(book)


class TestTwoTurns(unittest.TestCase):
    def test_example_2_in_two_turns_with_the_batch_tool(self):
        """The loop and the real batch tool together, including the check of nested input."""
        queries = [{"ticker": t, "date": d} for t in ("ACME", "BOLT") for d in (D1, D2, D5)]
        batch = {"type": "tool_use", "id": "a", "name": "get_stock_prices", "input": {"queries": queries}}
        broken = {"type": "tool_use", "id": "b", "name": "get_stock_prices",
                  "input": {"queries": [{"ticker": "ACME"}]}}
        model = Scripted(reply("tool_use", batch, broken),
                         reply("end_turn", text("BOLT rose more and closed at 8400 cents.")))
        r = run_agent("q", model, [make_batch_price_tool(BOOK)], max_turns=2)
        self.assertEqual((r.status, r.turns), ("done", 2))
        (good, good_error), (bad, bad_error) = results_of(r.messages[2])
        self.assertEqual([row["close_cents"] for row in json.loads(good)],
                         [15000, 15300, 14900, 8000, 8400, 8820])
        self.assertEqual((good_error, bad_error), (False, True))
        self.assertIn("queries[0].date", bad)


def price(step_id, ticker, date):
    return {"id": step_id, "op": "price", "ticker": ticker, "date": date}


def math(step_id, op, a, b):
    return {"id": step_id, "op": op, "args": [a, b]}


EXAMPLE_PLAN = {
    "steps": [
        price("a1", "ACME", D1), price("a5", "ACME", D5), price("b1", "BOLT", D1), price("b5", "BOLT", D5),
        math("ra", "div", "$a5", "$a1"), math("rb", "div", "$b5", "$b1"),
        {"id": "win", "op": "pick_max", "options": {"ACME": "$ra", "BOLT": "$rb"}},
        price("p", "$win", D2),
    ],
    "answer": "{win} rose more, and it closed at {p} cents.",
}


class TestPlan(unittest.TestCase):
    def test_example_2_plan(self):
        self.assertEqual(execute_plan(EXAMPLE_PLAN, BOOK), "BOLT rose more, and it closed at 8400 cents.")

    def value(self, *steps):
        return execute_plan({"steps": list(steps), "answer": "{x}"}, BOOK)

    def test_number_format(self):
        for a, b, want in ((1, 3, "0.33"), (2, 3, "0.67"), (1, 8, "0.13"), (-1, 8, "-0.13"),
                           (-1, 1000, "0.00"), (6, 3, "2"), (0, 5, "0"), (-7, 2, "-3.50")):
            self.assertEqual(self.value(math("x", "div", a, b)), want)

    def test_ties_go_to_the_first_label_in_alphabetical_order(self):
        for op in ("pick_max", "pick_min"):
            self.assertEqual(self.value({"id": "x", "op": op, "options": {"B": 1, "A": 1}}), "A")
        self.assertEqual(self.value({"id": "x", "op": "pick_min", "options": {"A": 2, "B": 1}}), "B")

    def test_template(self):
        plan = {"steps": [math("x", "add", 1, 2)], "answer": "{x} {x} {X} {} {x.real} {0}"}
        self.assertEqual(execute_plan(plan, BOOK), "3 3 {X} {} {x.real} {0}")
        self.assertEqual(execute_plan({"steps": [], "answer": "none"}, BOOK), "none")

    def test_bad_plans(self):
        good = math("x", "add", 1, 2)
        bad_steps = [
            [good, good],
            [math("x", "add", "$y", 1), math("y", "add", 1, 1)],
            [math("x", "add", "$x", 1)],
            [math("x", "div", 1, 0)],
            [math("x", "add", True, 1)],
            [math("x", "add", 1.5, 1)],
            [math("x", "add", "1", 1)],
            [{"id": "x", "op": "add", "args": [1]}],
            [{"id": "x", "op": "add", "args": [1, 2, 3]}],
            [{"id": "x", "op": "add"}],
            [{"id": "x", "op": "add", "args": [1, 2], "note": ""}],
            [{"id": "X", "op": "add", "args": [1, 2]}],
            [{"op": "add", "args": [1, 2]}],
            [{"id": "x", "op": "eval", "args": [1, 2]}],
            [{"id": "x", "op": "pick_max", "options": {}}],
            [price("x", "NOPE", D1)],
            [price("x", "ACME", "2026-10-04")],
            [price("x", 5, D1)],
            [good, price("p", "$x", D1)],
            [price("w", "ACME", D1), {"id": "l", "op": "pick_max", "options": {"A": 1}}, math("x", "add", "$l", 1)],
            ["x"],
        ]
        for steps in bad_steps:
            with self.assertRaises(PlanError, msg=str(steps)):
                execute_plan({"steps": steps, "answer": "ok"}, BOOK)
        for plan in ({"steps": []}, {"answer": "a"}, {"steps": [], "answer": "{y}"}, [], None,
                     {"steps": [], "answer": 5}):
            with self.assertRaises(PlanError):
                execute_plan(plan, BOOK)

    def test_limits(self):
        steps = [math(f"s{i}", "add", i, 1) for i in range(51)]
        self.assertEqual(execute_plan({"steps": steps[:50], "answer": "{s49}"}, BOOK), "50")
        with self.assertRaises(PlanError):
            execute_plan({"steps": steps, "answer": "ok"}, BOOK)
        squares = [math("s0", "add", 9, 1)] + [math(f"s{i}", "mul", f"$s{i-1}", f"$s{i-1}") for i in range(1, 12)]
        with self.assertRaises(PlanError):
            execute_plan({"steps": squares, "answer": "ok"}, BOOK)
        self.assertEqual(self.value(math("x", "add", 10 ** 30, 0)), "1" + "0" * 30)
        for bad in (math("x", "add", 10 ** 30, 1), math("x", "div", 1, 10 ** 30 + 1)):
            with self.assertRaises(PlanError):
                self.value(bad)

    def test_random_plans_against_direct_math(self):
        rng = random.Random(7)
        for _ in range(300):
            steps, values = [], []
            for i in range(rng.randint(1, 8)):
                if rng.random() < 0.3:
                    t = rng.choice(list(BOOK))
                    d = rng.choice(list(BOOK[t]))
                    steps.append(price(f"s{i}", t, d))
                    values.append(Fraction(BOOK[t][d]))
                    continue
                args, nums = [], []
                for _ in range(2):
                    if values and rng.random() < 0.6:
                        j = rng.randrange(len(values))
                        args.append(f"$s{j}")
                        nums.append(values[j])
                    else:
                        n = rng.randint(-5, 5)
                        args.append(n)
                        nums.append(Fraction(n))
                op = rng.choice(["add", "sub", "mul", "div"])
                if op == "div" and nums[1] == 0:
                    op = "sub"
                out = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b,
                       "mul": lambda a, b: a * b, "div": lambda a, b: a / b}[op](*nums)
                if max(abs(out.numerator), out.denominator) > 10 ** 25:
                    break
                steps.append(math(f"s{i}", op, *args))
                values.append(out)
            if not steps:
                continue
            got = execute_plan({"steps": steps, "answer": f"{{s{len(steps) - 1}}}"}, BOOK)
            want = values[-1]
            if want.denominator == 1:
                self.assertEqual(got, str(want))
            else:
                self.assertLessEqual(abs(Fraction(got) - want), Fraction(1, 200))
                self.assertRegex(got, r"^-?[0-9]+\.[0-9]{2}$")


def submit(plan, call_id="p1", name="submit_plan"):
    return {"type": "tool_use", "id": call_id, "name": name, "input": plan}


class TestOneTurn(unittest.TestCase):
    def test_example_2_in_one_turn(self):
        model = Scripted(reply("tool_use", submit(EXAMPLE_PLAN)))
        r = run_one_turn("Which rose more?", model, BOOK)
        self.assertEqual((r.answer, r.status, r.turns, r.tool_calls),
                         ("BOLT rose more, and it closed at 8400 cents.", "done", 1, 1))
        self.assertEqual(len(model.requests), 1)
        self.assertEqual([t["name"] for t in model.requests[0]["tools"]], ["submit_plan"])
        check_transcript(r.messages)

    def test_bad_plan_is_reported_and_can_continue(self):
        model = Scripted(reply("tool_use", submit({"steps": [price("x", "NOPE", D1)], "answer": "{x}"})))
        r = run_one_turn("q", model, BOOK)
        self.assertEqual((r.answer, r.status, r.turns), ("", "bad_plan", 1))
        check_transcript(r.messages)
        self.assertTrue(results_of(r.messages[-1])[0][1])
        self.assertIn("NOPE", results_of(r.messages[-1])[0][0])

    def test_other_endings(self):
        plan = {"steps": [], "answer": "x"}
        for response, answer, status in (
                (reply("end_turn", text("A ticker is a stock symbol.")), "A ticker is a stock symbol.", "done"),
                (reply("end_turn"), "", "bad_response"),
                (reply("max_tokens", submit(plan)), "", "truncated"),
                (reply("refusal", submit(plan)), "", "refused"),
                (reply("tool_use", submit(plan), submit(plan, "p2")), "", "bad_response"),
                (reply("tool_use", submit(plan, name="other")), "", "bad_response"),
                (reply("tool_use", text("hm")), "", "bad_response")):
            r = run_one_turn("q", Scripted(response), BOOK)
            self.assertEqual((r.answer, r.status, r.turns, r.tool_calls), (answer, status, 1, 0))

    def test_bad_arguments(self):
        model = Scripted()
        with self.assertRaises(ValueError):
            run_one_turn(" ", model, BOOK)
        with self.assertRaises(ValueError):
            run_one_turn("q", model, {"ACME": {D1: -1}})


class TestEvaluate(unittest.TestCase):
    def test_report(self):
        answers = {
            "ok": AgentResult("BOLT closed at 8400 cents.", "done", 2, 1),
            "slow": AgentResult("BOLT closed at 8400 cents.", "done", 3, 1),
            "wrong": AgentResult("BOLT closed at 84000 cents.", "done", 2, 1),
            "stuck": AgentResult("BOLT 8400", "max_turns", 2, 1),
        }

        def agent(question):
            return answers[question]
        cases = [(q, ["BOLT", "8400"]) for q in ("ok", "slow", "wrong", "stuck", "crash")]
        report = evaluate_agent(agent, cases, 2)
        self.assertEqual((report.total, report.correct, report.within_limit, report.passed), (5, 2, 3, 1))
        self.assertEqual(report.failures, [("slow", "used 3 turns"), ("wrong", "wrong answer"),
                                           ("stuck", "status max_turns"), ("crash", "crashed: KeyError")])

    def test_facts_must_stand_alone(self):
        for answer, fact, passed in (("It is 150.", "150", 1), ("150", "150", 1), ("(150)", "150", 1),
                                     ("It is 1500.", "150", 0), ("2150", "150", 0), ("150.25", "150", 0),
                                     ("2,150", "150", 0), ("0.150", "150", 0), ("-150", "150", 0), ("\u2212150", "150", 0),
                                     ("-150", "-150", 1), ("ACMEX", "ACME", 0), ("150, then", "150", 1)):
            report = evaluate_agent(lambda q, a=answer: AgentResult(a, "done", 1, 0), [("q", [fact])], 1)
            self.assertEqual(report.passed, passed, (answer, fact))

    def test_bad_arguments(self):
        def agent(question):
            return AgentResult("x", "done", 1, 0)
        for cases, limit in (([], 1), ([("q", [])], 1), ([("q", [""])], 1), ([("q", "BOLT")], 1), ([("q", ["x"])], 0)):
            with self.assertRaises(ValueError):
                evaluate_agent(agent, cases, limit)


if __name__ == "__main__":
    unittest.main()
