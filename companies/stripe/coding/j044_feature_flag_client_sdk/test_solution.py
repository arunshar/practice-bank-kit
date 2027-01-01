"""Tests for j044. They use only the public names, so any stable rollout method can pass."""
import json
import os
import random
import subprocess
import sys
import threading
import time
import unittest

from solution import FULL_ROLLOUT, Evaluation, FlagClient, FlagStore


def flag(rules=(), enabled=True, off=False, fallthrough=False):
    return {"enabled": enabled, "off_value": off, "fallthrough": fallthrough, "rules": list(rules)}


def cond(attribute, op, operand):
    return {"attribute": attribute, "op": op, "operand": operand}


def snap(version, **flags):
    return {"version": version, "flags": flags}


def no_fetch():
    raise ConnectionError("the flag service is down")


def client_with(version=1, **flags):
    return FlagClient(no_fetch, bootstrap=snap(version, **flags))


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class FakeService:
    """Counts calls. Each response is a snapshot to return or an exception to raise."""

    def __init__(self, response):
        self.response = response
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


CHECKOUT = flag([
    {"conditions": [cond("country", "in", ["US", "CA"])], "value": True},
    {"conditions": [cond("unit_id", "in", ["merchant_7"])], "value": True},
])


class ExampleTests(unittest.TestCase):
    def test_example_1_targeting_and_defaults(self):
        client = client_with(3, new_checkout=CHECKOUT)
        self.assertIs(client.is_enabled("new_checkout", "merchant_1", {"country": "US"}), True)
        self.assertIs(client.is_enabled("new_checkout", "merchant_1", {"country": "FR"}), False)
        self.assertIs(client.is_enabled("new_checkout", "merchant_7", {"country": "FR"}), True)
        self.assertIs(client.is_enabled("missing", "merchant_1"), False)
        self.assertIs(client.is_enabled("missing", "merchant_1", default=True), True)
        self.assertEqual(client.evaluate("new_checkout", "merchant_7", False, {"country": "FR"}),
                         Evaluation("new_checkout", True, "RULE", 3, 1))

    def test_example_2_switch_off_beats_rules(self):
        client = client_with(4, new_checkout=dict(CHECKOUT, enabled=False))
        self.assertEqual(client.evaluate("new_checkout", "merchant_7", True, {"country": "US"}),
                         Evaluation("new_checkout", False, "OFF", 4, None))

    def test_example_3_outage(self):
        clock, service = FakeClock(), FakeService(snap(1, a=flag(fallthrough=True)))
        client = FlagClient(service, refresh_seconds=30, clock=clock)
        self.assertEqual(client.evaluate("a", "u", False).reason, "NOT_READY")
        self.assertTrue(client.poll())
        self.assertTrue(client.is_enabled("a", "u"))
        service.response = TimeoutError("down")
        clock.now = 30.0
        self.assertFalse(client.poll())
        self.assertTrue(client.is_enabled("a", "u"))
        self.assertEqual(client.age_seconds(), 30.0)
        self.assertEqual(client.consecutive_failures, 1)


TEN_PERCENT_US = flag([{"conditions": [cond("country", "in", ["US"])], "rollout_bps": 1000,
                        "value": True}])


def context(**fields):
    return json.dumps(fields)


