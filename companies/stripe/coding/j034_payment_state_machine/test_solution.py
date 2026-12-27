"""Tests for j034: Payment state machine."""

import random
import time
import unittest
from collections import Counter

from solution import PaymentProcessor, parse_line, process_commands, process_lines


def create(pid, amount="100", payer="alice", payee="shop"):
    return ["CREATE", pid, payer, payee, amount]


def approve(pid, amount):
    return ["APPROVE", pid, "", "", amount]


def capture(pid, amount):
    return ["CAPTURE", pid, "", "", amount]


def cancel(pid):
    return ["CANCEL", pid, "", "", ""]


def refund(pid, amount):
    return ["REFUND", pid, "", "", amount]


def replay(log, pid, scope):
    """Rebuild (requested, approved, captured, refunded, canceled) from the log, or None."""
    found, requested, approved, captured, returned, canceled = False, 0, 0, 0, 0, False
    for name, other, amount in log:
        if name == "CANCEL" and scope == "all":
            if found and approved == 0:
                canceled = True
        elif other != pid:
            continue
        elif name == "CREATE":
            found, requested = True, amount
        elif name == "APPROVE":
            approved = amount
        elif name == "CAPTURE":
            captured += amount
        elif name == "REFUND":
            returned += amount
        else:
            canceled = True
    return (requested, approved, captured, returned, canceled) if found else None


def decide(log, name, pid, text, scope, repeat_partial):
    """Return (status, detail, amount) from a full replay, with no transition table."""
    amount = 0
    if name != "CANCEL":
        if text == "0":
            return "ERROR", "INVALID_AMOUNT", 0
        amount = int(text)
    view = replay(log, pid, scope)
    if name == "CREATE":
        return ("ERROR", "DUPLICATE_PAYMENT", 0) if view else ("OK", "CREATED", amount)
    if view is None:
        return "ERROR", "UNKNOWN_PAYMENT", 0
    requested, approved, captured, returned, canceled = view
    fresh = approved == 0 and not canceled
    wrong_state = ("ERROR", "INVALID_TRANSITION", 0)
    too_large = ("ERROR", "AMOUNT_TOO_LARGE", 0)
    if name == "CANCEL":
        if scope == "all":
            ids = {other for kind, other, _ in log if kind == "CREATE"}
            views = [replay(log, other, scope) for other in ids]
            return "OK", f"CANCELED {sum(v[1] == 0 and not v[4] for v in views)}", 0
        return ("OK", "CANCELED", 0) if fresh else wrong_state
    if name == "APPROVE":
        if not fresh:
            return wrong_state
        return too_large if amount > requested else ("OK", "APPROVED", amount)
    if name == "CAPTURE":
        if approved == 0 or captured == approved:
            return wrong_state
        left = approved - captured - amount
        if left < 0:
            return too_large
        if left == 0:
            return "OK", "SUCCEEDED", amount
        if captured > 0 and not repeat_partial:
            return wrong_state
        return "OK", "PARTIALLY_CAPTURED", amount
    # The command is REFUND.
    if approved == 0 or captured != approved or returned == captured:
        return wrong_state
    left = captured - returned - amount
    if left < 0:
        return too_large
    return "OK", "REFUNDED" if left == 0 else "PARTIALLY_REFUNDED", amount


def brute_force(commands, scope="one", repeat_partial=False, refunds=False):
    """Keep only a log of accepted commands and replay all of it before each command."""
    log = []
    output = []
    for name, pid, _, _, text in commands:
        if name == "REFUND" and not refunds:
            output.append(f"ERROR {pid} UNKNOWN_COMMAND")
            continue
        status, detail, amount = decide(log, name, pid, text, scope, repeat_partial)
        if status == "OK":
            log.append((name, pid, amount))
        output.append(f"{status} {pid} {detail}")
    return output


