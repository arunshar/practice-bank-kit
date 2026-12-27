"""Tests for s089. Run with: practicebank test s089 --target solution"""

import random
import unittest

from solution import (
    DailyCapPricing,
    HourlyByTierPricing,
    HourlyByVehiclePricing,
    OwnTierPolicy,
    ParkingLot,
    PayStation,
    PricingPolicy,
    SmallestFitPolicy,
    Spot,
    SpotPolicy,
    SpotTier,
    TicketState,
    Vehicle,
    VehicleType,
)

S, M, L = SpotTier.SMALL, SpotTier.MEDIUM, SpotTier.LARGE
KINDS = [(VehicleType.MOTORCYCLE, 1), (VehicleType.CAR, 2), (VehicleType.TRUCK, 3)]


def moto(plate):
    return Vehicle(plate, VehicleType.MOTORCYCLE)


def car(plate):
    return Vehicle(plate, VehicleType.CAR)


def truck(plate):
    return Vehicle(plate, VehicleType.TRUCK)


def by_tier():
    return HourlyByTierPricing({S: 100, M: 200, L: 400})


def by_vehicle():
    return HourlyByVehiclePricing(
        {VehicleType.MOTORCYCLE: 50, VehicleType.CAR: 150, VehicleType.TRUCK: 500}
    )


def make_lot(*rows, pricing=None, policy=None):
    spots = [Spot(spot_id, tier) for spot_id, tier in rows]
    return ParkingLot(spots, pricing or by_tier(), policy)


def spot_id(ticket):
    return None if ticket is None else ticket.spot.spot_id


def one_stay(pricing, vehicle, tier, minutes):
    lot = make_lot((1, tier), pricing=pricing)
    ticket = lot.park(vehicle, 7)
    return lot.leave(ticket.ticket_id, 7 + minutes).fee_cents


class ExampleTests(unittest.TestCase):
    def test_example_1_assignment(self):
        lot = make_lot((1, L), (2, M), (3, S), (4, S))
        self.assertEqual(spot_id(lot.park(moto("M1"), 0)), 3)
        self.assertEqual(spot_id(lot.park(car("C1"), 0)), 2)
        second = lot.park(car("C2"), 0)
        self.assertEqual(spot_id(second), 1)
        self.assertIsNone(lot.park(truck("T1"), 5))
        receipt = lot.leave(second.ticket_id, 61)
        self.assertEqual((receipt.fee_cents, receipt.exit_minute), (800, 61))
        self.assertEqual(receipt.ticket, second)
        self.assertEqual(spot_id(lot.park(truck("T1"), 62)), 1)

    def test_example_2_hour_boundaries(self):
        for minutes, fee in ((0, 200), (1, 200), (60, 200), (61, 400), (120, 400), (121, 600)):
            with self.subTest(minutes=minutes):
                self.assertEqual(one_stay(by_tier(), car("A"), M, minutes), fee)

    def test_example_3_daily_cap(self):
        pricing = DailyCapPricing(by_tier(), 1000)
        for minutes, fee in ((240, 800), (300, 1000), (301, 1000), (1440, 1000),
                             (1441, 1200), (2880, 2000), (0, 200)):
            with self.subTest(minutes=minutes):
                self.assertEqual(one_stay(pricing, car("A"), M, minutes), fee)

    def test_example_4_pay_station(self):
        lot = make_lot((1, M))
        station = PayStation(lot, 15)
        t = lot.park(car("A"), 0).ticket_id
        with self.assertRaises(ValueError):
            station.leave(t, 50)
        self.assertEqual(station.pay(t, 50), 200)
        self.assertIs(station.state(t, 65), TicketState.PAID)
        self.assertIs(station.state(t, 66), TicketState.UNPAID)
        self.assertEqual(station.pay(t, 66), 200)
        self.assertEqual(station.leave(t, 70).fee_cents, 400)
        self.assertEqual(lot.free_count(M), 1)


