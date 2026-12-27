"""Tests for s058. Run with: practicebank test s058 --target solution"""

import os
import random
import sqlite3
import tempfile
import threading
import time
import unittest

from solution import (
    KEY_HEADER,
    MAX_KEY_LENGTH,
    PAYMENT_SCHEMA,
    REPLAY_HEADER,
    IdempotentEndpoint,
    Request,
    Response,
    create_payment_once,
)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class CountingHandler:
    """Return 201 with a new number for each run, or the next scripted item."""

    def __init__(self, script=()):
        self.calls = 0
        self.script = list(script)

    def __call__(self, request):
        self.calls += 1
        if self.script:
            item = self.script.pop(0)
            if isinstance(item, BaseException):
                raise item
            return item
        return Response(201, b"payment-%d" % self.calls)


class BlockingHandler:
    """Signal the start of a run, then wait until the test releases it."""

    def __init__(self, outcome=None):
        self.started = threading.Event()
        self.release = threading.Event()
        self.lock = threading.Lock()
        self.calls = 0
        self.outcome = outcome or Response(201, b"slow")

    def __call__(self, request):
        with self.lock:
            self.calls += 1
        self.started.set()
        if not self.release.wait(5):
            raise RuntimeError("the test never released the handler")
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome


def post(key="k1", body=b"100", client="alice", path="/payments", method="POST"):
    return Request(client, method, path, body, {KEY_HEADER: key})


def replayed(response):
    return response.headers.get(REPLAY_HEADER) == "true"