class GetTests(unittest.TestCase):
    """The reported interface: get(key) and get(key, json_context)."""

    def test_basic_lookup(self):
        client = client_with(on=flag(fallthrough=True), off=flag(enabled=False, fallthrough=True),
                             rules=CHECKOUT)
        self.assertIs(client.get("on"), True)
        self.assertIs(client.get("off"), False)
        self.assertIs(client.get("rules"), False)       # no context, so no condition holds
        self.assertIs(client.get("missing"), False)

    def test_context_lookup(self):
        client = client_with(new_checkout=CHECKOUT, paid=flag([
            {"conditions": [cond("plan", "in", ["enterprise"])], "value": True}]))
        source = '{"userId": "abc123", "country": "US", "plan": "enterprise"}'
        self.assertIs(client.get("new_checkout", source), True)
        self.assertIs(client.get("paid", source), True)
        self.assertIs(client.get("new_checkout", context(userId="abc123", country="FR")), False)
        self.assertIs(client.get("new_checkout", context(userId="merchant_7", country="FR")), True)
        self.assertIs(client.get("new_checkout", "{}"), False)

    def test_ten_percent_of_users_in_the_us(self):
        client = client_with(ramp=TEN_PERCENT_US)
        users = [f"user_{i}" for i in range(20_000)]
        inside = sum(client.get("ramp", context(userId=u, country="US")) for u in users)
        self.assertAlmostEqual(inside / len(users), 0.1, delta=0.02)
        self.assertFalse(any(client.get("ramp", context(userId=u, country="FR")) for u in users[:2000]))
        self.assertFalse(client.get("ramp", context(country="US")))     # no user id

    def test_a_user_at_10_percent_stays_at_20_percent(self):
        wider = flag([dict(TEN_PERCENT_US["rules"][0], rollout_bps=2000)])
        low, high = client_with(ramp=TEN_PERCENT_US), client_with(ramp=wider)
        texts = [context(userId=f"user_{i}", country="US") for i in range(3000)]
        chosen = [t for t in texts if low.get("ramp", t)]
        self.assertGreater(len(chosen), 100)
        self.assertTrue(all(high.get("ramp", t) for t in chosen))

    def test_get_uses_the_same_user_as_the_other_lookups(self):
        client = rollout_client(5000)
        for i in range(300):
            self.assertIs(client.get("ramp", context(userId=f"user_{i}")),
                          client.is_enabled("ramp", f"user_{i}"))

    def test_declared_defaults(self):
        defaults = {"fraud_checks": True, "new_checkout": False}
        client = FlagClient(no_fetch, defaults=defaults)
        defaults["fraud_checks"] = False                # a later edit does not leak in
        for _ in range(2):
            self.assertIs(client.get("fraud_checks"), True)
            self.assertIs(client.get("fraud_checks", context(userId="u")), True)
            self.assertIs(client.view().get("fraud_checks"), True)
            self.assertIs(client.get("new_checkout"), False)
            self.assertIs(client.get("other"), False)
            self.assertFalse(client.refresh())
        # Once the data arrives, the flag decides and the default no longer matters.
        self.assertTrue(client.apply_snapshot(snap(1, fraud_checks=flag(enabled=False))))
        self.assertIs(client.get("fraud_checks"), False)
        for bad in (1, "yes", None):
            with self.assertRaises(ValueError):
                FlagClient(no_fetch, defaults={"a": bad})

    def test_refresh_that_fails_leaves_the_old_rules_in_place(self):
        service = FakeService(snap(1, ramp=CHECKOUT))
        client = FlagClient(service)
        self.assertTrue(client.refresh())
        for response in (TimeoutError("down"), {"version": 2, "flags": {"ramp": {}}}):
            service.response = response
            self.assertFalse(client.refresh())
            self.assertTrue(client.get("ramp", context(country="US")))

    def test_bad_context_acts_like_no_context_and_is_reported(self):
        seen = []
        client = FlagClient(no_fetch, on_evaluation=lambda r: seen.append((r.value, r.reason)), bootstrap=snap(
            1, on=flag(fallthrough=True), killed=flag(enabled=False, fallthrough=True), us=CHECKOUT))
        for bad in ("", "{", "[1]", '"US"', "null", "17", {"country": "US"}, 5, "[" * 200_000,
                    b'{"country": "US"}'):
            with self.subTest(bad=str(bad)[:20]):
                seen.clear()
                self.assertIs(client.get("on", bad), True)
                self.assertIs(client.get("us", bad), False)
                self.assertIs(client.get("killed", bad), False)
                self.assertIs(client.get("missing", bad), False)
                self.assertEqual(seen, [(True, "BAD_CONTEXT"), (False, "BAD_CONTEXT"),
                                        (False, "OFF"), (False, "NOT_FOUND")])

    def test_get_always_returns_a_bool_and_never_raises(self):
        client = client_with(limit=flag(off=5, fallthrough=10), us=CHECKOUT)
        self.assertIs(client.get("limit"), False)       # the flag holds numbers
        for key in (None, 7, ["us"], ""):
            self.assertIs(client.get(key), False)
        self.assertIs(client.get("us", '{"country": ["US"], "userId": {"a": 1}}'), False)
        self.assertIs(client.get("us", '{"country": NaN}'), False)
        self.assertIs(client.get("us", '{"country": "FR", "country": "US"}'), True)

    def test_user_id_that_is_not_text_cannot_enter_a_partial_rollout(self):
        half, full = rollout_client(5000), rollout_client(FULL_ROLLOUT)
        for user in range(100):
            self.assertIs(half.get("ramp", context(userId=user)), False)
            self.assertIs(full.get("ramp", context(userId=user)), True)

    def test_a_context_field_named_unit_id_is_not_the_user(self):
        # Only userId names the unit, so a caller cannot reach the allow list this way.
        client = client_with(new_checkout=CHECKOUT)
        self.assertIs(client.get("new_checkout", context(unit_id="merchant_7")), False)
        self.assertIs(
            client.get("new_checkout", context(userId="u", unit_id="merchant_7")), False)
        self.assertIs(
            client.get("new_checkout", context(userId="merchant_7", unit_id="u")), True)

    def test_get_reports_each_lookup_once(self):
        seen = []
        client = FlagClient(no_fetch, bootstrap=snap(3, us=CHECKOUT), on_evaluation=seen.append)
        client.get("us", context(country="US"))
        self.assertEqual(seen, [Evaluation("us", True, "RULE", 3, 0)])