class SpotRuleTests(unittest.TestCase):
    def test_each_type_against_each_single_spot(self):
        for policy, exact in ((SmallestFitPolicy(), False), (OwnTierPolicy(), True)):
            for kind, need in KINDS:
                for tier in SpotTier:
                    with self.subTest(exact=exact, kind=kind, tier=tier):
                        lot = make_lot((9, tier), policy=policy)
                        fits = tier == need if exact else tier >= need
                        self.assertEqual(
                            spot_id(lot.park(Vehicle("X", kind), 0)), 9 if fits else None
                        )

    def test_motorcycle_uses_tiers_from_small_to_large(self):
        lot = make_lot((1, L), (2, M), (3, S))
        self.assertEqual([spot_id(lot.park(moto(p), 0)) for p in "ABCD"], [3, 2, 1, None])

    def test_lowest_id_is_reused_first(self):
        lot = make_lot((7, S), (5, S), (6, S))
        tickets = [lot.park(moto(p), 0) for p in "ABC"]
        self.assertEqual([spot_id(t) for t in tickets], [5, 6, 7])
        lot.leave(tickets[1].ticket_id, 1)
        lot.leave(tickets[0].ticket_id, 1)
        self.assertEqual([spot_id(lot.park(moto(p), 2)) for p in "DE"], [5, 6])

    def test_parked_vehicle_is_never_moved(self):
        lot = make_lot((1, S), (2, M))
        first = lot.park(moto("A"), 0)
        lot.park(moto("B"), 0)
        lot.leave(first.ticket_id, 1)
        self.assertIsNone(lot.park(car("C"), 2))
        self.assertEqual(lot.find_ticket("B").spot, Spot(2, M))

    def test_new_rules_plug_in_without_changing_the_lot(self):
        class LargestFirst(SpotPolicy):
            def tiers_for(self, vehicle):
                return [L, M, S]

        class Flat(PricingPolicy):
            def fee(self, ticket, minutes):
                return 777

        lot = make_lot((1, S), (2, L), pricing=Flat(), policy=LargestFirst())
        ticket = lot.park(moto("A"), 0)
        self.assertEqual(spot_id(ticket), 2)
        self.assertEqual(lot.leave(ticket.ticket_id, 9999).fee_cents, 777)

    def test_interfaces_cannot_be_created(self):
        for interface in (SpotPolicy, PricingPolicy):
            with self.assertRaises(TypeError):
                interface()


class PricingTests(unittest.TestCase):
    def test_tier_rate_follows_the_spot_and_vehicle_rate_does_not(self):
        self.assertEqual(one_stay(by_tier(), moto("A"), L, 30), 400)
        self.assertEqual(one_stay(by_vehicle(), moto("A"), L, 30), 50)
        self.assertEqual(one_stay(by_vehicle(), truck("A"), L, 61), 1000)

    def test_cap_wraps_any_rule_even_another_cap(self):
        self.assertEqual(one_stay(DailyCapPricing(by_vehicle(), 120), car("A"), M, 5), 120)
        nested = DailyCapPricing(DailyCapPricing(by_tier(), 1000), 900)
        self.assertEqual(one_stay(nested, car("A"), M, 1440), 900)
        self.assertEqual(one_stay(DailyCapPricing(by_tier(), 0), car("A"), M, 5000), 0)

    def test_rate_table_is_copied(self):
        rates = {S: 1, M: 2, L: 3}
        pricing = HourlyByTierPricing(rates)
        rates[M] = 999
        self.assertEqual(one_stay(pricing, car("A"), M, 1), 2)

    def test_bad_rates(self):
        for rates in ({S: 1, M: 2}, {S: 1, M: 2, L: -1}, {S: 1, M: 2, L: 1.5},
                      {S: 1, M: 2, L: True}, {}):
            with self.subTest(rates=rates), self.assertRaises(ValueError):
                HourlyByTierPricing(rates)
        with self.assertRaises(ValueError):
            HourlyByVehiclePricing({S: 1, M: 2, L: 3})
        with self.assertRaises(ValueError):
            DailyCapPricing(by_tier(), -1)
        with self.assertRaises(ValueError):
            DailyCapPricing("hourly", 1)

    def test_negative_minutes(self):
        ticket = make_lot((1, M)).park(car("A"), 0)
        for pricing in (by_tier(), by_vehicle(), DailyCapPricing(by_tier(), 5)):
            with self.assertRaises(ValueError):
                pricing.fee(ticket, -1)


