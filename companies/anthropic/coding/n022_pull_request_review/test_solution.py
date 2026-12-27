import asyncio
import random
import unittest

from solution import (ApiError, ReplyCache, SearchBox, badge_text, can_send, merge_messages,
                      run_tool_calls, shorten_title, trim_history, with_retry)


class Script:
    """A fake send function that plays a list of replies and errors, plus a fake sleep."""

    def __init__(self, *steps):
        self.steps = list(steps)
        self.sent = 0
        self.waits = []

    def send(self):
        step = self.steps[self.sent]
        self.sent += 1
        if isinstance(step, Exception):
            raise step
        return step


class RetryTests(unittest.TestCase):
    def test_example_waits_and_then_succeeds(self):
        s = Script(ApiError(529), ApiError(None), "ok")
        self.assertEqual(with_retry(s.send, 3, s.waits.append), "ok")
        self.assertEqual(s.waits, [0.5, 1.0])

    def test_max_attempts_counts_every_call(self):
        last = ApiError(503)
        s = Script(ApiError(500), last, "too late")
        with self.assertRaises(ApiError) as caught:
            with_retry(s.send, 2, s.waits.append)
        self.assertIs(caught.exception, last)
        self.assertEqual((s.sent, s.waits), (2, [0.5]))

    def test_one_attempt_never_sleeps(self):
        s = Script(ApiError(500), "no")
        with self.assertRaises(ApiError):
            with_retry(s.send, 1, s.waits.append)
        self.assertEqual((s.sent, s.waits), (1, []))

    def test_which_statuses_are_tried_again(self):
        again = (None, 408, 409, 429, 500, 503, 529)
        for status in again + (400, 401, 404, 413, 499):
            s = Script(ApiError(status), "ok")
            if status in again:
                self.assertEqual(with_retry(s.send, 2, s.waits.append), "ok")
            else:
                with self.assertRaises(ApiError):
                    with_retry(s.send, 2, s.waits.append)
                self.assertEqual(s.sent, 1)

    def test_other_errors_pass_through(self):
        s = Script(KeyError("bug"), "ok")
        with self.assertRaises(KeyError):
            with_retry(s.send, 3, s.waits.append)
        self.assertEqual(s.sent, 1)

    def test_server_wait_wins_even_when_it_is_zero(self):
        s = Script(ApiError(429, 2), ApiError(429, 0), ApiError(500), "ok")
        with_retry(s.send, 4, s.waits.append)
        self.assertEqual(s.waits, [2, 0, 2.0])

    def test_falsy_reply_is_a_reply(self):
        s = Script("", "second")
        self.assertEqual(with_retry(s.send, 3, s.waits.append), "")

    def test_waits_double_from_a_custom_first_wait(self):
        s = Script(*[ApiError(500)] * 4, "ok")
        with_retry(s.send, 5, s.waits.append, 3)
        self.assertEqual(s.waits, [3, 6, 12, 24])

    def test_fractional_limit_still_stops(self):
        s = Script(*[ApiError(500)] * 3, "too late")
        with self.assertRaises(ApiError):
            with_retry(s.send, 2.5, s.waits.append)
        self.assertEqual(s.sent, 2)

    def test_bad_arguments(self):
        for attempts, wait in ((0, 1), (-1, 1), (3, -0.1)):
            with self.assertRaises(ValueError):
                with_retry(lambda: "ok", attempts, lambda _: None, wait)


def size(message):
    return message["n"]


def chat():
    return [{"role": "user", "n": 4},
            {"role": "assistant", "n": 2, "tool_call_ids": ["t1"]},
            {"role": "user", "n": 2, "tool_result_ids": ["t1"]},
            {"role": "assistant", "n": 3},
            {"role": "user", "n": 2}]


class HistoryTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(trim_history(chat(), size, 13), chat())
        self.assertEqual(trim_history(chat(), size, 12), chat()[4:])  # the pair stays together
        self.assertEqual(trim_history(chat(), size, 2), chat()[4:])

    def test_result_is_a_new_list_and_input_is_unchanged(self):
        messages = chat()
        kept = trim_history(messages, size, 100)
        self.assertIsNot(kept, messages)
        trim_history(messages, size, 5)
        self.assertEqual(messages, chat())

    def test_open_tool_turn_is_kept_whole(self):
        self.assertEqual(trim_history(chat()[:3], size, 8), chat()[:3])
        with self.assertRaises(ValueError):
            trim_history(chat()[:3], size, 7)

    def test_limits(self):
        self.assertEqual(trim_history([], size, 1), [])
        for limit in (0, -1, 1):
            with self.assertRaises(ValueError):
                trim_history(chat(), size, limit)

    def test_random_against_every_suffix(self):
        rng = random.Random(22)
        for _ in range(2000):
            messages = []
            for _ in range(rng.randint(1, 9)):
                message = {"role": rng.choice(["user", "assistant"]), "n": rng.randint(0, 5)}
                if message["role"] == "user" and rng.random() < 0.4:
                    message["tool_result_ids"] = ["t"]
                messages.append(message)
            limit = rng.randint(1, 25)
            legal = [messages[k:] for k in range(len(messages))
                     if messages[k]["role"] == "user" and "tool_result_ids" not in messages[k]
                     and sum(m["n"] for m in messages[k:]) <= limit]
            if legal:
                self.assertEqual(trim_history(messages, size, limit), max(legal, key=len))
            else:
                with self.assertRaises(ValueError):
                    trim_history(messages, size, limit)


def ask(prompt, **changes):
    return {"model": "m", "system": "", "prompt": prompt, "temperature": 0, **changes}


class CacheTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = 0
        self.loads = []

    async def load(self, request):
        self.loads.append(request["prompt"])
        return f"{request['prompt']}{len(self.loads)}"

    def make(self, max_entries=10, ttl=100):
        return ReplyCache(self.load, max_entries, ttl, lambda: self.now)

    async def test_example_every_field_matters(self):
        cache = self.make()
        for request in (ask("q"), ask("q", model="x"), ask("q", system="x"), ask("q", temperature=1)):
            await cache.get(request)
        self.assertEqual(len(self.loads), 4)
        self.assertEqual(await cache.get(ask("q")), "q1")

    async def test_fields_do_not_run_together(self):
        cache = self.make()
        await cache.get(ask("b,c", system="a"))
        await cache.get(ask("c", system="a,b"))
        self.assertEqual(len(self.loads), 2)

    async def test_expiry_boundary(self):
        cache = self.make()
        await cache.get(ask("q"))
        self.now = 99
        self.assertEqual(await cache.get(ask("q")), "q1")
        self.now = 100  # reading at 99 did not extend the life of the reply
        self.assertEqual(await cache.get(ask("q")), "q2")

    async def test_empty_reply_is_remembered(self):
        count = 0

        async def load(_):
            nonlocal count
            count += 1
            return ""
        cache = ReplyCache(load, 2, 100, lambda: 0)
        self.assertEqual([await cache.get(ask("q")) for _ in range(3)], ["", "", ""])
        self.assertEqual(count, 1)

    async def test_example_size_limit(self):
        cache = self.make(max_entries=2)
        for prompt in "abacab":
            await cache.get(ask(prompt))
        self.assertEqual(self.loads, ["a", "b", "c", "b"])

    async def test_same_request_at_the_same_time_loads_once(self):
        gate = asyncio.Event()

        async def load(request):
            self.loads.append(request["prompt"])
            await gate.wait()
            return "done"
        cache = ReplyCache(load, 10, 100, lambda: 0)
        callers = [asyncio.create_task(cache.get(ask("q"))) for _ in range(5)]
        await asyncio.sleep(0.01)
        callers[0].cancel()  # one impatient caller does not hurt the other four
        await asyncio.sleep(0)
        gate.set()
        self.assertEqual(await asyncio.gather(*callers[1:]), ["done"] * 4)
        self.assertEqual(self.loads, ["q"])

    async def test_failure_reaches_all_callers_and_is_not_kept(self):
        attempts = 0

        async def load(_):
            nonlocal attempts
            attempts += 1
            await asyncio.sleep(0)
            if attempts == 1:
                raise ApiError(500)
            return "ok"
        cache = ReplyCache(load, 10, 100, lambda: 0)
        both = await asyncio.gather(cache.get(ask("q")), cache.get(ask("q")), return_exceptions=True)
        self.assertEqual([type(x) for x in both], [ApiError, ApiError])
        self.assertEqual(await cache.get(ask("q")), "ok")
        self.assertEqual(attempts, 2)

    async def test_bad_arguments(self):
        for entries, ttl in ((0, 1), (-1, 1), (1, 0), (1, -1)):
            with self.assertRaises(ValueError):
                self.make(entries, ttl)

    async def test_random_against_a_plain_list(self):
        rng = random.Random(7)
        for _ in range(60):
            self.now, self.loads = 0, []
            limit, ttl = rng.randint(1, 4), rng.randint(1, 12)
            cache = self.make(limit, ttl)
            model = []  # [prompt, reply, saved_at], least recently used first
            loads = 0
            for _ in range(80):
                self.now += rng.randint(0, 3)
                prompt = rng.choice("abcdef")
                entry = next((e for e in model if e[0] == prompt), None)
                if entry:
                    model.remove(entry)
                if not entry or self.now - entry[2] >= ttl:
                    loads += 1
                    entry = [prompt, f"{prompt}{loads}", self.now]
                model.append(entry)
                model = model[-limit:]
                self.assertEqual(await cache.get(ask(prompt)), entry[1])
            self.assertEqual(len(self.loads), loads)


