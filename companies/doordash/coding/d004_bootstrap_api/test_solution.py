"""Tests for d004. All fake services live in this file."""
import itertools
import random
import threading
import time
import unittest

from solution import (BootstrapService, RetryPolicy, ServiceGate, ServiceResponse,
                      available_gift_credit, safe_call)

CONSUMER = {"first_name": "Ada", "last_name": "Park", "consumer_id": "c-9",
            "email": "ada@example.com", "roles": ["consumer"]}
PAYMENTS = {"default_card": "visa-1111",
            "gift_cards": [{"id": "g1", "balance_cents": 1500, "active": True},
                           {"id": "g2", "balance_cents": 700, "active": False},
                           {"id": "g3", "balance_cents": 250, "active": True}]}
ADDRESS = {"lat": 44.97, "lng": -93.23, "address": "12 Oak St,\n  Springfield", "address_id": "a-3"}


class Fake:
    """Replays scripted statuses, then answers 200. shouldFail forces a 503."""

    def __init__(self, data, script=(), hold=None):
        self.data, self.script, self.hold = data, list(script), hold
        self.ids = []

    def _reply(self, given_id, should_fail):
        self.ids.append(given_id)
        if self.hold is not None:
            self.hold()
        status = 503 if should_fail else (self.script.pop(0) if self.script else 200)
        return ServiceResponse(status, self.data if status == 200 else None)

    getUserById = _reply
    getPaymentMethodsByConsumerId = _reply
    getAddressByConsumerId = _reply


class Base(unittest.TestCase):
    def make(self, consumer=None, payments=None, address=None, **kwargs):
        self.c = consumer or Fake(CONSUMER)
        self.p = payments or Fake(PAYMENTS)
        self.a = address or Fake(ADDRESS)
        self.sleeps = []
        kwargs.setdefault("sleep", self.sleeps.append)
        service = BootstrapService(self.c, self.p, self.a, **kwargs)
        self.addCleanup(service.close)
        return service


