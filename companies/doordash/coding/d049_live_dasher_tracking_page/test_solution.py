"""Tests for d049. They import only from the module `solution`."""
from __future__ import annotations

import copy
import json
import random
import unittest

from solution import (
    OpaqueIdTracker,
    SSEParser,
    TrackingClient,
    apply_event,
    format_sse,
    initial_state,
    parse_last_event_id,
    reduce_events,
    reduce_many,
    replay_after,
    run,
    to_event,
)


def ev(event_id, order_id="o1", lat=37.7, lng=-122.4, status="picked_up"):
    return {"id": event_id, "order_id": order_id, "lat": lat, "lng": lng, "status": status}


def msg(event_id, event="location", **fields):
    data = ev(1, **fields)
    del data["id"]
    return {"event": event, "data": json.dumps(data), "id": str(event_id)}


def expected_state(order_id, events):
    """Brute force: the winner is the first own event that carries the highest own id."""
    own = [e for e in events if e["order_id"] == order_id]
    if not own:
        return {"order_id": order_id, "last_event_id": 0, "location": None, "status": "waiting"}
    top = max(e["id"] for e in own)
    first = [e for e in own if e["id"] == top][0]
    return {"order_id": order_id, "last_event_id": top,
            "location": {"lat": first["lat"], "lng": first["lng"]}, "status": first["status"]}


class FakeStream:
    def __init__(self, url, on_open, on_message, on_error):
        self.url, self.on_open, self.on_message, self.on_error = url, on_open, on_message, on_error
        self.closes = 0

    def close(self):
        self.closes += 1


class FakeConnect:
    def __init__(self):
        self.streams = []

    def __call__(self, url, on_open, on_message, on_error):
        self.streams.append(FakeStream(url, on_open, on_message, on_error))
        return self.streams[-1]


def started(order_id="o1"):
    connect = FakeConnect()
    client = TrackingClient(order_id, connect)
    client.start()
    return client, connect


class StateTests(unittest.TestCase):
    def test_source_empty_input(self):
        self.assertEqual(run('{"order_id":"o1","events":[]}'),
                         '{"order_id":"o1","last_event_id":0,"location":null,"status":"waiting"}')

    def test_mixed_stream_example(self):
        events = [ev(7), ev(7), ev(5, lat=37.0, lng=-122.0, status="assigned"),
                  ev(9, "o2", 40.0, -74.0, "delivered"), ev(8, lat=37.8, lng=-122.5)]
        self.assertEqual(run(json.dumps({"order_id": "o1", "events": events})),
                         '{"order_id":"o1","last_event_id":8,"location":{"lat":37.8,"lng":-122.5},'
                         '"status":"picked_up"}')

    def test_ignored_event_returns_same_object(self):
        state = apply_event(initial_state("o1"), ev(7))
        for ignored in (ev(7, lat=1.0), ev(6), ev(8, "o2"), ev(8, "O1")):
            self.assertIs(apply_event(state, ignored), state)

    def test_arguments_are_not_changed(self):
        state, event = initial_state("o1"), ev(3)
        before = copy.deepcopy((state, event))
        after = apply_event(state, event)
        self.assertIsNot(after, state)
        self.assertEqual((state, event), before)

    def test_gap_and_bounds_are_accepted(self):
        state = reduce_events("o1", [ev(1, lat=-90, lng=-180), ev(10**9, lat=90, lng=180)])
        self.assertEqual((state["last_event_id"], state["location"]), (10**9, {"lat": 90, "lng": 180}))
        self.assertEqual(reduce_events("o1", [ev(1, lat=-90, lng=-180)])["last_event_id"], 1)
        self.assertEqual(initial_state("x" * 100)["order_id"], "x" * 100)

    def test_invalid_events(self):
        bad = [ev(0), ev(-1), ev(10**9 + 1), ev(True), ev(1.0), ev("1"), ev(1, ""), ev(1, "x" * 101),
               ev(1, lat=90.01), ev(1, lat=-90.01), ev(1, lng=180.01), ev(1, lng=-180.01),
               ev(1, lat=float("nan")), ev(1, lat=True), ev(1, lng="0"), ev(1, status="waiting"),
               ev(1, status="Delivered"), {"id": 1}, [1]]
        for event in bad:
            with self.subTest(event=event), self.assertRaises(ValueError):
                apply_event(initial_state("o1"), event)

    def test_invalid_order_and_input(self):
        for order_id in ("", "x" * 101, None, 5):
            with self.assertRaises(ValueError):
                initial_state(order_id)
        for text in ("[]", '{"order_id":"o1"}', '{"events":[]}', "not json"):
            with self.assertRaises(ValueError):
                run(text)

    def test_random_against_brute_force(self):
        rng = random.Random(49)
        for _ in range(1500):
            events = [ev(rng.randint(1, 8), rng.choice(["o1", "o1", "o2"]), rng.randint(-90, 90),
                         rng.randint(-180, 180), rng.choice(["assigned", "picked_up", "delivered"]))
                      for _ in range(rng.randint(0, 9))]
            self.assertEqual(reduce_events("o1", iter(events)), expected_state("o1", events))

    def test_largest_input(self):
        events = [ev(i) for i in range(1, 100_001)]
        self.assertEqual(reduce_events("o1", events)["last_event_id"], 100_000)


