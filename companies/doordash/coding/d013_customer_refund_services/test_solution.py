import random
import threading
import time
import unittest

from solution import (AuditEntry, Balance, IdempotencyConflict, Payment, ProviderReply,
                      ProviderTimeout, RefundExecutionService, RefundPolicyService, RiskLimits,
                      UnknownResource, handle_http, run_cycle)


class ScriptedProvider:
    """A provider that moves money at most once per key and misbehaves on request.

    Script words: ok, pending, declined, unavailable, lost_before (a timeout before the money
    moves) and lost_after (a timeout after the money moves). An empty script means ok.
    """

    def __init__(self, *script):
        self.script = list(script)
        self.calls = []
        self.settled = {}      # key -> ProviderReply, the provider's own record
        self.paid = {}         # key -> (payment_id, amount) that really moved
        self.lookup_down = False
        self.hide_records = False

    def refund(self, key, payment_id, amount, currency):
        self.calls.append((key, payment_id, amount, currency))
        word = self.script.pop(0) if self.script else "ok"
        if word == "lost_before":
            raise ProviderTimeout()
        if word == "unavailable":
            return ProviderReply("UNAVAILABLE")
        if key not in self.settled or self.settled[key].status == "PENDING":
            if word == "declined":
                self.settled[key] = ProviderReply("DECLINED")
            elif word == "pending":
                self.settled[key] = ProviderReply("PENDING", "ref-" + key)
            else:
                self.settled[key] = ProviderReply("SUCCEEDED", "ref-" + key)
                self.paid[key] = (payment_id, amount)
        if word == "lost_after":
            raise ProviderTimeout()
        return self.settled[key]

    def lookup(self, key):
        if self.lookup_down:
            raise ProviderTimeout()
        return None if self.hide_records else self.settled.get(key)


PAYMENT = Payment("p_456", "o_123", "c_1", 2000, "USD", {"i_1": 500, "i_2": 1200})


def req(key="k1", **changes):
    body = {"order_id": "o_123", "payment_id": "p_456", "reason": "MISSING_ITEM",
            "idempotency_key": key}
    body.update(changes)
    return body


def items(*pairs):
    return [{"order_item_id": i, "amount": a} for i, a in pairs]


class Base(unittest.TestCase):
    def build(self, *script, payment=PAYMENT, max_attempts=3, **options):
        self.provider = ScriptedProvider(*script)
        self.policy = RefundPolicyService(**options)
        self.policy.register_payment(payment)
        self.execution = RefundExecutionService(self.provider, max_attempts)

    def create(self, key="k1", caller="app", **changes):
        return self.policy.create_refund(caller, req(key, **changes))

    def cycle(self, times=1):
        for _ in range(times):
            run_cycle(self.policy, self.execution)

    def status(self, refund_id="r_1"):
        return self.policy.get_refund(refund_id)["status"]

    def statuses(self, refund_id="r_1"):
        return [entry.status for entry in self.policy.get_history(refund_id)]

    def balance(self):
        return tuple(self.policy.get_balance("p_456"))


class SourceExample(Base):
    def test_item_refund_from_the_source_body(self):
        self.build()
        body = {"order_id": "o_123", "payment_id": "p_456",
                "items": [{"order_item_id": "i_1", "amount": 500}],
                "reason": "MISSING_ITEM", "idempotency_key": "client-request-uuid"}
        code, view = handle_http(self.policy, "app", "POST", "/refunds", body)
        self.assertEqual(code, 201)
        self.assertEqual(view, {
            "refund_id": "r_1", "payment_id": "p_456", "status": "PENDING_EXECUTION",
            "requested_amount": 500, "approved_amount": 500, "allocations": {"i_1": 500},
            "reason": "MISSING_ITEM", "decision": "AUTO_APPROVED", "provider_ref": None})
        self.assertEqual(self.balance(), (2000, 0, 1500))
        self.cycle()
        code, view = handle_http(self.policy, "app", "GET", "/refunds/r_1")
        self.assertEqual((code, view["status"], view["provider_ref"]), (200, "SUCCEEDED", "ref-r_1"))
        self.assertEqual(self.balance(), (2000, 500, 1500))
        self.assertEqual(self.provider.calls, [("r_1", "p_456", 500, "USD")])


