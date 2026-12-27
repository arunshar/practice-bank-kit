"""Tests for j032. Run: practicebank test j032 --target solution"""
import asyncio
import json
import random
import unittest

from solution import (
    OriginalPanel,
    ResourcePanel,
    Response,
    Superseded,
    UncancellablePanel,
    latest_only,
    replay,
)

A = {"id": "A"}
B = {"id": "B"}
FIXED = (ResourcePanel, UncancellablePanel)


def text(body):
    return json.dumps(body, indent=2, ensure_ascii=False)


SOURCE_TIMELINE = [
    ("select", 0, "A"),
    ("select", 10, "B"),
    ("respond", 50, 2, 200, B),
    ("respond", 100, 1, 200, A),
]


class FakeTransport:
    """Records every send and cancel, and lets a test finish requests by hand."""

    def __init__(self, error_on_cancel=False):
        self.log = []
        self.calls = []
        self.error_on_cancel = error_on_cancel

    def send(self, resource_id, on_response, on_error):
        number = len(self.calls) + 1
        self.log.append(("send", resource_id))
        self.calls.append((on_response, on_error))

        def cancel():
            self.log.append(("cancel", number))
            if self.error_on_cancel:
                on_error("aborted")

        return cancel

    def send_without_cancel(self, resource_id, on_response, on_error):
        self.send(resource_id, on_response, on_error)

    def respond(self, number, status, body=None):
        self.calls[number - 1][0](Response(status, body))

    def fail(self, number, message):
        self.calls[number - 1][1](message)


class SourceExample(unittest.TestCase):
    def test_repaired_panels_end_on_b(self):
        for panel in FIXED:
            with self.subTest(panel=panel.__name__):
                self.assertEqual(replay(SOURCE_TIMELINE, panel),
                                 ["Loading...", "Loading...", text(B), text(B)])

    def test_replay_uses_the_repaired_panel_by_default(self):
        self.assertEqual(replay(SOURCE_TIMELINE)[-1], text(B))

    def test_original_panel_ends_on_stale_a(self):
        self.assertEqual(replay(SOURCE_TIMELINE, OriginalPanel)[-1], text(A))


class OriginalBugs(unittest.TestCase):
    def test_old_completion_clears_loading_and_shows_old_data(self):
        events = [("select", 0, "A"), ("select", 10, "B"), ("respond", 20, 1, 200, A)]
        self.assertEqual(replay(events, OriginalPanel)[-1], text(A))

    def test_network_error_leaves_loading_on(self):
        events = [("select", 0, "A"), ("fail", 5, 1, "offline")]
        self.assertEqual(replay(events, OriginalPanel)[-1], "Loading...")

    def test_http_error_body_is_shown_as_data(self):
        events = [("select", 0, "A"), ("respond", 5, 1, 500, {"message": "boom"})]
        self.assertEqual(replay(events, OriginalPanel)[-1], text({"message": "boom"}))

    def test_falsy_bodies_read_as_no_data_but_empty_containers_do_not(self):
        for body in (None, 0, False, ""):
            with self.subTest(body=body):
                events = [("select", 0, "A"), ("respond", 1, 1, 200, body)]
                self.assertEqual(replay(events, OriginalPanel)[-1], "No data")
        for body in ([], {}):
            with self.subTest(body=body):
                events = [("select", 0, "A"), ("respond", 1, 1, 200, body)]
                self.assertEqual(replay(events, OriginalPanel)[-1], text(body))

    def test_late_response_still_writes_after_unmount(self):
        net = FakeTransport()
        panel = OriginalPanel(net.send)
        panel.select("A")
        panel.unmount()
        net.respond(1, 200, A)
        self.assertEqual(panel.data, A)