class EvaluationTests(unittest.TestCase):
    def test_first_matching_rule_wins(self):
        client = client_with(plan=flag([
            {"conditions": [cond("tier", "in", ["gold"])], "value": "a"},
            {"conditions": [cond("tier", "in", ["gold", "silver"])], "value": "b"},
        ], off="off", fallthrough="none"))
        self.assertEqual(client.get_value("plan", "u", "d", {"tier": "gold"}), "a")
        self.assertEqual(client.get_value("plan", "u", "d", {"tier": "silver"}), "b")
        self.assertEqual(client.get_value("plan", "u", "d", {"tier": "tin"}), "none")
        self.assertEqual(client.evaluate("plan", "u", "d").reason, "FALLTHROUGH")

    def test_all_conditions_of_a_rule_must_hold(self):
        client = client_with(f=flag([{"conditions": [
            cond("country", "in", ["US"]), cond("volume", "gte", 100)], "value": True}]))
        self.assertTrue(client.is_enabled("f", "u", {"country": "US", "volume": 100}))
        self.assertFalse(client.is_enabled("f", "u", {"country": "US", "volume": 99}))
        self.assertFalse(client.is_enabled("f", "u", {"country": "FR", "volume": 100}))

    def test_number_operators_at_the_threshold(self):
        client = client_with(
            ge=flag([{"conditions": [cond("n", "gte", 5)], "value": True}]),
            lt=flag([{"conditions": [cond("n", "lt", 5)], "value": True}]))
        for n, expected_ge in [(4, False), (4.999, False), (5, True), (5.0, True), (6, True)]:
            self.assertIs(client.is_enabled("ge", "u", {"n": n}), expected_ge)
            self.assertIs(client.is_enabled("lt", "u", {"n": n}), not expected_ge)
        for bad in ["5", True, None, float("nan"), [5]]:
            self.assertFalse(client.is_enabled("ge", "u", {"n": bad}))
            self.assertFalse(client.is_enabled("lt", "u", {"n": bad}))

    def test_missing_attribute_never_matches(self):
        client = client_with(f=flag([{"conditions": [cond("country", "not_in", ["US"])], "value": True}]))
        self.assertTrue(client.is_enabled("f", "u", {"country": "FR"}))
        self.assertFalse(client.is_enabled("f", "u", {"country": "US"}))
        self.assertFalse(client.is_enabled("f", "u", {}))
        self.assertFalse(client.is_enabled("f", "u"))

    def test_true_is_not_one(self):
        client = client_with(f=flag([{"conditions": [cond("x", "in", [1])], "value": True}]))
        self.assertTrue(client.is_enabled("f", "u", {"x": 1}))
        self.assertTrue(client.is_enabled("f", "u", {"x": 1.0}))
        self.assertFalse(client.is_enabled("f", "u", {"x": True}))
        self.assertFalse(client.is_enabled("f", "u", {"x": "1"}))

    def test_unit_id_argument_beats_an_attribute_with_that_name(self):
        client = client_with(f=flag([{"conditions": [cond("unit_id", "in", ["real"])], "value": True}]))
        self.assertTrue(client.is_enabled("f", "real", {"unit_id": "fake"}))
        self.assertFalse(client.is_enabled("f", "fake", {"unit_id": "real"}))

    def test_type_mismatch_returns_the_default(self):
        client = client_with(limit=flag(off=5, fallthrough=10), name=flag(off="x", fallthrough="y"))
        self.assertEqual(client.get_value("limit", "u", 1), 10)
        self.assertEqual(client.get_value("limit", "u", 1.5), 10)
        self.assertEqual(client.get_value("limit", "u", None), 10)
        self.assertEqual(client.evaluate("limit", "u", "many"),
                         Evaluation("limit", "many", "TYPE_MISMATCH", 1))
        self.assertIs(client.is_enabled("limit", "u"), False)
        self.assertIs(client.is_enabled("name", "u", default=True), True)

    def test_a_lookup_never_raises(self):
        client = client_with(f=flag([{"conditions": [cond("x", "in", [1])], "value": True}]))
        self.assertEqual(client.evaluate(["not", "a", "key"], "u", False).reason, "ERROR")
        self.assertEqual(client.evaluate("f", "u", False, 42).reason, "ERROR")
        self.assertIs(client.is_enabled("f", "u", {"x": [1]}), False)
        self.assertIs(client.is_enabled("f", 17), False)

    def test_hook_sees_each_result_and_cannot_break_a_lookup(self):
        seen = []

        def hook(result):
            seen.append((result.flag_key, result.value, result.reason))
            raise RuntimeError("metrics are down")

        client = FlagClient(no_fetch, bootstrap=snap(1, a=flag(fallthrough=True)), on_evaluation=hook)
        self.assertTrue(client.is_enabled("a", "u"))
        self.assertFalse(client.view().is_enabled("b", "u"))
        self.assertEqual(seen, [("a", True, "FALLTHROUGH"), ("b", False, "NOT_FOUND")])

    def test_lookups_do_not_fetch(self):
        service = FakeService(snap(1))
        client = FlagClient(service)
        for _ in range(50):
            client.is_enabled("a", "u")
        self.assertEqual(service.calls, 0)