class Amounts(Base):
    def test_full_refund(self):
        self.build()
        self.assertEqual(self.create()["approved_amount"], 2000)
        self.cycle()
        self.assertEqual(self.balance(), (2000, 2000, 0))
        self.assertEqual(self.create("k2")["status"], "REJECTED")

    def test_full_refund_takes_what_is_left(self):
        self.build()
        self.create("k1", amount=300)
        view = self.create("k2")
        self.assertEqual((view["requested_amount"], view["approved_amount"]), (1700, 1700))

    def test_exact_balance_fits_and_one_more_does_not(self):
        self.build()
        self.create("k1", amount=1500)
        over = self.create("k2", amount=501)
        self.assertEqual((over["status"], over["decision"], over["approved_amount"]),
                         ("REJECTED", "EXCEEDS_BALANCE", 0))
        self.assertEqual(self.balance(), (2000, 0, 500))
        self.assertEqual(self.create("k3", amount=500)["status"], "PENDING_EXECUTION")
        self.assertEqual(self.create("k4", amount=1)["status"], "REJECTED")
        self.cycle()
        self.assertEqual(sum(a for _, a in self.provider.paid.values()), 2000)

    def test_item_cap(self):
        self.build()
        self.create("k1", items=items(("i_1", 300)))
        self.assertEqual(self.create("k2", items=items(("i_1", 201)))["status"], "REJECTED")
        self.assertEqual(self.create("k3", items=items(("i_1", 200)))["status"], "PENDING_EXECUTION")

    def test_item_request_is_all_or_nothing(self):
        self.build()
        view = self.create("k1", items=items(("i_1", 500), ("i_2", 1201)))
        self.assertEqual((view["status"], view["allocations"]), ("REJECTED", {}))
        self.assertEqual(self.create("k2", items=items(("i_1", 500)))["status"], "PENDING_EXECUTION")

    def test_amount_refunds_limit_item_refunds(self):
        self.build()
        self.create("k1", amount=1600)
        self.assertEqual(self.create("k2", items=items(("i_1", 500)))["status"], "REJECTED")
        self.assertEqual(self.create("k3", items=items(("i_1", 400)))["status"], "PENDING_EXECUTION")

    def test_zero_capture(self):
        self.build(payment=PAYMENT._replace(captured=0))
        self.assertEqual(self.create()["status"], "REJECTED")

    def test_reduce_to_fit(self):
        self.build(reduce_to_fit=True)
        view = self.create("k1", items=items(("i_1", 700), ("i_2", 1000)))
        self.assertEqual((view["requested_amount"], view["approved_amount"], view["allocations"]),
                         (1700, 1500, {"i_1": 500, "i_2": 1000}))
        view = self.create("k2", amount=900)
        self.assertEqual((view["status"], view["approved_amount"]), ("PENDING_EXECUTION", 500))
        self.assertEqual(self.create("k3", amount=1)["status"], "REJECTED")