class RepairedPanels(unittest.TestCase):
    def check(self, events, expected):
        for panel in FIXED:
            with self.subTest(panel=panel.__name__):
                self.assertEqual(replay(events, panel), expected)

    def test_before_any_selection(self):
        self.check([], [])
        for panel in FIXED:
            self.assertEqual(panel(FakeTransport().send).render(), "No data")

    def test_old_success_does_not_clear_current_loading(self):
        self.check([("select", 0, "A"), ("select", 10, "B"), ("respond", 20, 1, 200, A),
                    ("respond", 30, 2, 200, B)],
                   ["Loading...", "Loading...", "Loading...", text(B)])

    def test_old_failures_are_ignored(self):
        self.check([("select", 0, "A"), ("select", 1, "B"), ("select", 2, "C"),
                    ("fail", 3, 1, "offline"), ("respond", 4, 2, 500, None),
                    ("respond", 5, 3, 200, [1])],
                   ["Loading..."] * 5 + [text([1])])

    def test_old_failure_after_current_success(self):
        self.check([("select", 0, "A"), ("select", 1, "B"), ("respond", 2, 2, 200, B),
                    ("fail", 3, 1, "offline")],
                   ["Loading...", "Loading...", text(B), text(B)])

    def test_current_failure_is_not_hidden_by_old_success(self):
        self.check([("select", 0, "A"), ("select", 1, "B"), ("respond", 2, 2, 404, None),
                    ("respond", 3, 1, 200, A)],
                   ["Loading...", "Loading...", "Error: HTTP 404", "Error: HTTP 404"])

    def test_returning_to_an_id_waits_for_its_newest_request(self):
        old, new = {"id": "A", "v": 1}, {"id": "A", "v": 2}
        self.check([("select", 0, "A"), ("select", 1, "B"), ("select", 2, "A"),
                    ("respond", 3, 1, 200, old), ("respond", 4, 3, 200, new),
                    ("respond", 5, 2, 200, B)],
                   ["Loading..."] * 4 + [text(new), text(new)])

    def test_new_selection_hides_old_data_and_old_error(self):
        self.check([("select", 0, "A"), ("respond", 1, 1, 200, A), ("select", 2, "B"),
                    ("fail", 3, 2, "offline"), ("select", 4, "C"),
                    ("respond", 5, 3, 200, None)],
                   ["Loading...", text(A), "Loading...", "Error: offline", "Loading...",
                    "No data"])

    def test_new_selection_clears_the_attributes(self):
        for panel_class in FIXED:
            net = FakeTransport()
            panel = panel_class(net.send)
            panel.select("A")
            net.respond(1, 200, A)
            panel.select("B")
            self.assertEqual((panel.loading, panel.data, panel.error), (True, None, None))
            net.fail(2, "offline")
            panel.select("C")
            self.assertEqual((panel.loading, panel.data, panel.error), (True, None, None))

    def test_status_boundaries(self):
        for status, good in ((199, False), (200, True), (204, True), (299, True),
                             (300, False), (404, False), (500, False)):
            expected = text(A) if good else f"Error: HTTP {status}"
            self.check([("select", 0, "A"), ("respond", 1, 1, status, A)],
                       ["Loading...", expected])

    def test_failed_response_leaves_no_data_behind(self):
        for panel_class in FIXED:
            net = FakeTransport()
            panel = panel_class(net.send)
            panel.select("A")
            net.respond(1, 500, A)
            self.assertEqual((panel.loading, panel.data, panel.error),
                             (False, None, "HTTP 500"))

    def test_empty_error_message_gets_a_default(self):
        self.check([("select", 0, "A"), ("fail", 1, 1, "")],
                   ["Loading...", "Error: Unable to load resource"])

    def test_only_null_reads_as_no_data(self):
        self.check([("select", 0, "A"), ("respond", 1, 1, 200, None)],
                   ["Loading...", "No data"])
        for body in (0, False, "", [], {}, "é"):
            self.check([("select", 0, "A"), ("respond", 1, 1, 200, body)],
                       ["Loading...", text(body)])

    def test_same_time_events_run_in_list_order(self):
        self.check([("select", 5, "A"), ("respond", 5, 1, 200, A), ("select", 5, "B")],
                   ["Loading...", text(A), "Loading..."])
        self.check([("select", 5, "A"), ("select", 5, "B"), ("respond", 5, 1, 200, A)],
                   ["Loading..."] * 3)

    def test_same_id_does_not_send_again(self):
        for panel_class in FIXED:
            net = FakeTransport()
            panel = panel_class(net.send)
            panel.select("A")
            panel.select("A")
            self.assertEqual(net.log, [("send", "A")])
            net.respond(1, 200, A)
            panel.select("A")
            self.assertEqual(net.log, [("send", "A")])
            self.assertEqual(panel.render(), text(A))

    def test_second_completion_of_one_request_is_ignored(self):
        for panel_class in FIXED:
            net = FakeTransport()
            panel = panel_class(net.send)
            panel.select("A")
            net.respond(1, 200, A)
            net.fail(1, "late")
            self.assertEqual(panel.render(), text(A))

    def test_unmount_freezes_state(self):
        for panel_class in FIXED:
            net = FakeTransport()
            panel = panel_class(net.send)
            panel.select("A")
            panel.unmount()
            net.respond(1, 200, A)
            self.assertIsNone(panel.data)
            self.assertIsNone(panel.error)
            self.assertTrue(panel.loading)
            self.assertEqual(panel.render(), "")
            panel.unmount()  # a second unmount does nothing
            with self.assertRaises(RuntimeError):
                panel.select("B")

    def test_response_that_arrives_inside_send(self):
        def send(resource_id, on_response, on_error):
            on_response(Response(200, {"id": resource_id}))
            return lambda: None

        for panel_class in FIXED:
            panel = panel_class(send)
            panel.select("A")
            self.assertEqual(panel.render(), text(A))
            panel.select("B")
            self.assertEqual(panel.render(), text(B))


