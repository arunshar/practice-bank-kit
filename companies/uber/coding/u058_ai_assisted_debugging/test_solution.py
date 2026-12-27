"""Tests for the transfer app. They import only from the module solution."""

import random
import threading
import time
import unittest

from solution import (HistoryEntry, InsufficientFunds, Ledger, MemoryStore, RequestConflict,
                      UnknownAccount, handle_request, parse_amount)


class SlowStore:
    """A store whose reads take time, so overlapping calls really overlap."""

    def __init__(self, delay=0.001):
        self.data = {}
        self.delay = delay

    def read(self, account_id):
        value = self.data.get(account_id)
        time.sleep(self.delay)
        return value

    def write(self, balances):
        self.data.update(balances)


class BreakingStore:
    """A store that refuses one chosen write and saves nothing for it."""

    def __init__(self):
        self.data = {}
        self.writes_until_failure = None

    def read(self, account_id):
        return self.data.get(account_id)

    def write(self, balances):
        if self.writes_until_failure is not None:
            self.writes_until_failure -= 1
            if self.writes_until_failure == 0:
                raise OSError("disk full")
        self.data.update(balances)


def make_ledger(store=None, **openings):
    ledger = Ledger(store)
    for account_id, cents in openings.items():
        ledger.open_account(account_id, cents)
    return ledger