class ExampleTests(unittest.TestCase):
    def check(self, pairs):
        self.assertEqual(
            process_lines([line for line, _ in pairs]), [want for _, want in pairs]
        )

    def test_example_1_two_captures(self):
        self.check([
            ("CREATE p1 alice shop 100", "OK p1 CREATED"),
            ('APPROVE p1 "" "" 80', "OK p1 APPROVED"),
            ('CAPTURE p1 "" "" 30', "OK p1 PARTIALLY_CAPTURED"),
            ('CAPTURE p1 "" "" 50', "OK p1 SUCCEEDED"),
        ])

    def test_example_2_cancel(self):
        self.check([
            ("CREATE p1 alice shop 100", "OK p1 CREATED"),
            ("CREATE p2 bob shop 40", "OK p2 CREATED"),
            ('APPROVE p2 "" "" 40', "OK p2 APPROVED"),
            ('CANCEL p1 "" "" ""', "OK p1 CANCELED"),
            ('CANCEL p2 "" "" ""', "ERROR p2 INVALID_TRANSITION"),
            ('CANCEL p3 "" "" ""', "ERROR p3 UNKNOWN_PAYMENT"),
            ('APPROVE p1 "" "" 100', "ERROR p1 INVALID_TRANSITION"),
        ])

    def test_example_3_rejections_change_nothing(self):
        self.check([
            ("CREATE p1 alice shop 100", "OK p1 CREATED"),
            ('CAPTURE p1 "" "" 10', "ERROR p1 INVALID_TRANSITION"),
            ('APPROVE p1 "" "" 101', "ERROR p1 AMOUNT_TOO_LARGE"),
            ('APPROVE p1 "" "" 0', "ERROR p1 INVALID_AMOUNT"),
            ('APPROVE p1 "" "" 100', "OK p1 APPROVED"),
            ('CAPTURE p1 "" "" 60', "OK p1 PARTIALLY_CAPTURED"),
            ('CAPTURE p1 "" "" 41', "ERROR p1 AMOUNT_TOO_LARGE"),
            ('CAPTURE p1 "" "" 20', "ERROR p1 INVALID_TRANSITION"),
            ('CAPTURE p1 "" "" 40', "OK p1 SUCCEEDED"),
        ])

    def test_example_4_broken_input(self):
        self.check([
            ("CREATE p1 alice shop", "ERROR - MALFORMED_COMMAND"),
            ('CREATE p1 "" shop 100', "ERROR p1 MALFORMED_COMMAND"),
            ("CREATE p1 alice shop 1.5", "ERROR p1 INVALID_AMOUNT"),
            ('VOID p1 "" "" ""', "ERROR p1 UNKNOWN_COMMAND"),
        ])


class ParsingTests(unittest.TestCase):
    def test_quotes(self):
        self.assertEqual(parse_line('CANCEL p1 "" "" ""'), ["CANCEL", "p1", "", "", ""])
        self.assertEqual(
            parse_line('CREATE  p1\t"Ann Lee" "The Shop" 5\n'),
            ["CREATE", "p1", "Ann Lee", "The Shop", "5"],
        )

    def test_ordinary_punctuation(self):
        self.assertEqual(
            parse_line("CREATE p#1 O'Brien a\\b 5"), ["CREATE", "p#1", "O'Brien", "a\\b", "5"]
        )

    def test_open_quote(self):
        with self.assertRaises(ValueError):
            parse_line('CREATE p1 "Ann shop 5')
        self.assertEqual(process_lines(['CREATE p1 "Ann shop 5']), ["ERROR - MALFORMED_COMMAND"])

    def test_blank_lines_and_empty_input(self):
        self.assertEqual(process_lines([]), [])
        self.assertEqual(process_commands([]), [])
        self.assertEqual(process_lines(["", "  \n", "CREATE p1 a b 5"]), ["OK p1 CREATED"])


