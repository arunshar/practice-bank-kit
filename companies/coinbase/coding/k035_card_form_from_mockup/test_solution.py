import random
import unittest
from fractions import Fraction

from solution import (
    BAD_FORMAT,
    FLASH_MS,
    MESSAGE_ID,
    NOT_POSITIVE,
    OVER_BALANCE,
    REQUIRED,
    SEND_LABEL,
    SENDING_LABEL,
    SENT,
    TOO_PRECISE,
    AmountCard,
    PriceTicker,
    validate_amount,
)

DIGITS = "0123456789"
VIEW_KEYS = {
    "value", "input_disabled", "button_disabled", "button_label", "spinner",
    "message", "message_role", "aria_invalid", "aria_describedby", "aria_busy",
}


def brute_validate(text, balance):
    """Check one character at a time and compare as fractions."""
    start, end = 0, len(text)
    while start < end and text[start] == " ":
        start += 1
    while end > start and text[end - 1] == " ":
        end -= 1
    body = text[start:end]
    if body == "":
        return REQUIRED
    points = sum(1 for c in body if c == ".")
    digits = sum(1 for c in body if c in DIGITS)
    if points > 1 or digits == 0 or points + digits != len(body):
        return BAD_FORMAT
    if points and len(body) - body.index(".") - 1 > 2:
        return TOO_PRECISE
    value, scale, seen_point = Fraction(0), Fraction(1), False
    for c in body:
        if c == ".":
            seen_point = True
        elif seen_point:
            scale /= 10
            value += DIGITS.index(c) * scale
        else:
            value = value * 10 + DIGITS.index(c)
    if value == 0:
        return NOT_POSITIVE
    if value > Fraction(balance):
        return OVER_BALANCE
    return None


class ValidateAmountTest(unittest.TestCase):
    def test_examples_from_question(self):
        expected = [
            ("", REQUIRED), ("12.", None), (".5", None), ("1,000", BAD_FORMAT),
            ("1.500", TOO_PRECISE), ("0.00", NOT_POSITIVE), ("100", None),
            ("100.01", OVER_BALANCE),
        ]
        for text, message in expected:
            with self.subTest(text=text):
                self.assertEqual(validate_amount(text, "100.00"), message)

    def test_exact_message_text(self):
        self.assertEqual(REQUIRED, "Enter an amount.")
        self.assertEqual(BAD_FORMAT, "Use digits and at most one decimal point.")
        self.assertEqual(TOO_PRECISE, "Use at most 2 decimal places.")
        self.assertEqual(NOT_POSITIVE, "Amount must be more than 0.")
        self.assertEqual(OVER_BALANCE, "Amount is more than your balance.")
        self.assertEqual(SENT, "Sent.")

    def test_bad_forms(self):
        # "\u0661" is Arabic-Indic one, and "\u00b2" is superscript two.
        for text in [".", "..", "1.2.3", "-1", "+1", "1e3", "1_000", "abc", "1 0",
                     "\t1", "1\n", "\u0661", "\u00b2", "nan", "inf", "\u00a01"]:
            with self.subTest(text=text):
                self.assertEqual(validate_amount(text, "100"), BAD_FORMAT)

    def test_spaces_and_rule_order(self):
        self.assertIsNone(validate_amount("  5  ", "100"))
        self.assertEqual(validate_amount("   ", "100"), REQUIRED)
        self.assertEqual(validate_amount("0.000", "100"), TOO_PRECISE)
        self.assertEqual(validate_amount("500.001", "100"), TOO_PRECISE)
        self.assertEqual(validate_amount("0", "0"), NOT_POSITIVE)
        self.assertEqual(validate_amount("0.01", "0"), OVER_BALANCE)

    def test_exact_at_large_size(self):
        balance = "9" * 40 + ".00"
        self.assertIsNone(validate_amount("9" * 40, balance))
        self.assertEqual(validate_amount("9" * 40 + ".01", balance), OVER_BALANCE)

    def test_bad_balance(self):
        for balance in ["", "-5", "1.234", " 5", "abc", "1,000", None, 100, 1.5]:
            with self.subTest(balance=balance):
                with self.assertRaises(ValueError):
                    validate_amount("1", balance)
                with self.assertRaises(ValueError):
                    AmountCard(balance)

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        alphabet = DIGITS + "000.. -e,\u0661"
        for _ in range(5000):
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 6)))
            balance = rng.choice(["0", "0.5", "10", "99.99", "100", "12345.6"])
            self.assertEqual(validate_amount(text, balance), brute_validate(text, balance),
                             (text, balance))