class Validation(Base):
    def test_bad_requests_store_nothing(self):
        self.build()
        bad = [{"amount": 0}, {"amount": -5}, {"amount": True}, {"amount": 5.0}, {"amount": "5"},
               {"amount": None}, {"items": []}, {"items": "i_1"}, {"items": ["i_1"]},
               {"items": items(("i_1", 0))}, {"items": items(("i_1", -1))},
               {"items": items(("i_9", 5))}, {"items": items(("i_1", 5), ("i_1", 5))},
               {"items": items(("i_1", 5)), "amount": 5}, {"order_id": "o_9"},
               {"reason": ""}, {"idempotency_key": ""}, {"idempotency_key": 7}]
        for changes in bad:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.create(**changes)
        with self.assertRaises(ValueError):
            self.create(caller="")
        self.assertEqual(self.balance(), (2000, 0, 2000))
        self.assertEqual(self.create("k1", amount=5)["refund_id"], "r_1")

    def test_unknown_ids(self):
        self.build()
        with self.assertRaises(UnknownResource):
            self.create(payment_id="p_9")
        for call in (self.policy.get_refund, self.policy.get_history, self.policy.get_balance):
            with self.assertRaises(UnknownResource):
                call("nope")
        with self.assertRaises(UnknownResource):
            self.execution.on_callback("e1", "nope", "SUCCEEDED")

    def test_register_payment(self):
        self.build()
        self.policy.register_payment(PAYMENT)
        with self.assertRaises(ValueError):
            self.policy.register_payment(PAYMENT._replace(captured=9999))
        with self.assertRaises(ValueError):
            self.policy.register_payment(PAYMENT._replace(payment_id="p_2", captured=-1))
        with self.assertRaises(ValueError):
            self.policy.register_payment(PAYMENT._replace(payment_id="p_2", items={"i": True}))

    def test_max_attempts(self):
        with self.assertRaises(ValueError):
            RefundExecutionService(ScriptedProvider(), 0)

    def test_http_codes(self):
        self.build()
        call = lambda method, path, body=None: handle_http(self.policy, "app", method, path, body)
        self.assertEqual(call("POST", "/refunds", req(amount=5))[0], 201)
        self.assertEqual(call("POST", "/refunds", req(amount=6))[0], 409)
        self.assertEqual(call("POST", "/refunds", req("k2", amount=-6))[0], 400)
        self.assertEqual(call("POST", "/refunds")[0], 400)
        self.assertEqual(call("GET", "/refunds/r_9")[0], 404)
        self.assertEqual(call("DELETE", "/refunds/r_1")[0], 404)
        code, body = call("GET", "/refunds/r_1/events")
        self.assertEqual((code, [e["status"] for e in body["events"]]),
                         (200, ["REQUESTED", "POLICY_CHECK", "PENDING_EXECUTION"]))


