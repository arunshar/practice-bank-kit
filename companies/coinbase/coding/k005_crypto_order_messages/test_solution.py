"""Tests for k005. Run: practicebank test k005 --target solution"""
import random
import unittest
from decimal import Decimal
from fractions import Fraction

from solution import (
    APPLIED, CANCELED, CANCEL_REFUSED, COMPLETED, DUPLICATE, IN_PROGRESS,
    KEY_CONFLICT, MALFORMED, MISMATCH, NEW, NOT_FOUND, ORDER_CANCELED,
    ORDER_EXISTS, OVERFILL, UNKNOWN_ORDER, KeyedOrderConsumer, OrderConsumer,
    parse_keyed_message, parse_message,
)

BASE = [
    "1234, BUY, BTC, 10, NEW",
    "1234, BUY, BTC, 5, FILLED",
    "1234, BUY, BTC, 3, FILLED",
    "1234, BUY, BTC, 2, FILLED",
    "5678, SELL, BTC, 20, NEW",
    "5678, SELL, BTC, 10, FILLED",
    "5678, SELL, BTC, 10, FILLED",
    "0000, BUY, BTC, 10, NEW",
    "1111, BUY, BTC, 10, NEW",
    "1111, BUY, BTC, 5, FILLED",
]
CANCEL = [
    "1234, BUY, BTC, 10, NEW",
    "1234, BUY, BTC, 5, FILLED",
    "1234, BUY, BTC, 3, FILLED",
    "1234, BUY, BTC, 10, CANCEL",
    "5678, SELL, BTC, 20, NEW",
    "5678, SELL, BTC, 20, CANCEL",
]


def fed(lines, cls=OrderConsumer):
    consumer = cls()
    outcomes = consumer.consume_messages(lines)
    return consumer, outcomes


class SourceExamples(unittest.TestCase):
    def test_base_example(self):
        consumer, outcomes = fed(BASE)
        self.assertEqual(outcomes, [APPLIED] * 10)
        got = [consumer.get_order_status(i) for i in ("1234", "5678", "0000", "1111")]
        self.assertEqual(got, ["COMPLETED", "COMPLETED", "NEW", "IN_PROGRESS"])

    def test_cancel_example(self):
        consumer, outcomes = fed(CANCEL)
        self.assertEqual(outcomes, [APPLIED] * 3 + [CANCEL_REFUSED] + [APPLIED] * 2)
        self.assertEqual(consumer.get_order_status("1234"), IN_PROGRESS)
        self.assertEqual(consumer.get_order_status("5678"), CANCELED)

    def test_spaces_do_not_matter(self):
        consumer, outcomes = fed([line.replace(" ", "") for line in BASE])
        self.assertEqual(outcomes, [APPLIED] * 10)
        self.assertEqual(consumer.get_order_status("1111"), IN_PROGRESS)


