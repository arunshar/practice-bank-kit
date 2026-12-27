"""Tests for d051. Parsers and the brute force model live in this file."""
import json
import random
import threading
import unittest

from solution import (RELOAD_FRAME, ChatState, EventStore, Feed, format_frame,
                      handle_request, mock_reply, parse_last_event_id)


def read(frames):
    """Turn SSE blocks into ("reload",) or ("event", dict) items, checking their shape."""
    items = []
    for frame in frames:
        if frame == RELOAD_FRAME:
            items.append(("reload",))
            continue
        lines = frame.split("\n")
        assert len(lines) == 4 and lines[2:] == ["", ""], frame
        assert lines[1].startswith("data: "), frame
        event = json.loads(lines[1][len("data: "):])
        assert lines[0] == f"id: {event['id']}", frame
        items.append(("event", event))
    return items


def ids(frames):
    return ["reload" if item[0] == "reload" else item[1]["id"] for item in read(frames)]


def filled(count, retention=None):
    store = EventStore(retention)
    for number in range(1, count + 1):
        store.create("order", f"m{number}")
    return store


class RestTests(unittest.TestCase):
    def test_source_example(self):
        store = EventStore()
        reply = handle_request(store, "POST", "/api/events",
                               {"type": "order", "message": "Order accepted"})
        self.assertEqual(reply, {"status": 201,
                                 "body": {"id": 1, "type": "order", "message": "Order accepted"}})
        self.assertEqual(handle_request(store, "GET", "/api/events"),
                         {"status": 200, "body": [reply["body"]]})

    def test_client_cannot_choose_id(self):
        reply = handle_request(EventStore(), "POST", "/api/events",
                               {"id": 99, "type": "order", "message": "x"})
        self.assertEqual(reply["body"]["id"], 1)

    def test_bad_bodies(self):
        store = EventStore()
        for body in (None, [], "text", {}, {"type": "order"}, {"type": "", "message": "x"},
                     {"type": "order", "message": "  "}, {"type": 1, "message": "x"}):
            with self.subTest(body=body):
                self.assertEqual(handle_request(store, "POST", "/api/events", body)["status"], 400)
        self.assertEqual(store.history(), [])

    def test_routes(self):
        store = EventStore()
        self.assertEqual(handle_request(store, "GET", "/api/other")["status"], 404)
        self.assertEqual(handle_request(store, "GET", "/api/events/stream")["status"], 404)
        self.assertEqual(handle_request(store, "DELETE", "/api/events")["status"], 405)

    def test_returned_dicts_are_copies(self):
        store = EventStore()
        made = store.create("order", "a")
        made["message"] = "changed"
        store.history()[0]["message"] = "changed"
        self.assertEqual(store.history()[0]["message"], "a")


