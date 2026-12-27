"""Tests for j003. They import only from the module named solution."""

import json
import random
import unittest

from solution import (
    build_post,
    distribute_payment,
    make_run_id,
    reconcile_by_reference,
    reconcile_over_http,
    reconcile_payment,
    reconcile_with_currency,
)


def matched(payment_id, amount, invoice_id, due):
    return f"Payment {payment_id} paid {amount} for invoice {invoice_id} due on {due}"


def unmatched(payment_id):
    return f"Payment {payment_id} could not be matched to any invoice"


def brute_choice(amount, reference, rows, forgiveness, currency=None, strict=False):
    """Run one separate scan per rule. A row is (id, due, amount, currency)."""

    def same(row):
        return currency is None or row[3] == currency

    rules = [
        lambda row: row[0] == reference,
        lambda row: row[2] == amount and (same(row) or not strict),
        lambda row: amount - forgiveness <= row[2] <= amount + forgiveness
        and (same(row) or not strict),
    ]
    for rule in rules:
        hits = [row for row in rows if rule(row)]
        home = [row for row in hits if same(row)]
        hits = home or hits
        if hits:
            earliest = sorted(row[1] for row in hits)[0]
            return next(row for row in hits if row[1] == earliest)
    return None


class SourceAndTableExamples(unittest.TestCase):
    def test_1_fee_is_forgiven(self):
        got = reconcile_payment("pay1, 98, March fee", ["inv1, 2026-03-01, 100"], 2)
        self.assertEqual(got, matched("pay1", 98, "inv1", "2026-03-01"))

    def test_2_no_forgiveness_by_default(self):
        got = reconcile_payment("pay1, 98, March fee", ["inv1, 2026-03-01, 100"])
        self.assertEqual(got, unmatched("pay1"))

    def test_3_reference_with_commas_and_mixed_case(self):
        rows = ["inv-b, 2026-01-01, 500", "INV-b, 2026-06-01, 900"]
        got = reconcile_payment("pay2, 500, Hosting, June, Paying For: INV-b", rows)
        self.assertEqual(got, matched("pay2", 500, "INV-b", "2026-06-01"))

    def test_4_earliest_date_among_equal_amounts(self):
        rows = ["a, 2026-05-01, 700", "b, 2026-02-01, 700"]
        self.assertEqual(
            reconcile_payment("pay3, 700, thanks", rows), matched("pay3", 700, "b", "2026-02-01")
        )

    def test_5_exact_beats_older_tolerance_match(self):
        rows = ["old, 2025-01-01, 995", "new, 2026-12-01, 1000"]
        for order in (rows, rows[::-1]):
            self.assertEqual(
                reconcile_payment("pay4, 1000, thanks", order, 5),
                matched("pay4", 1000, "new", "2026-12-01"),
            )

    def test_6_short_payment(self):
        self.assertEqual(reconcile_payment("pay5", ["a, 2026-05-01, 700"], 10), unmatched("pay5"))