class Cancelling(unittest.TestCase):
    def test_old_request_is_cancelled_before_the_new_one_is_sent(self):
        net = FakeTransport()
        panel = ResourcePanel(net.send)
        for resource_id in "ABC":
            panel.select(resource_id)
        self.assertEqual(net.log, [("send", "A"), ("cancel", 1), ("send", "B"),
                                   ("cancel", 2), ("send", "C")])

    def test_unmount_cancels_once(self):
        net = FakeTransport()
        panel = ResourcePanel(net.send)
        panel.select("A")
        panel.unmount()
        panel.unmount()
        self.assertEqual(net.log, [("send", "A"), ("cancel", 1)])

    def test_finished_request_is_not_cancelled(self):
        net = FakeTransport()
        panel = ResourcePanel(net.send)
        panel.select("A")
        net.respond(1, 200, A)
        panel.select("B")
        net.fail(2, "offline")
        panel.unmount()
        self.assertEqual(net.log, [("send", "A"), ("send", "B")])

    def test_error_raised_by_the_cancel_itself_is_not_shown(self):
        net = FakeTransport(error_on_cancel=True)
        panel = ResourcePanel(net.send)
        panel.select("A")
        panel.select("B")
        self.assertEqual(panel.render(), "Loading...")
        self.assertIsNone(panel.error)
        panel.unmount()
        self.assertIsNone(panel.error)

    def test_panels_work_when_send_returns_none(self):
        for panel_class in FIXED:
            net = FakeTransport()
            panel = panel_class(net.send_without_cancel)
            panel.select("A")
            panel.select("B")
            net.respond(2, 200, B)
            net.respond(1, 200, A)
            self.assertEqual(panel.render(), text(B))


class Validation(unittest.TestCase):
    def test_bad_ids(self):
        for panel_class in FIXED + (OriginalPanel,):
            for bad in ("", None, 3):
                with self.assertRaises(ValueError):
                    panel_class(FakeTransport().send).select(bad)

    def test_bad_status(self):
        for bad in (99, 600, -1, True, "200", None):
            with self.assertRaises(ValueError):
                Response(bad, None)
        self.assertEqual(Response(100).status, 100)
        self.assertEqual(Response(599).status, 599)

    def test_bad_timelines(self):
        start = ("select", 0, "A")
        bad = [
            [start, ("respond", 1, 0, 200, A)],
            [start, ("respond", 1, -1, 200, A)],
            [start, ("respond", 1, 2, 200, A)],
            [start, ("respond", 1, True, 200, A)],
            [start, ("fail", 1, 1, "x"), ("respond", 2, 1, 200, A)],
            [("select", 5, "A"), ("select", 4, "B")],
            [("select", -1, "A")],
            [("select", 1.5, "A")],
            [("unmount", 0), ("select", 1, "A")],
            [("jump", 0)],
            [("select", 0)],
            [()],
        ]
        for events in bad:
            with self.subTest(events=events), self.assertRaises(ValueError):
                replay(events)