def start(target):
    """Run target in a daemon thread and collect its result in a list."""
    results = []
    thread = threading.Thread(target=lambda: results.append(target()), daemon=True)
    thread.start()
    return thread, results


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.handler = CountingHandler()
        self.api = IdempotentEndpoint(self.handler, 10, clock=self.clock)

    def test_example_timeline(self):
        rows = [
            (0, "k1", b"100", 201, b"payment-1", False),
            (3, "k1", b"100", 201, b"payment-1", True),
            (4, "k1", b"250", 422, None, False),
            (5, "k2", b"100", 201, b"payment-2", False),
            (9, "k1", b"100", 201, b"payment-1", True),
            (10, "k1", b"100", 201, b"payment-3", False),
        ]
        for now, key, body, status, text, is_replay in rows:
            self.clock.now = now
            got = self.api.handle(post(key, body))
            self.assertEqual((got.status, replayed(got)), (status, is_replay), now)
            if text is not None:
                self.assertEqual(got.body, text)
        self.assertEqual(self.handler.calls, 3)

    def test_method_and_path_belong_to_the_request(self):
        self.api.handle(post())
        self.assertEqual(self.api.handle(post(path="/refunds")).status, 422)
        self.assertEqual(self.api.handle(post(method="PUT")).status, 422)
        self.assertEqual(self.handler.calls, 1)

    def test_field_boundaries_are_kept(self):
        self.api.handle(post(path="/a", body=b"bc"))
        self.assertEqual(self.api.handle(post(path="/ab", body=b"c")).status, 422)

    def test_mismatch_leaves_the_first_outcome_alone(self):
        self.api.handle(post())
        self.api.handle(post(body=b"999"))
        got = self.api.handle(post())
        self.assertEqual((got.body, replayed(got)), (b"payment-1", True))

    def test_clients_do_not_share_keys(self):
        first = self.api.handle(post(client="alice"))
        second = self.api.handle(post(client="bob"))
        self.assertNotEqual(first.body, second.body)
        self.assertFalse(replayed(second))

    def test_callers_cannot_change_the_stored_response(self):
        source = {"Location": "/payments/1"}
        api = IdempotentEndpoint(lambda r: Response(201, b"x", source), 10, clock=self.clock)
        first = api.handle(post())
        self.assertEqual(first.headers, {"Location": "/payments/1"})
        first.headers["Location"] = "broken"
        source["Location"] = "broken"
        second = api.handle(post())
        self.assertEqual(second.headers["Location"], "/payments/1")
        second.headers["Location"] = "broken"
        self.assertEqual(api.handle(post()).headers["Location"], "/payments/1")

    def test_client_error_is_stored_and_server_error_is_not(self):
        handler = CountingHandler(
            [Response(402, b"declined"), Response(499), Response(500), Response(503)]
        )
        api = IdempotentEndpoint(handler, 10, clock=self.clock)
        self.assertEqual(api.handle(post("a")).status, 402)
        self.assertTrue(replayed(api.handle(post("a"))))
        self.assertEqual(api.handle(post("b")).status, 499)
        self.assertTrue(replayed(api.handle(post("b"))))
        self.assertEqual(api.handle(post("c")).status, 500)
        self.assertEqual(api.handle(post("c")).status, 503)
        got = api.handle(post("c"))
        self.assertEqual((got.status, replayed(got)), (201, False))
        self.assertEqual(handler.calls, 5)

    def test_exception_or_bad_return_gives_500_and_frees_the_key(self):
        handler = CountingHandler([RuntimeError("boom"), "not a response"])
        api = IdempotentEndpoint(handler, 10, clock=self.clock)
        self.assertEqual(api.handle(post()).status, 500)
        self.assertEqual(len(api), 0)
        self.assertEqual(api.handle(post()).status, 500)
        self.assertEqual(api.handle(post()).status, 201)

    def test_malformed_response_gives_500_and_never_locks_the_key(self):
        broken = [Response(None), Response("201"), Response(201, "text"),
                  Response(201, bytearray(b"x")), Response(201, b"x", None)]
        api = IdempotentEndpoint(CountingHandler(broken), 10, wait_timeout=0, clock=self.clock)
        for _ in broken:
            self.assertEqual(api.handle(post()).status, 500)
            self.assertEqual(len(api), 0)
        self.assertEqual(api.handle(post()).status, 201)

    def test_interrupt_propagates_and_frees_the_key(self):
        api = IdempotentEndpoint(CountingHandler([KeyboardInterrupt()]), 10, clock=self.clock)
        with self.assertRaises(KeyboardInterrupt):
            api.handle(post())
        self.assertEqual(api.handle(post()).status, 201)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.handler = CountingHandler()
        self.api = IdempotentEndpoint(self.handler, 10, clock=FakeClock())

    def test_bad_keys_get_400_and_never_run(self):
        bad = ["", "  ", "a b", "a\nb", "caf\u00e9", "\u0661", "\x7f", "x" * (MAX_KEY_LENGTH + 1)]
        for key in bad:
            self.assertEqual(self.api.handle(post(key)).status, 400, repr(key))
        self.assertEqual(self.api.handle(Request("alice", "POST", "/p")).status, 400)
        twice = {"Idempotency-Key": "a", "idempotency-key": "a"}
        self.assertEqual(self.api.handle(Request("alice", "POST", "/p", b"", twice)).status, 400)
        self.assertEqual((self.handler.calls, len(self.api)), (0, 0))

    def test_longest_key_and_edge_characters_are_fine(self):
        for key in ("x" * MAX_KEY_LENGTH, "!", "~"):
            self.assertEqual(self.api.handle(post(key)).status, 201)

    def test_header_name_ignores_case_and_value_is_trimmed(self):
        self.api.handle(post("k1"))
        other = Request("alice", "POST", "/payments", b"100", {"IDEMPOTENCY-KEY": " k1\t"})
        self.assertTrue(replayed(self.api.handle(other)))

    def test_key_value_keeps_case(self):
        self.api.handle(post("abc"))
        self.assertFalse(replayed(self.api.handle(post("ABC"))))

    def test_bad_settings_and_empty_client(self):
        for ttl in (0, -1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                IdempotentEndpoint(self.handler, ttl)
        for wait in (-1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                IdempotentEndpoint(self.handler, 10, wait_timeout=wait)
        with self.assertRaises(ValueError):
            self.api.handle(post(client=""))


class ExpiryTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.handler = CountingHandler()
        self.api = IdempotentEndpoint(self.handler, 10, clock=self.clock)

    def test_exact_boundary(self):
        self.api.handle(post())
        self.clock.now = 9.999
        self.assertTrue(replayed(self.api.handle(post())))
        self.clock.now = 10
        self.assertFalse(replayed(self.api.handle(post())))

    def test_replay_does_not_extend_life(self):
        self.api.handle(post())
        for now in (4, 8):
            self.clock.now = now
            self.assertTrue(replayed(self.api.handle(post())))
        self.clock.now = 11
        self.assertFalse(replayed(self.api.handle(post())))

    def test_expired_key_accepts_a_new_body(self):
        self.api.handle(post())
        self.clock.now = 10
        self.assertEqual(self.api.handle(post(body=b"7")).status, 201)

    def test_other_traffic_frees_old_keys(self):
        for i in range(100):
            self.clock.now = i
            self.api.handle(post(f"k{i}"))
            self.assertLessEqual(len(self.api), 10)
        self.assertEqual(len(self.api), 10)

    def test_evict_expired_counts(self):
        self.api.handle(post("a"))
        self.clock.now = 5
        self.api.handle(post("b"))
        self.assertEqual(self.api.evict_expired(), 0)
        self.clock.now = 10
        self.assertEqual(self.api.evict_expired(), 1)
        self.assertEqual(len(self.api), 1)
        self.clock.now = 15
        self.assertEqual(self.api.evict_expired(), 1)
        self.assertEqual(self.api.evict_expired(), 0)

    def test_life_starts_at_completion(self):
        def slow(request):
            self.clock.now += 25
            return Response(201, b"slow")

        api = IdempotentEndpoint(slow, 10, clock=self.clock)
        api.handle(post())  # runs from 0 to 25
        self.clock.now = 34
        self.assertTrue(replayed(api.handle(post())))
        self.clock.now = 35
        self.assertEqual(api.evict_expired(), 1)


class ConcurrencyTests(unittest.TestCase):
    def test_retries_in_flight_wait_and_share_one_run(self):
        handler = BlockingHandler()
        api = IdempotentEndpoint(handler, 10, wait_timeout=5)
        self.addCleanup(handler.release.set)
        owner, owner_result = start(lambda: api.handle(post()))
        self.assertTrue(handler.started.wait(5))
        waiters = [start(lambda: api.handle(post())) for _ in range(8)]
        time.sleep(0.1)
        self.assertTrue(all(thread.is_alive() for thread, _ in waiters))
        handler.release.set()
        for thread, results in [(owner, owner_result)] + waiters:
            thread.join(5)
            self.assertEqual(results[0].body, b"slow")
        self.assertFalse(replayed(owner_result[0]))
        self.assertTrue(all(replayed(results[0]) for _, results in waiters))
        self.assertEqual(handler.calls, 1)

    def test_simultaneous_start(self):
        for _ in range(30):
            calls = []

            def handler(request):
                calls.append(1)
                time.sleep(0.001)
                return Response(201, b"x")

            api = IdempotentEndpoint(handler, 10, wait_timeout=5)
            barrier = threading.Barrier(8)

            def hit():
                barrier.wait(5)
                return api.handle(post())

            runs = [start(hit) for _ in range(8)]
            for thread, _ in runs:
                thread.join(5)
            self.assertEqual(sum(not replayed(r[0]) for _, r in runs), 1)
            self.assertEqual(len(calls), 1)

    def test_other_keys_are_not_blocked(self):
        slow = BlockingHandler()
        self.addCleanup(slow.release.set)

        def route(request):
            return slow(request) if request.path == "/slow" else Response(200, b"fast")

        api = IdempotentEndpoint(route, 10)
        thread, _ = start(lambda: api.handle(post("a", path="/slow")))
        self.assertTrue(slow.started.wait(5))
        other, results = start(lambda: api.handle(post("b", path="/fast")))
        other.join(2)
        self.assertEqual(results[0].status, 200)
        slow.release.set()
        thread.join(5)

    def test_no_wait_and_short_wait_give_409(self):
        for wait in (0, 0.05):
            handler = BlockingHandler()
            self.addCleanup(handler.release.set)
            api = IdempotentEndpoint(handler, 10, wait_timeout=wait)
            thread, _ = start(lambda: api.handle(post()))
            self.assertTrue(handler.started.wait(5))
            got = api.handle(post())
            self.assertEqual(got.status, 409)
            self.assertIn("Retry-After", got.headers)
            self.assertEqual(api.handle(post(body=b"other")).status, 422)
            handler.release.set()
            thread.join(5)
            self.assertTrue(replayed(api.handle(post())))
            self.assertEqual(handler.calls, 1)

    def test_running_call_is_never_evicted(self):
        clock = FakeClock()
        handler = BlockingHandler()
        self.addCleanup(handler.release.set)
        api = IdempotentEndpoint(handler, 10, wait_timeout=0, clock=clock)
        thread, _ = start(lambda: api.handle(post()))
        self.assertTrue(handler.started.wait(5))
        clock.now = 1000
        self.assertEqual(api.evict_expired(), 0)
        self.assertEqual(api.handle(post()).status, 409)
        handler.release.set()
        thread.join(5)
        self.assertEqual(handler.calls, 1)

    def test_waiters_share_a_failure_and_a_later_retry_runs(self):
        for outcome in (RuntimeError("boom"), Response(503, b"down")):
            handler = BlockingHandler(outcome)
            self.addCleanup(handler.release.set)
            api = IdempotentEndpoint(handler, 10, wait_timeout=5)
            runs = [start(lambda: api.handle(post()))]
            self.assertTrue(handler.started.wait(5))
            runs += [start(lambda: api.handle(post())) for _ in range(4)]
            time.sleep(0.2)  # let the retries reach the endpoint
            handler.release.set()
            for thread, _ in runs:
                thread.join(5)
            expected = 500 if isinstance(outcome, Exception) else 503
            self.assertEqual({r[0].status for _, r in runs}, {expected})
            self.assertEqual(handler.calls, 1)
            handler.outcome = Response(201)
            self.assertEqual(api.handle(post()).status, 201)


class RandomizedTests(unittest.TestCase):
    def test_against_full_history(self):
        """The model scans every stored outcome, with no eviction at all."""
        for seed in range(150):
            rng = random.Random(seed)
            clock = FakeClock()
            ttl = rng.randint(1, 8)
            runs = [0]

            def handler(request):
                runs[0] += 1
                clock.now += rng_steps[runs[0]]
                return Response(statuses[runs[0]], b"%d" % runs[0])

            statuses = [rng.choice([200, 201, 404, 500]) for _ in range(121)]
            rng_steps = [rng.choice([0, 0, 1, 3]) for _ in range(121)]
            api = IdempotentEndpoint(handler, ttl, clock=clock)
            history = []  # (client, key, body, finish time, status, text)
            model_runs = 0
            for _ in range(120):
                clock.now += rng.choice([0, 0, 1, 2])
                now = clock.now
                client, key = rng.choice("AB"), rng.choice("xyz")
                body = rng.choice([b"1", b"1", b"2"])
                got = api.handle(post(key, body, client))
                live = [h for h in history if h[:2] == (client, key) and now - h[3] < ttl]
                if live:
                    self.assertEqual(len(live), 1)
                    if live[0][2] != body:
                        self.assertEqual(got.status, 422)
                    else:
                        self.assertTrue(replayed(got))
                        self.assertEqual((got.status, got.body), live[0][4:])
                else:
                    model_runs += 1
                    status, text = statuses[model_runs], b"%d" % model_runs
                    self.assertFalse(replayed(got))
                    self.assertEqual((got.status, got.body), (status, text))
                    if status < 500:
                        history.append((client, key, body, clock.now, status, text))
                self.assertEqual(runs[0], model_runs)
                api.evict_expired()
                self.assertEqual(len(api), sum(clock.now - h[3] < ttl for h in history))


class SharedDatabaseTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "pay.db")
        self.conn = self.connect()
        self.conn.executescript(PAYMENT_SCHEMA)

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=8, check_same_thread=False)
        self.addCleanup(conn.close)
        return conn

    def count(self, table):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_replay_mismatch_and_expiry(self):
        pay = lambda key, amount, now, client="alice": create_payment_once(
            self.conn, client, key, amount, now, 10
        )
        self.assertEqual(pay("k", 100, 0), (201, 1, False))
        self.assertEqual(pay("k", 100, 9), (201, 1, True))
        self.assertEqual(pay("k", 250, 9), (422, None, False))
        self.assertEqual(pay("k", 100, 9, "bob"), (201, 2, False))
        self.assertEqual(pay("k", 250, 10), (201, 3, False))
        self.assertEqual((self.count("payments"), self.count("idempotency")), (3, 2))
        self.assertFalse(self.conn.in_transaction)

    def test_separate_connections_create_one_payment(self):
        barrier = threading.Barrier(6)

        def hit(conn):
            barrier.wait(5)
            return create_payment_once(conn, "alice", "k", 100, 0, 10)

        runs = [start(lambda c=self.connect(): hit(c)) for _ in range(6)]
        for thread, _ in runs:
            thread.join(8)
        self.assertEqual({r[0][:2] for _, r in runs}, {(201, 1)})
        self.assertEqual(sum(not r[0][2] for _, r in runs), 1)
        self.assertEqual(self.count("payments"), 1)

    def test_failure_between_the_two_writes_leaves_nothing(self):
        self.conn.execute(
            "CREATE TRIGGER crash BEFORE INSERT ON idempotency "
            "BEGIN SELECT RAISE(ABORT, 'crash'); END"
        )
        with self.assertRaises(sqlite3.DatabaseError):
            create_payment_once(self.conn, "alice", "k", 100, 0, 10)
        self.assertEqual(self.count("payments"), 0)
        self.conn.execute("DROP TRIGGER crash")
        self.assertEqual(create_payment_once(self.conn, "alice", "k", 100, 0, 10)[0], 201)
        self.assertEqual(self.count("payments"), 1)

    def test_every_transaction_mode_commits(self):
        modes = [{"isolation_level": None}, {"isolation_level": "EXCLUSIVE"}]
        if hasattr(sqlite3, "LEGACY_TRANSACTION_CONTROL"):  # Python 3.12 or later
            modes.append({"autocommit": True})
        for number, mode in enumerate(modes, 1):
            with self.subTest(mode=mode):
                conn = sqlite3.connect(self.path, timeout=1, **mode)
                self.addCleanup(conn.close)
                key = f"k{number}"
                self.assertEqual(create_payment_once(conn, "a", key, 5, 0, 10), (201, number, False))
                self.assertFalse(conn.in_transaction)
                # Another connection sees the payment and can write.
                self.assertEqual(
                    create_payment_once(self.conn, "a", key, 5, 0, 10), (201, number, True))

    def test_bad_arguments(self):
        for args in (("", "k", 1, 0, 10), ("a", "", 1, 0, 10), ("a", "k", 0, 0, 10), ("a", "k", 1, 0, 0)):
            with self.assertRaises(ValueError):
                create_payment_once(self.conn, *args)
        self.conn.execute("BEGIN")
        with self.assertRaises(ValueError):
            create_payment_once(self.conn, "a", "k", 1, 0, 10)
        self.conn.rollback()


if __name__ == "__main__":
    unittest.main()