class MatchingRules(unittest.TestCase):
    def test_id_beats_exact_and_tolerance(self):
        rows = ["x, 2020-01-01, 100", "y, 2020-01-01, 101", "z, 2030-01-01, 9999"]
        for order in (rows, rows[::-1]):
            self.assertEqual(
                reconcile_payment("p, 100, paying off: z", order, 5),
                matched("p", 100, "z", "2030-01-01"),
            )

    def test_unknown_reference_falls_through(self):
        rows = ["a, 2026-01-01, 100", "b, 2026-01-01, 205"]
        self.assertEqual(
            reconcile_payment("p, 100, paying for: nope", rows), matched("p", 100, "a", "2026-01-01")
        )
        self.assertEqual(
            reconcile_payment("p, 200, paying for: nope", rows, 5),
            matched("p", 200, "b", "2026-01-01"),
        )

    def test_tolerance_boundary_on_both_sides(self):
        for amount, hit in ((94, False), (95, True), (105, True), (106, False)):
            want = matched("p", 100, "a", "2026-01-01") if hit else unmatched("p")
            self.assertEqual(reconcile_payment("p, 100, m", [f"a, 2026-01-01, {amount}"], 5), want)

    def test_tolerance_takes_earliest_and_not_closest(self):
        rows = ["close, 2026-02-01, 101", "early, 2026-01-01, 105"]
        self.assertEqual(
            reconcile_payment("p, 100, m", rows, 5), matched("p", 100, "early", "2026-01-01")
        )

    def test_full_tie_keeps_input_order(self):
        rows = ["zeta, 2026-01-01, 100", "alpha, 2026-01-01, 100"]
        self.assertEqual(
            reconcile_payment("p, 100, m", rows), matched("p", 100, "zeta", "2026-01-01")
        )
        near = ["zeta, 2026-01-01, 103", "alpha, 2026-01-01, 101"]
        self.assertEqual(
            reconcile_payment("p, 100, m", near, 3), matched("p", 100, "zeta", "2026-01-01")
        )

    def test_repeated_id_takes_earliest_date(self):
        rows = ["a, 2026-03-01, 1", "a, 2026-01-01, 2", "a, 2026-02-01, 100"]
        for call in (reconcile_payment, reconcile_by_reference):
            self.assertEqual(
                call("p, 100, paying for: a", rows), matched("p", 100, "a", "2026-01-01")
            )

    def test_negative_forgiveness(self):
        with self.assertRaises(ValueError):
            reconcile_payment("p, 100, m", [], -1)
        with self.assertRaises(ValueError):
            reconcile_with_currency("p, 100, USD, m", [], -1)

    def test_tolerance_larger_than_the_payment(self):
        rows = ["b, 2026-01-02, 0", "a, 2026-01-02, 13", "c, 2026-01-01, 14"]
        self.assertEqual(
            reconcile_payment("p, 3, m", rows, 10), matched("p", 3, "b", "2026-01-02")
        )

    def test_dates_across_years_and_leap_days(self):
        rows = ["bad, 2023-02-29, 5", "late, 2024-02-29, 5", "early, 2023-12-31, 5"]
        self.assertEqual(
            reconcile_payment("p, 5, m", rows), matched("p", 5, "early", "2023-12-31")
        )
        self.assertEqual(
            reconcile_payment("p, 5, m", rows[:2]), matched("p", 5, "late", "2024-02-29")
        )

    def test_no_invoices(self):
        self.assertEqual(reconcile_payment("p, 100, paying for: a", [], 5), unmatched("p"))


