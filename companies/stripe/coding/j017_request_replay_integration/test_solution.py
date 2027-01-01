"""Tests for j017: Request replay integration."""

import copy
import io
import json
import os
import random
import tempfile
import threading
import unittest
import urllib.error
import urllib.response
from email.message import Message
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from solution import (
    BLOCKED,
    FAILED,
    OK,
    Recorded,
    Request,
    Response,
    find_failures,
    http_transport,
    load_requests,
    parse_log,
    replace_in_body,
    replace_in_url,
    replay,
    replay_template,
    replay_unchanged,
    replay_with_new_id,
    requests_that_hold,
    response_id,
)

ID_CHARACTERS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")

LOG_TEXT = """[
 {"request": {"method": "POST", "path": "/v1/customers", "body": {"email": "a@example.com"}},
  "response": {"status": 201, "body": {"id": "cus_1", "email": "a@example.com"}}},
 {"request": {"method": "POST", "path": "/v1/charges", "body": {"customer": "cus_1", "amount": 500}},
  "response": {"status": 201, "body": {"id": "ch_1", "customer": "cus_1", "amount": 500}}},
 {"request": {"method": "GET", "path": "/v1/customers/cus_1"},
  "response": {"status": 200, "body": {"id": "cus_1", "email": "a@example.com"}}},
 {"request": {"method": "POST", "path": "/v1/charges/ch_1/refund", "body": {"reason": "duplicate"}},
  "response": {"status": 201, "body": {"id": "re_1", "charge": "ch_1"}}}
]"""


class FakeApi:
    """A small payment API that makes its own ids and remembers its objects."""

    def __init__(self, ids, broken=()):
        self.ids = iter(ids)
        self.broken = set(broken)  # 0-based numbers of the calls that give 500
        self.objects = {}
        self.sent = []

    def __call__(self, request):
        number = len(self.sent)
        self.sent.append(request)
        if number in self.broken:
            return Response(500, {"error": "server error"})
        parts = request.path.strip("/").split("/")[1:]
        body = request.body or {}
        if request.method == "POST" and parts == ["customers"]:
            return self.create(email=body["email"])
        if request.method == "POST" and parts == ["charges"]:
            if body["customer"] not in self.objects:
                return Response(404, {"error": "no such customer"})
            return self.create(customer=body["customer"], amount=body["amount"])
        if len(parts) >= 2 and parts[1] not in self.objects:
            return Response(404, {"error": "no such object"})
        if request.method == "GET" and len(parts) == 2:
            return Response(200, dict(self.objects[parts[1]]))
        if request.method == "POST" and parts[2:] == ["refund"]:
            return self.create(charge=parts[1])
        return Response(400, {"error": "bad request"})

    def create(self, **fields):
        new_id = next(self.ids)
        self.objects[new_id] = {"id": new_id, **fields}
        return Response(201, dict(self.objects[new_id]))


def entry(method, path, body, status, reply):
    return Recorded(Request(method, path, body), Response(status, reply))


def scripted(*replies):
    """A send function with fixed replies. It keeps the requests it saw."""
    queue = list(replies)

    def send(request):
        send.sent.append(request)
        reply = queue.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    send.sent = []
    return send


FIVE_TEXT = """[
 {"method": "POST", "url": "/v1/customers", "body": {"email": "a@example.com"}},
 {"method": "GET", "url": "/v1/prices/price_basic"},
 {"method": "GET", "url": "/v1/customers/cus_123"},
 {"method": "POST", "url": "/v1/invoices",
  "body": {"customer": "cus_123", "lines": [{"price": "price_basic", "quantity": 2}]}},
 {"method": "POST", "url": "/v1/customers/cus_123/notes",
  "body": {"author": {"customer": "cus_123"}, "text": "Ask cus_123 about cus_1234"}}
]"""


class FiveApi:
    """A server that answers the five requests and makes its own customer id."""

    def __init__(self, new_id="cus_900", raw=False):
        self.new_id = new_id
        self.raw = raw
        self.known = set()
        self.sent = []

    def __call__(self, request):
        self.sent.append(request)
        parts, body = request.path.strip("/").split("/"), request.body or {}
        if parts == ["v1", "customers"]:
            self.known.add(self.new_id)
            reply = {"id": self.new_id, "email": body["email"]}
            return Response(200, json.dumps(reply) if self.raw else reply)
        if parts[1] == "prices":
            return Response(200, {"id": parts[2]})
        named = [parts[2]] if parts[1] == "customers" else [body["customer"]]
        if parts[-1] == "notes":
            named.append(body["author"]["customer"])
        if any(name not in self.known for name in named):
            return Response(404, {"error": "no such customer"})
        return Response(200, {"ok": True})


