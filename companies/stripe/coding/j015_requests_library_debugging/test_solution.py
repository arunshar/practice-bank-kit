"""Tests for j015. EchoServer below plays the outside echo service, and it has no planted bugs."""
import io
import json
import os
import random
import tempfile
import unittest
from urllib.parse import parse_qs, urlencode, urlsplit

from solution import (PreparedRequest, ReadTimeout, Response, Session, TooManyRedirects,
                      UnrewindableBodyError, super_len)

BASE = "http://bin.test"
CALL_LIMIT = 200


def read_all(body):
    """Read a body the way a socket writer does, from its current position to its end."""
    if body is None:
        return b""
    if isinstance(body, bytes):
        return body
    if hasattr(body, "read"):
        return body.read()
    return b"".join(body)


class EchoServer:
    """The transport. It records every request and checks the body against its headers.

    /redirect-to?url=U&status_code=S   answers S with Location U
    /hops?codes=307,302                answers the first code and points at the rest
    /loop                              answers 301 to itself for ever
    anything else                      answers 200 and echoes the body as JSON
    """

    def __init__(self, early_answer=False):
        self.early_answer = early_answer  # answer a redirect after reading only 2 bytes
        self.calls = []

    def __call__(self, request):
        if len(self.calls) >= CALL_LIMIT:
            raise AssertionError("the client does not stop following redirects")
        parts = urlsplit(request.url)
        redirecting = parts.path in ("/redirect-to", "/hops", "/loop")
        if self.early_answer and redirecting and hasattr(request.body, "read"):
            received = request.body.read(2)
        else:
            received = read_all(request.body)
            self.check_framing(request, received)
        self.calls.append({"method": request.method, "url": request.url, "data": received,
                           "headers": dict(request.headers), "body": request.body})
        return self.answer(parts, received)

    @staticmethod
    def check_framing(request, received):
        if request.headers.get("Transfer-Encoding") == "chunked":
            return
        declared = int(request.headers.get("Content-Length", "0"))
        if len(received) < declared:
            raise ReadTimeout(f"the server waits for {declared - len(received)} more bytes")
        if len(received) > declared:
            raise AssertionError(f"{len(received) - declared} bytes more than Content-Length")

    @staticmethod
    def answer(parts, received):
        query = parse_qs(parts.query)
        if parts.path == "/redirect-to":
            return Response(int(query["status_code"][0]), {"Location": query["url"][0]})
        if parts.path == "/loop":
            return Response(301, {"Location": "/loop"})
        if parts.path == "/hops":
            code, _, rest = query["codes"][0].partition(",")
            return Response(int(code), {"Location": f"/hops?codes={rest}" if rest else "/post"})
        return Response(200, {}, json.dumps({"data": received.decode("latin-1")}).encode())


def echoed(response):
    return json.loads(response.content)["data"]


class NoSeek:
    """A readable stream without a position, such as a socket."""

    def __init__(self, data):
        self._inner = io.BytesIO(data)

    def read(self, size=-1):
        return self._inner.read(size)


class BrokenTell(NoSeek):
    """A pipe-like stream: tell and seek exist, and both fail."""

    def tell(self):
        raise OSError("not seekable")

    def seek(self, *_):
        raise OSError("not seekable")


class TellOnly(NoSeek):
    """A stream that knows its position but cannot move."""

    def tell(self):
        return self._inner.tell()

    def seek(self, *_):
        raise io.UnsupportedOperation("seek")


class Case(unittest.TestCase):
    def setUp(self):
        self.server = EchoServer()
        self.session = Session(self.server)

    def post_redirect(self, data, status=307, **options):
        return self.session.post(BASE + "/redirect-to", data=data,
                                 params={"url": BASE + "/post", "status_code": status}, **options)

    def check_kept(self, response, expected, status=307):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.history[0].status_code, status)
        self.assertTrue(response.history[0].is_redirect)
        self.assertEqual(echoed(response), expected)
        self.assertEqual([c["method"] for c in self.server.calls], ["POST", "POST"])
        self.assertEqual([c["data"].decode() for c in self.server.calls], [expected, expected])


class SourceExamples(Case):
    def test_example_1_string_body(self):
        self.check_kept(self.post_redirect("test"), "test")

    def test_example_2_seekable_body(self):
        self.check_kept(self.post_redirect(io.BytesIO(b"test")), "test")

    def test_example_3_partly_read_body(self):
        data = io.BytesIO(b"hello world")
        data.read(len("hello"))
        self.check_kept(self.post_redirect(data), " world")


