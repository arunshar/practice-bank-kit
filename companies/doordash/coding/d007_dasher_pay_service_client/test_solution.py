"""Tests for d007. They import only public names from the module solution."""

import json
import random
import unittest
from decimal import Decimal

from solution import (
    DasherPayClient,
    MockDasherService,
    PayoutEndpoint,
    UnknownDasherError,
    UpstreamError,
    elapsed_minutes,
    elapsed_time_pay,
    per_order_pay,
    round_to_cents,
)

RATE = Decimal("0.30")
OVERLAP = [(0, 30), (20, 50)]
MIXED = [(540, 600), (550, 560), (600, 600), (630, 645)]


def to_activities(orders):
    """Turn (start, end) pairs into start and end records with unique ids."""
    records = []
    for index, (start, end) in enumerate(orders):
        records.append((start, f"o{index}", "started"))
        records.append((end, f"o{index}", "ended"))
    return records


def brute_elapsed(orders):
    """Collect every covered minute one at a time."""
    return len({minute for start, end in orders for minute in range(start, end)})


def brute_per_order(orders):
    """Count the open orders separately in every minute."""
    last = max((end for _, end in orders), default=0)
    return sum(
        sum(1 for start, end in orders if start <= minute < end)
        for minute in range(last)
    )


class FakeOrders:
    """Records its calls, and returns or raises what it was given."""

    def __init__(self, result):
        self.result = result
        self.calls = []

    def _answer(self, dasher_id):
        self.calls.append(dasher_id)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    fetchOrders = _answer
    fetchActivities = _answer