class StreamTests(unittest.TestCase):
    def test_live_event_is_delivered_once(self):
        store = EventStore()
        connection = store.connect()
        self.assertEqual(connection.frames(), [])
        store.create("order", "Order accepted")
        self.assertEqual(connection.frames(), [
            'id: 1\ndata: {"id":1,"type":"order","message":"Order accepted"}\n\n'])
        self.assertEqual(connection.frames(), [])

    def test_reconnect_sends_only_later_events(self):
        store = filled(3)
        self.assertEqual(ids(store.connect().frames()), [1, 2, 3])
        self.assertEqual(ids(store.connect(0).frames()), [1, 2, 3])
        self.assertEqual(ids(store.connect(1).frames()), [2, 3])
        self.assertEqual(ids(store.connect(3).frames()), [])

    def test_retention_edges(self):
        store = filled(5, retention=2)  # holds 4 and 5
        self.assertEqual([e["id"] for e in store.history()], [4, 5])
        self.assertEqual(ids(store.connect().frames()), [4, 5])
        self.assertEqual(ids(store.connect(3).frames()), [4, 5])  # nothing was missed
        self.assertEqual(ids(store.connect(2).frames()), ["reload", 4, 5])
        self.assertEqual(ids(store.connect(1).frames()), ["reload", 4, 5])
        self.assertEqual(ids(store.connect(4).frames()), [5])
        self.assertEqual(ids(store.connect(5).frames()), [])

    def test_last_id_from_before_a_restart(self):
        self.assertEqual(ids(filled(2).connect(3).frames()), ["reload", 1, 2])
        self.assertEqual(ids(EventStore().connect(7).frames()), ["reload"])

    def test_close(self):
        store = filled(1)
        connection = store.connect()
        self.assertEqual(store.connection_count, 1)
        connection.close()
        connection.close()
        store.create("order", "late")
        self.assertEqual(connection.frames(), [])
        self.assertEqual(store.connection_count, 0)

    def test_invalid_arguments(self):
        for retention in (0, -1):
            with self.assertRaises(ValueError):
                EventStore(retention)
        with self.assertRaises(ValueError):
            filled(2).connect(-1)
        with self.assertRaises(ValueError):
            EventStore().create("order", None)

    def test_frame_keeps_newlines_inside_one_data_line(self):
        event = {"id": 4, "type": "note", "message": "a\nb\r\nc\u2028d"}
        self.assertEqual(read([format_frame(event)]), [("event", event)])
        self.assertNotIn("\r", format_frame(event))

    def test_header_parsing(self):
        self.assertEqual(parse_last_event_id("0"), 0)
        self.assertEqual(parse_last_event_id("42"), 42)
        self.assertEqual(parse_last_event_id("9" * 18), int("9" * 18))
        for bad in (None, "", "-1", "+1", " 1", "1 ", "1.0", "abc", "\u0663", "\u00b2",
                    "9" * 19, "9" * 5000):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_last_event_id(bad))

    def test_thousand_events(self):
        store = EventStore()
        connection, feed = store.connect(), Feed()
        for number in range(1000):
            store.create("order", str(number))
        for item in read(connection.frames()):
            feed.add(item[1])
        self.assertEqual([e["id"] for e in feed.events()], list(range(1, 1001)))

    def test_connect_while_events_are_created(self):
        store = EventStore()
        start = threading.Barrier(5)

        def produce():
            start.wait()
            for _ in range(300):
                store.create("order", "x")

        workers = [threading.Thread(target=produce) for _ in range(4)]
        for worker in workers:
            worker.start()
        start.wait()
        connections = [store.connect() for _ in range(20)]
        for worker in workers:
            worker.join()
        for connection in connections:
            self.assertEqual(ids(connection.frames()), list(range(1, 1201)))

    def test_random_runs_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(300):
            retention = rng.choice([None, 1, 2, 3, 8])
            store, made = EventStore(retention), []
            connection, expected = store.connect(), []
            for _ in range(40):
                action = rng.random()
                if action < 0.5:
                    made.append(store.create("order", str(len(made))))
                    expected.append(made[-1]["id"])
                elif action < 0.75:
                    self.assertEqual(ids(connection.frames()), expected)
                    expected = []
                else:
                    connection.close()
                    last = rng.choice([None, rng.randint(0, len(made) + 2)])
                    connection = store.connect(last)
                    kept = made if retention is None else made[-retention:]
                    kept_ids = [e["id"] for e in kept]
                    if last is None:
                        expected = kept_ids
                    elif last > len(made) or any(i not in kept_ids
                                                 for i in range(last + 1, len(made) + 1)):
                        expected = ["reload"] + kept_ids
                    else:
                        expected = [i for i in kept_ids if i > last]
            self.assertEqual(ids(connection.frames()), expected)
            self.assertEqual(store.history(), made if retention is None else made[-retention:])