def brute_force(events):
    """Rebuild each frame from the whole history, with no running state."""
    frames = []
    for end in range(1, len(events) + 1):
        past = events[:end]
        if any(e[0] == "unmount" for e in past):
            frames.append("")
            continue
        sent = []
        for e in past:
            if e[0] == "select" and (not sent or sent[-1] != e[2]):
                sent.append(e[2])
        done = [e for e in past if e[0] in ("respond", "fail") and e[2] == len(sent)]
        if not sent:
            frames.append("No data")
        elif not done:
            frames.append("Loading...")
        elif done[0][0] == "fail":
            frames.append("Error: " + (done[0][3] or "Unable to load resource"))
        elif done[0][3] // 100 != 2:
            frames.append(f"Error: HTTP {done[0][3]}")
        else:
            frames.append("No data" if done[0][4] is None else text(done[0][4]))
    return frames


def random_timeline(rng):
    events, sent, open_requests, now, last = [], 0, [], 0, None
    for _ in range(rng.randrange(1, 16)):
        now += rng.randrange(0, 3)
        roll = rng.random()
        if roll < 0.45 or not open_requests:
            last_id, last = last, rng.choice("ABC")
            if last != last_id:
                sent += 1
                open_requests.append(sent)
            events.append(("select", now, last))
        else:
            number = open_requests.pop(rng.randrange(len(open_requests)))
            if roll < 0.6:
                events.append(("fail", now, number, rng.choice(["", "offline"])))
            else:
                status = rng.choice([200, 200, 201, 299, 300, 404, 503])
                body = rng.choice([None, 0, [], {"request": number}])
                events.append(("respond", now, number, status, body))
    if rng.random() < 0.3:
        events.append(("unmount", now))
        for number in open_requests:
            events.append(("respond", now + 1, number, 200, {"request": number}))
    return events


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(32)
        original_wrong = 0
        for _ in range(3000):
            events = random_timeline(rng)
            expected = brute_force(events)
            for panel in FIXED:
                self.assertEqual(replay(events, panel), expected, events)
            original_wrong += replay(events, OriginalPanel) != expected
        # The generator must really produce races and failures.
        self.assertGreater(original_wrong, 500)