class Parsing(unittest.TestCase):
    ROWS = ["a, 2026-01-01, 100"]

    def test_marker_spellings(self):
        for memo in ("paying for:a", "PAYING OFF:   a  ", "note, x, pAyInG fOr: a"):
            self.assertEqual(
                reconcile_payment(f"p, 7, {memo}", self.ROWS), matched("p", 7, "a", "2026-01-01")
            )
        for memo in ("paying  for: a", "paying for : a", "paying: a", "a", "paying for:"):
            self.assertEqual(reconcile_payment(f"p, 7, {memo}", self.ROWS), unmatched("p"))

    def test_letters_that_grow_when_lowercased(self):
        # This capital letter becomes two characters in lower case.
        memo = "\u0130\u0130\u0130 paying for: a"
        self.assertEqual(
            reconcile_payment(f"p, 7, {memo}", self.ROWS), matched("p", 7, "a", "2026-01-01")
        )

    def test_id_case_matters(self):
        self.assertEqual(reconcile_payment("p, 7, paying for: A", self.ROWS), unmatched("p"))

    def test_text_after_the_id_is_part_of_it(self):
        self.assertEqual(
            reconcile_payment("p, 7, paying for: a, thanks", self.ROWS), unmatched("p")
        )

    def test_first_marker_counts(self):
        # The reference is "q, paying for: a", and no invoice has that ID.
        self.assertEqual(
            reconcile_payment("p, 7, paying for: q, paying for: a", self.ROWS), unmatched("p")
        )

    def test_missing_memo_still_matches_amount(self):
        self.assertEqual(
            reconcile_payment("p, 100", self.ROWS), matched("p", 100, "a", "2026-01-01")
        )

    def test_malformed_payments_do_not_raise(self):
        self.assertEqual(reconcile_payment("", self.ROWS, 5), unmatched(""))
        bad = ["", "abc", "-100", "+100", "1.00", "1e2", "\u0661\u0660\u0660", "\u00b2", "9" * 5000]
        for amount in bad:
            line = f"p, {amount}, paying for: a"
            self.assertEqual(reconcile_payment(line, self.ROWS, 5), unmatched("p"), amount[:9])
        self.assertEqual(reconcile_payment("p, paying for: a", self.ROWS), unmatched("p"))

    def test_malformed_invoices_are_skipped(self):
        bad = [
            "",
            "a",
            "a, 2020-01-01",
            "a, 2020-01-01, 100, extra",
            ", 2020-01-01, 100",
            "a, 2020-1-1, 100",
            "a, 20200101, 100",
            "a, 2020-02-30, 100",
            "a, \u0662020-01-01, 100",
            "a, 2020-01-01, -100",
            "a, 2020-01-01, ten",
        ]
        self.assertEqual(reconcile_payment("p, 100, paying for: a", bad, 5), unmatched("p"))
        self.assertEqual(
            reconcile_payment("p, 100, m", bad + self.ROWS), matched("p", 100, "a", "2026-01-01")
        )

    def test_empty_reference_is_not_an_id(self):
        self.assertEqual(
            reconcile_payment("p, 1, paying for: ", [", 2020-01-01, 9"]), unmatched("p")
        )

    def test_zero_amount(self):
        rows = ["z, 2026-01-01, 0"]
        self.assertEqual(reconcile_payment("p, 0, m", rows), matched("p", 0, "z", "2026-01-01"))


class ByReference(unittest.TestCase):
    def test_id_only(self):
        rows = ["a, 2026-01-01, 100", "b, 2026-02-01, 7"]
        self.assertEqual(
            reconcile_by_reference("p, 100, paying for: b", rows),
            matched("p", 100, "b", "2026-02-01"),
        )
        self.assertEqual(reconcile_by_reference("p, 100, m", rows), unmatched("p"))
        self.assertEqual(reconcile_by_reference("p", rows), unmatched("p"))


class WithCurrency(unittest.TestCase):
    def test_same_currency_beats_older_date(self):
        rows = ["e, 2025-01-01, 100, EUR", "u, 2026-01-01, 100, usd"]
        self.assertEqual(
            reconcile_with_currency("p, 100, USD, m", rows), matched("p", 100, "u", "2026-01-01")
        )

    def test_level_still_comes_before_currency(self):
        rows = ["u, 2025-01-01, 101, USD", "e, 2026-01-01, 100, EUR"]
        self.assertEqual(
            reconcile_with_currency("p, 100, USD, m", rows, 5), matched("p", 100, "e", "2026-01-01")
        )
        self.assertEqual(
            reconcile_with_currency("p, 100, USD, m", rows, 5, require_same_currency=True),
            matched("p", 100, "u", "2025-01-01"),
        )

    def test_id_wins_in_any_currency(self):
        rows = ["u, 2025-01-01, 100, USD", "e, 2026-01-01, 9, EUR"]
        self.assertEqual(
            reconcile_with_currency("p, 100, USD, x, paying for: e", rows, 0, True),
            matched("p", 100, "e", "2026-01-01"),
        )

    def test_malformed(self):
        rows = ["a, 2026-01-01, 100", "b, 2026-01-01, 100, "]
        self.assertEqual(reconcile_with_currency("p, 100, USD, m", rows), unmatched("p"))
        good = ["a, 2026-01-01, 100, USD"]
        for line in ("p", "p, 100", "p, 100, , m", "p, x, USD, m"):
            self.assertEqual(reconcile_with_currency(line, good), unmatched("p"))

    def test_full_tie_keeps_input_order(self):
        rows = ["z, 2026-01-01, 100, USD", "a, 2026-01-01, 100, USD"]
        self.assertEqual(
            reconcile_with_currency("p, 100, USD, m", rows), matched("p", 100, "z", "2026-01-01")
        )