class ValidationTests(unittest.TestCase):
    def one(self, fields):
        return process_commands([fields])[0]

    def test_field_count_and_types(self):
        for fields in ([], ["CREATE"], create("p1") + [""], "ABCDE", ["CREATE", "p1", "a", "b", 5],
                       None, 5, {"CREATE", "p1", "a", "b", "5"}):
            with self.subTest(fields=fields):
                self.assertEqual(self.one(fields), "ERROR - MALFORMED_COMMAND")

    def test_ids(self):
        for pid in ("", " ", "a b", "a\n"):
            with self.subTest(pid=pid):
                self.assertEqual(self.one(create(pid)), "ERROR - MALFORMED_COMMAND")
                self.assertEqual(self.one(["VOID", pid, "", "", ""]), "ERROR - UNKNOWN_COMMAND")
        self.assertEqual(self.one(create("-")), "OK - CREATED")
        self.assertEqual(self.one(create("a\u00a0b")), "ERROR - MALFORMED_COMMAND")
        self.assertEqual(self.one(tuple(create("p1"))), "OK p1 CREATED")

    def test_shape_of_an_unknown_command_is_not_checked(self):
        self.assertEqual(self.one(["VOID", "p1", "a", "", "-1"]), "ERROR p1 UNKNOWN_COMMAND")
        self.assertEqual(self.one(["", "p1", "", "", ""]), "ERROR p1 UNKNOWN_COMMAND")

    def test_placeholders(self):
        bad = [
            ["CREATE", "p1", "a", "", "5"],
            ["APPROVE", "p1", "a", "", "5"],
            ["CAPTURE", "p1", "", "b", "5"],
            ["CANCEL", "p1", "", "", "5"],
        ]
        for fields in bad:
            with self.subTest(fields=fields):
                self.assertEqual(self.one(fields), "ERROR p1 MALFORMED_COMMAND")

    def test_amounts(self):
        bad = ["", "0", "000", "-5", "+5", " 5", "5 ", "1_0", "1.0", "\u0665", "\u00b2", "9" * 19]
        for text in bad:
            with self.subTest(text=text):
                self.assertEqual(self.one(create("p1", text)), "ERROR p1 INVALID_AMOUNT")
        for text in ("1", "007", "9" * 18):
            with self.subTest(text=text):
                self.assertEqual(self.one(create("p1", text)), "OK p1 CREATED")

    def test_command_name_is_case_sensitive(self):
        self.assertEqual(self.one(["create", "p1", "a", "b", "5"]), "ERROR p1 UNKNOWN_COMMAND")

    def test_reason_order(self):
        machine = PaymentProcessor()
        machine.execute(create("p1"))
        # The shape comes before the amount, and the amount comes before the lookup.
        self.assertEqual(
            machine.execute(["APPROVE", "p9", "x", "", "0"]), "ERROR p9 MALFORMED_COMMAND"
        )
        self.assertEqual(machine.execute(approve("p9", "0")), "ERROR p9 INVALID_AMOUNT")
        self.assertEqual(machine.execute(create("p1", "x")), "ERROR p1 INVALID_AMOUNT")
        # A state that never accepts the command comes before the size of the amount.
        self.assertEqual(machine.execute(capture("p1", "999")), "ERROR p1 INVALID_TRANSITION")
        machine.execute(cancel("p1"))
        self.assertEqual(machine.execute(approve("p1", "999")), "ERROR p1 INVALID_TRANSITION")

    def test_bad_option(self):
        for scope in ("", "ALL", "each"):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                PaymentProcessor(cancel_scope=scope)