def rollout_client(bps, key="ramp"):
    return FlagClient(no_fetch, bootstrap={"version": 1, "flags": {
        key: flag([{"rollout_bps": bps, "value": True}])}})


class RolloutTests(unittest.TestCase):
    def test_zero_and_full(self):
        nobody, everybody = rollout_client(0), rollout_client(FULL_ROLLOUT)
        for i in range(40_000):             # about 4 units share each hundredth of a percent
            unit = f"user_{i}"
            self.assertFalse(nobody.is_enabled("ramp", unit))
            self.assertTrue(everybody.is_enabled("ramp", unit))

    def test_smallest_step(self):
        first, last = rollout_client(1), rollout_client(FULL_ROLLOUT - 1)
        units = [f"user_{i}" for i in range(60_000)]
        inside = sum(first.is_enabled("ramp", u) for u in units)
        outside = sum(not last.is_enabled("ramp", u) for u in units)
        self.assertTrue(1 <= inside <= 20, inside)
        self.assertTrue(1 <= outside <= 20, outside)

    def test_share_is_close_and_growth_only_adds_units(self):
        units = [f"user_{i}" for i in range(20_000)]
        previous = set()
        for bps in [100, 1000, 2500, 5000, 9000]:
            client = rollout_client(bps)
            current = {u for u in units if client.is_enabled("ramp", u)}
            self.assertLessEqual(previous, current)
            self.assertAlmostEqual(len(current) / len(units), bps / FULL_ROLLOUT, delta=0.02)
            previous = current

    def test_two_flags_pick_different_units(self):
        client = client_with(a=flag([{"rollout_bps": 1000, "value": True}]),
                             b=flag([{"rollout_bps": 1000, "value": True}]))
        units = [f"user_{i}" for i in range(20_000)]
        both = sum(client.is_enabled("a", u) and client.is_enabled("b", u) for u in units)
        self.assertTrue(100 <= both <= 300, both)   # about 1 percent when they are independent

    def test_unit_without_an_id_needs_a_full_rollout(self):
        for unit in [None, "", 17]:
            self.assertFalse(rollout_client(FULL_ROLLOUT - 1).is_enabled("ramp", unit))
            self.assertTrue(rollout_client(FULL_ROLLOUT).is_enabled("ramp", unit))

    def test_a_unit_outside_the_rollout_tries_the_next_rule(self):
        client = client_with(f=flag([{"rollout_bps": 0, "value": "a"}, {"value": "b"}],
                                    off="o", fallthrough="z"))
        self.assertEqual(client.evaluate("f", "u", "d"), Evaluation("f", "b", "RULE", 1, 1))

    def test_same_answer_in_other_processes(self):
        units = [f"user_{i}" for i in range(200)] + ["zo\u00eb", "\ud800"]
        client = rollout_client(5000)
        here = [client.is_enabled("ramp", u) for u in units]
        path = os.path.abspath(sys.modules["solution"].__file__)
        child = (
            "import importlib.util, json, sys\n"
            "spec = importlib.util.spec_from_file_location('solution', sys.argv[1])\n"
            "m = importlib.util.module_from_spec(spec); sys.modules['solution'] = m\n"
            "spec.loader.exec_module(m)\n"
            "units, snapshot = json.loads(sys.stdin.read())\n"
            "c = m.FlagClient(lambda: None, bootstrap=snapshot)\n"
            "print(json.dumps([c.is_enabled('ramp', u) for u in units]))\n")
        payload = json.dumps([units, snap(1, ramp=flag([{"rollout_bps": 5000, "value": True}]))])
        for seed in ["1", "2"]:
            env = dict(os.environ, PYTHONHASHSEED=seed)
            done = subprocess.run([sys.executable, "-c", child, path], input=payload, env=env,
                                  capture_output=True, text=True, timeout=30, check=True)
            self.assertEqual(json.loads(done.stdout), here)


