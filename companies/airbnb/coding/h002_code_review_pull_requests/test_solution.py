import asyncio
import json
import os
import random
import sqlite3
import tempfile
import threading
import unittest
from datetime import date, datetime, timedelta, timezone, tzinfo

from solution import (HoldExpired, HoldService, PayoutClient, PayoutRejected, PayoutUncertain,
                      average_rating, count_nights, dashboard_summary, is_payout_due, notify_guests,
                      page_count, payout_cents, quote_total, run_payouts, search_listings)


def make_listing(listing_id, city="Paris", status="active", ratings=()):
    return {"id": listing_id, "city": city, "status": status, "ratings": list(ratings)}


def ids(listings):
    return [listing["id"] for listing in listings]


class DashboardTests(unittest.TestCase):
    def test_example_pages_cover_every_listing_once(self):
        listings = [make_listing(k) for k in range(1, 6)]
        self.assertEqual(ids(search_listings(listings, "Paris", 1, 2)), [1, 2])
        self.assertEqual(ids(search_listings(listings, "Paris", 2, 2)), [3, 4])
        self.assertEqual(ids(search_listings(listings, "Paris", 3, 2)), [5])
        self.assertEqual(search_listings(listings, "Paris", 4, 2), [])

    def test_same_call_twice_gives_the_same_answer(self):
        listings = [make_listing(1), make_listing(2)]
        first = search_listings(listings, "Paris", 1)
        self.assertEqual(ids(first), [1, 2])
        self.assertEqual(search_listings(listings, "Paris", 1), first)

    def test_city_is_compared_by_value(self):
        listings = json.loads('[{"id": 1, "city": "Paris", "status": "active", "ratings": []}]')
        self.assertEqual(ids(search_listings(listings, "".join(["Pa", "ris"]), 1)), [1])

    def test_filters_and_duplicates(self):
        listings = [make_listing(1, status="paused"), make_listing(1), make_listing(1),
                    make_listing(2, city="Rome"), make_listing(3)]
        self.assertEqual(ids(search_listings(listings, "Paris", 1)), [1, 3])

    def test_bad_page_arguments(self):
        for page, size in ((0, 5), (-1, 5), (1, 0), (1, -2)):
            with self.assertRaises(ValueError):
                search_listings([], "Paris", page, size)

    def test_page_count(self):
        self.assertEqual([page_count(n, 20) for n in (0, 1, 19, 20, 21, 40, 41)], [0, 1, 1, 1, 2, 2, 3])
        for total, size in ((-1, 20), (5, 0), (5, -1)):
            with self.assertRaises(ValueError):
                page_count(total, size)

    def test_average_rating(self):
        self.assertEqual(average_rating(make_listing(1, ratings=[4, 5])), 4.5)
        self.assertIsNone(average_rating(make_listing(1)))
        with self.assertRaises(KeyError):
            average_rating({"id": 1})
        with self.assertRaises(TypeError):
            average_rating({"id": 1, "ratings": ["5", "4"]})

    def test_summary(self):
        listings = [make_listing(1, ratings=[3]), make_listing(2), make_listing(3, ratings=[5]),
                    make_listing(4, ratings=[5, 5])]
        self.assertEqual(dashboard_summary(listings), {"rated_count": 3, "top_listing_id": 3})
        self.assertEqual(dashboard_summary(iter(listings)), {"rated_count": 3, "top_listing_id": 3})
        self.assertEqual(dashboard_summary([]), {"rated_count": 0, "top_listing_id": None})
        self.assertEqual(dashboard_summary([make_listing(9, ratings=[0])]),
                         {"rated_count": 1, "top_listing_id": 9})

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(400):
            listings = [make_listing(rng.randint(1, 12), rng.choice(["Paris", "Rome"]),
                                     rng.choice(["active", "active", "paused"]),
                                     [rng.randint(1, 5) for _ in range(rng.randint(0, 3))])
                        for _ in range(rng.randint(0, 20))]
            size = rng.randint(1, 6)
            expected = []
            for listing in listings:
                if (listing["city"] == "Paris" and listing["status"] == "active"
                        and listing["id"] not in ids(expected)):
                    expected.append(listing)
            pages = [search_listings(listings, "Paris", p, size)
                     for p in range(1, page_count(len(expected), size) + 1)]
            self.assertTrue(all(pages))  # no empty page
            self.assertTrue(all(len(p) == size for p in pages[:-1]))
            self.assertEqual([x for p in pages for x in p], expected)
            rated = [x for x in listings if x["ratings"]]
            best = sorted(rated, key=lambda x: -sum(x["ratings"]) / len(x["ratings"]))
            self.assertEqual(dashboard_summary(listings),
                             {"rated_count": len(rated), "top_listing_id": best[0]["id"] if best else None})