class Repeats(Base):
    def test_repeat_returns_the_same_refund(self):
        self.build()
        first = self.create(amount=600)
        self.assertEqual(self.create(amount=600), first)
        self.cycle()
        again = self.create(amount=600)
        self.assertEqual((again["refund_id"], again["status"]), ("r_1", "SUCCEEDED"))
        self.cycle(3)
        self.assertEqual(self.balance(), (2000, 600, 1400))
        self.assertEqual(len(self.provider.calls), 1)

    def test_item_sequence_does_not_matter(self):
        self.build()
        self.create(items=items(("i_1", 1), ("i_2", 2)))
        self.assertEqual(self.create(items=items(("i_2", 2), ("i_1", 1)))["refund_id"], "r_1")

    def test_changed_body_conflicts(self):
        self.build()
        self.create(amount=600)
        for changes in ({"amount": 601}, {}, {"amount": 600, "reason": "LATE"}):
            with self.subTest(changes=changes), self.assertRaises(IdempotencyConflict):
                self.create(**changes)
        self.assertEqual(self.balance(), (2000, 0, 1400))

    def test_keys_belong_to_a_caller(self):
        self.build()
        self.assertNotEqual(self.create(caller="app", amount=5)["refund_id"],
                            self.create(caller="support", amount=5)["refund_id"])

    def test_rejection_is_remembered(self):
        self.build("declined")
        self.create("k1", amount=2000)
        self.assertEqual(self.create("k2", amount=100)["status"], "REJECTED")
        self.cycle()
        self.assertEqual(self.balance(), (2000, 0, 2000))
        self.assertEqual(self.create("k2", amount=100)["status"], "REJECTED")

    def test_repeated_commands_and_events(self):
        self.build()
        self.create(amount=600)
        commands, events = [], []
        self.policy.publish_pending(commands.append)
        self.assertTrue(self.execution.on_command(commands[0]))
        self.assertFalse(self.execution.on_command(commands[0]))
        with self.assertRaises(ValueError):
            self.execution.on_command(dict(commands[0], amount=601))
        self.assertEqual(self.execution.execute_due(), 1)
        self.assertEqual(self.execution.execute_due(), 0)
        self.execution.publish_pending(events.append)
        self.assertEqual([self.policy.on_execution_event(e) for e in events + events],
                         [True, True, False, False])
        self.assertEqual(self.balance(), (2000, 600, 1400))

    def test_late_event_does_not_move_back(self):
        self.build("unavailable")
        self.create(amount=600)
        events = []
        self.policy.publish_pending(self.execution.on_command)
        self.execution.execute_due()
        self.execution.publish_pending(events.append)
        self.assertTrue(self.policy.on_execution_event(events[1]))
        self.assertFalse(self.policy.on_execution_event(events[0]))
        self.assertEqual(self.status(), "FAILED_RETRYABLE")

    def test_failed_delivery_is_sent_again(self):
        self.build()
        self.create(amount=600)

        def broken(message):
            raise ConnectionError("down")

        with self.assertRaises(ConnectionError):
            self.policy.publish_pending(broken)
        self.cycle()
        self.assertEqual(self.status(), "SUCCEEDED")
        self.assertEqual(self.policy.publish_pending(broken), 0)

    def test_two_workers_share_the_due_refunds(self):
        self.build()
        self.create("k1", amount=100)
        self.create("k2", amount=100)
        self.policy.publish_pending(self.execution.on_command)
        real, counts = self.provider.refund, []

        def second_worker_runs_meanwhile(*args):
            self.provider.refund = real
            counts.append(self.execution.execute_due())
            return real(*args)

        self.provider.refund = second_worker_runs_meanwhile
        counts.append(self.execution.execute_due())
        self.assertEqual(counts, [1, 1])
        self.assertEqual(sorted(c[0] for c in self.provider.calls), ["r_1", "r_2"])

    def test_event_for_a_refund_that_was_not_sent(self):
        self.build(limits=RiskLimits(review_amount=10))
        self.create(amount=11)
        with self.assertRaises(ValueError):
            self.policy.on_execution_event({"refund_id": "r_1", "seq": 1, "status": "SUCCEEDED"})
        with self.assertRaises(ValueError):
            self.policy.on_execution_event({"refund_id": "r_1", "seq": 1, "status": "REJECTED"})