class FeedTests(unittest.TestCase):
    def test_history_and_stream_in_any_order(self):
        feed = Feed()
        for event_id in (3, 1, 3, 2, 1):
            feed.add({"id": event_id, "type": "order", "message": str(event_id)})
        self.assertEqual([e["id"] for e in feed.events()], [1, 2, 3])
        self.assertEqual(feed.last_id, 3)
        self.assertFalse(feed.add({"id": 2, "type": "order", "message": "again"}))
        self.assertEqual(feed.events()[1]["message"], "2")

    def test_clear_allows_reused_ids(self):
        feed = Feed()
        self.assertIsNone(feed.last_id)
        self.assertTrue(feed.add({"id": 1, "type": "order", "message": "old"}))
        feed.clear()
        self.assertTrue(feed.add({"id": 1, "type": "order", "message": "new"}))
        self.assertEqual(feed.events()[0]["message"], "new")

    def test_bad_ids(self):
        for bad in (0, -1, "1", 1.0, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Feed().add({"id": bad, "type": "order", "message": "x"})

    def test_status(self):
        feed = Feed()
        self.assertEqual(feed.status, "connecting")
        feed.opened()
        self.assertEqual(feed.status, "live")
        feed.failed()
        self.assertEqual(feed.status, "reconnecting")
        feed.failed(permanent=True)
        self.assertEqual(feed.status, "closed")

    def test_acceptance_with_lost_connections(self):
        rng = random.Random(7)
        store, feed = EventStore(), Feed()
        connection, seen = store.connect(), None
        for number in range(500):
            store.create("order", str(number))
            if rng.random() < 0.3:
                frames = connection.frames()
                arrived = frames[: rng.randint(0, len(frames))]  # the rest is lost in transit
                for item in read(arrived):
                    feed.add(item[1])
                    seen = item[1]["id"]
                if len(arrived) < len(frames) or rng.random() < 0.3:
                    connection.close()
                    connection = store.connect(seen)
        for item in read(connection.frames()):
            feed.add(item[1])
        self.assertEqual(feed.events(), store.history())


class AdversarialTests(unittest.TestCase):
    def test_retention_of_one_and_a_huge_last_id(self):
        store = filled(3, retention=1)
        self.assertEqual(ids(store.connect(2).frames()), [3])
        self.assertEqual(ids(store.connect(1).frames()), ["reload", 3])
        self.assertEqual(ids(store.connect(10**30).frames()), ["reload", 3])

    def test_non_ascii_text_and_surrogates_survive_the_wire(self):
        store = EventStore()
        connection = store.connect()
        made = store.create("\u0663", "caf\u00e9 \U0001f600 \ud800 data: x\n\nid: 99")
        frames = connection.frames()
        self.assertEqual(read(frames), [("event", made)])
        frames[0].encode("utf-8")  # a lone surrogate is escaped, so the block can be sent


class ChatTests(unittest.TestCase):
    def test_send_and_reply(self):
        chat = ChatState()
        request = chat.submit("  where is my order?  ")
        self.assertTrue(chat.sending)
        chat.resolve(request, mock_reply(chat.messages))
        self.assertFalse(chat.sending)
        self.assertEqual(chat.messages, [
            {"role": "user", "text": "where is my order?"},
            {"role": "assistant", "text": "[mock] You said: where is my order?"}])

    def test_refused_sends(self):
        chat = ChatState()
        self.assertIsNone(chat.submit("   "))
        chat.submit("one")
        self.assertIsNone(chat.submit("two"))
        self.assertIsNone(chat.retry())
        self.assertEqual(len(chat.messages), 1)

    def test_failure_retry_and_late_reply(self):
        chat = ChatState()
        self.assertIsNone(chat.retry())
        first = chat.submit("hi")
        chat.reject(first, "timeout")
        self.assertEqual((chat.sending, chat.error), (False, "timeout"))
        second = chat.retry()
        self.assertNotEqual(first, second)
        self.assertIsNone(chat.error)
        chat.resolve(first, "late")
        chat.reject(first, "late")
        self.assertEqual((chat.sending, chat.error, len(chat.messages)), (True, None, 1))
        chat.resolve(second, "hello")
        chat.resolve(second, "hello again")
        chat.reject(second, "after the reply")
        self.assertEqual([m["text"] for m in chat.messages], ["hi", "hello"])
        self.assertIsNone(chat.error)

    def test_new_message_clears_error(self):
        chat = ChatState()
        chat.reject(chat.submit("a"), "down")
        self.assertIsNotNone(chat.submit("b"))
        self.assertIsNone(chat.error)

    def test_mock_reply_uses_newest_user_message(self):
        history = [{"role": "user", "text": "a"}, {"role": "user", "text": "b"},
                   {"role": "assistant", "text": "c"}]
        self.assertEqual(mock_reply(history), "[mock] You said: b")
        with self.assertRaises(ValueError):
            mock_reply([])


if __name__ == "__main__":
    unittest.main()