class SplitTests(unittest.TestCase):
    def test_shares_follow_the_weights(self):
        client = client_with(color=flag([{"split": [["red", 5000], ["blue", 3000], ["green", 2000],
                                                    ["never", 0]]}], off="none", fallthrough="none"))
        counts = {}
        for i in range(20_000):
            value = client.get_value("color", f"user_{i}", "d")
            counts[value] = counts.get(value, 0) + 1
        self.assertEqual(set(counts), {"red", "blue", "green"})
        self.assertAlmostEqual(counts["red"] / 20_000, 0.5, delta=0.02)
        self.assertAlmostEqual(counts["blue"] / 20_000, 0.3, delta=0.02)

    def test_zero_weight_first_is_never_picked(self):
        client = client_with(color=flag([{"split": [["never", 0], ["red", 5000], ["blue", 5000]]}],
                                        off="none", fallthrough="none"))
        for i in range(40_000):
            self.assertNotEqual(client.get_value("color", f"user_{i}", "d"), "never")

    def test_split_inside_a_small_rollout_stays_even(self):
        client = client_with(color=flag([{"rollout_bps": 1000, "split": [["red", 5000], ["blue", 5000]]}],
                                        off="none", fallthrough="none"))
        values = [client.get_value("color", f"user_{i}", "d") for i in range(20_000)]
        red, blue = values.count("red"), values.count("blue")
        self.assertAlmostEqual((red + blue) / 20_000, 0.1, delta=0.02)
        self.assertAlmostEqual(red / (red + blue), 0.5, delta=0.06)

    def test_split_needs_a_unit_id(self):
        client = client_with(color=flag([{"split": [["red", 5000], ["blue", 5000]]}],
                                        off="none", fallthrough="none"))
        self.assertEqual(client.get_value("color", None, "d"), "none")


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.service = FakeService(snap(1, a=flag()))
        self.client = FlagClient(self.service, refresh_seconds=10.0, max_backoff_seconds=35.0,
                                 clock=self.clock)

    def test_poll_runs_only_when_due(self):
        self.assertIsNone(self.client.version)
        self.assertIsNone(self.client.age_seconds())
        self.assertTrue(self.client.poll())
        self.clock.now = 9.999
        self.assertFalse(self.client.poll())
        self.assertEqual(self.service.calls, 1)
        self.clock.now = 10.0               # the exact due time counts as due
        self.assertFalse(self.client.poll())    # same version, so nothing changed
        self.assertEqual(self.service.calls, 2)
        self.assertEqual(self.client.age_seconds(), 0.0)

    def test_failures_wait_longer_up_to_the_cap(self):
        self.service.response = ConnectionError("down")
        due = 0.0
        for calls, wait in enumerate([10, 20, 35, 35], start=1):
            self.clock.now = due - 0.5
            self.client.poll()
            self.assertEqual(self.service.calls, calls - 1)
            self.clock.now = due
            self.assertFalse(self.client.poll())
            self.assertEqual((self.service.calls, self.client.consecutive_failures), (calls, calls))
            due += wait
        self.service.response = snap(2, a=flag(fallthrough=True))
        self.clock.now = due
        self.assertTrue(self.client.poll())
        self.assertEqual(self.client.consecutive_failures, 0)
        self.clock.now = due + 10
        self.client.poll()
        self.assertEqual(self.service.calls, 6)

    def test_a_very_long_outage(self):
        self.service.response = ConnectionError("down")
        for _ in range(1500):
            self.assertFalse(self.client.refresh())
        self.clock.now = 35.0
        self.service.response = snap(1, a=flag())
        self.assertTrue(self.client.poll())

    def test_older_data_never_replaces_newer(self):
        self.assertTrue(self.client.apply_snapshot(snap(5, a=flag(fallthrough=True))))
        self.clock.now = 4.0
        self.assertFalse(self.client.refresh())             # the service answers version 1
        self.assertFalse(self.client.apply_snapshot(snap(4, a=flag())))
        self.assertEqual(self.client.version, 5)
        self.assertTrue(self.client.is_enabled("a", "u"))
        self.assertEqual(self.client.age_seconds(), 4.0)    # old data confirms nothing
        self.assertFalse(self.client.apply_snapshot(snap(5, a=flag())))
        self.assertTrue(self.client.is_enabled("a", "u"))   # an equal version changes nothing
        self.assertEqual(self.client.age_seconds(), 0.0)

    def test_push_during_a_slow_fetch(self):
        client = None

        def slow_fetch():
            answer = snap(1, a=flag())
            client.apply_snapshot(snap(2, a=flag(fallthrough=True)))
            return answer

        client = FlagClient(slow_fetch)
        self.assertFalse(client.refresh())
        self.assertEqual(client.version, 2)
        self.assertTrue(client.is_enabled("a", "u"))

    def test_only_one_fetch_at_a_time(self):
        calls, inner = [], []

        def fetch():
            calls.append(1)
            inner.append(client.refresh())
            return snap(1)

        client = FlagClient(fetch)
        self.assertTrue(client.refresh())
        self.assertEqual((calls, inner), ([1], [False]))

    def test_bad_data_is_refused_as_a_whole(self):
        self.client.refresh()
        good = flag(fallthrough=True)
        bad_flags = [
            None, {}, {"enabled": True}, dict(good, enabled=1), dict(good, extra=1),
            dict(good, off_value=0), dict(good, fallthrough=None), dict(good, rules={}),
            flag([{}]), flag([{"value": True, "split": [[True, 10000]]}]),
            flag([{"value": "text"}]), flag([{"value": True, "start_at": 5}]),
            flag([{"value": True, "rollout_bps": -1}]), flag([{"value": True, "rollout_bps": 10001}]),
            flag([{"value": True, "rollout_bps": 50.0}]), flag([{"value": True, "rollout_bps": True}]),
            flag([{"split": []}]), flag([{"split": [[True, 9999]]}]),
            flag([{"split": [[True, 10001], [False, -1]]}]),
            flag([{"value": True, "conditions": [cond("x", "matches", "a")]}]),
            flag([{"value": True, "conditions": [cond("", "in", ["a"])]}]),
            flag([{"value": True, "conditions": [cond("x", "in", "US")]}]),
            flag([{"value": True, "conditions": [cond("x", "in", [None])]}]),
            flag([{"value": True, "conditions": [cond("x", "gte", "5")]}]),
            flag([{"value": True, "conditions": [cond("x", "lt", float("nan"))]}]),
        ]
        store = FlagStore()
        for bad in bad_flags:
            with self.subTest(bad=bad):
                self.assertFalse(self.client.apply_snapshot(snap(9, a=good, b=bad)))
                self.assertEqual(self.client.version, 1)
                with self.assertRaises(ValueError):
                    store.put_flag("b", bad)
        for bad in [None, [], {"flags": {}}, {"version": -1, "flags": {}}, {"version": "2", "flags": {}},
                    {"version": True, "flags": {}}, {"version": 2, "flags": []},
                    {"version": 2, "flags": {"": good}}]:
            with self.subTest(bad=bad):
                self.service.response = bad
                self.assertFalse(self.client.refresh())
                self.assertEqual(self.client.version, 1)
                with self.assertRaises(ValueError):
                    FlagClient(no_fetch, bootstrap=bad or {})
        self.assertEqual(self.client.consecutive_failures, 8)
        self.assertEqual(store.snapshot(), {"version": 0, "flags": {}})

    def test_bad_settings(self):
        for settings in [{"refresh_seconds": 0}, {"refresh_seconds": -1},
                         {"refresh_seconds": 10, "max_backoff_seconds": 9}]:
            with self.assertRaises(ValueError):
                FlagClient(no_fetch, **settings)

    def test_bootstrap_serves_but_has_no_age(self):
        client = FlagClient(no_fetch, bootstrap=snap(0, a=flag(fallthrough=True)))
        self.assertTrue(client.is_enabled("a", "u"))
        self.assertFalse(client.refresh())
        self.assertTrue(client.is_enabled("a", "u"))
        self.assertIsNone(client.age_seconds())

    def test_later_edits_to_the_input_do_not_leak_in(self):
        raw = snap(1, a=flag([{"conditions": [cond("x", "in", ["p"])], "value": True}]))
        client = FlagClient(no_fetch, bootstrap=raw)
        raw["flags"]["a"]["rules"][0]["conditions"][0]["operand"].append("q")
        raw["flags"]["b"] = flag(fallthrough=True)
        self.assertFalse(client.is_enabled("a", "u", {"x": "q"}))
        self.assertEqual(client.evaluate("b", "u", False).reason, "NOT_FOUND")

    def test_view_stays_on_one_version(self):
        client = client_with(1, a=flag())
        view = client.view()
        self.assertTrue(client.apply_snapshot(snap(2, a=flag(fallthrough=True))))
        self.assertFalse(view.is_enabled("a", "u"))
        self.assertEqual(view.evaluate("a", "u", False).version, 1)
        self.assertEqual(view.get_value("a", "u", None), False)
        self.assertTrue(client.is_enabled("a", "u"))


