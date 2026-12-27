"""Tests for k007. The brute force keeps a log and replays all of it for each answer."""

import random
import unittest
from decimal import Decimal
from fractions import Fraction

from solution import OrderSystem, parse_line, run_lines


def split_example(text):
    """Turn 'line -> reply' rows into two lists."""
    rows = [row.split("->") for row in text.strip().splitlines()]
    return [r[0].strip() for r in rows], [r[1].strip() for r in rows]


# The brute force uses an explicit table with two separate paused states.
MOVES = {
    ("NEW", "PAUSE"): "PAUSED_NEW",
    ("IN_PROGRESS", "PAUSE"): "PAUSED_IN_PROGRESS",
    ("PAUSED_NEW", "RESUME"): "NEW",
    ("PAUSED_IN_PROGRESS", "RESUME"): "IN_PROGRESS",
    ("NEW", "CANCEL"): "CANCELED",
    ("PAUSED_NEW", "CANCEL"): "CANCELED",
}
PARTIAL_CANCELS = {
    ("IN_PROGRESS", "CANCEL"): "CANCELED",
    ("PAUSED_IN_PROGRESS", "CANCEL"): "CANCELED",
}


class ReplayModel:
    def __init__(self, fills, cancel_partial):
        self.fills = fills
        self.moves = {**MOVES, **(PARTIAL_CANCELS if cancel_partial else {})}
        self.log = []  # accepted events only

    def replay(self, order_id):
        """Return (state, left, symbol) or None."""
        found = None
        for event in self.log:
            if event[1] != order_id:
                continue
            if event[0] == "PLACE":
                found = ("NEW", Fraction(event[4]), event[3])
                continue
            state, left, symbol = found
            if event[0] == "FILL":
                left -= Fraction(event[2])
                state = "COMPLETED" if left == 0 else "IN_PROGRESS"
            else:
                state = self.moves[state, event[0]]
            found = (state, left, symbol)
        return found

    def status(self, order_id):
        return self.replay(order_id)[0].split("_NEW")[0].replace("PAUSED_IN_PROGRESS", "PAUSED")

    def apply(self, line):
        event = tuple(line.split(","))
        action, order_id = event[:2]
        found = self.replay(order_id)
        reason = None
        if action == "PLACE":
            if found:
                reason = "DUPLICATE_ORDER"
        elif action == "FILL" and not self.fills:
            reason = "UNKNOWN_ACTION"
        elif not found:
            reason = "UNKNOWN_ORDER"
        elif action == "FILL":
            if found[0] not in ("NEW", "IN_PROGRESS"):
                reason = "INVALID_TRANSITION"
            elif Fraction(event[2]) > found[1]:
                reason = "QUANTITY_TOO_LARGE"
        elif (found[0], action) not in self.moves:
            reason = "INVALID_TRANSITION"
        if reason == "UNKNOWN_ACTION":
            return "ERROR - UNKNOWN_ACTION"
        if reason:
            return f"ERROR {order_id} {reason}"
        self.log.append(event)
        return f"OK {order_id} {self.status(order_id)}"

    def apply_to_symbol(self, action, symbol):
        placed = [e[1] for e in self.log if e[0] == "PLACE" and e[3] == symbol]
        return [i for i in placed if self.apply(f"{action},{i}").startswith("OK")]


class Base(unittest.TestCase):
    def check(self, text, system=None):
        lines, replies = split_example(text)
        if system is None:
            self.assertEqual(run_lines(lines), replies)
        else:
            self.assertEqual([system.apply(line) for line in lines], replies)

    def assertReason(self, reason, function, *args):
        with self.assertRaises(ValueError) as caught:
            function(*args)
        self.assertEqual(str(caught.exception), reason)