class BankExamples(Case):
    def test_example_4_partly_read_without_redirect(self):
        data = io.BytesIO(b"hello world")
        data.read(6)
        response = self.session.post(BASE + "/post", data=data)
        self.assertEqual(echoed(response), "world")
        self.assertEqual(response.history, [])
        self.assertEqual(self.server.calls[0]["headers"]["Content-Length"], "5")

    def test_example_5_loop_stops_at_the_limit(self):
        session = Session(self.server, max_redirects=3)
        with self.assertRaises(TooManyRedirects):
            session.get(BASE + "/loop")
        self.assertEqual(len(self.server.calls), 4)

    def test_example_6_303_becomes_get_without_body(self):
        response = self.post_redirect("test", status=303, headers={"content-type": "text/plain", "X-Id": "7"})
        self.assertEqual(response.status_code, 200)
        last = self.server.calls[-1]
        self.assertEqual((last["method"], last["data"]), ("GET", b""))
        self.assertEqual(last["headers"], {"X-Id": "7"})

    def test_example_7_history_of_a_chain(self):
        response = self.session.post(BASE + "/hops", data="x", params={"codes": "307,308,302"})
        self.assertEqual([r.status_code for r in response.history], [307, 308, 302])
        self.assertEqual([len(r.history) for r in response.history], [0, 1, 2])
        self.assertEqual([c["method"] for c in self.server.calls], ["POST", "POST", "POST", "GET"])

    def test_example_8_one_shot_body(self):
        def parts():
            yield b"te"
            yield b"st"
        self.assertEqual(echoed(self.session.post(BASE + "/post", data=parts())), "test")
        self.assertEqual(self.server.calls[0]["headers"]["Transfer-Encoding"], "chunked")
        self.server.calls.clear()
        with self.assertRaises(UnrewindableBodyError):
            self.post_redirect(parts())
        self.assertEqual(len(self.server.calls), 1)


class StreamBodies(Case):
    def test_308_keeps_the_body(self):
        data = io.BytesIO(b"hello world")
        data.seek(5)
        self.check_kept(self.post_redirect(data, status=308), " world", status=308)

    def test_every_hop_of_a_long_chain(self):
        data = io.BytesIO(b"abcdef")
        data.seek(2)
        self.session.post(BASE + "/hops", data=data, params={"codes": "307,308,307,308"})
        self.assertEqual([c["data"] for c in self.server.calls], [b"cdef"] * 5)

    def test_real_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "body.bin")
            with open(path, "wb") as out:
                out.write(b"0123456789")
            with open(path, "rb") as data:
                data.read(3)
                self.check_kept(self.post_redirect(data), "3456789")

    def test_empty_and_used_up_streams(self):
        used_up = io.BytesIO(b"abc")
        used_up.read()
        past_end = io.BytesIO(b"abc")
        past_end.seek(9)
        for data in (io.BytesIO(b""), used_up, past_end):
            self.server.calls.clear()
            self.check_kept(self.post_redirect(data), "")
            self.assertEqual([c["headers"]["Content-Length"] for c in self.server.calls], ["0", "0"])

    def test_the_stream_object_itself_is_sent(self):
        data = io.BytesIO(b"test")
        self.post_redirect(data)
        self.assertTrue(all(c["body"] is data for c in self.server.calls))

    def test_server_that_answers_before_reading_everything(self):
        server = EchoServer(early_answer=True)
        data = io.BytesIO(b"hello world")
        data.read(5)
        response = Session(server).post(BASE + "/hops", data=data, params={"codes": "307,307"})
        self.assertEqual(echoed(response), " world")

    def test_streams_that_cannot_go_back(self):
        for kind in (NoSeek, BrokenTell, TellOnly):
            self.server.calls.clear()
            self.assertEqual(echoed(self.session.post(BASE + "/post", data=kind(b"test"))), "test")
            self.server.calls.clear()
            with self.assertRaises(UnrewindableBodyError):
                self.post_redirect(kind(b"test"))
            self.assertEqual(len(self.server.calls), 1)

    def test_one_shot_body_is_fine_when_the_body_is_dropped(self):
        for status in (301, 302, 303):
            response = self.post_redirect(NoSeek(b"test"), status=status)
            self.assertEqual((response.status_code, echoed(response)), (200, ""))
            self.assertNotIn("Transfer-Encoding", self.server.calls[-1]["headers"])

    def test_body_dropped_then_307(self):
        response = self.session.post(BASE + "/hops", data=io.BytesIO(b"test"), params={"codes": "302,307"})
        self.assertEqual(echoed(response), "")
        self.assertEqual([c["method"] for c in self.server.calls], ["POST", "GET", "GET"])

    def test_copy_can_be_sent_and_owns_its_headers(self):
        data = io.BytesIO(b"hello world")
        data.read(5)
        first = PreparedRequest()
        first.prepare("post", BASE + "/hops?codes=307", data=data)
        second = first.copy()
        second.headers["X-Id"] = "1"
        self.assertNotIn("X-Id", first.headers)
        self.assertIs(second.body, data)
        self.assertEqual(echoed(self.session.send(second)), " world")

    def test_no_redirect_following_leaves_the_stream_used(self):
        data = io.BytesIO(b"test")
        response = self.post_redirect(data, allow_redirects=False)
        self.assertEqual((response.status_code, response.history), (307, []))
        self.assertEqual((len(self.server.calls), data.tell()), (1, 4))