def run_together(calls):
    """Run the calls at once and return their results, or the exceptions they raised."""
    barrier = threading.Barrier(len(calls))
    results = [None] * len(calls)

    def run(index):
        barrier.wait()
        try:
            results[index] = calls[index]()
        except Exception as error:
            results[index] = error

    threads = [threading.Thread(target=run, args=(i,), daemon=True) for i in range(len(calls))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
    if any(thread.is_alive() for thread in threads):
        raise AssertionError("the calls did not finish")
    return results


class ReportedSymptoms(unittest.TestCase):
    def test_example_1_plain_transfer(self):
        ledger = make_ledger(ana=10000, bo=5000)
        self.assertEqual(ledger.transfer("ana", "bo", 3000), 1)
        self.assertEqual((ledger.balance("ana"), ledger.balance("bo")), (7000, 8000))

    def test_example_2_same_account(self):
        ledger = make_ledger(ana=10000)
        with self.assertRaises(ValueError):
            ledger.transfer("ana", "ana", 3000)
        self.assertEqual(ledger.balance("ana"), 10000)

    def test_example_3_mistyped_target(self):
        ledger = make_ledger(ana=10000)
        with self.assertRaises(UnknownAccount):
            ledger.transfer("ana", "boo", 3000)
        self.assertEqual(ledger.balance("ana"), 10000)
        with self.assertRaises(UnknownAccount):
            ledger.balance("boo")

    def test_example_4_amount_text(self):
        self.assertEqual(parse_amount("19.99"), 1999)

    def test_example_5_repeated_request(self):
        ledger = make_ledger(ana=10000, bo=0)
        self.assertEqual(ledger.transfer("ana", "bo", 3000, "r1"), 1)
        self.assertEqual(ledger.transfer("ana", "bo", 3000, "r1"), 1)
        self.assertEqual((ledger.balance("ana"), ledger.balance("bo")), (7000, 3000))
        self.assertEqual(ledger.transfer("ana", "bo", 3000, "r2"), 2)
        self.assertEqual(ledger.balance("bo"), 6000)

    def test_example_6_overlapping_transfers(self):
        ledger = make_ledger(SlowStore(0.02), ana=10000, bo=10000, cy=0)
        run_together([lambda: ledger.transfer("ana", "cy", 1000),
                      lambda: ledger.transfer("bo", "cy", 2000)])
        self.assertEqual([ledger.balance(i) for i in ("ana", "bo", "cy")], [9000, 8000, 3000])

    def test_example_7_history(self):
        ledger = make_ledger(ana=10000, bo=0)
        ledger.transfer("ana", "bo", 3000)
        ledger.transfer("bo", "ana", 500)
        self.assertEqual(ledger.history("ana"),
                         [HistoryEntry(2, "bo", 500, 7500), HistoryEntry(1, "bo", -3000, 7000)])


class Amounts(unittest.TestCase):
    def test_every_cent_value_up_to_200_dollars(self):
        for cents in range(20001):
            self.assertEqual(parse_amount(f"{cents // 100}.{cents % 100:02d}"), cents)

    def test_forms(self):
        cases = {"0": 0, "12": 1200, "12.5": 1250, "12.05": 1205, "007": 700,
                 "90071992547409.93": 9007199254740993}
        for text, cents in cases.items():
            self.assertEqual(parse_amount(text), cents, text)

    def test_bad_text(self):
        for text in ("", " 1", "1\n", "-1", "+1", "1.", ".5", "1.234", "1,000", "1e3", "nan",
                     "\u0661", "1.\u0665", None, 12, 1.5):
            with self.assertRaises(ValueError, msg=repr(text)):
                parse_amount(text)


class Transfers(unittest.TestCase):
    def test_exact_balance_and_one_cent_more(self):
        ledger = make_ledger(ana=100, bo=0)
        with self.assertRaises(InsufficientFunds):
            ledger.transfer("ana", "bo", 101)
        self.assertEqual((ledger.balance("ana"), ledger.balance("bo")), (100, 0))
        ledger.transfer("ana", "bo", 100)
        self.assertEqual((ledger.balance("ana"), ledger.balance("bo")), (0, 100))

    def test_bad_input(self):
        ledger = make_ledger(ana=100, bo=100)
        for cents in (0, -5, 1.5, True, "5", None):
            with self.assertRaises(ValueError, msg=repr(cents)):
                ledger.transfer("ana", "bo", cents)
        for source, target in (("", "bo"), ("ana", ""), (None, "bo"), ("ana", 7)):
            with self.assertRaises(ValueError):
                ledger.transfer(source, target, 5)
        for request_id in ("", 7):
            with self.assertRaises(ValueError):
                ledger.transfer("ana", "bo", 5, request_id)
        self.assertEqual((ledger.balance("ana"), ledger.balance("bo")), (100, 100))
        self.assertEqual(ledger.history("ana"), [])

    def test_open_account(self):
        ledger = make_ledger(ana=100)
        for account_id, cents in (("ana", 5), ("", 5), (3, 5), ("bo", -1), ("bo", True), ("bo", 1.0)):
            with self.assertRaises(ValueError):
                ledger.open_account(account_id, cents)
        self.assertEqual(ledger.balance("ana"), 100)
        ledger.open_account("bo")
        self.assertEqual(ledger.balance("bo"), 0)

    def test_unknown_source(self):
        ledger = make_ledger(ana=100)
        with self.assertRaises(UnknownAccount):
            ledger.transfer("zed", "ana", 5)
        self.assertEqual(ledger.balance("ana"), 100)

    def test_storage_failure_leaves_no_half_transfer(self):
        for failing_write in (1, 2, 3):
            store = BreakingStore()
            ledger = make_ledger(store, ana=100, bo=100)
            store.writes_until_failure = failing_write
            finished = 0
            for number in range(4):
                try:
                    ledger.transfer("ana", "bo", 10, f"r{number}")
                    finished += 1
                except OSError:
                    pass
                self.assertEqual(ledger.balance("ana"), 100 - 10 * finished)
                self.assertEqual(ledger.balance("bo"), 100 + 10 * finished)
                self.assertEqual(len(ledger.history("ana")), finished)
            # The failed request was not remembered, so its retry moves the money.
            ledger.transfer("ana", "bo", 10, f"r{failing_write - 1}")
            self.assertEqual(ledger.balance("bo"), 100 + 10 * (finished + 1))


class RepeatedRequests(unittest.TestCase):
    def test_other_details_conflict(self):
        ledger = make_ledger(ana=100, bo=100, cy=0)
        ledger.transfer("ana", "bo", 10, "r")
        for details in (("ana", "bo", 11), ("ana", "cy", 10), ("bo", "ana", 10)):
            with self.assertRaises(RequestConflict):
                ledger.transfer(*details, "r")
        self.assertEqual([ledger.balance(i) for i in ("ana", "bo", "cy")], [90, 110, 0])

    def test_repeat_works_after_the_money_is_gone(self):
        ledger = make_ledger(ana=10, bo=0)
        self.assertEqual(ledger.transfer("ana", "bo", 10, "r"), 1)
        self.assertEqual(ledger.transfer("ana", "bo", 10, "r"), 1)
        self.assertEqual(len(ledger.history("bo")), 1)

    def test_refused_request_may_be_sent_again(self):
        ledger = make_ledger(ana=5, bo=10)
        with self.assertRaises(InsufficientFunds):
            ledger.transfer("ana", "bo", 10, "r")
        ledger.transfer("bo", "ana", 5)
        self.assertEqual(ledger.transfer("ana", "bo", 10, "r"), 2)

    def test_no_request_id_means_no_link(self):
        ledger = make_ledger(ana=100, bo=0)
        self.assertEqual([ledger.transfer("ana", "bo", 10) for _ in range(2)], [1, 2])
        self.assertEqual(ledger.balance("bo"), 20)


class ManyThreads(unittest.TestCase):
    def test_no_update_is_lost(self):
        ledger = make_ledger(SlowStore(), hub=0, **{f"a{i}": 100 for i in range(8)})

        def sender(name):
            return lambda: [ledger.transfer(name, "hub", 10) for _ in range(5)]

        results = run_together([sender(f"a{i}") for i in range(8)])
        self.assertEqual(ledger.balance("hub"), 400)
        self.assertEqual(sorted(i for ids in results for i in ids), list(range(1, 41)))

    def test_money_is_spent_once(self):
        ledger = make_ledger(SlowStore(), ana=100, bo=0, cy=0)
        results = run_together([lambda: ledger.transfer("ana", "bo", 100),
                                lambda: ledger.transfer("ana", "cy", 100)])
        self.assertEqual(sum(isinstance(r, InsufficientFunds) for r in results), 1)
        self.assertEqual(ledger.balance("ana"), 0)
        self.assertEqual(ledger.balance("bo") + ledger.balance("cy"), 100)

    def test_same_request_at_once(self):
        ledger = make_ledger(SlowStore(), ana=100, bo=0)
        results = run_together([lambda: ledger.transfer("ana", "bo", 10, "r")] * 6)
        self.assertEqual(results, [1] * 6)
        self.assertEqual(ledger.balance("bo"), 10)

    def test_reader_never_sees_half_a_transfer(self):
        class SlowWriteStore(SlowStore):
            def write(self, balances):
                for account_id, cents in balances.items():
                    self.data[account_id] = cents
                    time.sleep(0.005)

        ledger = make_ledger(SlowWriteStore(0), ana=100, bo=0)

        def read_both():
            # ana is read first, so finished transfers can only raise the sum.
            return [ledger.balance("ana") + ledger.balance("bo") for _ in range(200)]

        results = run_together([lambda: [ledger.transfer("ana", "bo", 1) for _ in range(20)],
                                read_both])
        self.assertGreaterEqual(min(results[1]), 100)
        self.assertEqual((ledger.balance("ana"), ledger.balance("bo")), (80, 20))

    def test_opposite_directions_finish(self):
        ledger = make_ledger(SlowStore(), ana=1000, bo=1000)
        run_together([lambda: [ledger.transfer("ana", "bo", 3) for _ in range(10)],
                      lambda: [ledger.transfer("bo", "ana", 5) for _ in range(10)]])
        self.assertEqual((ledger.balance("ana"), ledger.balance("bo")), (1020, 980))


class History(unittest.TestCase):
    def test_limit(self):
        ledger = make_ledger(ana=100, bo=0, cy=0)
        for _ in range(3):
            ledger.transfer("ana", "bo", 10)
        self.assertEqual([e.transfer_id for e in ledger.history("ana")], [3, 2, 1])
        self.assertEqual([e.transfer_id for e in ledger.history("ana", 2)], [3, 2])
        self.assertEqual(ledger.history("ana", 0), [])
        self.assertEqual(len(ledger.history("ana", 99)), 3)
        self.assertEqual(ledger.history("cy"), [])
        for limit in (-1, True, 1.0, "2"):
            with self.assertRaises(ValueError):
                ledger.history("ana", limit)
        with self.assertRaises(UnknownAccount):
            ledger.history("zed")

    def test_caller_cannot_change_the_record(self):
        ledger = make_ledger(ana=100, bo=0)
        ledger.transfer("ana", "bo", 10)
        ledger.history("ana").clear()
        self.assertEqual(len(ledger.history("ana")), 1)


class Requests(unittest.TestCase):
    def setUp(self):
        self.ledger = make_ledger(MemoryStore(), ana=10000, bo=0)

    def post(self, **changes):
        body = {"from": "ana", "to": "bo", "amount": "19.99", "request_id": "r1", **changes}
        return handle_request(self.ledger, "POST", "/transfers", body)

    def balance(self, account_id):
        return handle_request(self.ledger, "GET", f"/accounts/{account_id}")

    def test_transfer_and_retry(self):
        self.assertEqual(self.post(), (201, {"transfer_id": 1}))
        self.assertEqual(self.post(), (201, {"transfer_id": 1}))
        self.assertEqual(self.balance("ana"), (200, {"account": "ana", "balance_cents": 8001}))
        self.assertEqual(self.balance("bo"), (200, {"account": "bo", "balance_cents": 1999}))

    def test_request_id_is_optional(self):
        body = {"from": "ana", "to": "bo", "amount": "1"}
        for expected in (1, 2):
            self.assertEqual(handle_request(self.ledger, "POST", "/transfers", body),
                             (201, {"transfer_id": expected}))

    def test_error_statuses(self):
        self.post()
        cases = [({"amount": "20"}, 409), ({"amount": "500", "request_id": "r2"}, 409),
                 ({"to": "zed", "request_id": "r3"}, 404), ({"to": "ana", "request_id": "r4"}, 400),
                 ({"amount": "x"}, 400), ({"amount": "0"}, 400), ({"amount": 5}, 400),
                 ({"from": None}, 400), ({"request_id": 5}, 400)]
        for changes, status in cases:
            got, reply = self.post(**changes)
            self.assertEqual((got, list(reply)), (status, ["error"]), changes)
        self.assertEqual(self.balance("bo")[1]["balance_cents"], 1999)

    def test_amounts_that_are_not_ascii_digits_or_far_too_long(self):
        for amount in ("\u0661\u0669.99", "9" * 5000, "19.99\n", "-0", ["19.99"], True):
            got, reply = self.post(amount=amount)
            self.assertIn(got, (400, 409))
            self.assertEqual(list(reply), ["error"])
        self.assertEqual(self.balance("ana")[1]["balance_cents"], 10000)

    def test_bad_body_and_routes(self):
        for body in (None, [], "text"):
            self.assertEqual(handle_request(self.ledger, "POST", "/transfers", body)[0], 400)
        for method, path in (("GET", "/"), ("GET", "/transfers"), ("POST", "/accounts/ana"),
                             ("GET", "/accounts"), ("GET", "/accounts/zed"),
                             ("GET", "/accounts/zed/history"), ("GET", "/accounts/ana/other")):
            self.assertEqual(handle_request(self.ledger, method, path)[0], 404, path)

    def test_history_route_and_escaped_id(self):
        self.ledger.open_account("d/e f", 0)
        self.post(to="d/e f")
        self.assertEqual(
            handle_request(self.ledger, "GET", "/accounts/d%2Fe%20f/history"),
            (200, {"account": "d/e f", "entries": [
                {"transfer_id": 1, "other_account": "ana", "change_cents": 1999,
                 "balance_after": 1999}]}))


class AgainstReplay(unittest.TestCase):
    """Compare with a reference that replays every accepted transfer from the start."""

    def test_random_sequences(self):
        rng = random.Random(58)
        names = ["ana", "bo", "cy", "zed"]  # zed is never opened
        for _ in range(150):
            opening = {name: rng.randint(0, 60) for name in names[:3]}
            ledger = make_ledger(**opening)
            accepted = []  # (source, target, cents, request id)

            def replay():
                balances, lines = dict(opening), {name: [] for name in opening}
                for number, (source, target, cents, _) in enumerate(accepted, 1):
                    balances[source] -= cents
                    lines[source].insert(0, (number, target, -cents, balances[source]))
                    balances[target] += cents
                    lines[target].insert(0, (number, source, cents, balances[target]))
                return balances, lines

            for _ in range(40):
                source, target = rng.choice(names), rng.choice(names)
                cents, request_id = rng.randint(0, 25), rng.choice([None, "r1", "r2", "r3"])
                balances = replay()[0]
                earlier = [(i, t) for i, t in enumerate(accepted, 1)
                           if request_id is not None and t[3] == request_id]
                if cents == 0 or source == target:
                    expected = ValueError
                elif earlier:
                    number, old = earlier[0]
                    expected = number if old[:3] == (source, target, cents) else RequestConflict
                elif source not in balances or target not in balances:
                    expected = UnknownAccount
                elif balances[source] < cents:
                    expected = InsufficientFunds
                else:
                    accepted.append((source, target, cents, request_id))
                    expected = len(accepted)
                try:
                    got = ledger.transfer(source, target, cents, request_id)
                except Exception as error:
                    got = type(error)
                self.assertEqual(got, expected)
            balances, lines = replay()
            for name in opening:
                self.assertEqual(ledger.balance(name), balances[name])
                self.assertEqual(ledger.history(name), lines[name])
            self.assertEqual(sum(balances.values()), sum(opening.values()))


if __name__ == "__main__":
    unittest.main()