class TestExamples(Base):
    def test_example_1_life_cycle(self):
        self.check("""
            PLACE,1234,BUY,BTC,10 -> OK 1234 NEW
            PAUSE,1234 -> OK 1234 PAUSED
            RESUME,1234 -> OK 1234 NEW
            CANCEL,1234 -> OK 1234 CANCELED
            RESUME,1234 -> ERROR 1234 INVALID_TRANSITION
        """)

    def test_example_2_illegal_actions(self):
        self.check("""
            PLACE,0000,SELL,ETH,0.5 -> OK 0000 NEW
            RESUME,0000 -> ERROR 0000 INVALID_TRANSITION
            PAUSE,0000 -> OK 0000 PAUSED
            PAUSE,0000 -> ERROR 0000 INVALID_TRANSITION
            CANCEL,0000 -> OK 0000 CANCELED
            CANCEL,0000 -> ERROR 0000 INVALID_TRANSITION
            PAUSE,0 -> ERROR 0 UNKNOWN_ORDER
        """)

    def test_example_3_bad_input(self):
        self.check("""
            PLACE,7,BUY,BTC -> ERROR - MALFORMED
            PLACE,7,HOLD,BTC,1 -> ERROR 7 INVALID_SIDE
            PLACE,7,BUY,BTC,0 -> ERROR 7 INVALID_QUANTITY
            STOP,7 -> ERROR - UNKNOWN_ACTION
            PLACE,7,BUY,BTC,1 -> OK 7 NEW
            PLACE,7,SELL,ETH,2 -> ERROR 7 DUPLICATE_ORDER
        """)

    def test_example_4_fills(self):
        self.check("""
            PLACE,1,BUY,BTC,10 -> OK 1 NEW
            FILL,1,4 -> OK 1 IN_PROGRESS
            PAUSE,1 -> OK 1 PAUSED
            FILL,1,1 -> ERROR 1 INVALID_TRANSITION
            CANCEL,1 -> ERROR 1 INVALID_TRANSITION
            RESUME,1 -> OK 1 IN_PROGRESS
            FILL,1,7 -> ERROR 1 QUANTITY_TOO_LARGE
            FILL,1,6 -> OK 1 COMPLETED
            PAUSE,1 -> ERROR 1 INVALID_TRANSITION
        """, OrderSystem(fills=True))


class TestParsing(Base):
    def test_spaces_around_fields(self):
        self.assertEqual(parse_line(" PLACE , 1 , BUY , BTC , 10 "), ("PLACE", "1", "BUY", "BTC", "10"))

    def test_parse_line_errors(self):
        for line in ("", "pause,1", ",1", "NEW,1,BUY,BTC,1"):
            self.assertReason("UNKNOWN_ACTION", parse_line, line)
        for line in ("PAUSE", "PAUSE,", "PAUSE,1,", "PAUSE,a b", "PLACE,1,BUY,,1",
                     "PLACE,1,BUY,B C,1", "PLACE,1,BUY,BTC,1,2", "FILL,1"):
            self.assertReason("MALFORMED", parse_line, line)

    def test_blank_lines_are_skipped(self):
        self.assertEqual(run_lines(["", "PLACE,1,BUY,BTC,1", "  \n"]), ["OK 1 NEW"])
        self.assertEqual(run_lines([]), [])

    def test_quantities(self):
        good = ("1", "007", "0.000000000000000001", "9999999999.999999999999999999")
        bad = ("0", "0.0", "-1", "+1", "1.", ".5", "1e3", "NaN", "", "1 0", "\u0661", "\u00b2",
               "10000000000", "0.0000000000000000001", "1\n")
        for text in good:
            self.assertEqual(OrderSystem().place("1", "BUY", "BTC", text), "NEW")
        for text in bad:
            self.assertReason("INVALID_QUANTITY", OrderSystem().place, "1", "BUY", "BTC", text)

    def test_reason_order(self):
        system = OrderSystem(fills=True)
        system.place("1", "BUY", "BTC", "1")
        self.assertEqual(system.apply("PLACE,1,HOLD,BTC,0"), "ERROR 1 INVALID_SIDE")
        self.assertEqual(system.apply("PLACE,1,BUY,BTC,0"), "ERROR 1 INVALID_QUANTITY")
        self.assertEqual(system.apply("FILL,2,0"), "ERROR 2 INVALID_QUANTITY")
        system.pause("1")
        self.assertEqual(system.apply("FILL,1,9"), "ERROR 1 INVALID_TRANSITION")


class TestMethods(Base):
    def test_direct_calls(self):
        system = OrderSystem()
        self.assertEqual(system.place("a", "BUY", "BTC", "1"), "NEW")
        self.assertEqual(system.pause("a"), "PAUSED")
        self.assertEqual(system.status("a"), "PAUSED")
        self.assertEqual(system.resume("a"), "NEW")
        self.assertEqual(system.cancel("a"), "CANCELED")
        self.assertReason("DUPLICATE_ORDER", system.place, "a", "BUY", "BTC", "1")

    def test_bad_names(self):
        system = OrderSystem()
        for name in ("", "a b", "a,b", " a"):
            self.assertReason("MALFORMED", system.place, name, "BUY", "BTC", "1")
            self.assertReason("MALFORMED", system.place, "1", "BUY", name, "1")
            self.assertReason("MALFORMED", system.apply_once, name, "PAUSE,1")

    def test_unknown_order(self):
        system = OrderSystem(fills=True)
        for method in (system.pause, system.resume, system.cancel, system.status, system.remaining):
            self.assertReason("UNKNOWN_ORDER", method, "x")
        self.assertReason("UNKNOWN_ORDER", system.fill, "x", "1")

    def test_rejected_action_changes_nothing(self):
        system = OrderSystem()
        system.apply("PLACE,1,BUY,BTC,5")
        system.apply("PLACE,1,BUY,BTC,9")
        system.apply("RESUME,1")
        self.assertEqual((system.status("1"), system.remaining("1")), ("NEW", Decimal(5)))