class Distribute(unittest.TestCase):
    ROWS = ["a, 2026-03-01, 100", "b, 2026-01-01, 50", "c, 2026-02-01, 70"]

    def test_by_date_with_partial_last(self):
        self.assertEqual(distribute_payment("p, 130, m", self.ROWS), ([("b", 50), ("c", 70), ("a", 10)], 0))

    def test_exact_finish_adds_no_zero_share(self):
        self.assertEqual(distribute_payment("p, 120, m", self.ROWS), ([("b", 50), ("c", 70)], 0))

    def test_named_invoice_first(self):
        self.assertEqual(
            distribute_payment("p, 130, paying for: a", self.ROWS), ([("a", 100), ("b", 30)], 0)
        )

    def test_leftover(self):
        self.assertEqual(
            distribute_payment("p, 225, m", self.ROWS), ([("b", 50), ("c", 70), ("a", 100)], 5)
        )

    def test_edges(self):
        self.assertEqual(distribute_payment("p, 0, m", self.ROWS), ([], 0))
        self.assertEqual(distribute_payment("p", self.ROWS), ([], 0))
        self.assertEqual(distribute_payment("p, 9, m", []), ([], 9))
        rows = ["z, 2020-01-01, 0", "y, 2026-01-01, 5", "x, 2026-01-01, 5"]
        self.assertEqual(distribute_payment("p, 7, m", rows), ([("y", 5), ("x", 2)], 0))