class StateTests(unittest.TestCase):
    def test_duplicate_id_even_after_cancel(self):
        self.assertEqual(
            process_commands([create("p1"), create("p1", "5"), cancel("p1"), create("p1")]),
            [
                "OK p1 CREATED",
                "ERROR p1 DUPLICATE_PAYMENT",
                "OK p1 CANCELED",
                "ERROR p1 DUPLICATE_PAYMENT",
            ],
        )

    def test_finished_payment_accepts_nothing(self):
        machine = PaymentProcessor()
        for fields in (create("p1"), approve("p1", "100"), capture("p1", "100")):
            machine.execute(fields)
        for fields in (approve("p1", "1"), capture("p1", "1"), cancel("p1")):
            self.assertEqual(machine.execute(fields), "ERROR p1 INVALID_TRANSITION")

    def test_payment_view(self):
        machine = PaymentProcessor()
        for fields in (create("p1"), approve("p1", "80"), capture("p1", "30")):
            machine.execute(fields)
        want = {
            "payer": "alice",
            "payee": "shop",
            "state": "PARTIALLY_CAPTURED",
            "amount": 100,
            "approved": 80,
            "captured": 30,
            "refunded": 0,
        }
        self.assertEqual(machine.payment("p1"), want)
        # Rejected commands leave every field as it was.
        for fields in (capture("p1", "51"), capture("p1", "20"), approve("p1", "9"), cancel("p1")):
            self.assertTrue(machine.execute(fields).startswith("ERROR"))
        self.assertEqual(machine.payment("p1"), want)
        # The caller cannot change the stored payment through the returned dictionary.
        machine.payment("p1")["state"] = "SUCCEEDED"
        self.assertEqual(machine.payment("p1"), want)

    def test_largest_amounts_stay_exact(self):
        # A float cannot tell these amounts apart.
        top = 10**18 - 1
        got = process_commands([
            create("p1", str(top)), approve("p1", str(top)), capture("p1", str(top - 1)),
            capture("p1", "2"), capture("p1", "1"),
        ])
        self.assertEqual(got[2:], [
            "OK p1 PARTIALLY_CAPTURED", "ERROR p1 AMOUNT_TOO_LARGE", "OK p1 SUCCEEDED",
        ])

    def test_payment_view_unknown_id(self):
        machine = PaymentProcessor()
        machine.execute(create("p1", "0"))
        with self.assertRaises(ValueError):
            machine.payment("p1")