class TestFills(Base):
    def test_fill_is_off_by_default(self):
        system = OrderSystem()
        system.place("1", "BUY", "BTC", "1")
        for line in ("FILL,1,1", "FILL,1", "FILL", " FILL , ,x"):
            self.assertEqual(system.apply(line), "ERROR - UNKNOWN_ACTION")
        self.assertReason("UNKNOWN_ACTION", system.fill, "1", "1")

    def test_decimal_fills_are_exact(self):
        system = OrderSystem(fills=True)
        system.place("1", "BUY", "BTC", "0.3")
        system.fill("1", "0.1")
        self.assertEqual(system.remaining("1"), Decimal("0.2"))
        self.assertEqual(system.fill("1", "0.20"), "COMPLETED")
        self.assertEqual(system.remaining("1"), 0)

    def test_longest_quantities_are_exact(self):
        system = OrderSystem(fills=True)
        system.place("1", "BUY", "BTC", "9999999999.999999999999999999")
        self.assertEqual(system.fill("1", "9999999999.999999999999999998"), "IN_PROGRESS")
        self.assertReason("QUANTITY_TOO_LARGE", system.fill, "1", "0.000000000000000002")
        self.assertEqual(system.fill("1", "0.000000000000000001"), "COMPLETED")

    def test_cancel_after_partial_fill(self):
        for paused in (False, True):
            for allowed in (False, True):
                with self.subTest(paused=paused, allowed=allowed):
                    system = OrderSystem(fills=True, cancel_partial=allowed)
                    system.place("1", "BUY", "BTC", "10")
                    system.fill("1", "4")
                    if paused:
                        system.pause("1")
                    if allowed:
                        self.assertEqual(system.cancel("1"), "CANCELED")
                        self.assertEqual(system.remaining("1"), 0)
                    else:
                        self.assertReason("INVALID_TRANSITION", system.cancel, "1")
                        self.assertEqual(system.remaining("1"), 6)

    def test_completed_order_cannot_be_canceled(self):
        system = OrderSystem(fills=True, cancel_partial=True)
        system.place("1", "BUY", "BTC", "1")
        self.assertEqual(system.fill("1", "1"), "COMPLETED")
        self.assertReason("INVALID_TRANSITION", system.cancel, "1")


class TestApplyOnce(Base):
    def test_repeat_returns_first_reply(self):
        system = OrderSystem(fills=True)
        system.apply("PLACE,1,BUY,BTC,10")
        self.assertEqual(system.apply_once("r1", "FILL,1,4"), "OK 1 IN_PROGRESS")
        system.pause("1")
        self.assertEqual(system.apply_once("r1", " FILL, 1, 4"), "OK 1 IN_PROGRESS")
        self.assertEqual((system.remaining("1"), system.status("1")), (6, "PAUSED"))

    def test_rejections_are_remembered(self):
        system = OrderSystem()
        self.assertEqual(system.apply_once("r1", "PAUSE,1"), "ERROR 1 UNKNOWN_ORDER")
        system.apply("PLACE,1,BUY,BTC,10")
        self.assertEqual(system.apply_once("r1", "PAUSE,1"), "ERROR 1 UNKNOWN_ORDER")
        self.assertEqual(system.apply_once("r2", "PAUSE,1"), "OK 1 PAUSED")

    def test_reused_request_id(self):
        system = OrderSystem()
        system.apply_once("r1", "PLACE,1,BUY,BTC,10")
        self.assertEqual(system.apply_once("r1", "CANCEL,1"), "ERROR - REQUEST_ID_REUSED")
        self.assertEqual(system.status("1"), "NEW")
        self.assertEqual(system.apply_once("r1", "PLACE,1,BUY,BTC,10"), "OK 1 NEW")