class VariantTests(unittest.TestCase):
    def test_opaque_ids(self):
        tracker = OpaqueIdTracker("o1", 2)
        self.assertEqual(tracker.state, initial_state("o1"))
        first = tracker.apply(ev("b", status="assigned"))
        self.assertEqual(first["last_event_id"], "b")
        self.assertIs(tracker.apply(ev("b", lat=1.0)), first)  # duplicate
        self.assertIs(tracker.apply(ev("z", "o2")), first)  # other order
        self.assertEqual(tracker.apply(ev("a", status="assigned"))["last_event_id"], "a")
        self.assertIs(tracker.apply(ev("b", lat=1.0, status="assigned")), tracker.state)  # still held
        tracker.apply(ev("c"))  # "b" is now the third newest and is forgotten
        self.assertEqual(tracker.apply(ev("b"))["last_event_id"], "b")

    def test_opaque_status_never_moves_back(self):
        tracker = OpaqueIdTracker("o1", 1)
        done = tracker.apply(ev("x", status="delivered"))
        self.assertIs(tracker.apply(ev("y", status="picked_up")), done)
        self.assertIs(tracker.apply(ev("z", status="assigned")), done)

    def test_opaque_invalid(self):
        for capacity in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                OpaqueIdTracker("o1", capacity)
        for bad in ("", "x" * 101, 3, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                OpaqueIdTracker("o1", 1).apply(ev(bad))

    def test_opaque_random_against_brute_force(self):
        rng = random.Random(7)
        rank = ["assigned", "picked_up", "delivered"]
        for _ in range(500):
            capacity = rng.randint(1, 4)
            tracker, applied = OpaqueIdTracker("o1", capacity), []
            for step in range(12):
                event = ev(rng.choice("abcdef"), lat=step, status=rng.choice(rank[:2] * 4 + rank[2:]))
                recent = [e["id"] for e in applied[-capacity:]]
                if event["id"] not in recent and (
                        not applied or rank.index(event["status"]) >= rank.index(applied[-1]["status"])):
                    applied.append(event)
                state = tracker.apply(event)
                if applied:
                    self.assertEqual((state["last_event_id"], state["location"]["lat"]),
                                     (applied[-1]["id"], applied[-1]["lat"]))

    def test_many_orders(self):
        events = [ev(2), ev(1, "o2"), ev(9, "o3"), ev(1)]
        states = reduce_many(["o1", "o2", "o4", "o1"], iter(events))
        self.assertEqual(sorted(states), ["o1", "o2", "o4"])
        for order_id, state in states.items():
            self.assertEqual(state, expected_state(order_id, events))
        with self.assertRaises(ValueError):
            reduce_many(["o1"], [ev(0, "o9")])

    def test_snapshot_after_a_gap(self):
        state = apply_event(initial_state("o1"), ev(3))
        self.assertEqual(apply_event(state, ev(40, lat=1.0))["last_event_id"], 40)
        self.assertIs(apply_event(state, ev(3, lat=1.0)), state)


class WireTests(unittest.TestCase):
    SOURCE_FRAME = ('id: 7\nevent: location\ndata: '
                    '{"order_id":"o1","lat":37.7,"lng":-122.4,"status":"picked_up"}\n\n')

    def test_source_frame(self):
        self.assertEqual(format_sse(ev(7)), self.SOURCE_FRAME)
        messages = SSEParser().feed(self.SOURCE_FRAME)
        self.assertEqual([to_event(m) for m in messages], [ev(7)])

    def test_every_split_and_line_ending(self):
        for end in ("\n", "\r\n", "\r"):
            text = (self.SOURCE_FRAME + format_sse(ev(8))).replace("\n", end)
            for cut in range(len(text) + 1):
                parser = SSEParser()
                messages = parser.feed(text[:cut]) + parser.feed("") + parser.feed(text[cut:])
                self.assertEqual([to_event(m) for m in messages], [ev(7), ev(8)], (end, cut))

    def test_crlf_split_does_not_end_a_message_early(self):
        parser = SSEParser()
        self.assertEqual(parser.feed("data: a\r"), [])
        self.assertEqual(parser.feed("\ndata: b\r\n"), [])
        self.assertEqual(parser.feed("\r\n"), [{"event": "message", "data": "a\nb", "id": ""}])

    def test_field_rules(self):
        text = ("\ufeff: ping\n\nevent: x\n\ndata:  two spaces\ndata\nretry: 5\nid: 3\n\n"
                "data:y\nid: a\0b\n\ndata: unfinished\n")
        self.assertEqual(SSEParser().feed(text), [
            {"event": "message", "data": " two spaces\n", "id": "3"},
            {"event": "message", "data": "y", "id": "3"},
        ])

    def test_to_event_rejects_bad_messages(self):
        self.assertIsNone(to_event(msg(1, event="message")))
        for bad_id in ("", "0", "-1", "1.5", " 1", "\u0661", "\u00b2", "1000000001", "9" * 40):
            with self.subTest(bad_id=bad_id), self.assertRaises(ValueError):
                to_event(msg(bad_id))
        for data in ("{", "[1]", '{"order_id":"o1"}'):
            with self.assertRaises(ValueError):
                to_event({"event": "location", "data": data, "id": "1"})

    def test_sse_id_wins_over_data_field(self):
        data = json.dumps({**ev(99), "extra": 1})
        self.assertEqual(to_event({"event": "location", "data": data, "id": "4"})["id"], 4)

    def test_newline_in_order_id_survives(self):
        event = ev(2, "a\n\nb")
        self.assertEqual([to_event(m) for m in SSEParser().feed(format_sse(event))], [event])


class ServerTests(unittest.TestCase):
    def test_header(self):
        for header, number in ((None, 0), ("", 0), ("0", 0), ("12", 12), ("1000000000", 10**9)):
            self.assertEqual(parse_last_event_id(header), number)
        for bad in ("x", "-1", "+1", " 1", "1_000", "\u0661", "1000000001"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_last_event_id(bad)

    def test_replay_example_and_edges(self):
        log = [ev(3), ev(1), ev(2), ev(2, "o2")]
        self.assertEqual(replay_after(log, "o1", 1), [ev(2), ev(3)])
        self.assertEqual(replay_after(log, "o1", 0), [ev(1), ev(2), ev(3)])
        self.assertEqual(replay_after(log, "o1", 3), [])
        for bad in (-1, True, "1", 10**9 + 1):
            with self.assertRaises(ValueError):
                replay_after(log, "o1", bad)
        with self.assertRaises(ValueError):
            replay_after(log, "", 0)


class ClientTests(unittest.TestCase):
    def test_connection_states(self):
        client, connect = started()
        stream = connect.streams[0]
        self.assertEqual(stream.url, "/api/orders/o1/tracking")
        self.assertEqual(client.connection, "waiting")
        stream.on_open()
        self.assertEqual(client.connection, "connected")
        stream.on_error(False)
        self.assertEqual(client.connection, "reconnecting")
        self.assertEqual((stream.closes, len(connect.streams)), (0, 1))
        stream.on_open()
        self.assertEqual(client.connection, "connected")

    def test_error_before_first_open(self):
        client, connect = started()
        connect.streams[0].on_error(False)
        self.assertEqual(client.connection, "reconnecting")

    def test_messages_and_bad_messages(self):
        client, connect = started()
        stream = connect.streams[0]
        stream.on_message(msg(2))
        before = client.state
        for ignored in (msg(2), msg(1), msg(9, order_id="o2"), msg(3, event="ping")):
            stream.on_message(ignored)
        self.assertIs(client.state, before)
        stream.on_message(msg("x"))
        stream.on_message({"event": "location", "data": "{", "id": "3"})
        self.assertEqual((client.rejected, stream.closes), (2, 0))

    def test_start_twice_opens_one_stream(self):
        client, connect = started()
        client.start()
        self.assertEqual(len(connect.streams), 1)

    def test_close_is_safe_and_late_callbacks_are_ignored(self):
        client, connect = started()
        stream = connect.streams[0]
        client.close()
        client.close()
        stream.on_open()
        stream.on_message(msg(1))
        stream.on_error(False)
        stream.on_error(True)
        self.assertEqual((stream.closes, client.connection), (1, "closed"))
        self.assertEqual(client.state, initial_state("o1"))

    def test_start_after_close_resumes(self):
        client, connect = started()
        connect.streams[0].on_message(msg(4))
        client.close()
        client.start()
        self.assertEqual(connect.streams[1].url, "/api/orders/o1/tracking?last_event_id=4")
        self.assertEqual(client.connection, "waiting")

    def test_fatal_error_and_retry(self):
        client, connect = started()
        first = connect.streams[0]
        client.retry()  # nothing to retry yet
        self.assertEqual(len(connect.streams), 1)
        first.on_message(msg(5))
        first.on_error(True)
        self.assertEqual((client.connection, first.closes), ("failed", 1))
        client.retry()
        self.assertEqual(client.connection, "reconnecting")
        self.assertEqual(connect.streams[1].url, "/api/orders/o1/tracking?last_event_id=5")
        first.on_open()
        first.on_message(msg(8))
        self.assertEqual((client.connection, client.state["last_event_id"]), ("reconnecting", 5))

    def test_delivered_closes_the_stream(self):
        client, connect = started()
        stream = connect.streams[0]
        stream.on_message(msg(1, status="delivered"))
        self.assertEqual((client.connection, stream.closes), ("closed", 1))
        client.start()
        client.retry()
        self.assertEqual(len(connect.streams), 1)

    def test_switch_order(self):
        client, connect = started()
        old = connect.streams[0]
        old.on_message(msg(6))
        old.on_message(msg("x"))
        client.switch_order("o1")
        self.assertEqual((old.closes, client.state["last_event_id"]), (0, 6))
        client.switch_order("a/b ?")
        new = connect.streams[1]
        self.assertEqual(new.url, "/api/orders/a%2Fb%20%3F/tracking")
        self.assertEqual((old.closes, client.state, client.rejected, client.connection),
                         (1, initial_state("a/b ?"), 0, "waiting"))
        old.on_message(msg(9, order_id="a/b ?"))
        self.assertEqual(client.state["last_event_id"], 0)
        with self.assertRaises(ValueError):
            client.switch_order("")
        self.assertEqual(new.closes, 0)

    def test_switch_without_a_stream_stays_closed(self):
        connect = FakeConnect()
        client = TrackingClient("o1", connect)
        client.switch_order("o2")
        self.assertEqual((connect.streams, client.connection), ([], "waiting"))

    def test_random_reconnects_reach_the_server_state(self):
        rng = random.Random(4949)
        for _ in range(300):
            log = [ev(i, lat=rng.randint(-90, 90), status="assigned") for i in range(1, rng.randint(1, 15))]
            client, connect = started()
            seen = 0
            while seen < len(log):
                stream = connect.streams[-1]
                stream.on_open()
                start = rng.randint(0, seen)  # the replay may repeat old events
                stop = rng.randint(seen, len(log))
                for event in log[start:stop]:
                    for piece in SSEParser().feed(format_sse(event)):
                        stream.on_message(piece)
                seen = stop
                if rng.random() < 0.2:
                    stream.on_error(True)
                    client.retry()
                else:
                    stream.on_error(False)
            self.assertEqual(client.state, expected_state("o1", log))


class AdversarialTests(unittest.TestCase):
    def test_deeply_nested_data_is_a_bad_message_not_a_crash(self):
        deep = "[" * 100_000 + "]" * 100_000
        client, connect = started()
        connect.streams[0].on_message({"event": "location", "data": deep, "id": "1"})
        self.assertEqual((client.rejected, client.state), (1, initial_state("o1")))
        with self.assertRaises(ValueError):
            run('{"order_id":"o1","events":' + deep + "}")

    def test_resume_after_the_smallest_id(self):
        client, connect = started()
        connect.streams[0].on_message(msg(1))
        connect.streams[0].on_error(True)
        client.retry()
        self.assertEqual(connect.streams[1].url, "/api/orders/o1/tracking?last_event_id=1")


if __name__ == "__main__":
    unittest.main()