class RedirectRules(Case):
    def test_method_table(self):
        table = {("POST", 301): "GET", ("POST", 302): "GET", ("POST", 303): "GET", ("POST", 307): "POST",
                 ("POST", 308): "POST", ("PUT", 301): "PUT", ("PUT", 302): "GET", ("PUT", 303): "GET",
                 ("PUT", 307): "PUT", ("HEAD", 301): "HEAD", ("HEAD", 302): "HEAD", ("HEAD", 303): "HEAD"}
        for (method, status), expected in table.items():
            self.server.calls.clear()
            self.session.request(method, BASE + "/hops", params={"codes": status})
            self.assertEqual(self.server.calls[-1]["method"], expected, (method, status))

    def test_limit_is_exact(self):
        for limit in range(4):
            for hops in range(1, 6):
                self.server.calls.clear()
                session = Session(self.server, max_redirects=limit)
                params = {"codes": ",".join(["307"] * hops)}
                if hops <= limit:
                    response = session.post(BASE + "/hops", data=io.BytesIO(b"x"), params=params)
                    self.assertEqual(len(response.history), hops)
                else:
                    with self.assertRaises(TooManyRedirects):
                        session.post(BASE + "/hops", data=io.BytesIO(b"x"), params=params)
                    self.assertEqual(len(self.server.calls), limit + 1)

    def test_default_limit(self):
        with self.assertRaises(TooManyRedirects):
            self.session.get(BASE + "/loop")
        self.assertEqual(len(self.server.calls), 31)

    def test_bad_limits(self):
        for bad in (-1, 2.5, "3", None, True):
            with self.assertRaises(ValueError):
                Session(self.server, max_redirects=bad)

    def test_redirect_code_without_location(self):
        response = Session(lambda request: Response(307)).post(BASE + "/x", data="a")
        self.assertEqual((response.status_code, response.is_redirect, response.history), (307, False, []))
        self.assertFalse(Response(200, {"Location": "/x"}).is_redirect)
        self.assertFalse(Response(304, {"Location": "/x"}).is_redirect)

    def test_authorization_stays_on_one_origin(self):
        table = {"/post": True, "http://bin.test:80/post": True, "http://other.test/post": False,
                 "https://bin.test/post": False, "http://bin.test:81/post": False}
        for target, kept in table.items():
            self.session.post(BASE + "/redirect-to", data="a", headers={"authorization": "k"},
                              params={"url": target, "status_code": 307})
            self.assertEqual("Authorization" in self.server.calls[-1]["headers"], kept, target)

    def test_response_points_at_its_own_request(self):
        response = self.post_redirect("test")
        self.assertEqual(response.url, BASE + "/post")
        self.assertEqual(response.request.url, BASE + "/post")
        self.assertTrue(response.history[0].request.url.startswith(BASE + "/redirect-to?"))