class RandomizedAgainstBruteForce(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(20261226)

    def make_rows(self):
        rng = self.rng
        return [
            (
                rng.choice("abcdef"),
                f"2026-{rng.randint(1, 3):02d}-{rng.randint(9, 11):02d}",
                rng.randint(0, 12),
                rng.choice(["USD", "EUR"]),
            )
            for _ in range(rng.randint(0, 7))
        ]

    def test_matching(self):
        for _ in range(6000):
            rows = self.make_rows()
            amount, slack = self.rng.randint(0, 12), self.rng.randint(0, 4)
            reference = self.rng.choice(["", "a", "b", "q"])
            memo = f"note, paying for: {reference}" if reference else "note, none"

            lines = [f"{r[0]}, {r[1]}, {r[2]}" for r in rows]
            pick = brute_choice(amount, reference, rows, slack)
            want = matched("p", amount, pick[0], pick[1]) if pick else unmatched("p")
            self.assertEqual(reconcile_payment(f"p, {amount}, {memo}", lines, slack), want)

            strict = self.rng.random() < 0.5
            lines = [f"{r[0]}, {r[1]}, {r[2]}, {r[3]}" for r in rows]
            pick = brute_choice(amount, reference, rows, slack, "USD", strict)
            want = matched("p", amount, pick[0], pick[1]) if pick else unmatched("p")
            got = reconcile_with_currency(f"p, {amount}, USD, {memo}", lines, slack, strict)
            self.assertEqual(got, want)

    def test_distribution_one_cent_at_a_time(self):
        for _ in range(3000):
            rows = self.make_rows()
            amount = self.rng.randint(0, 40)
            owed = [row[2] for row in rows]
            shares, order, left = {}, [], amount
            while left and any(owed):
                due = [i for i in range(len(rows)) if owed[i]]
                named = [i for i in due if rows[i][0] == "a"]
                pick = min(named or due, key=lambda i: (rows[i][1], i))
                if pick not in shares:
                    order.append(pick)
                    shares[pick] = 0
                shares[pick] += 1
                owed[pick] -= 1
                left -= 1
            want = ([(rows[i][0], shares[i]) for i in order], left)
            lines = [f"{r[0]}, {r[1]}, {r[2]}" for r in rows]
            self.assertEqual(distribute_payment(f"p, {amount}, paying off: a", lines), want)


class FakeServer:
    """Reply from a script, and remember each request."""

    def __init__(self, script):
        self.script = list(script)
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        reply = self.script.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class Integration(unittest.TestCase):
    TEXT = "inv1, 2026-03-01, 100\ninv2, 2026-01-01, 100"
    ROWS = (200, json.dumps({"invoices": TEXT.split("\n")}).encode())
    WANT = "Payment p paid 98 for invoice inv2 due on 2026-01-01"

    def run_flow(self, server, **extra):
        return reconcile_over_http(
            "http://test.invalid/v1/", "test-token", "p, 98, m", self.TEXT, server, 2, **extra
        )

    def test_run_id(self):
        first = make_run_id("p, 1, m", "text", 0)
        self.assertRegex(first, r"\A[0-9a-f]{32}\Z")
        self.assertEqual(first, make_run_id("p, 1, m", "text"))
        others = {
            make_run_id("p, 1, m", "text", 1),
            make_run_id("p, 1, mt", "ext"),
            make_run_id("p, 2, m", "text"),
        }
        self.assertEqual(len(others | {first}), 4)

    def test_build_post(self):
        request = build_post("http://test.invalid/x", "tok", b"body", "text/csv", "run", "upload")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.full_url, "http://test.invalid/x")
        self.assertEqual(request.data, b"body")
        headers = {name.lower(): value for name, value in request.header_items()}
        self.assertEqual(headers["authorization"], "Bearer tok")
        self.assertEqual(headers["content-type"], "text/csv")
        self.assertEqual(headers["reconciliation-id"], "run")
        self.assertEqual(headers["idempotency-key"], "run:upload")
        for empty in ("", "  "):
            with self.assertRaises(ValueError):
                build_post("http://test.invalid/x", empty, b"", "text/csv", "run", "upload")

    def test_happy_flow(self):
        server = FakeServer([self.ROWS, (201, b"{}")])
        self.assertEqual(self.run_flow(server), self.WANT)
        upload, report = server.requests
        self.assertEqual(upload.full_url, "http://test.invalid/v1/invoices")
        self.assertEqual(upload.data, self.TEXT.encode())
        self.assertEqual(report.full_url, "http://test.invalid/v1/reconciliations")
        run_id = make_run_id("p, 98, m", self.TEXT, 2)
        self.assertEqual(
            json.loads(report.data),
            {"reconciliation_id": run_id, "payment": "p, 98, m", "result": self.WANT},
        )
        sent = [{k.lower(): v for k, v in r.header_items()} for r in server.requests]
        self.assertEqual([h["reconciliation-id"] for h in sent], [run_id, run_id])
        self.assertEqual([h["idempotency-key"] for h in sent], [f"{run_id}:upload", f"{run_id}:result"])
        self.assertEqual([h["content-type"] for h in sent], ["text/csv", "application/json"])

    def test_retry_repeats_the_same_key(self):
        server = FakeServer([(500, b""), OSError("lost"), self.ROWS, (503, b""), (200, b"{}")])
        self.assertEqual(self.run_flow(server), self.WANT)
        keys = [
            {k.lower(): v for k, v in r.header_items()}["idempotency-key"].split(":")[1]
            for r in server.requests
        ]
        self.assertEqual(keys, ["upload"] * 3 + ["result"] * 2)

    def test_failures(self):
        server = FakeServer([(500, b"")] * 5)
        with self.assertRaises(RuntimeError):
            self.run_flow(server)
        self.assertEqual(len(server.requests), 3)
        for status in (301, 401, 499):
            server = FakeServer([(status, b"")] * 5)
            with self.assertRaises(RuntimeError):
                self.run_flow(server)
            self.assertEqual(len(server.requests), 1)
        with self.assertRaises(ValueError):
            self.run_flow(FakeServer([]), max_attempts=0)


if __name__ == "__main__":
    unittest.main()
