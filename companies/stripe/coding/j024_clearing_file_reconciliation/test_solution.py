"""Tests for j024. The fake service below checks the contract on its own."""

import json
import random
import re
import tempfile
import threading
import unittest
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from solution import (
    ApiError,
    BankRecord,
    ClearingClient,
    ClearingEntry,
    CurrencySummary,
    Dispute,
    NetworkError,
    Payment,
    Request,
    Response,
    Validation,
    apply_disputes,
    build_entries,
    format_clearing_file,
    format_payments,
    http_transport,
    load_payments,
    parse_clearing_file,
    parse_payments,
    reconcile_by_id,
    reconcile_by_time,
    report_payload,
    run_reconciliation,
    summarize,
)

SAMPLE = """[
  {"merchant": "acct_707", "amt": 91088, "currency": "usd"},
  {"merchant": "acct_707", "amt": 77855, "currency": "usd"}
]"""
BATCH = 1764547200  # 2025-12-01 00:00:00 UTC
SAMPLE_FILE = (
    "txn000000001,20251201000000,000000091088,usd\n"
    "txn000000002,20251201000000,000000077855,usd\n"
)


def entry(name, amount=100, time=1000, currency="usd"):
    return ClearingEntry(name, time, amount, currency)


def bank(name, amount=100, time=1000, currency="usd", txn=None):
    return BankRecord(name, time, amount, currency, txn)


def ids(result):
    """Reduce a reconciliation to plain names."""
    return (
        [(p.entry.transaction_id, p.record.bank_id) for p in result.matched],
        [(p.entry.transaction_id, p.record.bank_id) for p in result.mismatched],
        [e.transaction_id for e in result.missing_in_bank],
        [r.bank_id for r in result.unexpected_in_bank],
    )


class FakeService:
    """A strict clearing service. `faults` maps a path to scripted failures.

    A fault is a status code, "lost" (no request arrives) or "cut" (the
    request is processed and the answer is lost).
    """

    LINE = re.compile(r"[!-+\--~]{1,12} *,[0-9]{14},[0-9]{12},[a-z]{3}\Z")

    def __init__(self, transactions=(), disputes=(), faults=None):
        self.transactions = list(transactions)
        self.dispute_rows = list(disputes)
        self.faults = {k: list(v) for k, v in (faults or {}).items()}
        self.calls = []
        self.files = {}
        self.reports = []
        self.logins = 0
        self.overrides = {}

    def __call__(self, request):
        self.calls.append(request)
        queue = self.faults.get(request.path, [])
        fault = queue.pop(0) if queue else None
        if fault == "lost":
            raise NetworkError("lost")
        if isinstance(fault, int):
            return Response(fault, "scripted")
        reply = self.answer(request)
        if fault == "cut":
            raise NetworkError("cut")
        return reply

    def answer(self, request):
        if request.path in self.overrides:
            return self.overrides[request.path]
        if request.path == "/login":
            if json.loads(request.body) != {"client_id": "me", "secret": "test"}:
                return Response(401, "bad login")
            self.logins += 1
            return self.ok({"api_key": f"key{self.logins}"})
        if request.headers.get("Authorization") != f"Bearer key{self.logins}":
            return Response(401, "bad key")
        route = (request.method, request.path)
        if route == ("POST", "/submit_clearing_file"):
            lines = request.body.split("\n")
            if lines.pop() != "" or not lines:
                return Response(400, "bad end")
            if any(len(x) != 44 or not self.LINE.match(x) for x in lines):
                return Response(400, "bad line")
            key = request.headers["Idempotency-Key"]
            file_id = self.files.setdefault(key, f"file{len(self.files) + 1}")
            return self.ok(
                {"status": "accepted", "file_id": file_id, "record_count": len(lines)}
            )
        if route == ("GET", "/get_bank_account_transactions"):
            return self.ok({"transactions": self.transactions})
        if route == ("GET", "/get_disputes"):
            return self.ok({"disputes": self.dispute_rows})
        if route == ("POST", "/validate_reconciliation_report"):
            self.reports.append(json.loads(request.body))
            return self.ok({"valid": True, "errors": []})
        return Response(404, "no route")

    @staticmethod
    def ok(value):
        return Response(200, json.dumps(value))

    def count(self, path):
        return sum(call.path == path for call in self.calls)