class Failures(Base):
    def test_timeout_after_the_money_moved(self):
        self.build("lost_after")
        self.create(amount=600)
        self.cycle()
        self.assertEqual(self.status(), "UNKNOWN_PROVIDER_RESULT")
        self.assertEqual(self.balance(), (2000, 0, 1400))
        self.cycle()
        self.assertEqual((self.status(), len(self.provider.calls)), ("SUCCEEDED", 1))
        self.assertEqual(self.balance(), (2000, 600, 1400))

    def test_timeout_before_the_money_moved(self):
        self.build("lost_before")
        self.create(amount=600)
        self.cycle(2)
        self.assertEqual(self.status(), "SUCCEEDED")
        self.assertEqual([c[0] for c in self.provider.calls], ["r_1", "r_1"])
        self.assertEqual(self.provider.paid, {"r_1": ("p_456", 600)})

    def test_lookup_timeout_changes_nothing(self):
        self.build("lost_after")
        self.create(amount=600)
        self.cycle()
        self.provider.lookup_down = True
        self.cycle(5)
        self.assertEqual((self.status(), len(self.provider.calls)), ("UNKNOWN_PROVIDER_RESULT", 1))

    def test_unavailable_lookup_never_frees_the_money(self):
        # The provider accepted the only allowed attempt, and then its lookup breaks.
        for word in ("pending", "lost_after"):
            with self.subTest(word=word):
                self.build(word, max_attempts=1)
                self.create(amount=600)
                self.cycle()
                before = self.status()
                real = self.provider.lookup
                self.provider.lookup = lambda key: ProviderReply("UNAVAILABLE")
                self.cycle(3)
                self.assertEqual((self.status(), self.balance()), (before, (2000, 0, 1400)))
                self.provider.lookup = real
                self.provider.settled["r_1"] = ProviderReply("SUCCEEDED", "ref-r_1")
                self.cycle()
                self.assertEqual((self.status(), self.balance()), ("SUCCEEDED", (2000, 600, 1400)))

    def test_lookup_loses_a_pending_refund_on_the_last_attempt(self):
        self.build("pending", max_attempts=1)
        self.create(amount=600)
        self.cycle()
        self.provider.hide_records = True
        self.cycle(3)
        self.assertEqual((self.status(), self.balance(), len(self.provider.calls)),
                         ("UNKNOWN_PROVIDER_RESULT", (2000, 0, 1400), 1))

    def test_decline_frees_the_money(self):
        self.build("declined")
        self.create("k1", items=items(("i_1", 500)))
        self.cycle()
        self.assertEqual((self.status(), self.balance()), ("FAILED_FINAL", (2000, 0, 2000)))
        self.assertEqual(self.create("k2", items=items(("i_1", 500)))["status"], "PENDING_EXECUTION")

    def test_retry_until_the_limit(self):
        self.build("unavailable", "unavailable", "unavailable")
        self.create(amount=600)
        self.cycle(2)
        self.assertEqual((self.status(), self.balance()), ("FAILED_RETRYABLE", (2000, 0, 1400)))
        self.cycle()
        self.assertEqual((self.status(), self.balance()), ("FAILED_FINAL", (2000, 0, 2000)))
        self.cycle(3)
        self.assertEqual(len(self.provider.calls), 3)

    def test_last_allowed_attempt_can_succeed(self):
        self.build("unavailable", "unavailable", "ok")
        self.create(amount=600)
        self.cycle(3)
        self.assertEqual(self.status(), "SUCCEEDED")

    def test_unclear_refund_never_frees_the_money(self):
        # Attempt 1 moved the money, but the provider's record is not visible yet.
        self.build("lost_after", "unavailable", max_attempts=2)
        self.create(amount=600)
        self.provider.hide_records = True
        self.cycle(6)
        self.assertEqual(self.status(), "UNKNOWN_PROVIDER_RESULT")
        self.assertEqual((self.balance(), len(self.provider.calls)), ((2000, 0, 1400), 2))
        self.provider.hide_records = False
        self.cycle()
        self.assertEqual((self.status(), self.balance()), ("SUCCEEDED", (2000, 600, 1400)))

    def test_no_record_on_the_last_attempt_keeps_the_money(self):
        self.build("lost_before", max_attempts=1)
        self.create(amount=600)
        self.cycle(4)
        self.assertEqual((self.status(), self.balance()),
                         ("UNKNOWN_PROVIDER_RESULT", (2000, 0, 1400)))

    def test_crash_during_the_call(self):
        self.build()
        self.create(amount=600)
        self.policy.publish_pending(self.execution.on_command)
        real, self.provider.refund = self.provider.refund, None  # the call blows up
        with self.assertRaises(TypeError):
            self.execution.execute_due()
        self.provider.refund = real
        self.cycle()
        self.assertEqual((self.status(), self.balance()), ("SUCCEEDED", (2000, 600, 1400)))