class AmountCardTest(unittest.TestCase):
    def test_first_view(self):
        self.assertEqual(AmountCard("100.00").view(), {
            "value": "", "input_disabled": False, "button_disabled": True,
            "button_label": "Send", "spinner": False, "message": None,
            "message_role": None, "aria_invalid": False, "aria_describedby": None,
            "aria_busy": False,
        })

    def test_example_fail_then_succeed(self):
        card = AmountCard("100.00")
        self.assertTrue(card.type_text("25"))
        self.assertFalse(card.view()["button_disabled"])
        self.assertEqual(card.submit(), 1)
        view = card.view()
        self.assertEqual(
            (view["spinner"], view["input_disabled"], view["button_disabled"],
             view["button_label"], view["aria_busy"], view["message"]),
            (True, True, True, SENDING_LABEL, True, None))
        self.assertEqual(card.status, "submitting")
        self.assertIsNone(card.submit())
        self.assertFalse(card.type_text("30"))
        self.assertEqual(card.value, "25")
        self.assertTrue(card.fail(1, "Network error."))
        view = card.view()
        self.assertEqual(
            (view["message"], view["message_role"], view["aria_invalid"],
             view["aria_describedby"], view["value"], view["button_disabled"]),
            ("Network error.", "alert", False, MESSAGE_ID, "25", False))
        self.assertEqual(card.status, "error")
        self.assertEqual(card.submit(), 2)
        self.assertTrue(card.succeed(2))
        view = card.view()
        self.assertEqual(
            (view["value"], view["message"], view["message_role"], view["button_label"],
             view["spinner"], view["button_disabled"]),
            ("", SENT, "status", SEND_LABEL, False, True))
        self.assertEqual(card.status, "success")

    def test_keystroke_validation_and_aria(self):
        card = AmountCard("100")
        card.type_text("1x")
        view = card.view()
        self.assertEqual(
            (view["message"], view["message_role"], view["aria_invalid"],
             view["aria_describedby"], view["button_disabled"]),
            (BAD_FORMAT, "alert", True, "amount-message", True))
        card.type_text("1")
        self.assertIsNone(card.view()["message"])
        card.type_text("")
        self.assertEqual(card.view()["message"], REQUIRED)

    def test_blur_and_early_submit_reveal_the_message(self):
        blurred = AmountCard("100")
        blurred.blur()
        self.assertEqual(blurred.view()["message"], REQUIRED)
        pressed = AmountCard("100")
        self.assertIsNone(pressed.submit())
        self.assertEqual(pressed.view()["message"], REQUIRED)
        self.assertEqual(pressed.status, "idle")

    def test_typing_clears_server_error_and_success(self):
        card = AmountCard("100")
        card.type_text("5")
        card.fail(card.submit(), "Down.")
        card.type_text("6")
        self.assertEqual((card.status, card.view()["message"]), ("idle", None))
        card.succeed(card.submit())
        card.type_text("x")
        self.assertEqual((card.status, card.view()["message"]), ("idle", BAD_FORMAT))

    def test_success_line_stays_until_the_next_keystroke(self):
        card = AmountCard("100")
        card.type_text("5")
        card.succeed(card.submit())
        card.blur()
        self.assertIsNone(card.submit())
        self.assertEqual(card.view()["message"], SENT)

    def test_disabled_property(self):
        card = AmountCard("100", disabled=True)
        view = card.view()
        self.assertEqual((view["input_disabled"], view["button_disabled"]), (True, True))
        self.assertFalse(card.type_text("5"))
        card.blur()
        self.assertIsNone(card.submit())
        card.set_disabled(False)
        self.assertEqual((card.value, card.view()["message"]), ("", None))

    def test_disabled_hides_validation_and_blocks_a_valid_send(self):
        card = AmountCard("100")
        card.type_text("x")
        card.set_disabled(True)
        view = card.view()
        self.assertEqual((view["message"], view["aria_invalid"]), (None, False))
        card.set_disabled(False)
        card.type_text("5")
        card.set_disabled(True)
        self.assertTrue(card.view()["button_disabled"])
        self.assertIsNone(card.submit())

    def test_answer_applies_while_disabled(self):
        card = AmountCard("100")
        card.type_text("5")
        request = card.submit()
        card.set_disabled(True)
        self.assertTrue(card.fail(request, "Down."))
        view = card.view()
        self.assertEqual((view["message"], view["input_disabled"]), ("Down.", True))

    def test_stale_and_unknown_answers(self):
        card = AmountCard("100")
        for bad in [0, 1, -1]:
            with self.assertRaises(ValueError):
                card.succeed(bad)
        card.type_text("5")
        first = card.submit()
        card.fail(first, "Down.")
        self.assertFalse(card.succeed(first))  # already answered
        second = card.submit()
        self.assertFalse(card.succeed(first))  # an older request
        self.assertFalse(card.fail(first, "Late."))
        self.assertEqual(card.status, "submitting")
        for bad in [0, -1, second + 1, True, 1.0, "1"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    card.succeed(bad)
                with self.assertRaises(ValueError):
                    card.fail(bad, "Down.")
        with self.assertRaises(ValueError):
            card.fail(second, "")
        self.assertTrue(card.succeed(second))
        self.assertFalse(card.succeed(second))

    def test_random_events_keep_the_view_consistent(self):
        rng = random.Random(7)
        texts = ["", "5", "100", "101", "x", "0", "1.234", " 9 "]
        for _ in range(200):
            card = AmountCard("100")
            text, disabled, busy, issued = "", False, False, 0
            for _ in range(40):
                event = rng.choice(["type", "blur", "submit", "ok", "bad", "toggle"])
                if event == "type":
                    new = rng.choice(texts)
                    took = card.type_text(new)
                    self.assertEqual(took, not (disabled or busy))
                    text = new if took else text
                elif event == "blur":
                    card.blur()
                elif event == "submit":
                    starts = (not disabled and not busy
                              and brute_validate(text, "100") is None)
                    self.assertEqual(card.submit(), issued + 1 if starts else None)
                    if starts:
                        issued, busy = issued + 1, True
                elif event in ("ok", "bad") and issued:
                    request = rng.randint(1, issued)
                    live = busy and request == issued
                    if event == "ok":
                        self.assertEqual(card.succeed(request), live)
                        text = "" if live else text
                    else:
                        self.assertEqual(card.fail(request, "Down."), live)
                    busy = busy and not live
                elif event == "toggle":
                    disabled = not disabled
                    card.set_disabled(disabled)
                view = card.view()
                self.assertEqual(set(view), VIEW_KEYS)
                self.assertEqual(view["value"], text)
                self.assertEqual(view["spinner"], busy)
                self.assertEqual(view["input_disabled"], disabled or busy)
                self.assertEqual(
                    view["button_disabled"],
                    disabled or busy or brute_validate(text, "100") is not None)
                self.assertEqual(view["aria_describedby"] is None, view["message"] is None)
                self.assertEqual(view["message_role"] is None, view["message"] is None)
                if view["aria_invalid"]:
                    self.assertEqual(view["message"], brute_validate(text, "100"))


class PriceTickerTest(unittest.TestCase):
    def test_example(self):
        ticker = PriceTicker()
        self.assertEqual(ticker.view(0), {"price": None, "direction": None, "flashing": False})
        self.assertTrue(ticker.apply(1, "64000.00", 0))
        self.assertEqual(ticker.view(0),
                         {"price": "64000.00", "direction": None, "flashing": False})
        self.assertTrue(ticker.apply(2, "64010.50", 1000))
        self.assertEqual(ticker.view(1000),
                         {"price": "64010.50", "direction": "up", "flashing": True})
        self.assertFalse(ticker.view(1500)["flashing"])
        self.assertFalse(ticker.apply(2, "63000.00", 1600))
        self.assertEqual(ticker.view(1600)["price"], "64010.50")
        self.assertTrue(ticker.apply(3, "64010.5", 2000))
        self.assertEqual(ticker.view(2000),
                         {"price": "64010.5", "direction": "flat", "flashing": False})

    def test_flash_boundary_and_down(self):
        self.assertEqual(FLASH_MS, 500)
        ticker = PriceTicker()
        ticker.apply(1, "100", 0)
        ticker.apply(5, "99", 10)
        self.assertEqual(ticker.view(509), {"price": "99", "direction": "down", "flashing": True})
        self.assertFalse(ticker.view(510)["flashing"])

    def test_flat_move_ends_a_running_flash(self):
        ticker = PriceTicker()
        ticker.apply(1, "1", 0)
        ticker.apply(2, "2", 0)
        ticker.apply(3, "2.0", 100)
        self.assertEqual(ticker.view(100)["flashing"], False)

    def test_stale_update_ignores_its_clock(self):
        ticker = PriceTicker()
        ticker.apply(3, "10", 100)
        self.assertFalse(ticker.apply(2, "11", 50))

    def test_bad_input(self):
        ticker = PriceTicker()
        ticker.apply(1, "10", 100)
        bad_calls = [(0, "1", 200), (-1, "1", 200), (True, "1", 200), (2, "0", 200),
                     (2, "-1", 200), (2, "1,0", 200), (2, "\u0661", 200), (2, 10, 200),
                     (2, "1", -1), (2, "1", 1.5), (2, "1", 99)]
        for call in bad_calls:
            with self.subTest(call=call):
                with self.assertRaises(ValueError):
                    ticker.apply(*call)
        for now in [-1, 99, 2.5]:
            with self.assertRaises(ValueError):
                ticker.view(now)
        self.assertEqual(ticker.view(100)["price"], "10")

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(200):
            ticker, shown, clock = PriceTicker(), [], 0
            for _ in range(30):
                clock += rng.choice([0, 1, 499, 500, 501])
                seq, cents = rng.randint(1, 40), rng.randint(1, 4)
                newer = all(seq > old_seq for old_seq, _, _ in shown)
                self.assertEqual(ticker.apply(seq, str(cents), clock), newer)
                if newer:
                    shown.append((seq, cents, clock))
                now = clock + rng.choice([0, 499, 500])
                _, price, at = shown[-1]
                direction = None
                if len(shown) > 1:
                    step = price - shown[-2][1]
                    direction = "up" if step > 0 else "down" if step < 0 else "flat"
                self.assertEqual(ticker.view(now), {
                    "price": str(price), "direction": direction,
                    "flashing": direction in ("up", "down") and now - at < 500,
                })
                clock = now


class AdversarialTest(unittest.TestCase):
    def test_long_and_padded_amounts(self):
        self.assertIsNone(validate_amount("0" * 998 + "1", "1"))
        self.assertIsNone(validate_amount("100.", "100.00"))
        self.assertEqual(validate_amount("0" * 100_000 + "x", "1"), BAD_FORMAT)
        self.assertEqual(validate_amount("\uff11", "100"), BAD_FORMAT)  # fullwidth one

    def test_ticker_compares_long_prices_exactly(self):
        ticker = PriceTicker()
        ticker.apply(1, "1", 0)
        ticker.apply(2, "1." + "0" * 40 + "1", 0)
        self.assertEqual(ticker.view(0)["direction"], "up")


if __name__ == "__main__":
    unittest.main()