class StoreTests(unittest.TestCase):
    def test_manage_and_push(self):
        store = FlagStore()
        client = FlagClient(store.snapshot)
        stop = store.subscribe(client.apply_snapshot)
        self.assertEqual(store.put_flag("a", flag(fallthrough=True)), 1)
        self.assertTrue(client.is_enabled("a", "u"))
        self.assertEqual(store.put_flag("a", flag(enabled=False)), 2)
        self.assertFalse(client.is_enabled("a", "u"))
        self.assertEqual(store.delete_flag("a"), 3)
        self.assertEqual(client.evaluate("a", "u", True), Evaluation("a", True, "NOT_FOUND", 3))
        with self.assertRaises(KeyError):
            store.delete_flag("a")
        self.assertEqual(store.snapshot()["version"], 3)
        stop()
        stop()
        store.put_flag("a", flag(fallthrough=True))
        self.assertEqual(client.version, 3)
        self.assertTrue(client.refresh())   # polling repairs a missed push
        self.assertEqual(client.version, 4)

    def test_one_broken_subscriber_does_not_stop_the_rest(self):
        store, got = FlagStore(), []

        def broken(_):
            raise RuntimeError("no")

        store.subscribe(broken)
        store.subscribe(lambda s: got.append(s["version"]))
        store.put_flag("a", flag())
        self.assertEqual(got, [1])

    def test_copies_are_separate(self):
        store, definition = FlagStore(), flag()
        store.put_flag("a", definition)
        definition["enabled"] = "broken"
        store.snapshot()["flags"].clear()
        self.assertEqual(store.snapshot(), snap(1, a=flag()))
        with self.assertRaises(ValueError):
            store.put_flag("", flag())