class TestApplyToSymbol(Base):
    def test_example_5(self):
        system = OrderSystem()
        for line in ("PLACE,b,BUY,BTC,1", "PLACE,x,BUY,ETH,1", "PLACE,a,SELL,BTC,1", "PAUSE,a"):
            system.apply(line)
        self.assertEqual(system.apply_to_symbol("PAUSE", "BTC"), ["b"])
        self.assertEqual(system.apply_to_symbol("RESUME", "BTC"), ["b", "a"])
        self.assertEqual(system.apply_to_symbol("CANCEL", "BTC"), ["b", "a"])
        self.assertEqual(system.apply_to_symbol("CANCEL", "BTC"), [])
        self.assertEqual(system.status("x"), "NEW")

    def test_partly_filled_orders_are_skipped_by_cancel(self):
        system = OrderSystem(fills=True)
        for line in ("PLACE,1,BUY,BTC,2", "PLACE,2,BUY,BTC,2", "FILL,1,1"):
            system.apply(line)
        self.assertEqual(system.apply_to_symbol("CANCEL", "BTC"), ["2"])
        self.assertEqual(system.status("1"), "IN_PROGRESS")

    def test_bad_action_and_unknown_symbol(self):
        self.assertReason("UNKNOWN_ACTION", OrderSystem().apply_to_symbol, "FILL", "BTC")
        self.assertEqual(OrderSystem().apply_to_symbol("PAUSE", "BTC"), [])


class TestRandom(Base):
    def test_against_replay(self):
        rng = random.Random(7)
        for trial in range(300):
            fills, partial = rng.random() < 0.8, rng.random() < 0.5
            system, model = OrderSystem(fills, partial), ReplayModel(fills, partial)
            for _ in range(60):
                order_id = str(rng.randrange(6))
                action = rng.choice(["PLACE", "PAUSE", "RESUME", "CANCEL", "FILL", "FILL", "ALL"])
                if action == "ALL":
                    if rng.random() < 0.3:
                        args = rng.choice(["PAUSE", "RESUME", "CANCEL"]), rng.choice(["BTC", "ETH"])
                        self.assertEqual(system.apply_to_symbol(*args), model.apply_to_symbol(*args))
                    continue
                line = f"{action},{order_id}"
                if action == "PLACE":
                    line += f",{rng.choice(['BUY', 'SELL'])},{rng.choice(['BTC', 'ETH'])},0.{rng.randint(1, 9)}"
                elif action == "FILL":
                    line += f",0.{rng.randint(1, 5)}"
                self.assertEqual(system.apply(line), model.apply(line), (trial, line))
            for number in range(6):
                if model.replay(str(number)):
                    self.assertEqual(system.status(str(number)), model.status(str(number)))

    def test_many_orders(self):
        lines = [f"{a},{i}{r}" for i in range(20000)
                 for a, r in (("PLACE", ",BUY,BTC,1"), ("PAUSE", ""), ("CANCEL", ""))]
        self.assertEqual(run_lines(lines)[-1], "OK 19999 CANCELED")


class TestAdversarial(Base):
    def test_rejected_lines_leave_no_trace_in_the_symbol_index(self):
        system = OrderSystem(fills=True)
        for line in ("PLACE,1,BUY,BTC,0", "PLACE,1,HOLD,BTC,1", "PLACE,1,BUY,BTC,1",
                     "PLACE,1,BUY,ETH,1", "FILL,1,1"):
            system.apply(line)
        for symbol in ("BTC", "ETH"):
            self.assertEqual(system.apply_to_symbol("CANCEL", symbol), [])
        self.assertEqual(system.status("1"), "COMPLETED")
        self.assertEqual(system._open, {})  # final orders must not slow later symbol actions

    def test_non_ascii_text_in_names_and_quantities(self):
        system = OrderSystem()
        self.assertEqual(system.apply("PLACE,\u0661,BUY,BTC,\uff11"), "ERROR \u0661 INVALID_QUANTITY")
        self.assertEqual(system.apply("PLACE,\u0661,BUY,BTC,1"), "OK \u0661 NEW")
        self.assertEqual(system.apply("PAUSE,1"), "ERROR 1 UNKNOWN_ORDER")
        self.assertEqual(system.apply("PAUSE,a\u00a0b"), "ERROR - MALFORMED")

    def test_paused_partial_fill_survives_many_cycles(self):
        system = OrderSystem(fills=True)
        system.place("1", "SELL", "BTC", "3")
        system.fill("1", "1")
        for _ in range(3):
            self.assertEqual(system.pause("1"), "PAUSED")
            self.assertReason("INVALID_TRANSITION", system.cancel, "1")
            self.assertEqual(system.resume("1"), "IN_PROGRESS")
        self.assertEqual(system.fill("1", "2"), "COMPLETED")


if __name__ == "__main__":
    unittest.main()