class LotStateTests(unittest.TestCase):
    def test_empty_lot(self):
        lot = make_lot()
        self.assertIsNone(lot.park(moto("A"), 0))
        self.assertEqual([lot.free_count(t) for t in SpotTier], [0, 0, 0])

    def test_ticket_ids_count_successes_and_are_not_reused(self):
        lot = make_lot((1, S))
        first = lot.park(moto("A"), 0)
        self.assertIsNone(lot.park(moto("B"), 0))
        lot.leave(first.ticket_id, 0)
        second = lot.park(moto("B"), 0)
        self.assertEqual((first.ticket_id, second.ticket_id), (1, 2))

    def test_find_ticket_and_fee_due_do_not_change_anything(self):
        lot = make_lot((1, M))
        ticket = lot.park(car("A"), 10)
        self.assertEqual(lot.fee_due(ticket.ticket_id, 71), 400)
        self.assertEqual(lot.fee_due(ticket.ticket_id, 70), 200)
        self.assertEqual(lot.find_ticket("A"), ticket)
        self.assertIsNone(lot.find_ticket("a"))  # plates are compared exactly
        self.assertEqual(lot.free_count(M), 0)
        lot.leave(ticket.ticket_id, 71)
        self.assertIsNone(lot.find_ticket("A"))
        self.assertEqual(lot.free_count(M), 1)

    def test_failed_calls_change_nothing(self):
        lot = make_lot((1, L), (2, L))
        ticket = lot.park(car("A"), 100)
        for call in (
            lambda: lot.park(truck("A"), 101),  # same plate, other type
            lambda: lot.leave(ticket.ticket_id, 99),  # before the entry
            lambda: lot.leave(2, 101),  # never issued
            lambda: lot.leave(True, 101),  # equals 1 in Python
            lambda: lot.leave(0, 101),
            lambda: lot.leave(ticket.ticket_id, 101.0),
            lambda: lot.fee_due(ticket.ticket_id, 99),
            lambda: lot.park(car("B"), -1),
            lambda: lot.park("B", 101),
        ):
            with self.assertRaises(ValueError):
                call()
            self.assertEqual(lot.free_count(L), 1)
            self.assertEqual(lot.find_ticket("A"), ticket)
        lot.leave(ticket.ticket_id, 100)
        with self.assertRaises(ValueError):
            lot.leave(ticket.ticket_id, 100)  # second use of one ticket
        self.assertEqual(lot.free_count(L), 2)

    def test_failing_price_rule_keeps_the_vehicle_inside(self):
        class Broken(PricingPolicy):
            def fee(self, ticket, minutes):
                raise RuntimeError("price service is down")

        lot = make_lot((1, M), pricing=Broken())
        ticket = lot.park(car("A"), 0)
        with self.assertRaises(RuntimeError):
            lot.leave(ticket.ticket_id, 5)
        self.assertEqual(lot.find_ticket("A"), ticket)
        self.assertEqual(lot.free_count(M), 0)

    def test_bad_objects(self):
        for bad_id in (0, -1, True, 1.0, "1", None):
            with self.subTest(bad_id=bad_id), self.assertRaises(ValueError):
                Spot(bad_id, S)
        for plate in ("", "  ", None, 7):
            with self.subTest(plate=plate), self.assertRaises(ValueError):
                moto(plate)
        for call in (
            lambda: Spot(1, 1),
            lambda: Vehicle("A", "car"),
            lambda: make_lot((1, S), (1, L)),
            lambda: ParkingLot([(1, S)], by_tier()),
            lambda: ParkingLot([], None),
            lambda: ParkingLot([], by_tier(), "smallest"),
            lambda: make_lot((1, S)).free_count(1),
        ):
            with self.assertRaises(ValueError):
                call()


class PayStationTests(unittest.TestCase):
    def setUp(self):
        self.lot = make_lot((1, M), (2, M))
        self.station = PayStation(self.lot, 15)
        self.t = self.lot.park(car("A"), 0).ticket_id

    def test_paid_ticket_owes_nothing_until_the_time_runs_out(self):
        self.assertEqual(self.station.amount_due(self.t, 55), 200)
        self.station.pay(self.t, 55)
        # Minute 61 starts a second hour, but the driver is on the way out.
        self.assertEqual(self.station.amount_due(self.t, 70), 0)
        self.assertEqual(self.station.amount_due(self.t, 71), 200)
        self.assertEqual(self.station.leave(self.t, 70).fee_cents, 200)

    def test_late_driver_in_the_same_hour_pays_zero_again(self):
        self.station.pay(self.t, 10)
        with self.assertRaises(ValueError):
            self.station.leave(self.t, 26)
        self.assertEqual(self.station.pay(self.t, 26), 0)
        self.assertEqual(self.station.leave(self.t, 41).fee_cents, 200)

    def test_rejected_calls(self):
        self.station.pay(self.t, 10)
        for call in (
            lambda: self.station.pay(self.t, 25),  # already paid
            lambda: self.station.state(self.t, 9),  # before the payment
            lambda: self.station.pay(99, 10),
            lambda: PayStation(self.lot, -1),
            lambda: PayStation(None),
        ):
            with self.assertRaises(ValueError):
                call()
        self.station.leave(self.t, 10)
        for call in (self.station.leave, self.station.pay, self.station.state):
            with self.assertRaises(ValueError):
                call(self.t, 10)

    def test_zero_exit_minutes_and_separate_tickets(self):
        station = PayStation(self.lot, 0)
        other = self.lot.park(car("B"), 0).ticket_id
        station.pay(self.t, 5)
        self.assertIs(station.state(self.t, 5), TicketState.PAID)
        self.assertIs(station.state(self.t, 6), TicketState.UNPAID)
        self.assertIs(station.state(other, 5), TicketState.UNPAID)