class Callbacks(Base):
    def pending(self):
        self.build("pending")
        self.create(amount=600)
        self.cycle()
        self.assertEqual(self.status(), "SUBMITTED_TO_PROVIDER")

    def test_success_callback_once(self):
        self.pending()
        self.assertTrue(self.execution.on_callback("e1", "r_1", "SUCCEEDED", "ref"))
        self.assertFalse(self.execution.on_callback("e1", "r_1", "SUCCEEDED", "ref"))
        self.assertFalse(self.execution.on_callback("e2", "r_1", "SUCCEEDED", "ref"))
        self.assertFalse(self.execution.on_callback("e1", "r_1", "DECLINED"))  # a known event id
        self.cycle()
        self.assertEqual((self.balance(), self.execution.conflicts()), ((2000, 600, 1400), ()))

    def test_decline_callback(self):
        self.pending()
        self.execution.on_callback("e1", "r_1", "DECLINED")
        self.cycle()
        self.assertEqual((self.status(), self.balance()), ("FAILED_FINAL", (2000, 0, 2000)))

    def test_contradiction_goes_to_a_person(self):
        self.pending()
        self.execution.on_callback("e1", "r_1", "SUCCEEDED")
        self.assertFalse(self.execution.on_callback("e2", "r_1", "DECLINED"))
        self.cycle()
        self.assertEqual((self.status(), self.execution.conflicts()), ("SUCCEEDED", ("r_1",)))

    def test_callback_arrives_before_the_reply(self):
        self.build("pending")
        self.create(amount=600)
        self.policy.publish_pending(self.execution.on_command)
        real = self.provider.refund

        def slow(*args):
            reply = real(*args)
            self.execution.on_callback("e1", "r_1", "SUCCEEDED", "early")
            return reply

        self.provider.refund = slow
        self.execution.execute_due()
        self.execution.publish_pending(self.policy.on_execution_event)
        self.assertEqual((self.status(), self.balance()), ("SUCCEEDED", (2000, 600, 1400)))
        self.assertEqual(self.execution.conflicts(), ())

    def test_bad_callbacks(self):
        self.build()
        self.create(amount=600)
        self.policy.publish_pending(self.execution.on_command)
        with self.assertRaises(ValueError):
            self.execution.on_callback("e1", "r_1", "SUCCEEDED")  # nothing was sent yet
        with self.assertRaises(ValueError):
            self.execution.on_callback("e1", "r_1", "PENDING")


class Risk(Base):
    def setUp(self):
        self.now = 1000.0

    def risky(self, **limits):
        self.build(limits=RiskLimits(**limits), clock=lambda: self.now)

    def test_amount_limit_is_inclusive(self):
        self.risky(review_amount=400)
        self.assertEqual(self.create("k1", amount=400)["status"], "PENDING_EXECUTION")
        view = self.create("k2", amount=401)
        self.assertEqual((view["status"], view["decision"]), ("RISK_REVIEW", "RISK_HIGH_AMOUNT"))
        self.assertEqual(self.balance(), (2000, 0, 1199))
        self.cycle()
        self.assertEqual(len(self.provider.calls), 1)

    def test_request_count_window(self):
        self.risky(max_requests=2, window_seconds=100)
        self.create("k1", amount=1)
        self.now = 1050.0
        self.create("k2", amount=1)
        self.create("k2", amount=1)          # a repeat does not count
        self.create("big", amount=5000)      # a rejected request does not count
        self.now = 1099.0
        self.assertEqual(self.create("k3", amount=1)["decision"], "RISK_TOO_MANY_REQUESTS")
        self.now = 1150.0                    # k1 and k2 are now 150 and exactly 100 seconds old
        self.assertEqual(self.create("k4", amount=1)["status"], "PENDING_EXECUTION")

    def test_count_is_per_customer(self):
        self.risky(max_requests=1)
        self.policy.register_payment(Payment("p_2", "o_2", "c_2", 50, "USD", {}))
        self.create("k1", amount=1)
        self.assertEqual(self.create("k2", payment_id="p_2", order_id="o_2", amount=1)["status"],
                         "PENDING_EXECUTION")

    def test_repeated_item(self):
        self.risky()
        self.create("k1", items=items(("i_1", 100)))
        self.assertEqual(self.create("k2", items=items(("i_1", 100)))["decision"], "RISK_REPEATED_ITEM")

    def test_review(self):
        self.risky(review_amount=10)
        self.create("k1", items=items(("i_1", 500)))
        self.create("k2", items=items(("i_2", 1200)))
        self.assertEqual(self.policy.review_refund("r_1", True, "ana")["status"], "PENDING_EXECUTION")
        denied = self.policy.review_refund("r_2", False, "ana")
        self.assertEqual((denied["status"], denied["decision"]), ("REJECTED", "DENIED_BY ana"))
        self.cycle()
        self.assertEqual(self.balance(), (2000, 500, 1500))
        with self.assertRaises(ValueError):
            self.policy.review_refund("r_2", True, "ana")
        self.assertEqual(len(self.provider.calls), 1)