class ThreadTests(unittest.TestCase):
    def test_background_refresh(self):
        store = FlagStore()
        store.put_flag("a", flag())
        client = FlagClient(store.snapshot, refresh_seconds=0.01)
        client.start()
        client.start()
        try:
            store.put_flag("a", flag(fallthrough=True))
            deadline = time.monotonic() + 3
            while not client.is_enabled("a", "u") and time.monotonic() < deadline:
                time.sleep(0.005)
            self.assertTrue(client.is_enabled("a", "u"))
        finally:
            client.close()
            client.close()
        store.put_flag("a", flag())
        time.sleep(0.05)
        self.assertTrue(client.is_enabled("a", "u"))    # closed, so no more refreshes

    def test_readers_see_whole_versions(self):
        client = client_with(0, x=flag(off=0, fallthrough=0), y=flag(off=0, fallthrough=0))
        done, problems = threading.Event(), []

        def read():
            last = 0
            while not done.is_set():
                view = client.view()
                x, y = view.get_value("x", "u", -1), view.get_value("y", "u", -1)
                if x != y or x < last:
                    problems.append((last, x, y))
                last = x

        def write(numbers):
            for n in numbers:
                client.apply_snapshot(snap(n, x=flag(off=0, fallthrough=n), y=flag(off=0, fallthrough=n)))

        readers = [threading.Thread(target=read) for _ in range(3)]
        writers = [threading.Thread(target=write, args=(range(s, 1501, 2),)) for s in (1, 2)]
        for t in readers + writers:
            t.start()
        for t in writers:
            t.join()
        done.set()
        for t in readers:
            t.join()
        self.assertEqual(problems, [])
        self.assertEqual(client.version, 1500)


def smallest_rollout(key, unit):
    """Find, through the public API alone, the smallest rollout that includes the unit."""
    low, high = 1, FULL_ROLLOUT
    while low < high:
        middle = (low + high) // 2
        if rollout_client(middle, key).is_enabled(key, unit):
            high = middle
        else:
            low = middle + 1
    return low