class PreparedBodies(Case):
    def test_super_len(self):
        data = io.BytesIO(b"hello world")
        self.assertEqual(super_len(data), 11)
        data.read(5)
        self.assertEqual((super_len(data), data.tell()), (6, 5))
        data.seek(40)
        self.assertEqual(super_len(data), 0)
        self.assertEqual(super_len(b"abc"), 3)
        for unknown in (NoSeek(b"a"), BrokenTell(b"a"), TellOnly(b"a"), iter([b"a"])):
            self.assertIsNone(super_len(unknown))

    def test_length_counts_bytes(self):
        self.session.post(BASE + "/post", data="h\u00e9")
        self.assertEqual(self.server.calls[0]["headers"]["Content-Length"], "3")

    def test_form_and_empty_bodies(self):
        self.assertEqual(echoed(self.session.post(BASE + "/post", data={"a": "1", "b": ["x", "y"]})), "a=1&b=x&b=y")
        self.assertEqual(self.server.calls[0]["headers"]["Content-Type"], "application/x-www-form-urlencoded")
        for empty in (None, "", b"", {}, []):
            self.session.post(BASE + "/post", data=empty)
            self.assertEqual(self.server.calls[-1]["headers"], {"Content-Length": "0"})
        self.session.get(BASE + "/get")
        self.assertEqual(self.server.calls[-1]["headers"], {})

    def test_bad_bodies(self):
        with self.assertRaises(ValueError):
            self.session.post(BASE + "/post", data=io.StringIO("text"))
        with self.assertRaises(TypeError):
            self.session.post(BASE + "/post", data=7)

    def test_caller_headers_are_not_changed(self):
        headers = {"content-length": "99", "x-id": "1"}
        self.session.post(BASE + "/post", data="ab", headers=headers)
        self.assertEqual(headers, {"content-length": "99", "x-id": "1"})
        self.assertEqual(self.server.calls[0]["headers"], {"Content-Length": "2", "X-Id": "1"})

    def test_params_join_an_existing_query(self):
        self.session.get(BASE + "/get?a=1", params={"b": 2})
        self.assertEqual(self.server.calls[0]["url"], BASE + "/get?a=1&b=2")


class RandomChains(unittest.TestCase):
    """Compare with a brute force that keeps the unread part of the body as bytes."""

    @staticmethod
    def expected_calls(method, payload, codes):
        calls = [(method, payload)]
        for code in codes:
            if code not in (307, 308):
                payload = b""
                if (code in (302, 303) and method != "HEAD") or (code == 301 and method == "POST"):
                    method = "GET"
            calls.append((method, payload))
        return calls

    def test_random(self):
        rng = random.Random(15)
        for _ in range(3000):
            raw = bytes(rng.randrange(256) for _ in range(rng.randrange(12)))
            start = rng.randrange(len(raw) + 1)
            codes = [rng.choice([301, 302, 303, 307, 308, 307, 308]) for _ in range(rng.randrange(6))]
            method = rng.choice(["POST", "PUT", "PATCH", "DELETE"])
            limit = rng.randrange(6)
            if rng.random() < 0.7:
                data = io.BytesIO(raw)
                data.seek(start)
            else:
                data = raw[start:]
            expected = self.expected_calls(method, raw[start:], codes)[:limit + 1]
            server = EchoServer(early_answer=rng.random() < 0.3)
            session = Session(server, max_redirects=limit)
            url = BASE + ("/hops?" + urlencode({"codes": ",".join(map(str, codes))}) if codes else "/post")
            if len(codes) > limit:
                with self.assertRaises(TooManyRedirects):
                    session.request(method, url, data=data)
            else:
                response = session.request(method, url, data=data)
                self.assertEqual([r.status_code for r in response.history], codes)
                self.assertEqual(echoed(response).encode("latin-1"), expected[-1][1])
            self.assertEqual([c["method"] for c in server.calls], [m for m, _ in expected])
            if not server.early_answer:
                self.assertEqual([c["data"] for c in server.calls], [p for _, p in expected])


class NoSeekToEnd(io.BytesIO):
    """A stream that can go back to a known position but cannot find its end."""

    def seek(self, offset, whence=0):
        if whence != 0:
            raise io.UnsupportedOperation("seek from the end")
        return super().seek(offset)


class Adversarial(Case):
    def test_unknown_length_can_still_be_sent_twice(self):
        data = NoSeekToEnd(b"hello world")
        data.read(5)
        self.check_kept(self.post_redirect(data), " world")
        self.assertEqual([c["headers"] for c in self.server.calls], [{"Transfer-Encoding": "chunked"}] * 2)

    def test_partly_read_stream_across_origins(self):
        data = io.BytesIO(b"hello world")
        data.read(5)
        self.session.post(BASE + "/redirect-to", data=data, headers={"Authorization": "test"},
                          params={"url": "http://other.test/post", "status_code": 307})
        self.assertEqual([c["data"] for c in self.server.calls], [b" world"] * 2)
        self.assertEqual(["Authorization" in c["headers"] for c in self.server.calls], [True, False])

    def test_zero_limit(self):
        session = Session(self.server, max_redirects=0)
        self.assertEqual(session.post(BASE + "/post", data=io.BytesIO(b"a")).status_code, 200)
        self.server.calls.clear()
        with self.assertRaises(TooManyRedirects):
            session.post(BASE + "/hops", data=io.BytesIO(b"a"), params={"codes": "307"})
        self.assertEqual(len(self.server.calls), 1)


if __name__ == "__main__":
    unittest.main()