async def always_yes(_call):
    return True


def call(number, name, value=None):
    return {"id": f"t{number}", "name": name, "input": value}


def tool(run, needs_approval=False):
    return {"run": run, "needs_approval": needs_approval}


class ToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_example_order_and_errors(self):
        async def wait(seconds):
            await asyncio.sleep(seconds)
            return str(seconds)

        async def bad(_):
            raise RuntimeError("boom")
        calls = [call(0, "wait", 0.02), call(1, "bad"), call(2, "nope"), call(3, "wait", 0)]
        results = await run_tool_calls(calls, {"wait": tool(wait), "bad": tool(bad)}, always_yes)
        self.assertEqual(results, [
            {"tool_use_id": "t0", "content": "0.02", "is_error": False},
            {"tool_use_id": "t1", "content": "tool failed: boom", "is_error": True},
            {"tool_use_id": "t2", "content": "unknown tool: nope", "is_error": True},
            {"tool_use_id": "t3", "content": "0", "is_error": False}])

    async def test_approval(self):
        events = []

        async def run(value):
            events.append(("run", value))
            return "done"

        async def ask_user(c):
            events.append(("ask", c["input"]))
            if c["input"] == "crash":
                raise RuntimeError("dialog closed")
            return {"yes": True, "no": False, "unclear": "maybe"}[c["input"]]
        calls = [call(k, "bash", v) for k, v in enumerate(["yes", "no", "unclear", "crash"])]
        calls.append(call(4, "read", "free"))
        tools = {"bash": tool(run, True), "read": tool(run)}
        results = await run_tool_calls(calls, tools, ask_user)
        self.assertEqual([r["is_error"] for r in results], [False, True, True, True, False])
        self.assertEqual(results[1]["content"], "the user did not approve this call")
        self.assertEqual(events[:4], [("ask", v) for v in ("yes", "no", "unclear", "crash")])
        self.assertCountEqual(events[4:], [("run", "yes"), ("run", "free")])

    async def test_parallel_limit(self):
        for limit in (1, 3, 20):
            active = peak = 0

            async def run(_):
                nonlocal active, peak
                active += 1
                peak = max(peak, active)
                await asyncio.sleep(0.002)
                active -= 1
                return ""
            await run_tool_calls([call(k, "t") for k in range(8)], {"t": tool(run)}, always_yes, limit)
            self.assertEqual(peak, min(limit, 8))

    async def test_same_id_and_same_tool_twice_keep_both_results(self):
        async def echo(value):
            return value
        calls = [call(0, "echo", "a"), call(0, "echo", "b"), call(0, "ECHO", "c")]
        results = await run_tool_calls(calls, {"echo": tool(echo)}, always_yes, 1)
        self.assertEqual([r["content"] for r in results], ["a", "b", "unknown tool: ECHO"])

    async def test_no_calls_and_bad_limit(self):
        self.assertEqual(await run_tool_calls([], {}, always_yes), [])
        for limit in (0, -1):
            with self.assertRaises(ValueError):
                await run_tool_calls([], {}, always_yes, limit)