def brute_force(definition, unit, attributes, threshold):
    """Apply the written rules directly to the raw definition."""
    if not definition["enabled"]:
        return definition["off_value"], "OFF", None
    for index, rule in enumerate(definition["rules"]):
        ok = True
        for c in rule.get("conditions", []):
            have = unit if c["attribute"] == "unit_id" else attributes.get(c["attribute"])
            if have is None:
                ok = False
            elif c["op"] == "in":
                ok = ok and any(have == v and type(have) is type(v) for v in c["operand"])
            elif c["op"] == "not_in":
                ok = ok and not any(have == v and type(have) is type(v) for v in c["operand"])
            elif type(have) is not int:
                ok = False
            elif c["op"] == "gte":
                ok = ok and have >= c["operand"]
            else:
                ok = ok and have < c["operand"]
        if ok and rule.get("rollout_bps", 10000) >= threshold:
            return rule["value"], "RULE", index
    return definition["fallthrough"], "FALLTHROUGH", None


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(44)
        keys, units = ["k0", "k1", "k2"], [f"u{i}" for i in range(6)]
        threshold = {(k, u): smallest_rollout(k, u) for k in keys for u in units}
        pool = ["US", "FR", 0, 1, 2, 3, True, False]

        def random_condition():
            op = rng.choice(["in", "not_in", "gte", "lt"])
            if op in ("gte", "lt"):
                return cond(rng.choice("pq"), op, rng.randint(0, 3))
            if rng.random() < 0.2:
                return cond("unit_id", op, rng.sample(units, 2))
            return cond(rng.choice("pq"), op, rng.sample(pool, rng.randint(0, 4)))

        for round_number in range(500):
            flags = {}
            for key in keys:
                rules = []
                for number in range(rng.randint(0, 4)):
                    rule = {"value": f"r{number}"}
                    if rng.random() < 0.7:
                        rule["conditions"] = [random_condition() for _ in range(rng.randint(0, 2))]
                    if rng.random() < 0.7:
                        # Aim at the exact edge of some unit half of the time.
                        edge = threshold[key, rng.choice(units)] - rng.randint(0, 1)
                        rule["rollout_bps"] = rng.choice([edge, rng.randint(0, 10000)])
                    rules.append(rule)
                flags[key] = flag(rules, rng.random() < 0.9, "off", "fall")
            client = client_with(round_number, **flags)
            for key in keys:
                for unit in units:
                    attributes = {a: rng.choice(pool) for a in "pq" if rng.random() < 0.8}
                    value, reason, index = brute_force(flags[key], unit, attributes, threshold[key, unit])
                    self.assertEqual(client.evaluate(key, unit, "d", attributes),
                                     Evaluation(key, value, reason, round_number, index))



class AdversarialTests(unittest.TestCase):
    def test_a_whole_weight_needs_no_unit_id(self):
        for split in ([["red", 10000]], [["red", 10000], ["never", 0]], [["never", 0], ["red", 10000]]):
            client = client_with(color=flag([{"split": split}], off="none", fallthrough="none"))
            for unit in (None, "", 17, "user_1"):
                with self.subTest(split=split, unit=unit):
                    self.assertEqual(client.get_value("color", unit, "d"), "red")

    def test_a_split_without_an_id_goes_on_to_the_next_rule(self):
        client = client_with(color=flag([{"split": [["red", 5000], ["blue", 5000]]}, {"value": "plain"}],
                                        off="none", fallthrough="none"))
        self.assertEqual(client.evaluate("color", None, "d"), Evaluation("color", "plain", "RULE", 1, 1))

    def test_every_missing_attribute_fails_an_empty_not_in(self):
        client = client_with(f=flag([{"conditions": [cond("x", "not_in", [])], "value": True}]))
        self.assertTrue(client.is_enabled("f", "u", {"x": 0}))
        self.assertTrue(client.is_enabled("f", "u", {"x": ""}))
        for attributes in (None, {}, {"x": None}, {"x": float("inf")}, {"x": ["a"]}):
            self.assertFalse(client.is_enabled("f", "u", attributes))

    def test_large_whole_numbers_stay_exact(self):
        big = 2 ** 53
        client = client_with(f=flag([{"conditions": [cond("n", "gte", big + 1)], "value": True}]))
        self.assertFalse(client.is_enabled("f", "u", {"n": big}))
        self.assertFalse(client.is_enabled("f", "u", {"n": float(big)}))
        self.assertTrue(client.is_enabled("f", "u", {"n": big + 1}))

    def test_a_push_does_not_move_the_poll_time(self):
        clock, service = FakeClock(), FakeService(snap(1, a=flag()))
        client = FlagClient(service, refresh_seconds=10, clock=clock)
        client.poll()
        clock.now = 9.0
        self.assertTrue(client.apply_snapshot(snap(2, a=flag())))
        clock.now = 10.0
        self.assertFalse(client.poll())
        self.assertEqual((service.calls, client.version, client.age_seconds()), (2, 2, 1.0))


if __name__ == "__main__":
    unittest.main()