class History(Base):
    def test_history(self):
        self.build("unavailable", "lost_after", clock=lambda: 7.0)
        self.create(amount=600)
        self.cycle(3)
        self.assertEqual(self.statuses(), [
            "REQUESTED", "POLICY_CHECK", "PENDING_EXECUTION", "SUBMITTED_TO_PROVIDER",
            "FAILED_RETRYABLE", "SUBMITTED_TO_PROVIDER", "UNKNOWN_PROVIDER_RESULT", "SUCCEEDED"])
        self.assertIsInstance(self.policy.get_history("r_1")[0], AuditEntry)
        self.assertEqual({entry.at for entry in self.policy.get_history("r_1")}, {7.0})

    def test_view_is_a_copy(self):
        self.build()
        self.create(items=items(("i_1", 500)))["allocations"]["i_1"] = 1
        self.assertEqual(self.policy.get_refund("r_1")["allocations"], {"i_1": 500})
        self.assertEqual(self.policy.get_balance("p_456"), Balance(2000, 0, 1500))


class Concurrency(Base):
    def together(self, jobs):
        errors, gate = [], threading.Barrier(len(jobs))

        def work(job):
            gate.wait()
            try:
                job()
            except Exception as error:  # surfaced in the assertion below
                errors.append(error)

        threads = [threading.Thread(target=work, args=(job,)) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])

    def test_simultaneous_partial_refunds(self):
        # The clock sleeps, which gives other threads a chance to run in the middle of a request.
        def clock():
            time.sleep(0.0005)
            return 0.0

        self.build(clock=clock, limits=RiskLimits(10**9, 10**9, 1))
        self.together([lambda n=n: self.create(f"k{n}", amount=300) for n in range(20)])
        views = [self.policy.get_refund(f"r_{n}") for n in range(1, 21)]
        self.assertEqual(sum(v["status"] == "PENDING_EXECUTION" for v in views), 6)
        self.assertEqual(self.balance(), (2000, 0, 200))
        self.together([self.cycle] * 6)
        self.cycle(3)
        self.assertEqual(self.balance(), (2000, 1800, 200))
        self.assertEqual(len(self.provider.paid), 6)

    def test_simultaneous_repeats(self):
        def clock():
            time.sleep(0.0005)
            return 0.0

        self.build(clock=clock)
        seen = []
        self.together([lambda: seen.append(self.create("same", amount=300)["refund_id"])] * 12)
        self.assertEqual(set(seen), {"r_1"})
        self.assertEqual(self.balance(), (2000, 0, 1700))