def make_client(service, sleeps=None, **options):
    record = (sleeps if sleeps is not None else []).append
    return ClearingClient(service, "me", "test", sleep=record, **options)


def bank_row(bank_id, txn, amount, time="20251201000500", currency="usd"):
    return {
        "bank_id": bank_id,
        "transaction_id": txn,
        "timestamp": time,
        "amount": amount,
        "currency": currency,
    }


class Part1Tests(unittest.TestCase):
    def test_source_sample(self):
        payments = parse_payments(SAMPLE)
        self.assertEqual(
            payments,
            [Payment("acct_707", 91088, "usd"), Payment("acct_707", 77855, "usd")],
        )
        self.assertEqual(summarize(payments), {"usd": CurrencySummary(2, 168943)})
        self.assertEqual(
            format_payments(payments), "acct_707  91088 usd\nacct_707  77855 usd"
        )

    def test_alignment(self):
        payments = [Payment("a", 5, "usd"), Payment("long", 1234, "eur")]
        self.assertEqual(format_payments(payments), "a        5 usd\nlong  1234 eur")
        self.assertEqual(format_payments([]), "")

    def test_currencies_are_not_added_together(self):
        payments = [
            Payment("a", 5, "usd"),
            Payment("b", 7, "eur"),
            Payment("a", 6, "usd"),
        ]
        self.assertEqual(
            summarize(payments),
            {"usd": CurrencySummary(2, 11), "eur": CurrencySummary(1, 7)},
        )
        self.assertEqual(summarize([]), {})

    def test_optional_fields_and_case(self):
        text = '[{"merchant":"m","amt":0,"currency":"USD","id":"t1","created":0}]'
        self.assertEqual(parse_payments(text), [Payment("m", 0, "usd", "t1", 0)])

    def test_files_in_order(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = Path(folder, "b.json"), Path(folder, "a.json")
            first.write_text(SAMPLE, encoding="utf-8")
            second.write_text(
                '[{"merchant":"z","amt":1,"currency":"eur"}]', encoding="utf-8"
            )
            loaded = load_payments([first, str(second)])
            self.assertEqual([p.amount for p in loaded], [91088, 77855, 1])
            second.write_text("[{}]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "a.json"):
                load_payments([first, second])
        self.assertEqual(load_payments([]), [])

    def test_bad_records(self):
        good = {"merchant": "m", "amt": 1, "currency": "usd"}
        bad_changes = [
            {"amt": -1},
            {"amt": 1.5},
            {"amt": "1"},
            {"amt": True},
            {"amt": None},
            {"amt": 10**12},
            {"currency": "us"},
            {"currency": "usdt"},
            {"currency": "u1d"},
            {"currency": "\u212ard"},  # The Kelvin sign lowers to "k".
            {"currency": None},
            {"merchant": ""},
            {"merchant": 7},
            {"id": ""},
            {"id": "a,b"},
            {"id": "a b"},
            {"id": "x" * 13},
            {"id": "\u00e9"},
            {"created": -1},
            {"created": 253402300800},
            {"created": "5"},
        ]
        for change in bad_changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse_payments(json.dumps([{**good, **change}]))
        for text in ("{}", "[1]", "[", "", "null"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_payments(text)
        parse_payments(json.dumps([{**good, "amt": 10**12 - 1, "id": "x" * 12}]))


class ClearingFileTests(unittest.TestCase):
    def test_sample_file(self):
        entries = build_entries(parse_payments(SAMPLE), BATCH)
        self.assertEqual(format_clearing_file(entries), SAMPLE_FILE)
        self.assertEqual(parse_clearing_file(SAMPLE_FILE), entries)

    def test_own_id_and_time_are_kept(self):
        payments = [Payment("m", 1, "usd", "ch_1", 0), Payment("m", 2, "eur")]
        entries = build_entries(payments, BATCH)
        self.assertEqual(
            entries,
            [
                ClearingEntry("ch_1", 0, 1, "usd"),
                ClearingEntry("txn000000002", BATCH, 2, "eur"),
            ],
        )
        self.assertEqual(
            format_clearing_file(entries).split("\n")[0],
            "ch_1        ,19700101000000,000000000001,usd",
        )

    def test_id_clash(self):
        with self.assertRaises(ValueError):
            build_entries([Payment("m", 1, "usd", "a"), Payment("m", 1, "usd", "a")], 0)
        with self.assertRaises(ValueError):
            build_entries(
                [Payment("m", 1, "usd", "txn000000002"), Payment("m", 1, "usd")], 0
            )
        with self.assertRaises(ValueError):
            build_entries([], -1)

    def test_limits(self):
        top = ClearingEntry("x" * 12, 253402300799, 10**12 - 1, "usd")
        line = "x" * 12 + ",99991231235959,999999999999,usd\n"
        self.assertEqual(format_clearing_file([top]), line)
        self.assertEqual(parse_clearing_file(line), [top])
        for bad in (
            ClearingEntry("x" * 13, 0, 1, "usd"),
            ClearingEntry("", 0, 1, "usd"),
            ClearingEntry("x", 253402300800, 1, "usd"),
            ClearingEntry("x", -1, 1, "usd"),
            ClearingEntry("x", 0, 10**12, "usd"),
            ClearingEntry("x", 0, -1, "usd"),
            ClearingEntry("x", 0, 1, "us"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                format_clearing_file([bad])
        with self.assertRaises(ValueError):
            format_clearing_file([entry("a"), entry("a")])

    def test_parse_rejects(self):
        good = "txn000000001,20251201000000,000000091088,usd\n"
        self.assertEqual(parse_clearing_file(""), [])
        for bad in (
            good[:-1],
            good + "\n",
            "\n",
            good.replace("\n", "\r\n"),
            good + good,
            good.replace("000000091088", "00000009108\u0661"),
            good.replace("000000091088", "-00000091088"),
            good.replace("20251201000000", "20251301000000"),
            good.replace("20251201000000", "19691231235959"),
            good.replace("20251201000000", "2025120100000\u0660"),
            good.replace("txn000000001", " " * 12),
            good.replace("txn000000001", "  txn0000001"),
            good.replace("usd", "u,d"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_clearing_file(bad)

    def test_random_round_trip(self):
        rng = random.Random(24)
        for _ in range(200):
            entries = [
                ClearingEntry(
                    f"t{i}" + "x" * rng.randint(0, 9),
                    rng.randint(0, 253402300799),
                    rng.choice([0, rng.randint(0, 10**12 - 1)]),
                    rng.choice(["usd", "eur", "jpy"]),
                )
                for i in range(rng.randint(0, 6))
            ]
            text = format_clearing_file(entries)
            self.assertTrue(all(len(x) == 44 for x in text.split("\n")[:-1]))
            self.assertEqual(parse_clearing_file(text), entries)


def slow_by_id(entries, records):
    """Quadratic restatement of the ID rule, on names only."""
    matched, mismatched, missing, used = [], [], [], []
    for e in entries:
        same = [r for r in records if r.transaction_id == e.transaction_id]
        good = [r for r in same if (r.amount, r.currency) == (e.amount, e.currency)]
        if good:
            matched.append((e.transaction_id, good[0].bank_id))
            used.append(good[0].bank_id)
        elif same:
            mismatched.append((e.transaction_id, same[0].bank_id))
            used.append(same[0].bank_id)
        else:
            missing.append(e.transaction_id)
    extra = [r.bank_id for r in records if r.bank_id not in used]
    return matched, mismatched, missing, extra


def most_pairs(entries, records, tolerance):
    """Try every one-to-one assignment and return the largest pair count."""

    def go(i, used):
        if i == len(entries):
            return 0
        best = go(i + 1, used)
        e = entries[i]
        for j, r in enumerate(records):
            if (
                j not in used
                and (r.amount, r.currency) == (e.amount, e.currency)
                and abs(r.timestamp - e.timestamp) <= tolerance
            ):
                best = max(best, 1 + go(i + 1, used | {j}))
        return best

    return go(0, frozenset())


class ReconcileByIdTests(unittest.TestCase):
    def test_worked_example(self):
        entries = [entry("t1", 91088), entry("t2", 77855), entry("t3", 500)]
        records = [
            bank("b1", 500, txn="t9"),
            bank("b2", 91088, time=1300, txn="t1"),
            bank("b3", 77800, txn="t2"),
        ]
        self.assertEqual(
            ids(reconcile_by_id(entries, records)),
            ([("t1", "b2")], [("t2", "b3")], ["t3"], ["b1"]),
        )

    def test_repeats_currency_and_no_id(self):
        entries = [entry("t1"), entry("t2")]
        records = [
            bank("b1", 99, txn="t1"),
            bank("b2", txn="t1"),
            bank("b3", txn="t1"),
            bank("b4", currency="eur", txn="t2"),
            bank("b5"),
        ]
        self.assertEqual(
            ids(reconcile_by_id(entries, records)),
            ([("t1", "b2")], [("t2", "b4")], [], ["b1", "b3", "b5"]),
        )

    def test_empty_and_duplicates(self):
        self.assertEqual(ids(reconcile_by_id([], [])), ([], [], [], []))
        for function in (
            reconcile_by_id,
            lambda a, b: reconcile_by_time(a, b, 5),
        ):
            with self.assertRaises(ValueError):
                function([entry("a"), entry("a")], [])
            with self.assertRaises(ValueError):
                function([], [bank("b"), bank("b")])

    def test_random_against_slow(self):
        rng = random.Random(7)
        for _ in range(500):
            entries = [
                entry(f"t{i}", rng.randint(1, 2), currency=rng.choice(["usd", "eur"]))
                for i in rng.sample(range(6), rng.randint(0, 6))
            ]
            records = [
                bank(
                    f"b{i}",
                    rng.randint(1, 2),
                    currency=rng.choice(["usd", "eur"]),
                    txn=rng.choice([None] + [f"t{k}" for k in range(7)]),
                )
                for i in range(rng.randint(0, 8))
            ]
            self.assertEqual(
                ids(reconcile_by_id(entries, records)), slow_by_id(entries, records)
            )


class ReconcileByTimeTests(unittest.TestCase):
    def test_tolerance_is_inclusive_both_ways(self):
        for time, hit in ((1060, True), (940, True), (1061, False), (939, False)):
            result = reconcile_by_time([entry("t")], [bank("b", time=time)], 60)
            self.assertEqual(len(result.matched), int(hit), time)
        self.assertEqual(
            len(reconcile_by_time([entry("t")], [bank("b")], 0).matched), 1
        )
        with self.assertRaises(ValueError):
            reconcile_by_time([], [], -1)

    def test_closest_first_would_lose_a_pair(self):
        entries = [entry("t1", time=100), entry("t2", time=160)]
        records = [bank("b1", time=150), bank("b2", time=210)]
        result = reconcile_by_time(entries, records, 50)
        self.assertEqual(ids(result), ([("t1", "b1"), ("t2", "b2")], [], [], []))

    def test_amount_and_currency_must_agree(self):
        records = [bank("b1", 101), bank("b2", currency="eur")]
        self.assertEqual(
            ids(reconcile_by_time([entry("t")], records, 10**6)),
            ([], [], ["t"], ["b1", "b2"]),
        )

    def test_random_against_every_assignment(self):
        rng = random.Random(11)
        for _ in range(600):
            entries = [
                entry(f"t{i}", rng.randint(1, 2), rng.randint(0, 20))
                for i in range(rng.randint(0, 5))
            ]
            records = [
                bank(f"b{i}", rng.randint(1, 2), rng.randint(0, 20))
                for i in range(rng.randint(0, 5))
            ]
            tolerance = rng.randint(0, 6)
            result = reconcile_by_time(entries, records, tolerance)
            matched, mismatched, missing, extra = ids(result)
            self.assertEqual(len(matched), most_pairs(entries, records, tolerance))
            self.assertEqual(mismatched, [])
            for pair in result.matched:
                gap = abs(pair.entry.timestamp - pair.record.timestamp)
                self.assertLessEqual(gap, tolerance)
                self.assertEqual(pair.entry.amount, pair.record.amount)
            # Each input appears once, and every list keeps its input order.
            t_order = [e.transaction_id for e in entries]
            b_order = [r.bank_id for r in records]
            hit_t = {t for t, _ in matched}
            hit_b = {b for _, b in matched}
            self.assertEqual(len(hit_b), len(matched))
            self.assertEqual([t for t, _ in matched], [t for t in t_order if t in hit_t])
            self.assertEqual(missing, [t for t in t_order if t not in hit_t])
            self.assertEqual(extra, [b for b in b_order if b not in hit_b])


class DisputeTests(unittest.TestCase):
    def setUp(self):
        self.result = reconcile_by_id(
            [entry("t1", 91088), entry("t2", 77855), entry("t3", 40, currency="eur")],
            [
                bank("b1", 91088, txn="t1"),
                bank("b2", 1, txn="t2"),
                bank("b3", 40, txn="t3", currency="eur"),
            ],
        )

    def outcome(self, *disputes):
        return apply_disputes(self.result, disputes)

    def test_partial_disputes(self):
        first = Dispute("d1", "t1", 1000, "usd")
        second = Dispute("d2", "t1", 88, "usd", "lost")
        result = self.outcome(first, second, first)
        self.assertEqual(result.applied, [first, second])
        self.assertEqual(result.unresolved, [])
        self.assertEqual(result.matched_totals, {"usd": 91088, "eur": 40})
        self.assertEqual(result.disputed_totals, {"usd": 1088, "eur": 0})
        self.assertEqual(result.settled_totals, {"usd": 90000, "eur": 40})

    def test_full_amount_is_allowed_and_one_more_is_not(self):
        full = Dispute("d1", "t1", 91088, "usd")
        self.assertEqual(self.outcome(full).settled_totals["usd"], 0)
        extra = Dispute("d2", "t1", 1, "usd")
        result = self.outcome(full, extra)
        self.assertEqual(result.unresolved, [full, extra])
        self.assertEqual(result.settled_totals["usd"], 91088)

    def test_unresolved_and_won(self):
        unknown = Dispute("d1", "t9", 5, "usd")
        mismatched = Dispute("d2", "t2", 5, "usd")
        currency = Dispute("d3", "t3", 5, "usd")
        won = Dispute("d4", "t1", 5, "usd", "won")
        result = self.outcome(unknown, mismatched, currency, won)
        self.assertEqual(result.unresolved, [unknown, mismatched, currency])
        self.assertEqual(result.applied, [])
        self.assertEqual(result.settled_totals, result.matched_totals)

    def test_a_bad_group_does_not_affect_another_payment(self):
        # One foreign currency spoils both disputes of t1, and t3 is still reduced to 0.
        good = Dispute("d1", "t1", 5, "usd")
        foreign = Dispute("d2", "t1", 5, "eur")
        other = Dispute("d3", "t3", 40, "eur")
        result = self.outcome(good, foreign, other)
        self.assertEqual((result.applied, result.unresolved), ([other], [good, foreign]))
        self.assertEqual(result.settled_totals, {"usd": 91088, "eur": 0})

    def test_conflicting_repeat(self):
        with self.assertRaises(ValueError):
            self.outcome(Dispute("d1", "t1", 5, "usd"), Dispute("d1", "t1", 6, "usd"))

    def test_random_against_slow(self):
        rng = random.Random(5)
        for _ in range(400):
            entries = [entry(f"t{i}", rng.randint(0, 6)) for i in range(4)]
            records = [
                bank(f"b{i}", e.amount, txn=e.transaction_id)
                for i, e in enumerate(entries)
                if rng.random() < 0.7
            ]
            disputes = [
                Dispute(
                    f"d{i}",
                    f"t{rng.randint(0, 4)}",
                    rng.randint(0, 4),
                    "usd",
                    rng.choice(["open", "lost", "won"]),
                )
                for i in range(rng.randint(0, 6))
            ]
            settled = 0
            for e in entries:
                if any(r.transaction_id == e.transaction_id for r in records):
                    taken = sum(
                        d.amount
                        for d in disputes
                        if d.transaction_id == e.transaction_id and d.status != "won"
                    )
                    settled += e.amount - (taken if taken <= e.amount else 0)
            result = apply_disputes(reconcile_by_id(entries, records), disputes)
            self.assertEqual(result.settled_totals.get("usd", 0), settled)
            listed = Counter(d.dispute_id for d in result.applied + result.unresolved)
            self.assertEqual(
                listed, Counter(d.dispute_id for d in disputes if d.status != "won")
            )

    def test_payload_with_and_without_disputes(self):
        base = {
            "matched": [
                {"transaction_id": "t1", "bank_id": "b1"},
                {"transaction_id": "t3", "bank_id": "b3"},
            ],
            "mismatched": [{"transaction_id": "t2", "bank_id": "b2"}],
            "missing_in_bank": [],
            "unexpected_in_bank": [],
            "matched_totals": {"usd": 91088, "eur": 40},
        }
        self.assertEqual(report_payload(self.result), base)
        disputes = [Dispute("d1", "t1", 88, "usd"), Dispute("d2", "t9", 1, "usd")]
        self.assertEqual(
            report_payload(self.result, disputes),
            {
                **base,
                "disputes": [{"dispute_id": "d1", "transaction_id": "t1", "amount": 88}],
                "unresolved_disputes": ["d2"],
                "disputed_totals": {"usd": 88, "eur": 0},
                "settled_totals": {"usd": 91000, "eur": 40},
            },
        )


class ClientTests(unittest.TestCase):
    SUBMIT = "/submit_clearing_file"

    def test_full_run(self):
        service = FakeService(
            transactions=[
                bank_row("b1", "txn000000001", 91088),
                bank_row("b2", "txn000000002", 77855),
                bank_row("b3", None, 12),
            ],
            disputes=[
                {
                    "dispute_id": "d1",
                    "transaction_id": "txn000000002",
                    "amount": 77855,
                    "currency": "usd",
                }
            ],
        )
        payload, verdict = run_reconciliation(
            make_client(service), parse_payments(SAMPLE), BATCH
        )
        self.assertEqual(verdict, Validation(True, ()))
        self.assertEqual(service.reports, [payload])
        self.assertEqual(payload["settled_totals"], {"usd": 91088})
        self.assertEqual(payload["unexpected_in_bank"], ["b3"])
        self.assertEqual(service.count("/login"), 1)
        sent = next(c for c in service.calls if c.path == self.SUBMIT)
        self.assertEqual(sent.body, SAMPLE_FILE)

    def test_no_disputes_keeps_the_part_3_body(self):
        service = FakeService(transactions=[bank_row("b1", "txn000000001", 91088)])
        payload, _ = run_reconciliation(
            make_client(service), parse_payments(SAMPLE), BATCH
        )
        self.assertEqual(payload["missing_in_bank"], ["txn000000002"])
        self.assertNotIn("settled_totals", payload)

    def test_retry_after_a_cut_answer_stores_one_file(self):
        service = FakeService(faults={self.SUBMIT: ["cut", 503, "lost"]})
        sleeps = []
        client = make_client(service, sleeps)
        self.assertEqual(client.submit_clearing_file(SAMPLE_FILE), "file1")
        self.assertEqual(len(service.files), 1)
        self.assertEqual(service.count(self.SUBMIT), 4)
        self.assertEqual(sleeps, [0.5, 1.0, 2.0])

    def test_attempts_run_out(self):
        sleeps = []
        service = FakeService(faults={self.SUBMIT: ["lost"] * 9})
        with self.assertRaises(NetworkError):
            make_client(service, sleeps).submit_clearing_file(SAMPLE_FILE)
        self.assertEqual((service.count(self.SUBMIT), len(sleeps)), (4, 3))
        service = FakeService(faults={"/get_disputes": [500] * 9})
        with self.assertRaisesRegex(ApiError, "500"):
            make_client(service, max_attempts=2).disputes()
        self.assertEqual(service.count("/get_disputes"), 2)
        with self.assertRaises(ValueError):
            make_client(service, max_attempts=0)

    def test_client_error_is_not_repeated(self):
        service = FakeService(faults={self.SUBMIT: [400]})
        with self.assertRaisesRegex(ApiError, "400"):
            make_client(service).submit_clearing_file(SAMPLE_FILE)
        self.assertEqual(service.count(self.SUBMIT), 1)

    def test_expired_key(self):
        service = FakeService()
        client = make_client(service)
        client.login()
        service.logins += 1  # The key that the client holds is now old.
        self.assertEqual(client.disputes(), [])
        self.assertEqual(service.count("/login"), 2)
        service.faults["/get_disputes"] = [401, 401]
        with self.assertRaisesRegex(ApiError, "401"):
            client.disputes()
        self.assertEqual(service.count("/get_disputes"), 4)

    def test_bad_login(self):
        service = FakeService()
        with self.assertRaisesRegex(ApiError, "401"):
            ClearingClient(service, "me", "wrong", sleep=lambda s: None).disputes()
        self.assertEqual(len(service.calls), 1)
        service.overrides["/login"] = FakeService.ok({"api_key": ""})
        with self.assertRaises(ApiError):
            make_client(service).login()

    def test_upload_is_verified(self):
        good = {"status": "accepted", "file_id": "f", "record_count": 2}
        for change in ({"status": "rejected"}, {"record_count": 1}, {"file_id": None}):
            service = FakeService()
            service.overrides[self.SUBMIT] = FakeService.ok({**good, **change})
            with self.subTest(change=change), self.assertRaises(ApiError):
                make_client(service).submit_clearing_file(SAMPLE_FILE)
        service = FakeService()
        with self.assertRaises(ValueError):
            make_client(service).submit_clearing_file("")
        self.assertEqual(service.calls, [])

    def test_record_count_must_be_a_real_number(self):
        one_line = SAMPLE_FILE[:45]
        for count in (True, "1", 1.0, None):
            service = FakeService()
            service.overrides[self.SUBMIT] = FakeService.ok(
                {"status": "accepted", "file_id": "f", "record_count": count}
            )
            with self.subTest(count=count), self.assertRaises(ApiError):
                make_client(service).submit_clearing_file(one_line)
        client = make_client(FakeService())
        self.assertEqual(client.submit_clearing_file(one_line), "file1")

    def test_very_deep_json(self):
        deep = "[" * 200_000
        with self.assertRaises(ValueError):
            parse_payments(deep)
        service = FakeService()
        service.overrides["/get_disputes"] = Response(200, deep)
        with self.assertRaises(ApiError):
            make_client(service).disputes()

    def test_unusable_answers(self):
        path = "/get_bank_account_transactions"
        row = bank_row("b1", "t1", 5)
        bodies = ["", "[]", "{}", '{"transactions": 5}', '{"transactions": [7]}']
        for change in (
            {"amount": -5},
            {"amount": "5"},
            {"timestamp": "2025-12-01"},
            {"bank_id": None},
            {"currency": 1},
            {"transaction_id": 4},
        ):
            bodies.append(json.dumps({"transactions": [{**row, **change}]}))
        for body in bodies:
            service = FakeService()
            service.overrides[path] = Response(200, body)
            with self.subTest(body=body), self.assertRaises(ApiError):
                make_client(service).bank_transactions()

    def test_bank_record_is_decoded(self):
        service = FakeService(
            transactions=[bank_row("b1", None, 5, "19700101000100", "USD")]
        )
        self.assertEqual(
            make_client(service).bank_transactions(), [bank("b1", 5, 60, "usd")]
        )

    def test_invalid_verdict_is_returned(self):
        path = "/validate_reconciliation_report"
        service = FakeService()
        service.overrides[path] = FakeService.ok({"valid": False, "errors": ["x"]})
        client = make_client(service)
        self.assertEqual(client.validate_report({}), Validation(False, ("x",)))
        service.overrides[path] = FakeService.ok({"valid": "yes"})
        with self.assertRaises(ApiError):
            client.validate_report({})


class TransportTests(unittest.TestCase):
    def test_bad_url(self):
        for url in ("", "file:///etc/hosts", "localhost:80"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                http_transport(url)

    def test_real_socket(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                size = int(self.headers["Content-Length"])
                body = self.rfile.read(size)
                if self.path == "/cut":
                    self.send_response(200)
                    self.send_header("Content-Length", "50")
                    self.end_headers()
                    self.wfile.write(b"short")
                    return
                answer = self.headers["Authorization"].encode() + b"|" + body
                self.send_response(422 if self.path == "/bad" else 200)
                self.send_header("Content-Length", str(len(answer)))
                self.end_headers()
                self.wfile.write(answer)

            def log_message(self, *args):
                pass

        try:
            server = HTTPServer(("127.0.0.1", 0), Handler)
        except PermissionError:
            self.skipTest("this sandbox does not allow a local port")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}/"
        send = http_transport(url, timeout=5)
        headers = {"Authorization": "Bearer k"}
        try:
            self.assertEqual(
                send(Request("POST", "/x", headers, "hi")), Response(200, "Bearer k|hi")
            )
            self.assertEqual(
                send(Request("POST", "/bad", headers, "")), Response(422, "Bearer k|")
            )
            with self.assertRaises(NetworkError):
                send(Request("POST", "/cut", headers, ""))
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
        with self.assertRaises(NetworkError):
            send(Request("POST", "/x", headers, "hi"))


if __name__ == "__main__":
    unittest.main()