class LatestOnly(unittest.TestCase):
    """Futures are finished by hand, so no test depends on real time."""

    def run_calls(self, scenario):
        return asyncio.run(asyncio.wait_for(scenario(), 5))

    def test_single_call_passes_value_and_arguments(self):
        async def scenario():
            async def fetch(a, *, b):
                return a + b
            return await latest_only(fetch)(1, b=2)
        self.assertEqual(self.run_calls(scenario), 3)

    def test_old_call_is_superseded_and_cancelled(self):
        cancelled = []

        async def scenario():
            gates = {}

            async def fetch(key):
                gates[key] = asyncio.get_running_loop().create_future()
                try:
                    return await gates[key]
                except asyncio.CancelledError:
                    cancelled.append(key)
                    raise
            call = latest_only(fetch)
            first = asyncio.ensure_future(call("A"))
            await asyncio.sleep(0.001)
            second = asyncio.ensure_future(call("B"))
            await asyncio.sleep(0.001)
            gates["B"].set_result("b")
            return await asyncio.gather(first, second, return_exceptions=True)

        first, second = self.run_calls(scenario)
        self.assertIsInstance(first, Superseded)
        self.assertEqual(second, "b")
        self.assertEqual(cancelled, ["A"])

    def stubborn(self, fail):
        """The old call ignores the cancel and still finishes."""
        async def scenario():
            async def fetch(key):
                try:
                    await asyncio.sleep(0 if key == "B" else 60)
                except asyncio.CancelledError:
                    if fail:
                        raise OSError("socket closed")
                return key
            call = latest_only(fetch)
            first = asyncio.ensure_future(call("A"))
            await asyncio.sleep(0.001)
            second = asyncio.ensure_future(call("B"))
            return await asyncio.gather(first, second, return_exceptions=True)
        return self.run_calls(scenario)

    def test_call_that_ignores_cancel(self):
        for fail in (False, True):
            first, second = self.stubborn(fail)
            self.assertIsInstance(first, Superseded)
            self.assertEqual(second, "B")

    def test_error_of_the_newest_call_is_kept(self):
        async def scenario():
            async def fetch():
                raise OSError("offline")
            await latest_only(fetch)()
        with self.assertRaises(OSError):
            self.run_calls(scenario)

    def test_calls_in_turn_both_succeed(self):
        async def scenario():
            async def fetch(key):
                return key
            call = latest_only(fetch)
            return [await call("A"), await call("B")]
        self.assertEqual(self.run_calls(scenario), ["A", "B"])

    def test_two_wrappers_do_not_interfere(self):
        async def scenario():
            async def fetch(key):
                await asyncio.sleep(0)
                return key
            return await asyncio.gather(latest_only(fetch)("A"), latest_only(fetch)("B"))
        self.assertEqual(self.run_calls(scenario), ["A", "B"])

    def test_cancel_from_the_caller_stays_a_cancel(self):
        async def scenario():
            async def fetch(key):
                await asyncio.sleep(0 if key == "B" else 60)
                return key
            call = latest_only(fetch)
            first = asyncio.ensure_future(call("A"))
            await asyncio.sleep(0.001)
            second = asyncio.ensure_future(call("B"))
            first.cancel()
            return await asyncio.gather(first, second, return_exceptions=True)

        async def alone():
            async def fetch():
                await asyncio.sleep(60)
            task = asyncio.ensure_future(latest_only(fetch)())
            await asyncio.sleep(0.001)
            task.cancel()
            return await asyncio.gather(task, return_exceptions=True)

        self.assertIsInstance(self.run_calls(alone)[0], asyncio.CancelledError)
        first, second = self.run_calls(scenario)
        self.assertIsInstance(first, asyncio.CancelledError)
        self.assertEqual(second, "B")

    def test_cancel_from_the_caller_wins_when_the_function_ignores_it(self):
        for fail in (False, True):
            for newer_call in (False, True):
                async def scenario():
                    async def fetch(key):
                        try:
                            await asyncio.sleep(0 if key == "B" else 60)
                        except asyncio.CancelledError:
                            if fail:
                                raise OSError("socket closed")
                        return key
                    call = latest_only(fetch)
                    first = asyncio.ensure_future(call("A"))
                    await asyncio.sleep(0.001)
                    first.cancel()
                    if newer_call:
                        self.assertEqual(await call("B"), "B")
                    return await asyncio.gather(first, return_exceptions=True)
                with self.subTest(fail=fail, newer_call=newer_call):
                    self.assertIsInstance(self.run_calls(scenario)[0], asyncio.CancelledError)

    def test_cancel_that_was_handled_before_the_call_does_not_count(self):
        async def scenario():
            async def fetch(key):
                await asyncio.sleep(0 if key == "B" else 60)
                return key
            call = latest_only(fetch)

            async def caller():
                try:
                    await asyncio.sleep(60)
                except asyncio.CancelledError:
                    pass  # the caller goes on, for example to clean up
                return await call("A")
            first = asyncio.ensure_future(caller())
            await asyncio.sleep(0.001)
            first.cancel()
            await asyncio.sleep(0.001)
            second = await call("B")
            return await asyncio.gather(first, return_exceptions=True) + [second]
        first, second = self.run_calls(scenario)
        self.assertIsInstance(first, Superseded)
        self.assertEqual(second, "B")

    def test_timeout_around_a_call_stays_a_timeout(self):
        async def scenario():
            async def fetch():
                await asyncio.sleep(60)
            async with asyncio.timeout(0.001):
                await latest_only(fetch)()
        with self.assertRaises(TimeoutError):
            self.run_calls(scenario)


if __name__ == "__main__":
    unittest.main()
