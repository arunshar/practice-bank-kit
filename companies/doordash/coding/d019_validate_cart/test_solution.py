"""Tests for d019: Validate a cart."""

import random
import time
import unittest

from solution import (
    ABOVE_MAXIMUM,
    BELOW_MINIMUM,
    CATALOG_UNAVAILABLE,
    EMPTY_CART,
    INSUFFICIENT_STOCK,
    INVALID_QUANTITY,
    ITEM_UNAVAILABLE,
    LOGGER_NAME,
    UNKNOWN_ITEM,
    CartLine,
    CartValidator,
    CatalogUnavailableError,
    ItemInfo,
    MockCatalog,
    ValidationError,
    check_cart,
    is_orderable_cart,
)


def sample_items():
    items = [
        ItemInfo("burger", stock=10, min_quantity=1, max_quantity=5),
        ItemInfo("cookie", stock=100, min_quantity=6, max_quantity=24),
        ItemInfo("soda", stock=3),
        ItemInfo("salad", stock=0),
        ItemInfo("soup", stock=8, available=False),
    ]
    return {item.item_id: item for item in items}


def cart_of(pairs):
    return [CartLine(item_id, quantity) for item_id, quantity in pairs]


def pairs_of(result):
    return [(error.item_id, error.code) for error in result.errors]


class RecordingCatalog:
    """Remembers each call, and raises instead of answering when given an error."""

    def __init__(self, items, error=None):
        self.items = items
        self.error = error
        self.calls = []

    def fetch_items(self, item_ids):
        self.calls.append(list(item_ids))
        if self.error is not None:
            raise self.error
        return {i: self.items[i] for i in item_ids if i in self.items}


# (name, cart, expected errors in order)
CASES = [
    ("example 1: valid cart", [("burger", 2), ("cookie", 6)], []),
    ("example 2: repeated lines pass the limit together",
     [("burger", 3), ("soda", 1), ("burger", 3)], [("burger", ABOVE_MAXIMUM)]),
    ("example 3: several errors",
     [("cookie", 2), ("salad", 1), ("burger", 0), ("pizza", 1), ("soda", 4)],
     [("cookie", BELOW_MINIMUM), ("salad", ITEM_UNAVAILABLE), ("burger", INVALID_QUANTITY),
      ("pizza", UNKNOWN_ITEM), ("soda", INSUFFICIENT_STOCK)]),
    ("example 4: empty cart", [], [(None, EMPTY_CART)]),
    ("negative quantity", [("burger", -1)], [("burger", INVALID_QUANTITY)]),
    ("a negative line is not hidden by the sum",
     [("burger", 3), ("burger", -1)], [("burger", INVALID_QUANTITY)]),
    ("a zero line is not hidden by the sum",
     [("burger", 0), ("burger", 2)], [("burger", INVALID_QUANTITY)]),
    ("two bad lines give one error",
     [("burger", 0), ("burger", -2)], [("burger", INVALID_QUANTITY)]),
    ("a bad line stops the limit checks",
     [("burger", 50), ("burger", 0)], [("burger", INVALID_QUANTITY)]),
    ("bad quantity and unknown item",
     [("pizza", 0)], [("pizza", INVALID_QUANTITY), ("pizza", UNKNOWN_ITEM)]),
    ("bad quantity and sold out",
     [("salad", 0)], [("salad", INVALID_QUANTITY), ("salad", ITEM_UNAVAILABLE)]),
    ("equal to the minimum", [("cookie", 6)], []),
    ("one under the minimum", [("cookie", 5)], [("cookie", BELOW_MINIMUM)]),
    ("repeated lines reach the minimum together", [("cookie", 3), ("cookie", 3)], []),
    ("equal to the maximum", [("burger", 5)], []),
    ("one over the maximum", [("burger", 6)], [("burger", ABOVE_MAXIMUM)]),
    ("equal to the stock", [("soda", 3)], []),
    ("one over the stock", [("soda", 4)], [("soda", INSUFFICIENT_STOCK)]),
    ("repeated lines pass the stock together",
     [("soda", 2), ("soda", 2)], [("soda", INSUFFICIENT_STOCK)]),
    ("over maximum and stock",
     [("burger", 11)], [("burger", ABOVE_MAXIMUM), ("burger", INSUFFICIENT_STOCK)]),
    ("turned off although stock remains", [("soup", 1)], [("soup", ITEM_UNAVAILABLE)]),
    ("turned off gives no stock error", [("soup", 9)], [("soup", ITEM_UNAVAILABLE)]),
    ("item IDs are case sensitive", [("Burger", 1)], [("Burger", UNKNOWN_ITEM)]),
]