class Randomized(unittest.TestCase):
    """Compares every decision with a slow model that adds up the whole refund list each time."""

    WORDS = ["ok", "ok", "pending", "declined", "unavailable", "lost_before", "lost_after"]

    def test_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(250):
            prices = {f"i{n}": rng.randint(0, 9) for n in range(rng.randint(1, 3))}
            captured = max(0, sum(prices.values()) + rng.randint(-3, 5))
            payment = Payment("p", "o", "c", captured, "USD", prices)
            reduce_to_fit = rng.random() < 0.4
            policy = RefundPolicyService(reduce_to_fit=reduce_to_fit)
            policy.register_payment(payment)
            provider = ScriptedProvider(*(rng.choice(self.WORDS) for _ in range(40)))
            execution = RefundExecutionService(provider, rng.randint(1, 4))
            ledger = []  # every view, refreshed before each decision
            old_requests, old_messages = [], []

            def live():
                return [v for v in (policy.get_refund(r) for r in ledger)
                        if v["status"] not in ("REJECTED", "FAILED_FINAL")]

            def check():
                done = sum(v["approved_amount"] for v in live() if v["status"] == "SUCCEEDED")
                used = sum(v["approved_amount"] for v in live())
                self.assertLessEqual(used, captured)
                self.assertEqual(tuple(policy.get_balance("p")), (captured, done, captured - used))
                self.assertLessEqual(sum(a for _, a in provider.paid.values()), captured)

            for step in range(25):
                action = rng.random()
                if action < 0.35:
                    body = {"order_id": "o", "payment_id": "p", "reason": "x",
                            "idempotency_key": f"k{step}"}
                    form = rng.randrange(3)
                    left = captured - sum(v["approved_amount"] for v in live())
                    if form == 0:
                        want, fit, split = left, left, {}
                    elif form == 1:
                        want = body["amount"] = rng.randint(1, 9)
                        fit, split = min(want, left), {}
                    else:
                        chosen = rng.sample(sorted(prices), rng.randint(1, len(prices)))
                        wanted = [(i, rng.randint(1, 9)) for i in chosen]
                        body["items"] = items(*wanted)
                        want, split = sum(a for _, a in wanted), {}
                        for i, a in wanted:
                            used = sum(v["allocations"].get(i, 0) for v in live())
                            part = min(a, prices[i] - used, left - sum(split.values()))
                            if part > 0:
                                split[i] = part
                        fit = sum(split.values())
                    accept = fit > 0 and (fit == want or reduce_to_fit)
                    view = policy.create_refund("app", body)
                    self.assertEqual(
                        (view["status"], view["approved_amount"], view["allocations"]),
                        ("PENDING_EXECUTION", fit, split) if accept else ("REJECTED", 0, {}))
                    ledger.append(view["refund_id"])
                    old_requests.append((body, view["refund_id"]))
                elif action < 0.45 and old_requests:
                    body, refund_id = rng.choice(old_requests)
                    self.assertEqual(policy.create_refund("app", body)["refund_id"], refund_id)
                elif action < 0.60:
                    policy.publish_pending(execution.on_command)
                elif action < 0.75:
                    execution.execute_due()
                elif action < 0.85:
                    execution.reconcile()
                else:
                    batch = []
                    execution.publish_pending(batch.append)
                    old_messages += batch
                    batch += rng.sample(old_messages, min(2, len(old_messages)))
                    rng.shuffle(batch)
                    for message in batch:
                        policy.on_execution_event(message)
                check()

            # The provider recovers and answers every pending refund, so all refunds must settle
            # except those that ran out of attempts without a provider record.
            provider.script = []
            for key, reply in list(provider.settled.items()):
                if reply.status == "PENDING":
                    provider.settled[key] = ProviderReply("SUCCEEDED", "ref-" + key)
                    provider.paid[key] = ("p", policy.get_refund(key)["approved_amount"])
            for _ in range(5):
                run_cycle(policy, execution)
            check()
            for view in live():
                if view["status"] != "SUCCEEDED":
                    self.assertEqual(view["status"], "UNKNOWN_PROVIDER_RESULT")
                    self.assertNotIn(view["refund_id"], provider.settled)
            self.assertEqual(policy.get_balance("p").refunded,
                             sum(a for _, a in provider.paid.values()))
            self.assertEqual(execution.conflicts(), ())


if __name__ == "__main__":
    unittest.main()