class SearchBoxTests(unittest.IsolatedAsyncioTestCase):
    async def test_example_late_reply_is_ignored(self):
        gates = {"c": asyncio.Event(), "ca": asyncio.Event()}

        async def search(query):
            await gates[query].wait()
            return [query]
        box = SearchBox(search)
        old = asyncio.create_task(box.type("c"))
        await asyncio.sleep(0)
        new = asyncio.create_task(box.type("ca"))
        await asyncio.sleep(0)
        gates["c"].set()
        await old
        self.assertEqual((box.results, box.loading), ([], True))  # still waiting for "ca"
        gates["ca"].set()
        await new
        self.assertEqual((box.results, box.loading, box.failed), (["ca"], False, False))

    async def test_late_failure_and_cleared_box(self):
        gate = asyncio.Event()

        async def search(_):
            await gate.wait()
            raise RuntimeError("offline")
        box = SearchBox(search)
        old = asyncio.create_task(box.type("c"))
        await asyncio.sleep(0)
        await box.type("  ")
        self.assertFalse(box.loading)
        gate.set()
        await old
        self.assertEqual((box.results, box.loading, box.failed), ([], False, False))

    async def test_failure_then_blank(self):
        sent = []

        async def search(query):
            sent.append(query)
            if query == "bad":
                raise RuntimeError("offline")
            return ["hit"]
        box = SearchBox(search)
        await box.type("good")
        self.assertEqual(box.results, ["hit"])
        await box.type("bad")
        self.assertEqual((box.results, box.loading, box.failed), ([], False, True))
        await box.type("")
        self.assertEqual((sent, box.failed), (["good", "bad"], False))


def note(message_id, sent_at, text=""):
    return {"id": message_id, "sent_at": sent_at, "text": text}


class FrontendTests(unittest.TestCase):
    def test_merge_example(self):
        shown = [note("9", 1), note("10", 2, "old")]
        fetched = [note("10", 2, "edited"), note("2", 3)]
        self.assertEqual(merge_messages(shown, fetched),
                         [note("9", 1), note("10", 2, "edited"), note("2", 3)])
        self.assertEqual(shown[1]["text"], "old")
        self.assertEqual(merge_messages([], []), [])

    def test_merge_tie_keeps_first_seen_order(self):
        self.assertEqual(merge_messages([note("b", 1)], [note("a", 1), note("b", 1, "new")]),
                         [note("b", 1, "new"), note("a", 1)])

    def test_merge_random(self):
        rng = random.Random(3)
        for _ in range(500):
            shown = [note(str(i), rng.randint(0, 9)) for i in rng.sample(range(12), rng.randint(0, 8))]
            fetched = [note(str(i), rng.randint(0, 9), "f")
                       for i in rng.sample(range(12), rng.randint(0, 8))]
            newest = {m["id"]: m for m in fetched}
            expected = []
            for m in shown + fetched:
                if all(m["id"] != e["id"] for e in expected):
                    expected.append(newest.get(m["id"], m))
            for end in range(len(expected), 1, -1):  # bubble sort swaps only unequal neighbors
                for k in range(end - 1):
                    if expected[k]["sent_at"] > expected[k + 1]["sent_at"]:
                        expected[k], expected[k + 1] = expected[k + 1], expected[k]
            self.assertEqual(merge_messages(shown, fetched), expected)

    def test_can_send(self):
        self.assertEqual([can_send(t, False) for t in ("", " \n", "hi")], [False, False, True])
        self.assertIs(can_send("hi", True), False)
        self.assertEqual([can_send("x" * n, False, 3) for n in (3, 4)], [True, False])

    def test_badge(self):
        self.assertEqual([badge_text(n) for n in (0, 1, 99, 100, 5000)], ["", "1", "99", "99+", "99+"])
        with self.assertRaises(ValueError):
            badge_text(-1)

    def test_title(self):
        self.assertEqual([shorten_title(t, 8) for t in (" a\n b ", "", "abcdefgh", "abcdefghi")],
                         ["a b", "New chat", "abcdefgh", "abcdefg…"])
        self.assertEqual(shorten_title("ab cdef", 4), "ab…")
        self.assertEqual(shorten_title("abc", 1), "…")
        with self.assertRaises(ValueError):
            shorten_title("abc", 0)


if __name__ == "__main__":
    unittest.main()