class CheckCartTest(unittest.TestCase):
    def test_table(self):
        for name, pairs, expected in CASES:
            with self.subTest(name):
                result = check_cart(cart_of(pairs), sample_items())
                self.assertEqual(pairs_of(result), expected)
                self.assertIs(result.is_valid, expected == [])
                self.assertIs(result.retryable, False)

    def test_boolean_version(self):
        for name, pairs, expected in CASES:
            with self.subTest(name):
                self.assertIs(is_orderable_cart(cart_of(pairs), sample_items()), expected == [])

    def test_sold_out_item_still_reports_its_limits(self):
        items = {"cake": ItemInfo("cake", stock=0, min_quantity=2, max_quantity=4)}
        self.assertEqual(
            pairs_of(check_cart(cart_of([("cake", 1)]), items)),
            [("cake", ITEM_UNAVAILABLE), ("cake", BELOW_MINIMUM)])
        self.assertEqual(
            pairs_of(check_cart(cart_of([("cake", 5)]), items)),
            [("cake", ITEM_UNAVAILABLE), ("cake", ABOVE_MAXIMUM)])

    def test_below_minimum_and_over_stock_together(self):
        items = {"cake": ItemInfo("cake", stock=2, min_quantity=5)}
        self.assertEqual(
            pairs_of(check_cart(cart_of([("cake", 3)]), items)),
            [("cake", BELOW_MINIMUM), ("cake", INSUFFICIENT_STOCK)])

    def test_unavailable_with_no_stock_gives_one_error(self):
        items = {"cake": ItemInfo("cake", stock=0, available=False)}
        self.assertEqual(
            pairs_of(check_cart(cart_of([("cake", 1)]), items)), [("cake", ITEM_UNAVAILABLE)])

    def test_interleaved_lines_and_huge_quantities(self):
        big = 10**30
        items = {"a": ItemInfo("a", stock=2 * big), "b": ItemInfo("b", stock=2 * big - 1)}
        cart = cart_of([("b", big), ("a", big), ("b", big), ("a", big)])
        self.assertEqual(pairs_of(check_cart(cart, items)), [("b", INSUFFICIENT_STOCK)])

    def test_ids_are_not_trimmed_or_normalized(self):
        items = {"caf\u00e9": ItemInfo("caf\u00e9", stock=5)}
        cart = cart_of([("caf\u00e9", 1), ("cafe\u0301", 1), (" caf\u00e9", 1)])
        self.assertEqual(
            pairs_of(check_cart(cart, items)),
            [("cafe\u0301", UNKNOWN_ITEM), (" caf\u00e9", UNKNOWN_ITEM)])

    def test_messages_hold_the_number_the_user_needs(self):
        cart = cart_of([("cookie", 2), ("burger", 6), ("soda", 4)])
        messages = [error.message for error in check_cart(cart, sample_items()).errors]
        self.assertEqual(len(messages), 3)
        for message, number in zip(messages, ("6", "5", "3")):
            self.assertIn(number, message)

    def test_every_error_has_a_message(self):
        for name, pairs, _ in CASES:
            for error in check_cart(cart_of(pairs), sample_items()).errors:
                with self.subTest(name, code=error.code):
                    self.assertTrue(error.message.strip())

    def test_catalog_entry_under_the_wrong_id(self):
        with self.assertRaises(ValueError):
            check_cart(cart_of([("burger", 1)]), {"burger": ItemInfo("soda", stock=1)})

    def test_inputs_are_not_changed(self):
        cart, items = cart_of([("burger", 3), ("burger", 3)]), sample_items()
        check_cart(cart, items)
        self.assertEqual(cart, cart_of([("burger", 3), ("burger", 3)]))
        self.assertEqual(items, sample_items())