class VariantTests(unittest.TestCase):
    def test_cancel_all(self):
        machine = PaymentProcessor(cancel_scope="all")
        for fields in (create("p1"), create("p2"), create("p3"), approve("p3", "5")):
            machine.execute(fields)
        self.assertEqual(machine.execute(cancel("p9")), "ERROR p9 UNKNOWN_PAYMENT")
        self.assertEqual(machine.execute(cancel("p3")), "OK p3 CANCELED 2")
        self.assertEqual(machine.execute(cancel("p1")), "OK p1 CANCELED 0")
        states = [machine.payment(pid)["state"] for pid in ("p1", "p2", "p3")]
        self.assertEqual(states, ["CANCELED", "CANCELED", "APPROVED"])
        machine.execute(create("p4"))
        self.assertEqual(machine.execute(cancel("p1")), "OK p1 CANCELED 1")

    def test_repeat_partial(self):
        machine = PaymentProcessor(repeat_partial=True)
        machine.execute(create("p1", "10"))
        machine.execute(approve("p1", "4"))
        got = [machine.execute(capture("p1", text)) for text in ("1", "1", "3", "1", "1", "1")]
        self.assertEqual(got, [
            "OK p1 PARTIALLY_CAPTURED",
            "OK p1 PARTIALLY_CAPTURED",
            "ERROR p1 AMOUNT_TOO_LARGE",
            "OK p1 PARTIALLY_CAPTURED",
            "OK p1 SUCCEEDED",
            "ERROR p1 INVALID_TRANSITION",
        ])

    def test_options_do_not_leak(self):
        PaymentProcessor(repeat_partial=True, refunds=True)
        got = process_commands([
            create("p1", "10"), approve("p1", "9"), capture("p1", "1"), capture("p1", "1"),
            capture("p1", "8"), refund("p1", "1"),
        ])
        self.assertEqual(got[3], "ERROR p1 INVALID_TRANSITION")
        self.assertEqual(got[4:], ["OK p1 SUCCEEDED", "ERROR p1 UNKNOWN_COMMAND"])

    def test_refunds_and_totals(self):
        machine = PaymentProcessor(refunds=True)
        self.assertEqual(machine.payee_totals(), {})
        steps = [
            (create("p1", "10"), "OK p1 CREATED"),
            (approve("p1", "8"), "OK p1 APPROVED"),
            (capture("p1", "3"), "OK p1 PARTIALLY_CAPTURED"),
            (refund("p1", "1"), "ERROR p1 INVALID_TRANSITION"),
            (capture("p1", "5"), "OK p1 SUCCEEDED"),
            (refund("p1", "9"), "ERROR p1 AMOUNT_TOO_LARGE"),
            (refund("p1", "2"), "OK p1 PARTIALLY_REFUNDED"),
            (refund("p1", "1"), "OK p1 PARTIALLY_REFUNDED"),
            (create("p2", "7", payee="shop"), "OK p2 CREATED"),
            (create("p3", "7", payee="cafe"), "OK p3 CREATED"),
            (approve("p2", "7"), "OK p2 APPROVED"),
            (capture("p2", "4"), "OK p2 PARTIALLY_CAPTURED"),
        ]
        for fields, want in steps:
            self.assertEqual(machine.execute(fields), want)
        self.assertEqual(machine.payee_totals(), {"shop": 9, "cafe": 0})
        self.assertEqual(machine.execute(refund("p1", "4")), "OK p1 PARTIALLY_REFUNDED")
        self.assertEqual(machine.execute(refund("p1", "1")), "OK p1 REFUNDED")
        self.assertEqual(machine.execute(refund("p1", "1")), "ERROR p1 INVALID_TRANSITION")
        self.assertEqual(machine.payee_totals(), {"shop": 4, "cafe": 0})


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(34)
        makers = [create, approve, capture, capture, refund]
        seen = Counter()
        for _ in range(1500):
            commands = []
            if rng.random() < 0.5:
                # Random commands alone almost never finish a payment, so help half of the runs.
                cents = str(rng.randint(1, 6))
                commands = [create("a", "6"), approve("a", cents), capture("a", cents)]
            for _ in range(rng.randint(1, 25)):
                pid = rng.choice(["a", "b", "c"])
                if rng.random() < 0.12:
                    commands.append(cancel(pid))
                else:
                    commands.append(rng.choice(makers)(pid, str(rng.randint(0, 6))))
            scope = rng.choice(["one", "all"])
            repeat, refunds = rng.random() < 0.5, rng.random() < 0.7
            machine = PaymentProcessor(scope, repeat, refunds)
            got = [machine.execute(fields) for fields in commands]
            seen.update(line.split()[2] for line in got)
            self.assertEqual(
                got,
                brute_force(commands, scope, repeat, refunds),
                (scope, repeat, refunds, commands),
            )
            self.assertEqual(process_commands(commands), brute_force(commands))
        # Every state and every reason that these commands can cause must really occur.
        for word in (
            "CREATED", "APPROVED", "PARTIALLY_CAPTURED", "SUCCEEDED", "CANCELED",
            "PARTIALLY_REFUNDED", "REFUNDED", "UNKNOWN_COMMAND", "INVALID_AMOUNT",
            "DUPLICATE_PAYMENT", "UNKNOWN_PAYMENT", "INVALID_TRANSITION", "AMOUNT_TOO_LARGE",
        ):
            self.assertGreater(seen[word], 20, word)

    def test_many_cancels(self):
        machine = PaymentProcessor(cancel_scope="all")
        start = time.perf_counter()
        for number in range(50_000):
            machine.execute(create(f"p{number}"))
            self.assertEqual(machine.execute(cancel("p0")), "OK p0 CANCELED 1")
        self.assertLess(time.perf_counter() - start, 5)


if __name__ == "__main__":
    unittest.main()