class FakeResponse:
    def __init__(self, status_code, body=None):
        self.status_code = status_code
        self.body = body

    def json(self):
        if self.body is None:
            raise ValueError("no JSON")
        return self.body


class FakeProvider:
    """Plays a script of outcomes. "lost" pays the host and then times out."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self.paid = {}  # idempotency key -> cents

    def post(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"json": json, "key": headers["Idempotency-Key"], "timeout": timeout})
        step = self.script.pop(0)
        if isinstance(step, BaseException):
            raise step
        if step == "lost":
            self.paid.setdefault(self.calls[-1]["key"], json["amount_cents"])
            raise TimeoutError("reply lost")
        if step == "ok":
            self.paid.setdefault(self.calls[-1]["key"], json["amount_cents"])
            return FakeResponse(200, {"id": "tr_1"})
        return step if isinstance(step, FakeResponse) else FakeResponse(step)


def make_payout(payout_id="p1", status="pending"):
    return {"id": payout_id, "host_id": 7, "amount_cents": 1000, "currency": "USD",
            "status": status, "bank_account": "TEST-ACCOUNT"}


class ShiftingZone(tzinfo):
    """UTC-5 until 02:00 on 8 March 2026, then UTC-4."""

    def utcoffset(self, moment):
        return timedelta(hours=-5 if moment.replace(tzinfo=None) < datetime(2026, 3, 8, 2) else -4)

    def dst(self, moment):
        return self.utcoffset(moment) + timedelta(hours=5)


class PayoutTests(unittest.TestCase):
    def make_client(self, script, **options):
        provider = FakeProvider(script)
        sleeps = []
        return provider, sleeps, PayoutClient(provider, sleep=sleeps.append, **options)

    def test_payout_cents(self):
        self.assertEqual(payout_cents(1999, 1, 0), 1999)
        self.assertEqual(payout_cents(1999, 1, 300), 1939)   # the fee is 59.97, so 60
        self.assertEqual(payout_cents(50, 1, 100), 49)       # the fee is exactly 0.5, so 1
        self.assertEqual(payout_cents(49, 1, 100), 49)       # the fee is 0.49, so 0
        self.assertEqual(payout_cents(12999, 3, 10_000), 0)
        for bad in ((-1, 1, 0), (100, 0, 0), (100, -1, 0), (100, 1, -1), (100, 1, 10_001)):
            with self.assertRaises(ValueError):
                payout_cents(*bad)

    def test_due_at_exactly_24_hours(self):
        check_in = datetime(2026, 8, 1, 15, tzinfo=timezone.utc)
        self.assertFalse(is_payout_due(check_in, check_in + timedelta(hours=24, microseconds=-1000)))
        self.assertTrue(is_payout_due(check_in, check_in + timedelta(hours=24)))
        elsewhere = timezone(timedelta(hours=9))
        self.assertFalse(is_payout_due(check_in, datetime(2026, 8, 2, 23, 59, tzinfo=elsewhere)))
        self.assertTrue(is_payout_due(check_in, datetime(2026, 8, 3, 0, 0, tzinfo=elsewhere)))

    def test_due_counts_real_hours_over_a_clock_change(self):
        zone = ShiftingZone()
        check_in = datetime(2026, 3, 7, 15, tzinfo=zone)
        self.assertFalse(is_payout_due(check_in, datetime(2026, 3, 8, 15, tzinfo=zone)))  # 23 hours
        self.assertTrue(is_payout_due(check_in, datetime(2026, 3, 8, 16, tzinfo=zone)))

    def test_naive_datetimes_are_refused(self):
        aware, naive = datetime(2026, 8, 1, tzinfo=timezone.utc), datetime(2026, 8, 1)
        for pair in ((aware, naive), (naive, aware), (naive, naive)):
            with self.assertRaises(ValueError):
                is_payout_due(*pair)

    def test_lost_reply_does_not_pay_twice(self):
        provider, sleeps, client = self.make_client(["lost", "ok"])
        self.assertEqual(client.send(make_payout()), "tr_1")
        self.assertEqual(len(provider.calls), 2)
        self.assertEqual(len(provider.paid), 1)
        self.assertEqual(len(sleeps), 1)

    def test_every_call_has_a_timeout_and_no_bank_data(self):
        provider, _, client = self.make_client(["ok"], timeout_seconds=2.5)
        client.send(make_payout())
        self.assertEqual(provider.calls[0]["timeout"], 2.5)
        self.assertEqual(provider.calls[0]["json"], {"host_id": 7, "amount_cents": 1000, "currency": "USD"})

    def test_keys_differ_between_payouts(self):
        provider, _, client = self.make_client(["ok", "ok"])
        client.send(make_payout("p1"))
        client.send(make_payout("p2"))
        self.assertEqual(len(provider.paid), 2)

    def test_rejection_is_final(self):
        provider, sleeps, client = self.make_client([400, "ok"])
        with self.assertRaises(PayoutRejected):
            client.send(make_payout())
        self.assertEqual((len(provider.calls), sleeps), (1, []))

    def test_unclear_statuses_are_retried(self):
        for status in (302, 408, 409, 425, 429, 500, 503):
            _, _, client = self.make_client([status, "ok"])
            self.assertEqual(client.send(make_payout()), "tr_1")

    def test_gives_up_with_growing_waits(self):
        provider, sleeps, client = self.make_client([500, ConnectionError(), 503, TimeoutError(), "ok"],
                                                    max_attempts=4)
        with self.assertRaises(PayoutUncertain):
            client.send(make_payout())
        self.assertEqual(len(provider.calls), 4)
        self.assertEqual(sleeps, [0.5, 1.0, 2.0])

    def test_unreadable_success_is_uncertain(self):
        for body in (None, {}, []):
            _, _, client = self.make_client([FakeResponse(200, body)])
            with self.assertRaises(PayoutUncertain):
                client.send(make_payout())
        _, _, client = self.make_client([FakeResponse(201, {"id": "tr_9"})])
        self.assertEqual(client.send(make_payout()), "tr_9")

    def test_programming_errors_are_not_hidden(self):
        _, _, client = self.make_client(["ok"])
        with self.assertRaises(KeyError):
            client.send({"id": "p1"})
        _, _, client = self.make_client([AttributeError("bug"), "ok"])
        with self.assertRaises(AttributeError):
            client.send(make_payout())

    def test_bad_settings(self):
        for options in ({"max_attempts": 0}, {"timeout_seconds": 0}):
            with self.assertRaises(ValueError):
                PayoutClient(FakeProvider([]), **options)

    def test_run_reports_what_happened_and_can_be_rerun(self):
        payouts = [make_payout("a"), make_payout("b"), make_payout("c"), make_payout("d", "paid")]
        provider, _, client = self.make_client(["ok", 400, "lost", "lost", "lost", "ok"])
        self.assertEqual(run_payouts(client, payouts), {"paid": ["a"], "rejected": ["b"], "uncertain": ["c"]})
        self.assertEqual([p["status"] for p in payouts], ["paid", "rejected", "uncertain", "paid"])
        self.assertEqual(run_payouts(client, payouts), {"paid": ["c"], "rejected": [], "uncertain": []})
        self.assertEqual(len(provider.paid), 2)  # a and c, once each


DAY = date(2026, 8, 1)


def day(offset):
    return DAY + timedelta(days=offset)


class HoldTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "holds.db")
        self.now = 1000.0

    def make_service(self, ttl_seconds=600):
        return HoldService(self.path, ttl_seconds, clock=lambda: self.now)

    def test_back_to_back_stays_do_not_clash(self):
        service = self.make_service()
        self.assertTrue(service.place_hold(1, 10, day(0), day(3)))
        self.assertTrue(service.place_hold(1, 11, day(3), day(5)))
        self.assertFalse(service.place_hold(1, 12, day(2), day(3)))
        self.assertTrue(service.place_hold(2, 12, day(2), day(3)))

    def test_failed_hold_leaves_nothing_behind(self):
        service = self.make_service()
        self.assertTrue(service.place_hold(1, 10, day(2), day(3)))
        self.assertFalse(service.place_hold(1, 11, day(0), day(3)))
        self.assertTrue(service.place_hold(1, 12, day(0), day(2)))

    def test_failed_renewal_keeps_the_old_hold(self):
        service = self.make_service()
        service.place_hold(1, 10, day(0), day(1))
        service.place_hold(1, 11, day(1), day(2))
        self.assertFalse(service.place_hold(1, 10, day(0), day(2)))
        service.confirm(1, 10, day(0), day(1))

    def test_hold_ends_exactly_at_the_limit(self):
        service = self.make_service()
        service.place_hold(1, 10, day(0), day(1))
        self.now += 599.5
        self.assertFalse(service.place_hold(1, 11, day(0), day(1)))
        self.now = 1600.0
        with self.assertRaises(HoldExpired):
            service.confirm(1, 10, day(0), day(1))
        self.assertTrue(service.place_hold(1, 11, day(0), day(1)))

    def test_a_missing_guest_is_an_error_and_not_a_taken_night(self):
        service = self.make_service()
        with self.assertRaises(sqlite3.IntegrityError):
            service.place_hold(1, None, day(0), day(2))
        self.assertTrue(service.place_hold(1, 11, day(0), day(2)))  # nothing was left behind

    def test_mixed_expired_live_and_free_nights(self):
        service = self.make_service()
        service.place_hold(1, 10, day(0), day(1))
        self.now += 300
        service.place_hold(1, 11, day(1), day(2))
        self.now += 300  # night 0 has just expired, night 1 is live, night 2 is free
        self.assertFalse(service.place_hold(1, 12, day(0), day(3)))
        self.assertTrue(service.place_hold(1, 11, day(0), day(3)))
        service.confirm(1, 11, day(0), day(3))

    def test_same_guest_renews(self):
        service = self.make_service()
        service.place_hold(1, 10, day(0), day(1))
        self.now += 500
        self.assertTrue(service.place_hold(1, 10, day(0), day(1)))
        self.now += 500
        service.confirm(1, 10, day(0), day(1))

    def test_confirm_needs_the_whole_live_hold(self):
        service = self.make_service()
        with self.assertRaises(HoldExpired):
            service.confirm(1, 10, day(0), day(1))
        service.place_hold(1, 10, day(0), day(2))
        with self.assertRaises(HoldExpired):
            service.confirm(1, 11, day(0), day(2))
        with self.assertRaises(HoldExpired):
            service.confirm(1, 10, day(0), day(3))
        self.now += 700  # the failed confirm above must not have booked nights 0 and 1
        self.assertTrue(service.place_hold(1, 11, day(0), day(2)))

    def test_booked_nights_stay_booked(self):
        service = self.make_service()
        service.place_hold(1, 10, day(0), day(2))
        service.confirm(1, 10, day(0), day(2))
        service.confirm(1, 10, day(0), day(2))  # a repeated confirm is harmless
        self.now += 10_000
        self.assertEqual(service.sweep(), 0)
        self.assertFalse(service.place_hold(1, 11, day(1), day(2)))
        self.assertFalse(service.place_hold(1, 10, day(1), day(2)))

    def test_sweep_counts_expired_nights(self):
        service = self.make_service()
        service.place_hold(1, 10, day(0), day(3))
        self.now += 300
        service.place_hold(2, 10, day(0), day(1))
        self.assertEqual(service.sweep(), 0)
        self.now += 300
        self.assertEqual(service.sweep(), 3)
        self.assertEqual(service.sweep(), 0)

    def test_bad_arguments(self):
        service = self.make_service()
        for method in (service.place_hold, service.confirm):
            for start, end in ((day(0), day(0)), (day(1), day(0)),
                               (datetime(2026, 8, 1, 15), datetime(2026, 8, 2, 11))):
                with self.assertRaises(ValueError):
                    method(1, 10, start, end)
        for args in (("", 600), (":memory:", 600), (self.path, 0), (self.path, -1)):
            with self.assertRaises(ValueError):
                HoldService(*args)

    def test_two_servers_and_many_threads_have_one_winner(self):
        servers = [self.make_service(), self.make_service()]
        for round_number in range(5):
            wins, errors = [], []
            barrier = threading.Barrier(8)

            def book(guest):
                try:
                    barrier.wait(timeout=10)
                    # Every stay contains night 3, so any two of them clash.
                    if servers[guest % 2].place_hold(round_number, guest, day(guest % 4), day(4)):
                        wins.append(guest)
                except Exception as error:
                    errors.append(error)

            threads = [threading.Thread(target=book, args=(g,)) for g in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual(errors, [])
            self.assertEqual(len(wins), 1)

    def test_random_against_a_plain_dictionary(self):
        rng = random.Random(7)
        servers = [self.make_service(50), self.make_service(50)]
        claims = {}  # (listing, night) -> (guest, end), where end None means booked
        for _ in range(600):
            self.now += rng.choice([0, 0, 1, 5, 25])
            service, listing, guest = rng.choice(servers), rng.randint(1, 2), rng.randint(1, 3)
            start = rng.randint(0, 6)
            end = start + rng.randint(1, 3)
            keys = [(listing, night) for night in range(start, end)]
            live = {k: v for k, v in claims.items() if v[1] is None or v[1] > self.now}
            action = rng.random()
            if action < 0.7:
                free = all(k not in live or (live[k][0] == guest and live[k][1] is not None) for k in keys)
                self.assertEqual(service.place_hold(listing, guest, day(start), day(end)), free)
                if free:
                    claims.update({k: (guest, self.now + 50) for k in keys})
            elif action < 0.9:
                if all(k in live and live[k][0] == guest for k in keys):
                    service.confirm(listing, guest, day(start), day(end))
                    claims.update({k: (guest, None) for k in keys})
                else:
                    with self.assertRaises(HoldExpired):
                        service.confirm(listing, guest, day(start), day(end))
            else:
                self.assertEqual(service.sweep(), len(claims) - len(live))
                claims = live
            if len([v for v in claims.values() if v[1] is None]) > 8:
                claims = {}
                os.remove(self.path)
                servers = [self.make_service(50), self.make_service(50)]


class FakeMailer:
    def __init__(self, broken=(), slow=()):
        self.broken, self.slow, self.sent = broken, slow, []

    async def send(self, guest_id):
        await asyncio.sleep(30 if guest_id in self.slow else 0)
        if guest_id in self.broken:
            raise ConnectionError("mail server down")
        self.sent.append(guest_id)


def run_notify(mailer, guest_ids, timeout_seconds=5.0):
    async def main():
        return await notify_guests(mailer, guest_ids, timeout_seconds)

    return asyncio.run(main())


class NotifyTests(unittest.TestCase):
    def test_all_messages_are_sent_before_it_returns(self):
        mailer = FakeMailer()
        self.assertEqual(run_notify(mailer, [1, 2, 3]), [])
        self.assertEqual(sorted(mailer.sent), [1, 2, 3])
        self.assertEqual(run_notify(mailer, []), [])

    def test_failures_are_reported_and_do_not_stop_the_rest(self):
        mailer = FakeMailer(broken={4, 1}, slow={3})
        self.assertEqual(run_notify(mailer, [4, 2, 3, 1, 5], 0.05), [4, 3, 1])
        self.assertEqual(sorted(mailer.sent), [2, 5])


class QuoteTests(unittest.TestCase):
    def test_total_above_the_32_bit_limit(self):
        self.assertEqual(quote_total(500_000_000, 5, 0), 2_500_000_000)
        self.assertEqual(quote_total(10_000, 3, 2_500), 32_500)

    def test_64_bit_limit(self):
        self.assertEqual(quote_total(2 ** 62, 1, 2 ** 62 - 1), 2 ** 63 - 1)
        with self.assertRaises(OverflowError):
            quote_total(2 ** 62, 2, 0)

    def test_bad_amounts(self):
        for bad in ((-1, 1, 0), (1, 0, 0), (1, -1, 0), (1, 1, -1)):
            with self.assertRaises(ValueError):
                quote_total(*bad)

    def test_nights(self):
        self.assertEqual(count_nights("2026-03-07", "2026-03-09"), 2)  # US clocks change on 8 March
        self.assertEqual(count_nights("2028-02-28", "2028-03-01"), 2)  # leap year
        self.assertEqual(count_nights("2026-12-31", "2027-01-01"), 1)

    def test_bad_days(self):
        for pair in (("2026-02-31", "2026-03-05"), ("2026-3-1", "2026-03-05"), ("20260301", "2026-03-05"),
                     ("2026-03-05", "2026-03-05"), ("2026-03-06", "2026-03-05"), ("", "2026-03-05"),
                     ("2026-03-0\u0661", "2026-03-05"), ("2026-03-01\n", "2026-03-05")):
            with self.assertRaises(ValueError):
                count_nights(*pair)


if __name__ == "__main__":
    unittest.main()