class BadDataTest(unittest.TestCase):
    def test_bad_cart_lines(self):
        for item_id, quantity in [("", 1), ("  ", 1), (7, 1), (None, 1),
                                  ("burger", "2"), ("burger", 1.0), ("burger", True),
                                  ("burger", None)]:
            with self.subTest(item_id=item_id, quantity=quantity):
                with self.assertRaises(ValueError):
                    CartLine(item_id, quantity)

    def test_bad_item_info(self):
        bad = [
            {"item_id": "", "stock": 1},
            {"item_id": "x", "stock": -1},
            {"item_id": "x", "stock": 1.5},
            {"item_id": "x", "stock": True},
            {"item_id": "x", "stock": 1, "min_quantity": 0},
            {"item_id": "x", "stock": 1, "min_quantity": 3, "max_quantity": 2},
            {"item_id": "x", "stock": 1, "max_quantity": 0},
            {"item_id": "x", "stock": 1, "available": "yes"},
        ]
        for fields in bad:
            with self.subTest(fields):
                with self.assertRaises(ValueError):
                    ItemInfo(**fields)

    def test_minimum_may_equal_maximum(self):
        items = {"kit": ItemInfo("kit", stock=9, min_quantity=2, max_quantity=2)}
        self.assertTrue(check_cart(cart_of([("kit", 2)]), items).is_valid)


class CartValidatorTest(unittest.TestCase):
    def test_table_through_the_service(self):
        for name, pairs, expected in CASES:
            with self.subTest(name):
                result = CartValidator(RecordingCatalog(sample_items())).validate(cart_of(pairs))
                self.assertEqual(pairs_of(result), expected)

    def test_one_call_with_each_id_once(self):
        catalog = RecordingCatalog(sample_items())
        CartValidator(catalog).validate(cart_of([("soda", 1), ("burger", 1), ("soda", 1)]))
        self.assertEqual(catalog.calls, [["soda", "burger"]])

    def test_empty_cart_makes_no_call(self):
        catalog = RecordingCatalog({}, error=CatalogUnavailableError("down"))
        self.assertEqual(pairs_of(CartValidator(catalog).validate([])), [(None, EMPTY_CART)])
        self.assertEqual(catalog.calls, [])

    def test_catalog_down_fails_closed_and_is_logged(self):
        catalog = RecordingCatalog(sample_items(), error=CatalogUnavailableError("timeout"))
        with self.assertLogs(LOGGER_NAME, level="ERROR") as logs:
            result = CartValidator(catalog).validate(cart_of([("burger", 1), ("soda", 0)]))
        self.assertIs(result.is_valid, False)
        self.assertIs(result.retryable, True)
        self.assertEqual(pairs_of(result), [(None, CATALOG_UNAVAILABLE)])
        self.assertEqual(len(logs.output), 1)
        self.assertIn("catalog", logs.output[0])
        self.assertEqual(len(catalog.calls), 1)

    def test_other_exceptions_are_not_hidden(self):
        catalog = RecordingCatalog({}, error=KeyError("bug"))
        with self.assertRaises(KeyError):
            CartValidator(catalog).validate(cart_of([("burger", 1)]))

    def test_mock_catalog(self):
        catalog = MockCatalog(list(sample_items().values()))
        validator = CartValidator(catalog)
        cart = cart_of([("burger", 1), ("pizza", 1)])
        self.assertEqual(pairs_of(validator.validate(cart)), [("pizza", UNKNOWN_ITEM)])
        catalog.is_down = True
        with self.assertLogs(LOGGER_NAME, level="ERROR"):
            self.assertTrue(validator.validate(cart).retryable)