class Parsing(unittest.TestCase):
    def test_fields(self):
        self.assertEqual(parse_message(" 0000 ,SELL, ETH,0.25 , FILLED\n"),
                         ("0000", "SELL", "ETH", Decimal("0.25"), "FILLED"))
        self.assertEqual(parse_keyed_message("1, BUY, BTC, 5, NEW, k9"),
                         ("k9", ("1", "BUY", "BTC", Decimal(5), "NEW")))

    def test_malformed_lines_raise(self):
        bad = [
            "", "1, BUY, BTC, 10", "1, BUY, BTC, 10, NEW, extra", ", BUY, BTC, 10, NEW",
            "1, BUY, , 10, NEW", "1, HOLD, BTC, 10, NEW", "1, buy, BTC, 10, NEW",
            "1, BUY, BTC, 10, TRUE", "1, BUY, BTC, 10, new", "1, BUY, BTC, 0, NEW",
            "1, BUY, BTC, 0.00, NEW", "1, BUY, BTC, -5, NEW", "1, BUY, BTC, +5, NEW",
            "1, BUY, BTC, ten, NEW", "1, BUY, BTC, NaN, NEW", "1, BUY, BTC, 1e3, NEW",
            "1, BUY, BTC, 1_0, NEW", "1, BUY, BTC, .5, NEW", "1, BUY, BTC, 5., NEW",
            "1, BUY, BTC, \u0665, NEW", "1, BUY, BTC, \u00b2, NEW",
            "1, BUY, BTC, " + "9" * 19 + ", NEW", "1, BUY, BTC, 0." + "1" * 19 + ", NEW",
            None, 7,
        ]
        for line in bad:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    parse_message(line)
                consumer, outcomes = fed([line, "1, BUY, BTC, 1, NEW"])
                self.assertEqual(outcomes, [MALFORMED, APPLIED])
                self.assertEqual(consumer.get_order_status("1"), NEW)

    def test_keyed_line_needs_a_key(self):
        for line in ("1, BUY, BTC, 5, NEW", "1, BUY, BTC, 5, NEW, ", "1, BUY, BTC, 5, NEW, a, b"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse_keyed_message(line)


class Rules(unittest.TestCase):
    def test_empty_and_unknown(self):
        consumer, outcomes = fed([])
        self.assertEqual(outcomes, [])
        self.assertEqual(consumer.get_order_status("1"), NOT_FOUND)
        self.assertIsNone(consumer.get_order("1"))

    def test_ids_are_strings(self):
        consumer, _ = fed(["0000, BUY, BTC, 1, NEW"])
        self.assertEqual(consumer.get_order_status("0"), NOT_FOUND)
        for bad in (0, 1234, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                consumer.get_order_status(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                consumer.get_order(bad)

    def test_one_string_is_refused(self):
        with self.assertRaises(ValueError):
            OrderConsumer().consume_messages("1, BUY, BTC, 1, NEW")

    def test_details(self):
        consumer, _ = fed(BASE)
        self.assertEqual(consumer.get_order("1111"),
                         ("1111", "BUY", "BTC", Decimal(10), Decimal(5), IN_PROGRESS))
        self.assertIsNone(consumer.get_order("9"))

    def test_details_are_a_snapshot(self):
        consumer, _ = fed(["1, BUY, BTC, 2, NEW"])
        before = consumer.get_order("1")
        consumer.consume("1, BUY, BTC, 2, FILLED")
        self.assertEqual((before.filled, before.status), (0, NEW))

    def test_single_full_fill(self):
        consumer, _ = fed(["1, BUY, BTC, 2, NEW", "1, BUY, BTC, 2, FILLED"])
        self.assertEqual(consumer.get_order_status("1"), COMPLETED)

    def test_unknown_order(self):
        consumer, outcomes = fed(["1, BUY, BTC, 1, FILLED", "2, BUY, BTC, 1, CANCEL"])
        self.assertEqual(outcomes, [UNKNOWN_ORDER] * 2)
        self.assertEqual(consumer.get_order_status("1"), NOT_FOUND)
        self.assertEqual(consumer.get_order_status("2"), NOT_FOUND)

    def test_overfill_changes_nothing(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW", "1, BUY, BTC, 8, FILLED", "1, BUY, BTC, 3, FILLED"])
        self.assertEqual(outcomes[-1], OVERFILL)
        self.assertEqual(consumer.get_order("1").filled, 8)
        self.assertEqual(consumer.consume("1, BUY, BTC, 2, FILLED"), APPLIED)
        self.assertEqual(consumer.get_order_status("1"), COMPLETED)
        self.assertEqual(consumer.consume("1, BUY, BTC, 1, FILLED"), OVERFILL)

    def test_second_new_changes_nothing(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW", "1, BUY, BTC, 4, FILLED", "1, BUY, BTC, 99, NEW"])
        self.assertEqual(outcomes[-1], ORDER_EXISTS)
        self.assertEqual(consumer.get_order("1")[3:5], (10, 4))

    def test_mismatch(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW", "1, SELL, BTC, 5, FILLED", "1, BUY, ETH, 5, FILLED",
            "1, SELL, BTC, 10, CANCEL", "1, BUY, BTC, 9, CANCEL"])
        self.assertEqual(outcomes[1:], [MISMATCH] * 4)
        self.assertEqual(consumer.get_order_status("1"), NEW)

    def test_cancel_is_final(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW", "1, BUY, BTC, 10, CANCEL", "1, BUY, BTC, 10, CANCEL",
            "1, BUY, BTC, 5, FILLED", "1, BUY, BTC, 10, NEW"])
        self.assertEqual(outcomes[1:], [APPLIED, ORDER_CANCELED, ORDER_CANCELED, ORDER_EXISTS])
        self.assertEqual(consumer.get_order("1")[4:], (0, CANCELED))

    def test_mismatch_comes_before_the_state_of_the_order(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW", "1, BUY, BTC, 10, CANCEL", "1, BUY, BTC, 9, CANCEL",
            "1, SELL, BTC, 5, FILLED", "2, BUY, BTC, 4, NEW", "2, BUY, BTC, 4, FILLED",
            "2, BUY, BTC, 3, CANCEL", "2, BUY, ETH, 9, FILLED"])
        self.assertEqual(outcomes[2:4] + outcomes[6:], [MISMATCH] * 4)
        self.assertEqual(consumer.get_order_status("1"), CANCELED)
        self.assertEqual(consumer.get_order_status("2"), COMPLETED)

    def test_smallest_missing_amount_keeps_the_order_open(self):
        nines = "0." + "9" * 18
        consumer, _ = fed(["1, BUY, BTC, 1, NEW", f"1, BUY, BTC, {nines}, FILLED"])
        self.assertEqual(consumer.get_order_status("1"), IN_PROGRESS)
        self.assertEqual(consumer.consume("1, BUY, BTC, 1, CANCEL"), CANCEL_REFUSED)
        self.assertEqual(consumer.consume(f"1, BUY, BTC, 0.{'0' * 17}2, FILLED"), OVERFILL)
        self.assertEqual(consumer.consume(f"1, BUY, BTC, 0.{'0' * 17}1, FILLED"), APPLIED)
        self.assertEqual(consumer.get_order_status("1"), COMPLETED)

    def test_cancel_of_completed_order(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 1, NEW", "1, BUY, BTC, 1, FILLED", "1, BUY, BTC, 1, CANCEL"])
        self.assertEqual(outcomes[-1], CANCEL_REFUSED)
        self.assertEqual(consumer.get_order_status("1"), COMPLETED)

    def test_fractions_are_exact(self):
        consumer, _ = fed([
            "1, BUY, BTC, 0.3, NEW", "1, BUY, BTC, 0.1, FILLED", "1, BUY, BTC, 0.2, FILLED"])
        self.assertEqual(consumer.get_order_status("1"), COMPLETED)

    def test_long_quantities_are_exact(self):
        tiny = "0." + "0" * 17 + "1"
        consumer, outcomes = fed([
            f"1, BUY, ETH, 100000000000000000.{'0' * 17}1, NEW",
            "1, BUY, ETH, 100000000000000000, FILLED"])
        self.assertEqual(consumer.get_order_status("1"), IN_PROGRESS)
        self.assertEqual(consumer.consume(f"1, BUY, ETH, {tiny}, FILLED"), APPLIED)
        self.assertEqual(consumer.get_order_status("1"), COMPLETED)
        self.assertEqual(consumer.consume(f"1, BUY, ETH, {tiny}, FILLED"), OVERFILL)


class IdempotencyKey(unittest.TestCase):
    def test_redelivery(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW, a", "1, BUY, BTC, 5, FILLED, b",
            "1, BUY, BTC, 5.0, FILLED, b", "1, BUY, BTC, 10, NEW, a"], KeyedOrderConsumer)
        self.assertEqual(outcomes, [APPLIED, APPLIED, DUPLICATE, DUPLICATE])
        self.assertEqual(consumer.get_order_status("1"), IN_PROGRESS)
        self.assertEqual(consumer.consume("1, BUY, BTC, 5, FILLED, c"), APPLIED)
        self.assertEqual(consumer.get_order_status("1"), COMPLETED)

    def test_conflict(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW, a", "1, BUY, BTC, 5, FILLED, b",
            "1, BUY, BTC, 4, FILLED, b", "2, BUY, BTC, 4, NEW, a"], KeyedOrderConsumer)
        self.assertEqual(outcomes[2:], [KEY_CONFLICT, KEY_CONFLICT])
        self.assertEqual(consumer.get_order("1").filled, 5)
        self.assertEqual(consumer.get_order_status("2"), NOT_FOUND)

    def test_refused_line_can_be_retried(self):
        _, outcomes = fed([
            "1, BUY, BTC, 5, FILLED, b", "1, BUY, BTC, 10, NEW, a",
            "1, BUY, BTC, 5, FILLED, b", "1, BUY, BTC, 5, FILLED, b"], KeyedOrderConsumer)
        self.assertEqual(outcomes, [UNKNOWN_ORDER, APPLIED, APPLIED, DUPLICATE])

    def test_missing_key_is_malformed(self):
        _, outcomes = fed(["1, BUY, BTC, 5, NEW"], KeyedOrderConsumer)
        self.assertEqual(outcomes, [MALFORMED])


class Listing(unittest.TestCase):
    def setUp(self):
        self.consumer, _ = fed([f"id{n}, BUY, BTC, 1, NEW" for n in range(1, 6)])

    def ids(self, limit, cursor=None):
        page, following = self.consumer.list_orders(limit, cursor)
        return [order.order_id for order in page], following

    def test_walk(self):
        self.assertEqual(self.ids(2), (["id5", "id4"], 4))
        self.assertEqual(self.ids(2, 4), (["id3", "id2"], 2))
        self.assertEqual(self.ids(2, 2), (["id1"], None))

    def test_exact_last_page(self):
        self.assertEqual(self.ids(5), (["id5", "id4", "id3", "id2", "id1"], None))
        self.assertEqual(self.ids(3, 4), (["id3", "id2", "id1"], None))
        self.assertEqual(self.ids(4), (["id5", "id4", "id3", "id2"], 2))

    def test_ends(self):
        self.assertEqual(self.ids(2, 1), ([], None))
        self.assertEqual(self.ids(1, 99), (["id5"], 5))
        self.assertEqual(OrderConsumer().list_orders(3), ([], None))

    def test_arrivals_between_pages(self):
        _, following = self.ids(2)
        self.consumer.consume("id6, BUY, BTC, 1, NEW")
        self.assertEqual(self.ids(2, following)[0], ["id3", "id2"])

    def test_refused_lines_take_no_number(self):
        self.consumer.consume("id5, BUY, BTC, 1, NEW")
        self.consumer.consume("id6, BUY, BTC, 1, NEW")
        self.assertEqual(self.ids(1), (["id6"], 6))

    def test_bad_arguments(self):
        for args in ((0,), (-1,), (True,), (1.0,), (1, 0), (1, -1), (1, True), (1, "4")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.consumer.list_orders(*args)


def replay_status(lines, order_id):
    """Brute force: reread the whole log for one order, with exact fractions."""
    total, filled, side, canceled = None, Fraction(0), None, False
    for line in lines:
        oid, operation, symbol, quantity, kind = line.split(", ")
        if oid != order_id:
            continue
        amount = Fraction(quantity)
        if kind == "NEW":
            if total is None:
                total, side = amount, (operation, symbol)
        elif total is not None and side == (operation, symbol) and not canceled:
            if kind == "FILLED" and filled + amount <= total:
                filled += amount
            elif kind == "CANCEL" and filled == 0 and amount == total:
                canceled = True
    if total is None:
        return "NOT_FOUND"
    if canceled:
        return "CANCELED"
    if filled == 0:
        return "NEW"
    return "COMPLETED" if filled == total else "IN_PROGRESS"


class Randomized(unittest.TestCase):
    def test_against_replay(self):
        rng = random.Random(5)
        seen = set()
        for _ in range(1500):
            lines, consumer = [], OrderConsumer()
            for _ in range(rng.randint(1, 14)):
                line = ", ".join((
                    rng.choice(("0", "00", "7")),
                    "SELL" if rng.random() < 0.1 else "BUY",
                    "ETH" if rng.random() < 0.05 else "BTC",
                    rng.choice(("0.1", "0.2", "0.3", "0.30")),
                    rng.choice(("NEW", "FILLED", "FILLED", "CANCEL"))))
                lines.append(line)
                consumer.consume(line)
                for order_id in ("0", "00", "7"):
                    expected = replay_status(lines, order_id)
                    seen.add(expected)
                    self.assertEqual(consumer.get_order_status(order_id), expected, lines)
        self.assertEqual(len(seen), 5)  # every status really occurred

    def test_duplicates_do_not_change_the_result(self):
        rng = random.Random(6)
        for _ in range(300):
            lines = []
            for order_id in ("a", "b"):
                lines.append(f"{order_id}, BUY, BTC, 6, NEW, {order_id}0")
                for n in range(1, rng.randint(1, 5)):
                    lines.append(f"{order_id}, BUY, BTC, {rng.randint(1, 3)}, FILLED, {order_id}{n}")
            noisy = []
            for line in lines:
                noisy.append(line)
                if rng.random() < 0.6:
                    noisy.append(rng.choice(noisy))
            clean, _ = fed(lines, KeyedOrderConsumer)
            repeated, _ = fed(noisy, KeyedOrderConsumer)
            for order_id in ("a", "b"):
                self.assertEqual(clean.get_order(order_id), repeated.get_order(order_id))


if __name__ == "__main__":
    unittest.main()