class ReportedTaskTests(unittest.TestCase):
    def setUp(self):
        self.requests = self.load(FIVE_TEXT)

    def load(self, text):
        with tempfile.TemporaryDirectory() as folder:
            name = os.path.join(folder, "requests.json")
            with open(name, "w", encoding="utf-8") as file:
                file.write(text)
            return load_requests(name)

    def test_load(self):
        self.assertEqual(len(self.requests), 5)
        self.assertEqual(self.requests[1], Request("GET", "/v1/prices/price_basic", None))
        self.assertEqual(self.load("[]"), [])

    def test_load_rejects_bad_files(self):
        for text in ("", "{}", "[5]", '[{"method": "GET"}]', '[{"url": "/a"}]', "[" * 200000,
                     '[{"method": "", "url": "/a"}]', '[{"method": "GET", "url": ""}]'):
            with self.subTest(text=text[:40]), self.assertRaises(ValueError):
                self.load(text)
        with self.assertRaises(OSError):
            load_requests(os.path.join(tempfile.gettempdir(), "no", "such", "file.json"))

    def test_part_1(self):
        api = FiveApi()
        self.assertEqual(replay_unchanged(self.requests, api), [200, 200, 404, 404, 404])
        self.assertEqual(api.sent, self.requests)
        self.assertEqual(requests_that_hold(self.requests, "cus_123"), [2, 3, 4])
        self.assertEqual(requests_that_hold(self.requests, "cus_12"), [])

    def test_part_2(self):
        self.assertEqual(response_id(Response(200, {"id": "cus_900"})), "cus_900")
        self.assertEqual(response_id(Response(201, '{"id": "cus_900"}')), "cus_900")
        self.assertEqual(response_id(Response(299, b'{"key": "k"}'), "key"), "k")
        for reply in (Response(404, {"id": "req_1"}), Response(199, {"id": "a"}),
                      Response(300, {"id": "a"}), Response(200, None), Response(200, "<html>"),
                      Response(200, []), Response(200, {"id": 5}), Response(200, {"id": ""}),
                      Response(200, {"data": {"id": "deep"}}), Response(200, "[" * 200000)):
            with self.subTest(status=reply.status), self.assertRaises(ValueError):
                response_id(reply)

    def test_part_3(self):
        before = copy.deepcopy(self.requests)
        for raw in (False, True):
            api = FiveApi(raw=raw)
            self.assertEqual(replay_with_new_id(self.requests, api, "cus_123"), [200] * 5)
            self.assertEqual(api.sent[0], self.requests[0])
            self.assertEqual(api.sent[2].path, "/v1/customers/cus_900")
            self.assertEqual(api.sent[3].body, {
                "customer": "cus_900", "lines": [{"price": "price_basic", "quantity": 2}]})
            self.assertEqual(api.sent[4], Request("POST", "/v1/customers/cus_900/notes", {
                "author": {"customer": "cus_900"}, "text": "Ask cus_123 about cus_1234"}))
            self.assertEqual(self.requests, before)  # so a second run works too

    def test_url_or_body_alone_is_not_enough(self):
        # The last request needs the new id in both places.
        for path, name in (("cus_900", "cus_123"), ("cus_123", "cus_900")):
            api = FiveApi()
            api(self.requests[0])
            reply = api(Request("POST", f"/v1/customers/{path}/notes", {"author": {"customer": name}}))
            self.assertEqual(reply.status, 404)

    def test_first_response_without_an_id(self):
        for reply in (Response(500, {"id": "req_1"}), Response(200, {"email": "a"})):
            send = scripted(reply)
            with self.assertRaises(ValueError):
                replay_with_new_id(self.requests, send, "cus_123")
            self.assertEqual(len(send.sent), 1)
        self.assertEqual(replay_with_new_id([], scripted(), "cus_123"), [])

    def test_only_the_first_response_supplies_the_id(self):
        send = scripted(Response(200, {"id": "A"}), Response(200, {"id": "B"}), Response(200))
        rows = [Request("POST", "/x"), Request("GET", "/x/old"), Request("GET", "/x/old")]
        self.assertEqual(replay_with_new_id(rows, send, "old"), [200, 200, 200])
        self.assertEqual([request.path for request in send.sent], ["/x", "/x/A", "/x/A"])

    def test_url_cases(self):
        for url, want in [
            ("/c/id1", "/c/N"), ("/c/id1/", "/c/N/"), ("/id1/c/id1", "/N/c/N"), ("id1", "N"),
            ("/c/id10/xid1/id1-b", "/c/id10/xid1/id1-b"), ("/c/id1?x=id1#id1", "/c/N?x=id1#id1"),
            ("https://id1.test/c/id1", "https://id1.test/c/N"), ("https://id1", "https://id1"),
            ("/c/%69d1", "/c/N"), ("", ""), ("/a//b", "/a//b"),
        ]:
            with self.subTest(url=url):
                self.assertEqual(replace_in_url(url, "id1", "N"), want)
        self.assertEqual(replace_in_url("/c/id1", "id1", "a/b c"), "/c/a%2Fb%20c")

    def test_body_cases(self):
        body = {"id1": "id1", "n": [1, "id1", None, {"x": "id1 "}], "t": "see id1"}
        self.assertEqual(replace_in_body(body, "id1", "N"),
                         {"id1": "N", "n": [1, "N", None, {"x": "id1 "}], "t": "see id1"})
        self.assertEqual(body["n"][1], "id1")
        self.assertEqual(replace_in_body("id1", "id1", "N"), "N")
        self.assertIsNone(replace_in_body(None, "id1", "N"))

    def test_new_id_that_contains_the_old_one(self):
        sent = []

        def send(request):
            sent.append(request)
            return Response(200, {"id": "x/a1"})

        requests = [Request("POST", "/c"), Request("PUT", "/c/a1/peers/a1", ["a1", {"a1": "a1"}])]
        self.assertEqual(replay_with_new_id(requests, send, "a1"), [200, 200])
        self.assertEqual(sent[1], Request("PUT", "/c/x%2Fa1/peers/x%2Fa1", ["x/a1", {"a1": "x/a1"}]))
        self.assertEqual(requests[1].path, "/c/a1/peers/a1")

    def test_later_error_with_an_id_changes_nothing(self):
        replies = iter([Response(201, '{"id": "n1"}'), Response(500, {"id": "err"}),
                        Response(200, {"id": "n2"}), Response(200)])
        sent = []

        def send(request):
            sent.append(request.path)
            return next(replies)

        requests = [Request("POST", "/c")] + [Request("GET", "/c/a1")] * 3
        self.assertEqual(replay_with_new_id(requests, send, "a1"), [201, 500, 200, 200])
        self.assertEqual(sent, ["/c", "/c/n1", "/c/n1", "/c/n1"])

    def test_empty_old_id(self):
        for old in ("", None, 5):
            for call in (lambda: replace_in_url("/a", old, "N"), lambda: replace_in_body([], old, "N"),
                         lambda: requests_that_hold([], old),
                         lambda: replay_with_new_id([], scripted(), old)):
                with self.assertRaises(ValueError):
                    call()

    def test_random_against_a_slow_rewrite(self):
        rng = random.Random(171)
        words = ["id1", "id10", "1", "x", "id1-b", "", "v1"]

        def slow(value):
            if isinstance(value, str):
                return "NEW" if value == "id1" else value
            if isinstance(value, list):
                return [slow(item) for item in value]
            if isinstance(value, dict):
                return {key: slow(item) for key, item in value.items()}
            return value

        def make(depth):
            kind = rng.randint(0, 5 if depth else 3)
            if kind == 4:
                return [make(depth - 1) for _ in range(rng.randint(0, 3))]
            if kind == 5:
                return {rng.choice(words): make(depth - 1) for _ in range(rng.randint(0, 3))}
            return rng.choice([rng.choice(words), rng.choice(words), 1, None, True])

        for _ in range(1500):
            parts = [rng.choice(words) for _ in range(rng.randint(0, 5))]
            query = rng.choice(["", "?a=id1", "#id1"])
            request = Request("POST", "/" + "/".join(parts) + query, make(3))
            path = "/" + "/".join("NEW" if part == "id1" else part for part in parts) + query
            send = scripted(Response(200, {"id": "NEW"}), Response(200))
            replay_with_new_id([Request("POST", "/"), request], send, "id1")
            self.assertEqual(send.sent[1], Request("POST", path, slow(request.body)))
            changed = path != request.path or slow(request.body) != request.body
            self.assertEqual(requests_that_hold([request], "id1"), [0] if changed else [])