class ExtraChecksTest(unittest.TestCase):
    @staticmethod
    def pack_of_six(item, quantity):
        if item.item_id == "cookie" and quantity % 6 != 0:
            return ValidationError(item.item_id, "NOT_A_FULL_PACK", "Cookies come in packs of 6.")
        return None

    def test_extra_check_runs_after_the_standard_ones(self):
        cases = [
            ([("cookie", 12)], []),
            ([("cookie", 5), ("cookie", 7)], []),
            ([("cookie", 7)], [("cookie", "NOT_A_FULL_PACK")]),
            ([("cookie", 5)], [("cookie", BELOW_MINIMUM), ("cookie", "NOT_A_FULL_PACK")]),
            ([("cookie", -1)], [("cookie", INVALID_QUANTITY)]),
            ([("cookie", 0), ("cookie", 7)], [("cookie", INVALID_QUANTITY)]),
        ]
        for pairs, expected in cases:
            with self.subTest(pairs):
                cart = cart_of(pairs)
                pure = check_cart(cart, sample_items(), [self.pack_of_six])
                served = CartValidator(
                    RecordingCatalog(sample_items()), [self.pack_of_six]).validate(cart)
                self.assertEqual(pairs_of(pure), expected)
                self.assertEqual(served, pure)


    def test_extra_check_runs_for_unavailable_but_not_for_unknown_items(self):
        seen = []

        def record(item, quantity):
            seen.append((item.item_id, quantity))

        check_cart(cart_of([("soup", 1), ("pizza", 4), ("soup", 2)]), sample_items(), [record])
        self.assertEqual(seen, [("soup", 3)])


def brute_force(pairs, items):
    """Rescan the whole cart for each line, and write each rule out directly."""
    if not pairs:
        return [(None, EMPTY_CART)]
    expected = []
    for position, (item_id, _) in enumerate(pairs):
        if any(other == item_id for other, _ in pairs[:position]):
            continue
        same = [quantity for other, quantity in pairs if other == item_id]
        bad = min(same) <= 0
        if bad:
            expected.append((item_id, INVALID_QUANTITY))
        if item_id not in items:
            expected.append((item_id, UNKNOWN_ITEM))
            continue
        item = items[item_id]
        sold_out = item.stock == 0 or not item.available
        if sold_out:
            expected.append((item_id, ITEM_UNAVAILABLE))
        if bad:
            continue
        if sum(same) < item.min_quantity:
            expected.append((item_id, BELOW_MINIMUM))
        if item.max_quantity is not None and sum(same) > item.max_quantity:
            expected.append((item_id, ABOVE_MAXIMUM))
        if not sold_out and sum(same) > item.stock:
            expected.append((item_id, INSUFFICIENT_STOCK))
    return expected


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(19)
        seen = set()
        for _ in range(4000):
            items = {}
            for item_id in "abcd":
                low = rng.randint(1, 4)
                items[item_id] = ItemInfo(
                    item_id, stock=rng.randint(0, 7), min_quantity=low,
                    max_quantity=rng.choice([None, low, low + 2]),
                    available=rng.random() < 0.85)
            lowest = rng.choice([-1, 1, 1])
            pairs = [(rng.choice("abcde"), rng.randint(lowest, 5))
                     for _ in range(rng.randint(0, 6))]
            expected = brute_force(pairs, items)
            seen.update(code for _, code in expected)
            seen.add("VALID" if not expected else "INVALID")
            self.assertEqual(pairs_of(check_cart(cart_of(pairs), items)), expected, pairs)
        self.assertEqual(len(seen), 9)  # all seven codes, plus valid and invalid carts

    def test_large_cart(self):
        items = {f"i{n}": ItemInfo(f"i{n}", stock=5) for n in range(50_000)}
        cart = cart_of([(f"i{n % 50_000}", 1) for n in range(100_000)])
        start = time.perf_counter()
        self.assertTrue(check_cart(cart, items).is_valid)
        self.assertLess(time.perf_counter() - start, 5)


if __name__ == "__main__":
    unittest.main()