class RandomTests(unittest.TestCase):
    def test_against_full_scan(self):
        rng = random.Random(89)
        rates = {1: 100, 2: 200, 3: 400}
        for case in range(300):
            exact, capped = case % 2 == 1, case % 3 == 0
            ids = rng.sample(range(1, 60), rng.randint(0, 12))
            tiers = {i: rng.randint(1, 3) for i in ids}
            lot = make_lot(
                *[(i, SpotTier(t)) for i, t in tiers.items()],
                pricing=DailyCapPricing(by_tier(), 1500) if capped else by_tier(),
                policy=OwnTierPolicy() if exact else SmallestFitPolicy(),
            )
            held = {}  # ticket id -> (spot id, entry minute)
            now = 0
            for step in range(60):
                now += rng.choice((0, 1, 59, 60, 61, 700))
                if held and rng.random() < 0.45:
                    ticket_id = rng.choice(sorted(held))
                    spot, entry = held.pop(ticket_id)
                    # Count the fee hour by hour, and close a block after each day.
                    fee, block, minute = 0, 0, entry
                    while minute < now or minute == entry:
                        block += rates[tiers[spot]]
                        minute += 60
                        if (minute - entry) % 1440 == 0 or minute >= now:
                            fee += min(block, 1500) if capped else block
                            block = 0
                    self.assertEqual(lot.leave(ticket_id, now).fee_cents, fee)
                else:
                    kind, need = rng.choice(KINDS)
                    used = {spot for spot, _ in held.values()}
                    options = [
                        (t, i) for i, t in tiers.items()
                        if i not in used and (t == need if exact else t >= need)
                    ]
                    ticket = lot.park(Vehicle(f"P{step}", kind), now)
                    self.assertEqual(spot_id(ticket), min(options)[1] if options else None)
                    if ticket:
                        held[ticket.ticket_id] = (ticket.spot.spot_id, now)
                used = {spot for spot, _ in held.values()}
                for tier in SpotTier:
                    free = sum(1 for i, t in tiers.items() if i not in used and t == tier)
                    self.assertEqual(lot.free_count(tier), free)

    def test_arrivals_only_fill_whenever_a_full_assignment_exists(self):
        # solution.md claims this for the smallest fit when no vehicle leaves.
        rng = random.Random(890)
        for _ in range(500):
            sizes = [rng.randint(1, 3) for _ in range(rng.randint(1, 8))]
            needs = [rng.randint(1, s) for s in sizes]
            rng.shuffle(needs)
            lot = make_lot(*[(i, SpotTier(s)) for i, s in enumerate(sizes, 1)])
            got = [
                spot_id(lot.park(Vehicle(f"P{i}", KINDS[need - 1][0]), 0))
                for i, need in enumerate(needs)
            ]
            self.assertEqual(sorted(got), list(range(1, len(sizes) + 1)))

    def test_large_lot(self):
        n = 50_000
        lot = make_lot(*[(i, S) for i in range(n, 0, -1)])
        for i in range(1, n + 1):
            self.assertEqual(spot_id(lot.park(moto(f"A{i}"), 0)), i)
        for i in range(n, 0, -1):
            lot.leave(i, 1)
        self.assertEqual(spot_id(lot.park(moto("Z"), 2)), 1)



class AdversarialTests(unittest.TestCase):
    def test_find_ticket_rejects_a_plate_that_is_not_text(self):
        lot = make_lot((1, S))
        for bad in (None, 7, ["A"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                lot.find_ticket(bad)

    def test_same_plate_can_return_after_leaving_and_starts_a_new_stay(self):
        lot = make_lot((1, M))
        station = PayStation(lot)
        first = lot.park(car("A"), 0).ticket_id
        station.pay(first, 0)
        station.leave(first, 0)
        second = lot.park(car("A"), 1).ticket_id
        self.assertIs(station.state(second, 1), TicketState.UNPAID)
        with self.assertRaises(ValueError):
            station.leave(second, 1)

    def test_capped_price_never_falls_as_a_stay_gets_longer(self):
        ticket = make_lot((1, M)).park(car("A"), 0)
        for cap in (0, 150, 1000, 10**9):
            pricing = DailyCapPricing(by_tier(), cap)
            fees = [pricing.fee(ticket, m) for m in range(3 * 1440 + 2)]
            self.assertEqual(fees, sorted(fees))

    def test_failing_price_rule_at_the_pay_station_loses_no_payment(self):
        class Fragile(PricingPolicy):
            broken = False

            def fee(self, ticket, minutes):
                if self.broken:
                    raise RuntimeError("price service is down")
                return 500

        rule = Fragile()
        lot = make_lot((1, M), pricing=rule)
        station = PayStation(lot)
        t = lot.park(car("A"), 0).ticket_id
        station.pay(t, 1)
        rule.broken = True
        with self.assertRaises(RuntimeError):
            station.leave(t, 2)
        self.assertEqual(lot.free_count(M), 0)
        rule.broken = False
        self.assertEqual(station.leave(t, 3).fee_cents, 500)


if __name__ == "__main__":
    unittest.main()