class ParseLogTests(unittest.TestCase):
    def test_example(self):
        log = parse_log(LOG_TEXT)
        self.assertEqual(len(log), 4)
        self.assertEqual(log[2].request, Request("GET", "/v1/customers/cus_1", None))
        self.assertEqual(log[3].response, Response(201, {"id": "re_1", "charge": "ch_1"}))

    def test_empty(self):
        self.assertEqual(parse_log("[]"), [])

    def test_status_limits(self):
        for status in (100, 599):
            text = json.dumps([{"request": {"method": "GET", "path": "/"}, "response": {"status": status}}])
            self.assertEqual(parse_log(text)[0].response.status, status)

    def test_malformed(self):
        good_request = {"method": "GET", "path": "/a"}
        good_response = {"status": 200}
        bad = [
            "not json",
            "{}",
            "[" * 200000,
            json.dumps([5]),
            json.dumps([{"request": good_request}]),
            json.dumps([{"response": good_response}]),
            json.dumps([{"request": {"path": "/a"}, "response": good_response}]),
            json.dumps([{"request": {"method": "", "path": "/a"}, "response": good_response}]),
            json.dumps([{"request": {"method": "GET", "path": "a"}, "response": good_response}]),
            json.dumps([{"request": {"method": "GET"}, "response": good_response}]),
        ]
        for status in (99, 600, -200, "200", 200.0, True, None):
            bad.append(json.dumps([{"request": good_request, "response": {"status": status}}]))
        for text in bad:
            with self.subTest(text=text[:80]), self.assertRaises(ValueError):
                parse_log(text)