class ElapsedTimeTests(unittest.TestCase):
    def test_source_example_overlap_adds_ten_minutes_not_twenty(self):
        self.assertEqual(elapsed_minutes(OVERLAP), 50)
        self.assertEqual(elapsed_time_pay(OVERLAP, RATE), Decimal("15.00"))

    def test_mixed_example(self):
        self.assertEqual(elapsed_minutes(MIXED), 75)
        self.assertEqual(elapsed_time_pay(MIXED, RATE), Decimal("22.50"))

    def test_empty(self):
        self.assertEqual(elapsed_minutes([]), 0)
        self.assertEqual(elapsed_time_pay([], RATE), 0)

    def test_shapes(self):
        cases = {
            "touching": ([(0, 10), (10, 20)], 20),
            "one minute gap": ([(0, 10), (11, 20)], 19),
            "zero length alone": ([(5, 5)], 0),
            "zero length inside": ([(0, 10), (5, 5)], 10),
            "duplicate": ([(3, 9), (3, 9)], 6),
            "nested, then past the inner end": ([(0, 100), (10, 20), (30, 110)], 110),
            "same start": ([(0, 5), (0, 9)], 9),
            "same end": ([(0, 9), (4, 9)], 9),
            "late first start": ([(700, 701)], 1),
            "unsorted": ([(20, 50), (60, 61), (0, 30)], 51),
        }
        for name, (orders, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(elapsed_minutes(orders), expected)

    def test_input_is_not_changed(self):
        orders = [(20, 50), (0, 30)]
        elapsed_minutes(orders)
        self.assertEqual(orders, [(20, 50), (0, 30)])

    def test_bad_orders(self):
        for order in [(10, 9), (-1, 5), (-5, -1), (0.0, 5), (0, "5"),
                      (True, 5), (1,), (1, 2, 3), None, "12"]:
            with self.subTest(order=order):
                with self.assertRaises(ValueError):
                    elapsed_minutes([(0, 1), order])

    def test_rates(self):
        self.assertEqual(elapsed_time_pay([(0, 7)], 2), 14)
        self.assertEqual(elapsed_time_pay([(0, 7)], 0), 0)
        for rate in [0.3, "0.3", None, True, -1, Decimal("-0.01"),
                     Decimal("NaN"), Decimal("Infinity")]:
            with self.subTest(rate=rate):
                with self.assertRaises(ValueError):
                    elapsed_time_pay([(0, 7)], rate)
                with self.assertRaises(ValueError):
                    per_order_pay([], rate)

    def test_calculation_is_exact(self):
        self.assertEqual(elapsed_time_pay([(0, 1)], Decimal("0.125")), Decimal("0.125"))


    def test_long_and_huge_rates_stay_exact(self):
        long_rate = Decimal("0." + "1" * 40)
        self.assertEqual(str(elapsed_time_pay([(0, 3)], long_rate)), "0." + "3" * 40)
        activities = to_activities([(0, 3)])
        self.assertEqual(str(per_order_pay(activities, long_rate)), "0." + "3" * 40)
        client = DasherPayClient(MockDasherService({"d1": [(0, 10)]}), 10 ** 30)
        self.assertEqual(str(client.getPay("d1")), "1" + "0" * 31 + ".00")

    def test_minus_zero_rate_does_not_show_a_minus_sign(self):
        client = DasherPayClient(MockDasherService({"d1": [(0, 10)]}), Decimal("-0"))
        self.assertEqual(str(client.getPay("d1")), "0.00")

    def test_missing_list_is_bad_data(self):
        with self.assertRaises(ValueError):
            elapsed_minutes(None)
        with self.assertRaises(ValueError):
            per_order_pay(None, RATE)


class RoundingTests(unittest.TestCase):
    def test_carry_into_a_new_digit(self):
        self.assertEqual(str(round_to_cents(Decimal("9.995"))), "10.00")
        self.assertEqual(str(round_to_cents(Decimal("0.004"))), "0.00")

    def test_half_cent_rounds_up(self):
        for amount, expected in [("0.125", "0.13"), ("0.135", "0.14"),
                                 ("0.1249", "0.12"), ("0", "0.00")]:
            with self.subTest(amount):
                self.assertEqual(str(round_to_cents(Decimal(amount))), expected)


class ClientTests(unittest.TestCase):
    def test_pay_through_the_mock_service(self):
        service = MockDasherService({"d1": OVERLAP, "d2": MIXED, "d3": []})
        client = DasherPayClient(service, RATE)
        self.assertEqual(client.getPay("d1"), Decimal("15.00"))
        self.assertEqual(client.getPay("d2"), Decimal("22.50"))
        self.assertEqual(str(client.getPay("d3")), "0.00")

    def test_total_is_rounded_once(self):
        # Three minutes at 0.125 make 0.375. Rounding each order gives 0.39.
        service = MockDasherService({"d1": [(0, 1), (5, 6), (9, 10)]})
        client = DasherPayClient(service, Decimal("0.125"))
        self.assertEqual(str(client.getPay("d1")), "0.38")

    def test_one_fetch_per_call_and_fresh_data(self):
        service = FakeOrders([(0, 10)])
        client = DasherPayClient(service, 1)
        self.assertEqual(service.calls, [])
        self.assertEqual(client.getPay("d1"), 10)
        service.result = [(0, 20)]
        self.assertEqual(client.getPay("d1"), 20)
        self.assertEqual(service.calls, ["d1", "d1"])

    def test_service_errors_reach_the_caller(self):
        for error in [UnknownDasherError("x"), UpstreamError("down"), TimeoutError()]:
            with self.subTest(error=error):
                service = FakeOrders(error)
                with self.assertRaises(type(error)):
                    DasherPayClient(service, RATE).getPay("d1")
                self.assertEqual(len(service.calls), 1)

    def test_bad_ids_never_reach_the_service(self):
        service = FakeOrders([])
        client = DasherPayClient(service, RATE)
        for dasher_id in ["", "  ", None, 7]:
            with self.subTest(dasher_id=dasher_id):
                with self.assertRaises(ValueError):
                    client.getPay(dasher_id)
        self.assertEqual(service.calls, [])

    def test_bad_data_and_bad_rate(self):
        with self.assertRaises(ValueError):
            DasherPayClient(FakeOrders([(9, 3)]), RATE).getPay("d1")
        with self.assertRaises(ValueError):
            DasherPayClient(FakeOrders([]), 0.3)

    def test_mock_service_protects_its_data(self):
        source = {"d1": [(0, 10)]}
        service = MockDasherService(source)
        source["d1"].append((20, 30))
        service.fetchOrders("d1").append((40, 50))
        self.assertEqual(service.fetchOrders("d1"), [(0, 10)])
        with self.assertRaises(UnknownDasherError):
            service.fetchOrders("nobody")


class PerOrderPayTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(per_order_pay(to_activities(OVERLAP), RATE), Decimal("18.00"))
        self.assertEqual(per_order_pay(to_activities(MIXED), RATE), Decimal("25.50"))
        self.assertEqual(per_order_pay([], RATE), 0)

    def test_default_rate_is_thirty_cents(self):
        self.assertEqual(per_order_pay(to_activities([(0, 10)])), Decimal("3.0"))

    def test_shared_starts_and_ends(self):
        self.assertEqual(per_order_pay(to_activities([(5, 15)] * 3), 1), 30)
        self.assertEqual(per_order_pay(to_activities([(0, 10), (10, 20)]), 1), 20)

    def test_any_input_order_gives_the_same_pay(self):
        records = to_activities([(0, 0), (0, 10), (10, 10), (10, 25)])
        self.assertEqual(per_order_pay(records[::-1], 1), 25)

    def test_day_limits(self):
        self.assertEqual(per_order_pay(to_activities([(0, 1440)]), 1), 1440)
        with self.assertRaises(ValueError):
            per_order_pay(to_activities([(0, 1441)]), 1)

    def test_bad_activities(self):
        start, end = (1, "A", "started"), (5, "A", "ended")
        cases = {
            "no end": [start],
            "no start": [end],
            "started twice": [start, (2, "A", "started"), end],
            "ended twice": [start, end, (6, "A", "ended")],
            "reused id": [start, end, (6, "A", "started"), (7, "A", "ended")],
            "end before start": [(5, "A", "started"), (1, "A", "ended")],
            "wrong order ends": [start, (5, "B", "ended")],
            "unknown kind": [(1, "A", "paused")],
            "negative minute": [(-1, "A", "started"), end],
            "bool minute": [(True, "A", "started"), end],
            "float minute": [(1.0, "A", "started"), end],
            "empty id": [(1, "", "started"), (5, "", "ended")],
            "id is not text": [(1, 3, "started"), (5, 3, "ended")],
            "two fields": [(1, "A")],
            "not a record": [None],
        }
        for name, records in cases.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    per_order_pay(records, RATE)


class EndpointTests(unittest.TestCase):
    BODY = json.dumps({"dasherId": "d1"})

    def assert_error(self, result, status):
        self.assertEqual(result[0], status)
        self.assertEqual(list(result[1]), ["error"])

    def test_success(self):
        upstream = FakeOrders(to_activities(OVERLAP))
        result = PayoutEndpoint(upstream).handle("POST", "/payout", self.BODY)
        self.assertEqual(result, (200, {"dasherId": "d1", "amount": "18.00"}))
        self.assertEqual(upstream.calls, ["d1"])
        json.dumps(result[1])  # the response must be valid JSON data

    def test_no_activity_pays_zero(self):
        result = PayoutEndpoint(FakeOrders([])).handle("POST", "/payout", self.BODY)
        self.assertEqual(result, (200, {"dasherId": "d1", "amount": "0.00"}))

    def test_custom_rate_and_rounding(self):
        endpoint = PayoutEndpoint(FakeOrders(to_activities([(0, 1)])), Decimal("0.125"))
        self.assertEqual(endpoint.handle("POST", "/payout", self.BODY)[1]["amount"], "0.13")
        with self.assertRaises(ValueError):
            PayoutEndpoint(FakeOrders([]), -1)

    def test_bad_requests_never_reach_the_upstream(self):
        upstream = FakeOrders([])
        endpoint = PayoutEndpoint(upstream)
        self.assert_error(endpoint.handle("POST", "/other", self.BODY), 404)
        self.assert_error(endpoint.handle("GET", "/other", self.BODY), 404)
        self.assert_error(endpoint.handle("GET", "/payout", self.BODY), 405)
        for body in ["", "{", "[]", "null", '"d1"', "{}", '{"dasherId": ""}',
                     '{"dasherId": "  "}', '{"dasherId": 5}', '{"dasherId": null}']:
            with self.subTest(body=body):
                self.assert_error(endpoint.handle("POST", "/payout", body), 400)
        self.assertEqual(upstream.calls, [])

    def test_upstream_problems(self):
        cases = [
            (UnknownDasherError("d1"), 404),
            (UpstreamError("down"), 502),
            ([(1, "A", "started")], 502),
            (None, 502),
        ]
        for result, status in cases:
            with self.subTest(status=status, result=result):
                endpoint = PayoutEndpoint(FakeOrders(result))
                self.assert_error(endpoint.handle("POST", "/payout", self.BODY), status)


class RandomAndScaleTests(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(1500):
            orders = []
            for _ in range(rng.randrange(8)):
                start = rng.randrange(25)
                orders.append((start, start + rng.randrange(12)))
            records = to_activities(orders)
            rng.shuffle(records)
            with self.subTest(orders=orders):
                self.assertEqual(elapsed_minutes(orders), brute_elapsed(orders))
                self.assertEqual(elapsed_time_pay(orders, RATE), brute_elapsed(orders) * RATE)
                self.assertEqual(per_order_pay(records, RATE), brute_per_order(orders) * RATE)
                # Paying each covered minute once can never pay more.
                self.assertLessEqual(elapsed_time_pay(orders, 1), per_order_pay(records, 1))

    def test_many_orders(self):
        chain = [(i, i + 2) for i in range(100_000)]
        self.assertEqual(elapsed_minutes(chain[::-1]), 100_001)
        same_day = [(i % 1000, i % 1000 + 100) for i in range(50_000)]
        self.assertEqual(per_order_pay(to_activities(same_day), 1), 5_000_000)


if __name__ == "__main__":
    unittest.main()