class BootstrapTests(Base):
    def test_all_succeed(self):
        got = self.make().bootstrap("u-1")
        self.assertEqual(got, ServiceResponse(200, {
            "user_id": "u-1", "consumer": CONSUMER, "payments": PAYMENTS, "address": ADDRESS,
            "partial": False, "errors": {}}))
        self.assertEqual(self.sleeps, [])

    def test_user_id_and_consumer_id_are_not_mixed(self):
        self.make().bootstrap("u-1")
        self.assertEqual((self.c.ids, self.p.ids, self.a.ids), (["u-1"], ["c-9"], ["c-9"]))

    def test_eight_combinations(self):
        down = "unavailable"
        skipped = {"consumer": down, "payments": "skipped", "address": "skipped"}
        table = {
            (False, False, False): (CONSUMER, PAYMENTS, ADDRESS, {}),
            (False, False, True): (CONSUMER, PAYMENTS, None, {"address": down}),
            (False, True, False): (CONSUMER, None, ADDRESS, {"payments": down}),
            (False, True, True): (CONSUMER, None, None, {"payments": down, "address": down}),
            (True, False, False): (None, None, None, skipped),
            (True, False, True): (None, None, None, skipped),
            (True, True, False): (None, None, None, skipped),
            (True, True, True): (None, None, None, skipped),
        }
        for flags, (consumer, payments, address, errors) in table.items():
            for limited in (False, True):
                with self.subTest(flags=flags, limited=limited):
                    service = self.make()
                    got = (service.bootstrap_within("u-1", 5.0, *flags) if limited
                           else service.bootstrap("u-1", *flags))
                    self.assertEqual(got, ServiceResponse(200, {
                        "user_id": "u-1", "consumer": consumer, "payments": payments,
                        "address": address, "partial": bool(errors), "errors": errors}))
                    if flags[0]:
                        self.assertEqual((self.p.ids, self.a.ids), ([], []))

    def test_fatal_consumer_variant(self):
        for flags in itertools.product((False, True), repeat=3):
            with self.subTest(flags=flags):
                service = self.make(consumer_failure_is_fatal=True)
                got = service.bootstrap("u-1", *flags)
                limited = service.bootstrap_within("u-1", 5.0, *flags)
                self.assertEqual(got, limited)
                if flags[0]:
                    self.assertEqual(got, ServiceResponse(500, None))
                    self.assertEqual((self.p.ids, self.a.ids), ([], []))
                else:
                    self.assertEqual(got.status, 200)
                    self.assertEqual(got.data["consumer"], CONSUMER)

    def test_consumer_reply_without_an_id_counts_as_failure(self):
        for bad in ({"first_name": "Ada"}, {"consumer_id": None}, {"consumer_id": ""}, {}, None):
            with self.subTest(bad=bad):
                got = self.make(consumer=Fake(bad)).bootstrap("u-1")
                self.assertEqual(got.data["errors"]["consumer"], "unavailable")
                self.assertIsNone(got.data["consumer"])
                self.assertEqual((self.p.ids, self.a.ids), ([], []))

    def test_consumer_id_zero_is_valid(self):
        got = self.make(consumer=Fake({**CONSUMER, "consumer_id": 0})).bootstrap("u-1")
        self.assertFalse(got.data["partial"])
        self.assertEqual(self.p.ids, [0])

    def test_unknown_fields_are_dropped_and_missing_fields_are_null(self):
        got = self.make(payments=Fake({"default_card": "visa-1111", "secret": "x"})).bootstrap("u-1")
        self.assertEqual(got.data["payments"], {"default_card": "visa-1111", "gift_cards": None})
        self.assertFalse(got.data["partial"])

    def test_bad_user_id(self):
        service = self.make()
        for bad in ("", "  ", None, 7):
            for call in (service.bootstrap, service.bootstrap_summary,
                         lambda u: service.bootstrap_within(u, 1.0)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call(bad)
        self.assertEqual(self.c.ids, [])


class RetryTests(Base):
    def call(self, statuses, policy=RetryPolicy(), **kwargs):
        fake, sleeps = Fake({"ok": 1}, statuses), []
        kwargs.setdefault("draw", lambda: 1.0)
        got = safe_call(lambda: fake.getUserById("x", False), policy, sleeps.append, **kwargs)
        return got, len(fake.ids), sleeps

    def test_recovers_on_the_last_attempt(self):
        self.assertEqual(self.call([503, 503]), ({"ok": 1}, 3, [0.05, 0.1]))

    def test_gives_up_after_the_last_attempt_without_sleeping(self):
        self.assertEqual(self.call([503, 503, 503]), (None, 3, [0.05, 0.1]))

    def test_one_attempt_means_no_retry(self):
        self.assertEqual(self.call([503], RetryPolicy(max_attempts=1)), (None, 1, []))

    def test_delay_cap_and_draw(self):
        policy = RetryPolicy(max_attempts=5, first_delay=1.0, max_delay=3.0)
        self.assertEqual(self.call([500] * 5, policy)[2], [1.0, 2.0, 3.0, 3.0])
        self.assertEqual(self.call([500] * 5, policy, draw=lambda: 0.5)[2], [0.5, 1.0, 1.5, 1.5])

    def test_which_statuses_are_retried(self):
        for status in (408, 429, 500, 503, 599):
            self.assertEqual(self.call([status])[:2], ({"ok": 1}, 2), status)
        for status in (201, 204, 400, 401, 404, 499, 600):
            self.assertEqual(self.call([status])[:2], (None, 1), status)

    def test_no_retry_that_would_start_at_or_after_the_deadline(self):
        self.assertEqual(self.call([503], time_left=lambda: 0.05), (None, 1, []))
        self.assertEqual(self.call([503], time_left=lambda: 0.06), ({"ok": 1}, 2, [0.05]))

    def test_exceptions_are_not_hidden(self):
        def broken():
            raise KeyError("bug")
        with self.assertRaises(KeyError):
            safe_call(broken)

    def test_policy_validation(self):
        for kwargs in ({"max_attempts": 0}, {"first_delay": -1}, {"max_delay": -0.1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                RetryPolicy(**kwargs)


class SummaryTests(Base):
    def test_all_succeed(self):
        self.assertEqual(self.make().bootstrap_summary("u-1"), ServiceResponse(200, {
            "user_id": "u-1", "default_card": "visa-1111", "gift_card_credit_cents": 1750,
            "address": {"first_name": "Ada", "last_name": "Park",
                        "formatted_address": "12 Oak St, Springfield"},
            "partial": False, "errors": {}}))

    def test_address_failure_keeps_the_names(self):
        got = self.make().bootstrap_summary("u-1", fail_address=True).data
        self.assertEqual(got["address"], {"first_name": "Ada", "last_name": "Park",
                                          "formatted_address": None})
        self.assertEqual((got["gift_card_credit_cents"], got["errors"]),
                         (1750, {"address": "unavailable"}))

    def test_payments_failure_is_null_and_not_zero(self):
        got = self.make().bootstrap_summary("u-1", fail_payments=True).data
        self.assertIsNone(got["gift_card_credit_cents"])
        self.assertIsNone(got["default_card"])
        self.assertTrue(got["partial"])

    def test_consumer_failure(self):
        got = self.make().bootstrap_summary("u-1", fail_consumer=True)
        self.assertEqual(got.status, 200)
        self.assertEqual(set(got.data["address"].values()), {None})
        fatal = self.make(consumer_failure_is_fatal=True).bootstrap_summary("u-1", fail_consumer=True)
        self.assertEqual(fatal, ServiceResponse(500, None))

    def test_bad_gift_cards_keep_the_default_card(self):
        for cards in (None, [{"balance_cents": -5, "active": True}]):
            got = self.make(payments=Fake({"default_card": "visa-1111", "gift_cards": cards}))
            body = got.bootstrap_summary("u-1").data
            self.assertEqual(body["default_card"], "visa-1111")
            self.assertIsNone(body["gift_card_credit_cents"])
            self.assertEqual(body["errors"], {"payments": "invalid_data"})

    def test_available_gift_credit(self):
        self.assertEqual(available_gift_credit([]), 0)
        self.assertEqual(available_gift_credit([{"balance_cents": 0, "active": True}]), 0)
        self.assertEqual(available_gift_credit([{"balance_cents": 90, "active": False}]), 0)
        for bad in (None, ["g1"], [{"balance_cents": 5}], [{"active": True}],
                    [{"balance_cents": 1.5, "active": True}], [{"balance_cents": True, "active": True}],
                    [{"balance_cents": -1, "active": False}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                available_gift_credit(bad)


class TimeLimitTests(Base):
    def test_optional_calls_overlap(self):
        # Each fake waits for the other, so the barrier breaks if they run one after the other.
        barrier = threading.Barrier(2)
        def meet():
            barrier.wait(timeout=2)
        service = self.make(payments=Fake(PAYMENTS, hold=meet), address=Fake(ADDRESS, hold=meet))
        self.assertFalse(service.bootstrap_within("u-1", 5.0).data["partial"])

    def test_slow_address_is_dropped(self):
        release = threading.Event()
        self.addCleanup(release.set)
        service = self.make(address=Fake(ADDRESS, hold=lambda: release.wait(5)))
        start = time.monotonic()
        got = service.bootstrap_within("u-1", 0.1)
        self.assertLess(time.monotonic() - start, 2.0)
        self.assertEqual(got.status, 200)
        self.assertEqual(got.data["payments"], PAYMENTS)
        self.assertIsNone(got.data["address"])
        self.assertEqual(got.data["errors"], {"address": "timeout"})

    def test_slow_consumer(self):
        release = threading.Event()
        self.addCleanup(release.set)
        hold = lambda: release.wait(5)
        got = self.make(consumer=Fake(CONSUMER, hold=hold)).bootstrap_within("u-1", 0.05)
        self.assertEqual(got.data["errors"],
                         {"consumer": "timeout", "payments": "skipped", "address": "skipped"})
        fatal = self.make(consumer=Fake(CONSUMER, hold=hold), consumer_failure_is_fatal=True)
        self.assertEqual(fatal.bootstrap_within("u-1", 0.05).status, 500)

    def test_a_raised_timeout_error_is_a_bug_and_not_a_late_reply(self):
        def broken():
            raise TimeoutError("bug in the mock")
        for name in ("consumer", "payments", "address"):
            service = self.make(**{name: Fake(CONSUMER, hold=broken)})
            for call in (service.bootstrap, lambda u: service.bootstrap_within(u, 5.0)):
                with self.subTest(name=name), self.assertRaises(TimeoutError):
                    call("u-1")

    def test_a_failed_retry_schedule_never_passes_the_limit(self):
        # The first wait (1 second) is longer than the limit, so there is one attempt per service.
        service = self.make(policy=RetryPolicy(3, 1.0, 1.0), draw=lambda: 1.0)
        got = service.bootstrap_within("u-1", 0.5, fail_payments=True)
        self.assertEqual((len(self.p.ids), self.sleeps), (1, []))
        self.assertEqual(got.data["errors"], {"payments": "unavailable"})

    def test_bad_limit(self):
        for bad in (0, -1, float("inf"), float("nan")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.make().bootstrap_within("u-1", bad)


class GateTests(Base):
    def setUp(self):
        self.now = 0.0
        self.gate = ServiceGate(failure_threshold=2, cooldown=10, clock=lambda: self.now)

    def fail(self, times):
        for _ in range(times):
            self.assertTrue(self.gate.may_call())
            self.gate.report(503)

    def test_closes_off_at_the_threshold(self):
        self.fail(1)
        self.assertTrue(self.gate.may_call())
        self.gate.report(503)
        self.assertFalse(self.gate.may_call())

    def test_success_and_client_errors_reset_the_count(self):
        for status in (200, 404):
            self.fail(1)
            self.gate.report(status)
        self.fail(1)
        self.assertTrue(self.gate.may_call())

    def test_one_trial_after_the_cooldown(self):
        self.fail(2)
        self.now = 9.99
        self.assertFalse(self.gate.may_call())
        self.now = 10.0
        self.assertTrue(self.gate.may_call())
        self.assertFalse(self.gate.may_call())
        self.gate.report(503)
        self.now = 19.99
        self.assertFalse(self.gate.may_call())
        self.now = 20.0
        self.assertTrue(self.gate.may_call())
        self.gate.report(200)
        self.fail(1)
        self.assertTrue(self.gate.may_call())

    def test_late_reply_does_not_reopen_access(self):
        self.fail(2)
        self.gate.report(200)
        self.assertFalse(self.gate.may_call())

    def test_service_skips_a_blocked_dependency(self):
        service = self.make(gates={"payments": self.gate})
        got = service.bootstrap("u-1", fail_payments=True)
        self.assertEqual(self.p.ids, ["c-9"] * 2)  # the third attempt is refused
        got = service.bootstrap("u-1")
        self.assertEqual(self.p.ids, ["c-9"] * 2)
        self.assertEqual(got.data["errors"], {"payments": "unavailable"})
        self.now = 10.0
        self.assertFalse(service.bootstrap("u-1").data["partial"])

    def test_a_crashing_trial_does_not_block_the_gate_forever(self):
        self.fail(2)
        self.now = 10.0
        def broken():
            raise KeyError("bug")
        with self.assertRaises(KeyError):
            safe_call(broken, gate=self.gate)
        self.now = 20.0
        self.assertTrue(self.gate.may_call())

    def test_validation(self):
        for args in ((0, 1), (1, -1)):
            with self.assertRaises(ValueError):
                ServiceGate(*args)


class RandomizedTests(Base):
    def test_against_a_literal_walk_of_the_rules(self):
        rng = random.Random(4004)
        retried = {408, 429, 500, 503}

        def outcome(script, attempts):
            """Return (succeeded, calls made) by walking the script one status at a time."""
            calls = 0
            for status in (script + [200] * attempts)[:attempts]:
                calls += 1
                if status == 200:
                    return True, calls
                if status not in retried:
                    return False, calls
            return False, calls

        for round_number in range(600):
            attempts = rng.randint(1, 4)
            fatal = rng.random() < 0.3
            scripts = [[rng.choice([200, 200, 404, 408, 429, 500, 503])
                        for _ in range(rng.randint(0, 5))] for _ in range(3)]
            (c_ok, c_n), (p_ok, p_n), (a_ok, a_n) = (outcome(s, attempts) for s in scripts)
            if not c_ok:
                p_ok = a_ok = False
                p_n = a_n = 0
            service = self.make(Fake(CONSUMER, scripts[0]), Fake(PAYMENTS, scripts[1]),
                                Fake(ADDRESS, scripts[2]), policy=RetryPolicy(attempts, 0.0, 0.0),
                                consumer_failure_is_fatal=fatal)
            got = (service.bootstrap("u-1") if round_number % 2
                   else service.bootstrap_within("u-1", 5.0))
            service.close()
            with self.subTest(scripts=scripts, attempts=attempts, fatal=fatal):
                self.assertEqual((len(self.c.ids), len(self.p.ids), len(self.a.ids)), (c_n, p_n, a_n))
                if fatal and not c_ok:
                    self.assertEqual(got, ServiceResponse(500, None))
                    continue
                self.assertEqual(got.status, 200)
                self.assertEqual(got.data["consumer"], CONSUMER if c_ok else None)
                self.assertEqual(got.data["payments"], PAYMENTS if p_ok else None)
                self.assertEqual(got.data["address"], ADDRESS if a_ok else None)
                self.assertEqual(got.data["partial"], not (c_ok and p_ok and a_ok))


if __name__ == "__main__":
    unittest.main()