class FindFailuresTests(unittest.TestCase):
    def test_example(self):
        api = FakeApi(["cus_7"])
        log = parse_log(LOG_TEXT)
        self.assertEqual(find_failures(log, api), [1, 2, 3])
        self.assertEqual(api.sent, [item.request for item in log])

    def test_recorded_error_that_repeats_is_not_a_failure(self):
        log = [entry("GET", "/x", None, 404, None), entry("GET", "/y", None, 404, None)]
        self.assertEqual(find_failures(log, scripted(Response(404), Response(200))), [1])

    def test_other_success_status_is_a_failure(self):
        log = [entry("POST", "/x", None, 201, None)]
        self.assertEqual(find_failures(log, scripted(Response(200))), [0])

    def test_broken_connection(self):
        log = [entry("GET", "/x", None, 200, None)] * 3
        send = scripted(TimeoutError(), Response(200), ConnectionResetError())
        self.assertEqual(find_failures(log, send), [0, 2])

    def test_empty(self):
        self.assertEqual(find_failures([], scripted()), [])


class ReplayTests(unittest.TestCase):
    def test_example_first_response_only(self):
        api = FakeApi(["cus_7", "ch_8", "re_9"])
        result = replay(parse_log(LOG_TEXT), api, learn_from=1)
        self.assertEqual([s.outcome for s in result.steps], [OK, OK, OK, FAILED])
        self.assertEqual(result.id_map, {"cus_1": "cus_7"})
        self.assertEqual(api.sent[3].path, "/v1/charges/ch_1/refund")

    def test_example_all_responses(self):
        api = FakeApi(["cus_7", "ch_8", "re_9"])
        result = replay(parse_log(LOG_TEXT), api)
        self.assertEqual(result.indices(OK), [0, 1, 2, 3])
        self.assertEqual(result.id_map, {"cus_1": "cus_7", "ch_1": "ch_8", "re_1": "re_9"})
        self.assertEqual(api.sent[1].body, {"customer": "cus_7", "amount": 500})
        self.assertEqual(api.sent[2].path, "/v1/customers/cus_7")
        self.assertEqual(api.sent[3].path, "/v1/charges/ch_8/refund")
        self.assertEqual([s.request for s in result.steps], api.sent)

    def test_example_broken_charge_blocks_its_refund(self):
        api = FakeApi(["cus_7", "ch_8", "re_9"], broken={1})
        log = parse_log(LOG_TEXT)
        result = replay(log, api)
        self.assertEqual([s.outcome for s in result.steps], [OK, FAILED, OK, BLOCKED])
        self.assertEqual(len(api.sent), 3)
        self.assertIsNone(result.steps[3].response)
        self.assertEqual(result.steps[3].request, log[3].request)
        self.assertEqual(result.steps[1].response.status, 500)

    def test_empty(self):
        result = replay([], scripted())
        self.assertEqual((result.steps, result.id_map), ([], {}))

    def test_learn_from_zero_and_large(self):
        log = parse_log(LOG_TEXT)
        self.assertEqual(replay(log, FakeApi(["cus_7"]), learn_from=0).indices(FAILED), [1, 2, 3])
        many = replay(log, FakeApi(["cus_7", "ch_8", "re_9"]), learn_from=99)
        self.assertEqual(many.indices(OK), [0, 1, 2, 3])

    def test_bad_arguments(self):
        for value in (-1, True, 1.0, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                replay([], scripted(), learn_from=value)
        for value in ((), "id", 42, True, {"id": 1}, {"id"}, iter(["id"])):
            with self.subTest(value=value), self.assertRaises(ValueError):
                replay([], scripted(), id_fields=value)

    def send_after_ids(self, pairs, path="/", body=None):
        """Create one object per (old, new) pair, then return the next request."""
        log = [entry("POST", "/a", None, 201, {"id": old}) for old, _ in pairs]
        log.append(entry("POST", path, body, 200, None))
        send = scripted(*(Response(201, {"id": new}) for _, new in pairs), Response(200))
        replay(log, send)
        return send.sent[-1]

    def test_id_inside_a_longer_id_stays(self):
        sent = self.send_after_ids(
            [("cus_1", "NEW")],
            "/c/cus_1/cus_10/xcus_1/cus_1-b",
            ["cus_1", "cus_10", "cus_1-b"],
        )
        self.assertEqual(sent.path, "/c/NEW/cus_10/xcus_1/cus_1-b")
        self.assertEqual(sent.body, ["NEW", "cus_10", "cus_1-b"])

    def test_new_ids_that_equal_other_recorded_ids(self):
        sent = self.send_after_ids([("a", "b"), ("b", "a")], "/x/a/b", {"p": "a", "q": "b"})
        self.assertEqual(sent.path, "/x/b/a")
        self.assertEqual(sent.body, {"p": "b", "q": "a"})

    def test_query_escape_and_text(self):
        sent = self.send_after_ids(
            [("cus_1", "cus_7")],
            "/s?customer=cus_1&q=for%20cus_1&r=a%3Acus_1",
            {"memo": "Refund for cus_1.", "url": "/v1/customers/cus_1"},
        )
        self.assertEqual(sent.path, "/s?customer=cus_7&q=for%20cus_7&r=a%3Acus_7")
        self.assertEqual(sent.body, {"memo": "Refund for cus_7.", "url": "/v1/customers/cus_7"})

    def test_percent_escape_is_not_an_id(self):
        sent = self.send_after_ids([("20", "99"), ("b", "Z")], "/s/20?q=a%20b", "20 or a%20b")
        self.assertEqual(sent.path, "/s/99?q=a%20Z")
        self.assertEqual(sent.body, "99 or a%20b")  # "20b" is one word in body text

    def test_nested_body_keys_and_other_types(self):
        body = {"items": [{"customer": "cus_1"}, 1, None, True, 2.5], "cus_1": "x"}
        sent = self.send_after_ids([("cus_1", "cus_7")], body=body)
        self.assertEqual(
            sent.body, {"items": [{"customer": "cus_7"}, 1, None, True, 2.5], "cus_1": "x"}
        )

    def test_log_is_not_modified(self):
        log = parse_log(LOG_TEXT)
        before = copy.deepcopy(log)
        replay(log, FakeApi(["cus_7", "ch_8", "re_9"]))
        self.assertEqual(log, before)

    def test_nested_ids_and_lists_by_position(self):
        log = [entry("POST", "/a", None, 201, {"id": "o1", "lines": [{"id": "l1"}, {"id": "l2"}], "card": {"id": "c1"}})]
        live = {"card": {"id": "C"}, "lines": [{"id": "L1"}, {"id": "L2"}, {"id": "L3"}], "id": "O"}
        result = replay(log, scripted(Response(201, live)))
        self.assertEqual(result.id_map, {"o1": "O", "l1": "L1", "l2": "L2", "c1": "C"})

    def test_first_value_for_an_id_stays(self):
        log = [
            entry("POST", "/a", None, 201, {"id": "a1"}),
            entry("POST", "/a", None, 201, {"id": "b1"}),
            entry("GET", "/a", None, 200, [{"id": "a1"}, {"id": "b1"}]),
            entry("GET", "/a/a1", None, 200, None),
        ]
        send = scripted(
            Response(201, {"id": "A"}),
            Response(201, {"id": "B"}),
            Response(200, [{"id": "B"}, {"id": "A"}]),
            Response(200),
        )
        self.assertEqual(replay(log, send).id_map, {"a1": "A", "b1": "B"})
        self.assertEqual(send.sent[3].path, "/a/A")

    def test_path_word_that_equals_an_id_is_swapped_too(self):
        # This is the written rule: a whole word that equals a recorded id is that id.
        self.assertEqual(self.send_after_ids([("a", "Z")], "/a/a").path, "/Z/Z")

    def test_id_missing_from_a_good_response_blocks(self):
        for live in (None, {}, {"id": 5}, {"id": ""}, {"id": "a b"}, "text", []):
            with self.subTest(live=live):
                log = [entry("POST", "/a", None, 201, {"id": "a1"}), entry("GET", "/a/a1", None, 200, None)]
                result = replay(log, scripted(Response(201, live)))
                self.assertEqual([s.outcome for s in result.steps], [OK, BLOCKED])

    def test_error_body_supplies_no_id(self):
        log = [entry("POST", "/a", None, 201, {"id": "a1"}), entry("POST", "/b", ["a1"], 200, None)]
        result = replay(log, scripted(Response(500, {"id": "req_9"})))
        self.assertEqual([s.outcome for s in result.steps], [FAILED, BLOCKED])
        self.assertEqual(result.id_map, {})

    def test_recorded_error_with_an_id_is_used(self):
        log = [entry("POST", "/ch", None, 402, {"id": "ch_1"}), entry("GET", "/ch/ch_1", None, 200, None)]
        send = scripted(Response(402, {"id": "ch_5"}), Response(200))
        self.assertEqual(replay(log, send).indices(OK), [0, 1])
        self.assertEqual(send.sent[1].path, "/ch/ch_5")

    def test_blocking_spreads_and_can_end(self):
        log = [
            entry("POST", "/a", None, 201, {"id": "a1"}),
            entry("POST", "/b", {"a": "a1"}, 201, {"id": "b1"}),
            entry("GET", "/b/b1", None, 200, {"id": "b1"}),
            entry("GET", "/a", None, 200, [{"id": "a1"}]),
            entry("GET", "/a/a1", None, 200, None),
        ]
        send = scripted(TimeoutError(), Response(200, [{"id": "A"}]), Response(200))
        result = replay(log, send)
        self.assertEqual([s.outcome for s in result.steps], [FAILED, BLOCKED, BLOCKED, OK, OK])
        self.assertIsNone(result.steps[0].response)
        self.assertEqual(send.sent[2].path, "/a/A")

    def test_unknown_id_is_sent_as_recorded(self):
        log = [entry("GET", "/prices/price_basic", None, 200, None)]
        send = scripted(Response(200))
        self.assertEqual(replay(log, send).indices(OK), [0])
        self.assertEqual(send.sent[0].path, "/prices/price_basic")

    def test_other_id_fields(self):
        log = [entry("POST", "/a", None, 201, {"order_id": "o1", "id": "x1"}), entry("GET", "/a/o1/x1", None, 200, None)]
        send = scripted(Response(201, {"order_id": "O", "id": "X"}), Response(200))
        self.assertEqual(replay(log, send, id_fields=["order_id"]).id_map, {"o1": "O"})
        self.assertEqual(send.sent[1].path, "/a/O/x1")

    def test_deep_body(self):
        def deep(leaf):
            for _ in range(5000):
                leaf = [leaf]
            return leaf

        log = [
            entry("POST", "/a", None, 201, deep({"id": "a1"})),
            entry("POST", "/b", deep("a1"), 200, None),
        ]
        send = scripted(Response(201, deep({"id": "A"})), Response(200))
        self.assertEqual(len(replay(log, send).steps), 2)
        value = send.sent[1].body
        while isinstance(value, list):
            value = value[0]
        self.assertEqual(value, "A")


# ---------------------------------------------------------------------------
# Randomized check against a slow and simple replay
# ---------------------------------------------------------------------------


def slow_swap(text, pairs, used):
    """Scan one character at a time and compare each word with every pair."""
    out, word = "", ""
    for character in text + "\0":
        if character in ID_CHARACTERS:
            word += character
            continue
        used.add(word)
        for old, new in pairs:
            if word == old:
                word = new
                break
        out += word + character
        word = ""
    return out[:-1]


def slow_replay(log, send):
    """Bodies are flat objects, and each response holds at most one id."""
    pairs, lost, outcomes = [], [], []
    for item in log:
        used = set()
        path = slow_swap(item.request.path, pairs, used)
        body = None
        if item.request.body is not None:
            body = {
                key: slow_swap(value, pairs, used) if isinstance(value, str) else value
                for key, value in item.request.body.items()
            }
        reply = None
        if any(name in used for name in lost):
            outcomes.append(BLOCKED)
        else:
            reply = send(Request(item.request.method, path, body))
            outcomes.append(OK if reply.status == item.response.status else FAILED)
        old = (item.response.body or {}).get("id")
        if old is None or any(old == pair[0] for pair in pairs):
            continue
        if outcomes[-1] == OK:
            pairs.append((old, reply.body["id"]))
        else:
            lost.append(old)
    return outcomes, dict(pairs)


class RandomTests(unittest.TestCase):
    def record(self, rng, ids):
        api, log, customers, charges = FakeApi(ids), [], [], []
        for _ in range(rng.randint(1, 14)):
            kind = rng.choice(["customer", "charge", "read", "refund", "missing"])
            if kind == "charge" and customers:
                request = Request("POST", "/v1/charges", {"customer": rng.choice(customers), "amount": rng.randint(1, 9)})
            elif kind == "read" and customers + charges:
                request = Request("GET", "/v1/any/" + rng.choice(customers + charges))
            elif kind == "refund" and charges:
                request = Request("POST", f"/v1/charges/{rng.choice(charges)}/refund", {})
            elif kind == "missing":
                request = Request("GET", "/v1/any/never-made")
            else:
                request = Request("POST", "/v1/customers", {"email": "a@b.c"})
            reply = api(request)
            log.append(Recorded(request, reply))
            if request.path == "/v1/customers":
                customers.append(reply.body["id"])
            elif request.path == "/v1/charges":
                charges.append(reply.body["id"])
        return log

    def test_against_slow_replay(self):
        rng = random.Random(17)
        # Old and new ids share one pool, and many are parts of other ids.
        pool = [str(number) for number in range(1, 30)] + ["a", "a_1", "a-1", "a_10"]
        blocked = 0
        for _ in range(1500):
            log = self.record(rng, rng.sample(pool, len(pool)))
            new_ids = rng.sample(pool, len(pool))
            broken = [n for n in range(len(log)) if rng.random() < 0.15]
            fast_api, slow_api = FakeApi(new_ids, broken), FakeApi(new_ids, broken)
            result = replay(log, fast_api)
            outcomes, id_map = slow_replay(log, slow_api)
            self.assertEqual([s.outcome for s in result.steps], outcomes)
            self.assertEqual(result.id_map, id_map)
            self.assertEqual(fast_api.sent, slow_api.sent)
            blocked += outcomes.count(BLOCKED)
        self.assertGreater(blocked, 100)

    def test_healthy_server_repeats_every_status(self):
        rng = random.Random(18)
        for _ in range(500):
            log = self.record(rng, [f"old_{n}" for n in range(30)])
            result = replay(log, FakeApi([f"new_{n}" for n in range(30)]))
            self.assertEqual(result.indices(OK), list(range(len(log))))


class TemplateTests(unittest.TestCase):
    STEPS = [
        {"name": "customer", "method": "POST", "path": "/v1/customers", "body": {"email": "a@example.com"}},
        {"name": "charge", "method": "POST", "path": "/v1/charges", "body": {"customer": "{{customer.id}}", "amount": 500}},
        {"name": "refund", "method": "POST", "path": "/v1/charges/{{charge.id}}/refund"},
    ]

    def test_example(self):
        api = FakeApi(["cus_7", "ch_8", "re_9"])
        steps = replay_template(self.STEPS, api)
        self.assertEqual([s.outcome for s in steps], [OK, OK, OK])
        self.assertEqual(api.sent[1].body, {"customer": "cus_7", "amount": 500})
        self.assertEqual(api.sent[2].path, "/v1/charges/ch_8/refund")

    def test_failure_blocks_dependents(self):
        api = FakeApi(["cus_7", "ch_8"], broken={0})
        steps = replay_template(self.STEPS, api)
        self.assertEqual([s.outcome for s in steps], [FAILED, BLOCKED, BLOCKED])
        self.assertEqual(steps[2].request.path, "/v1/charges/{{charge.id}}/refund")
        self.assertEqual(len(api.sent), 1)

    def fill(self, reply, path="/", body=None):
        steps = [
            {"name": "a", "method": "GET", "path": "/"},
            {"name": "b", "method": "POST", "path": path, "body": body},
        ]
        return replay_template(steps, scripted(Response(200, reply), Response(200)))[1]

    def test_types_lists_and_escaping(self):
        reply = {"data": [{"id": 17}, {"id": "x/y z"}], "flag": True}
        sent = self.fill(reply, "/o/{{a.data.0.id}}/{{a.data.1.id}}", ["{{a.data.0.id}}", "n={{a.data.0.id}}", "{{a.flag}}"])
        self.assertEqual(sent.request.path, "/o/17/x%2Fy%20z")
        self.assertEqual(sent.request.body, [17, "n=17", True])

    def test_unfillable_values_block(self):
        reply = {"data": [1], "flag": True, "none": None}
        for path in ("{{a.nope}}", "{{a.data.1}}", "{{a.data.-1}}", "{{a.data}}", "{{a.flag}}", "{{a.none}}", "{{a.data.0.id}}"):
            with self.subTest(path=path):
                self.assertEqual(self.fill(reply, "/" + path).outcome, BLOCKED)

    def test_huge_list_position_blocks(self):
        self.assertEqual(self.fill({"data": [1]}, "/{{a.data." + "9" * 5000 + "}}").outcome, BLOCKED)

    def test_text_that_is_not_a_full_placeholder_stays(self):
        sent = self.fill({"id": "x"}, "/{{a}}", ["{{a}}", "{{ a.id }}", "{a.id}", "{{a.id}}{{a.id}}"])
        self.assertEqual(sent.request.path, "/{{a}}")
        self.assertEqual(sent.request.body, ["{{a}}", "{{ a.id }}", "{a.id}", "xx"])

    def test_status_limits(self):
        step = [{"name": "a", "method": "GET", "path": "/"}]
        for status, outcome in ((199, FAILED), (200, OK), (299, OK), (300, FAILED)):
            self.assertEqual(replay_template(step, scripted(Response(status)))[0].outcome, outcome)
        self.assertEqual(replay_template(step, scripted(TimeoutError()))[0].outcome, FAILED)

    def test_bad_steps_send_nothing(self):
        first = {"name": "a", "method": "GET", "path": "/"}
        for bad in (
            {"name": "a", "method": "GET", "path": "/"},
            {"name": "", "method": "GET", "path": "/"},
            {"method": "GET", "path": "/"},
            {"name": "b", "method": "GET", "path": "x"},
            {"name": "b", "method": "GET", "path": "/{{c.id}}"},
            {"name": "b", "method": "GET", "path": "/{{b.id}}"},
            {"name": "b", "method": "POST", "path": "/", "body": {"x": ["{{c.id}}"]}},
        ):
            send = scripted()
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                replay_template([first, bad], send)
            self.assertEqual(send.sent, [])


class FakeReply(io.BytesIO):
    def __init__(self, status, data):
        super().__init__(data)
        self.status = status


class TransportTests(unittest.TestCase):
    def test_request_and_json_reply(self):
        seen = []

        def opener(outgoing, timeout):
            seen.append((outgoing, timeout))
            return FakeReply(201, b'{"id": "cus_7"}')

        send = http_transport("http://test.invalid/", {"Authorization": "Bearer example"}, 3, opener)
        self.assertEqual(send(Request("POST", "/v1/customers", {"n": 1})), Response(201, {"id": "cus_7"}))
        outgoing, timeout = seen[0]
        self.assertEqual(outgoing.full_url, "http://test.invalid/v1/customers")
        self.assertEqual(outgoing.get_method(), "POST")
        self.assertEqual(json.loads(outgoing.data), {"n": 1})
        self.assertEqual(outgoing.get_header("Content-type"), "application/json")
        self.assertEqual(outgoing.get_header("Authorization"), "Bearer example")
        self.assertEqual(timeout, 3)

    def test_error_status_empty_and_text(self):
        def opener(outgoing, timeout):
            if outgoing.full_url.endswith("/missing"):
                raise urllib.error.HTTPError(outgoing.full_url, 404, "Not Found", {}, io.BytesIO(b'{"error": "x"}'))
            return FakeReply(200, b"" if outgoing.full_url.endswith("/empty") else b"<html>")

        send = http_transport("http://test.invalid", opener=opener)
        self.assertEqual(send(Request("GET", "/missing")), Response(404, {"error": "x"}))
        self.assertEqual(send(Request("GET", "/empty")), Response(200, None))
        self.assertEqual(send(Request("GET", "/page")), Response(200, "<html>"))

    def test_replies_that_the_json_parser_refuses_stay_text(self):
        for data in (b"[" * 200000, b"9" * 5000, b"\xff"):
            send = http_transport("http://test.invalid", opener=lambda outgoing, timeout: FakeReply(200, data))
            with self.subTest(data=data[:3]):
                self.assertEqual(send(Request("GET", "/")).body, data.decode("utf-8", errors="replace"))

    def test_path_is_encoded_once(self):
        seen = []

        def opener(outgoing, timeout):
            seen.append(outgoing.full_url)
            return FakeReply(200, b"")

        http_transport("http://test.invalid", opener=opener)(Request("GET", "/a b/\u00e9/%20?q=1&r=[2]"))
        self.assertEqual(seen, ["http://test.invalid/a%20b/%C3%A9/%20?q=1&r=[2]"])

    def test_no_connection_is_a_failed_step(self):
        def opener(outgoing, timeout):
            raise urllib.error.URLError("refused")

        log = [entry("GET", "/x", None, 200, None)]
        self.assertEqual(replay(log, http_transport("http://test.invalid", opener=opener)).indices(FAILED), [0])

    def test_redirect_is_not_followed(self):
        seen = []

        def http_open(handler, outgoing):
            seen.append(outgoing.full_url)
            headers = Message()
            headers["Location"] = "http://test.invalid/elsewhere"
            status = 302 if len(seen) == 1 else 200
            reply = urllib.response.addinfourl(io.BytesIO(b""), headers, outgoing.full_url, status)
            reply.msg = "reply"
            return reply

        with mock.patch("urllib.request.HTTPHandler.http_open", http_open):
            reply = http_transport("http://test.invalid")(Request("GET", "/old"))
        self.assertEqual(reply, Response(302))
        self.assertEqual(seen, ["http://test.invalid/old"])

    def serve(self, api):
        """Answer real HTTP calls on this machine with api, and return a send function."""

        class Handler(BaseHTTPRequestHandler):
            def answer(self):
                size = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(size)) if size else None
                reply = api(Request(self.command, self.path, body))
                data = json.dumps(reply.body).encode()
                self.send_response(reply.status)
                if reply.status == 302:
                    self.send_header("Location", "/elsewhere")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = answer

            def log_message(self, *args):
                pass

        try:
            server = HTTPServer(("127.0.0.1", 0), Handler)
        except PermissionError:
            self.skipTest("this machine does not allow a local server")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)  # cleanups run in reverse order
        return http_transport(f"http://127.0.0.1:{server.server_port}")

    def test_real_server_reports_a_redirect(self):
        api = scripted(Response(302), Response(200))
        log = [entry("POST", "/old", {"a": 1}, 302, None)]
        self.assertEqual(replay(log, self.serve(api)).indices(OK), [0])
        self.assertEqual(api.sent, [Request("POST", "/old", {"a": 1})])

    def test_real_server_on_this_machine(self):
        result = replay(parse_log(LOG_TEXT), self.serve(FakeApi(["cus_7", "ch_8", "re_9"])))
        self.assertEqual(result.indices(OK), [0, 1, 2, 3])
        self.assertEqual(result.id_map["ch_1"], "ch_8")


if __name__ == "__main__":
    unittest.main()
