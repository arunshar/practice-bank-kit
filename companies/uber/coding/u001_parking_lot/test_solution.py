"""Tests for u001. Run with: practicebank test u001 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    Bus,
    Car,
    FlatRate,
    HourlyRate,
    MembershipRate,
    Motorcycle,
    ParkingAssignment,
    ParkingError,
    ParkingEvent,
    ParkingGarage,
    ParkingLot,
    PlateParkingLot,
    SlotType,
    Vehicle,
)

BIKE, CAR = SlotType.BIKE, SlotType.CAR


def row(prefix, pattern):
    """row("a", "bcc") is a level with bike slot a0 and car slots a1 and a2."""
    kinds = {"b": BIKE, "c": CAR}
    return [(f"{prefix}{i}", kinds[ch]) for i, ch in enumerate(pattern)]


class BruteLot:
    """Rescan plain lists on every call."""

    def __init__(self, patterns):
        self.cells = [
            [[f"{chr(97 + n)}{i}", ch, None] for i, ch in enumerate(pattern)]
            for n, pattern in enumerate(patterns)
        ]

    def park(self, plate, kind):
        length = 5 if kind == "bus" else 1
        for want in "bc" if kind == "moto" else "c":
            for level in self.cells:
                for start in range(len(level) - length + 1):
                    window = level[start : start + length]
                    if all(ch == want and who is None for _, ch, who in window):
                        for cell in window:
                            cell[2] = plate
                        return window[0][0]
        return None

    def unpark(self, slot_id):
        plate = next(c[2] for lv in self.cells for c in lv if c[0] == slot_id)
        for level in self.cells:
            for cell in level:
                if cell[2] == plate:
                    cell[2] = None

    def held(self, plate):
        return tuple(c[0] for lv in self.cells for c in lv if c[2] == plate)

    def free(self, n, want):
        return sum(1 for _, ch, who in self.cells[n] if ch == want and who is None)


class SlotKeyedTests(unittest.TestCase):
    def test_example_2_levels(self):
        lot = ParkingLot([row("a", "bc"), row("b", "bc")])
        self.assertEqual(lot.park(Motorcycle("M1")), "a0")
        self.assertEqual(lot.park(Motorcycle("M2")), "b0")
        self.assertEqual(lot.park(Motorcycle("M3")), "a1")
        self.assertEqual(lot.available_slots(0, CAR), 0)
        self.assertEqual(lot.available_slots(1, CAR), 1)
        self.assertEqual(lot.park(Car("C1")), "b1")
        self.assertIsNone(lot.park(Car("C2")))
        self.assertIsNone(lot.unpark("a1"))
        self.assertEqual(lot.park(Car("C2")), "a1")

    def test_example_3_bus(self):
        lot = ParkingLot([row("a", "ccccbccc"), row("b", "cccccc")])
        self.assertEqual(lot.park(Bus("B1")), "b0")
        self.assertEqual(lot.slots_of("B1"), ("b0", "b1", "b2", "b3", "b4"))
        self.assertEqual(lot.available_slots(1, CAR), 1)
        self.assertIsNone(lot.park(Bus("B2")))
        lot.unpark("b3")  # any slot of the bus ends its stay
        self.assertEqual(lot.available_slots(1, CAR), 6)
        self.assertEqual(lot.slots_of("B1"), ())

    def test_bus_needs_exactly_five_in_a_row(self):
        self.assertIsNone(ParkingLot([row("a", "cccc")]).park(Bus("B")))
        self.assertEqual(ParkingLot([row("a", "ccccc")]).park(Bus("B")), "a0")
        # A run never continues on the next level.
        self.assertIsNone(ParkingLot([row("a", "ccc"), row("b", "ccc")]).park(Bus("B")))

    def test_occupied_slot_breaks_the_run(self):
        lot = ParkingLot([row("a", "ccccccccc")])
        for i in range(5):
            self.assertEqual(lot.park(Car(f"C{i}")), f"a{i}")
        for i in range(4):
            lot.unpark(f"a{i}")
        self.assertEqual(lot.available_slots(0, CAR), 8)
        self.assertIsNone(lot.park(Bus("B")))
        lot.unpark("a4")
        self.assertEqual(lot.park(Bus("B")), "a0")

    def test_cars_after_a_bus_skip_its_slots(self):
        lot = ParkingLot([row("a", "cccccc")])
        self.assertEqual(lot.park(Bus("B")), "a0")
        self.assertEqual(lot.park(Car("C1")), "a5")
        self.assertIsNone(lot.park(Car("C2")))
        lot.unpark("a0")
        self.assertEqual([lot.park(Car(f"D{i}")) for i in range(6)],
                         ["a0", "a1", "a2", "a3", "a4", None])

    def test_car_never_uses_a_bike_slot(self):
        lot = ParkingLot([row("a", "bb")])
        self.assertIsNone(lot.park(Car("C")))
        self.assertEqual(lot.available_slots(0, BIKE), 2)

    def test_lowest_position_is_reused_first(self):
        lot = ParkingLot([row("a", "ccc")])
        for name in "XYZ":
            lot.park(Car(name))
        lot.unpark("a2")
        lot.unpark("a0")
        self.assertEqual(lot.park(Car("W")), "a0")
        self.assertEqual(lot.park(Car("V")), "a2")

    def test_empty_lots(self):
        self.assertIsNone(ParkingLot([]).park(Car("C")))
        lot = ParkingLot([[], row("b", "c")])
        self.assertEqual(lot.available_slots(0, CAR), 0)
        self.assertEqual(lot.park(Car("C")), "b0")

    def test_state_errors_change_nothing(self):
        lot = ParkingLot([row("a", "cc")])
        lot.park(Car("C"))
        with self.assertRaises(ParkingError):
            lot.park(Car("C"))
        with self.assertRaises(ParkingError):
            lot.unpark("a1")
        with self.assertRaises(ValueError):
            lot.unpark("zz")
        self.assertEqual(lot.available_slots(0, CAR), 1)
        self.assertEqual(lot.slots_of("C"), ("a0",))

    def test_a_refused_vehicle_may_try_again(self):
        lot = ParkingLot([row("a", "c")])
        lot.park(Car("C1"))
        self.assertIsNone(lot.park(Car("C2")))
        self.assertEqual(lot.slots_of("C2"), ())
        lot.unpark("a0")
        self.assertEqual(lot.park(Car("C2")), "a0")

    def test_bad_input(self):
        lot = ParkingLot([row("a", "c"), row("b", "c")])
        for level in (-1, 2, True, "0", None):
            with self.subTest(level=level), self.assertRaises(ValueError):
                lot.available_slots(level, CAR)
        with self.assertRaises(ValueError):
            lot.available_slots(0, "car")
        with self.assertRaises(ValueError):
            lot.park("C1")
        for plate in ("", "  ", None, 7):
            with self.subTest(plate=plate), self.assertRaises(ValueError):
                Car(plate)
        for levels in (
            [[("a", CAR), ("a", CAR)]],
            [[("a", CAR)], [("a", BIKE)]],
            [[("", CAR)]],
            [[("a", "car")]],
        ):
            with self.subTest(levels=levels), self.assertRaises(ValueError):
                ParkingLot(levels)

    def test_ids_of_the_wrong_type(self):
        lot = ParkingLot([row("a", "c")])
        lot.park(Car("C"))
        for wrong in (None, 0, ["a0"]):
            with self.subTest(wrong=wrong):
                with self.assertRaises(ValueError):
                    lot.unpark(wrong)
                with self.assertRaises(ValueError):
                    lot.slots_of(wrong)
        self.assertEqual(lot.slots_of("C"), ("a0",))

    def test_a_plate_cannot_change_while_parked(self):
        lot = ParkingLot([row("a", "ccccc")])
        bus = Bus("B")
        lot.park(bus)
        with self.assertRaises(AttributeError):
            bus.license_plate = "X"
        lot.unpark("a4")  # a changed plate would leave the slots taken
        self.assertEqual(lot.available_slots(0, CAR), 5)

    def test_motorcycle_in_a_car_slot_breaks_the_run(self):
        lot = ParkingLot([row("a", "cccccc"), row("b", "b")])
        self.assertEqual(lot.park(Motorcycle("M1")), "b0")
        self.assertEqual(lot.park(Motorcycle("M2")), "a0")
        self.assertEqual(lot.park(Bus("B")), "a1")  # the run ends in the last slot
        self.assertIsNone(lot.park(Motorcycle("M3")))
        lot.unpark("a5")
        self.assertEqual(lot.park(Car("C1")), "a1")
        self.assertIsNone(lot.park(Bus("B")))

    def test_new_vehicle_type_needs_no_change_to_the_lot(self):
        class Van(Vehicle):
            slot_preference = (SlotType.CAR,)
            slots_needed = 2

        lot = ParkingLot([row("a", "cbcc")])
        self.assertEqual(lot.park(Van("V")), "a2")
        self.assertEqual(lot.slots_of("V"), ("a2", "a3"))
        with self.assertRaises(TypeError):
            Vehicle("X")  # the general type is abstract

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        makers = {"moto": Motorcycle, "car": Car, "bus": Bus}
        buses = full = 0
        for _ in range(250):
            patterns = [
                "".join(rng.choice("bcccccc") for _ in range(rng.randint(0, 14)))
                for _ in range(rng.randint(1, 3))
            ]
            lot = ParkingLot([row(chr(97 + n), p) for n, p in enumerate(patterns)])
            brute = BruteLot(patterns)
            parked = []
            for step in range(60):
                if parked and rng.random() < 0.45:
                    plate = parked.pop(rng.randrange(len(parked)))
                    slot_id = rng.choice(brute.held(plate))
                    brute.unpark(slot_id)
                    lot.unpark(slot_id)
                else:
                    plate, kind = f"P{step}", rng.choice(["moto", "car", "bus"])
                    expected = brute.park(plate, kind)
                    self.assertEqual(lot.park(makers[kind](plate)), expected)
                    self.assertEqual(lot.slots_of(plate), brute.held(plate))
                    if expected is None:
                        full += 1
                    else:
                        parked.append(plate)
                        buses += kind == "bus"
                for n in range(len(patterns)):
                    self.assertEqual(lot.available_slots(n, BIKE), brute.free(n, "b"))
                    self.assertEqual(lot.available_slots(n, CAR), brute.free(n, "c"))
        self.assertGreater(buses, 100)  # the cases above really occurred
        self.assertGreater(full, 100)

    def test_memory_stays_flat_when_buses_come_and_go(self):
        lot, bus = ParkingLot([row("a", "ccccc")]), Bus("B")
        tracemalloc.start()
        try:
            for _ in range(10_000):
                lot.park(bus)
                lot.unpark("a2")
            kept = tracemalloc.get_traced_memory()[0]
        finally:
            tracemalloc.stop()
        self.assertLess(kept, 50_000)
        self.assertEqual(lot.available_slots(0, CAR), 5)

    def test_large_lot(self):
        levels = [[(f"{n}-{i}", CAR) for i in range(5000)] for n in range(4)]
        lot = ParkingLot(levels)
        ids = [lot.park(Car(f"C{i}")) for i in range(20000)]
        self.assertEqual((ids[0], ids[-1]), ("0-0", "3-4999"))
        self.assertIsNone(lot.park(Car("late")))
        for slot_id in ids:
            lot.unpark(slot_id)
        self.assertEqual([lot.available_slots(n, CAR) for n in range(4)], [5000] * 4)


class PlateKeyedTests(unittest.TestCase):
    def setUp(self):
        self.lot = PlateParkingLot(
            [
                ("m1", SlotType.MOTORCYCLE),
                ("m2", SlotType.MOTORCYCLE),
                ("r1", SlotType.REGULAR),
            ]
        )

    def test_example_1_from_the_source(self):
        lot = self.lot
        self.assertEqual(lot.park(Motorcycle("moto-1")).spot_id, "m1")
        self.assertEqual(lot.park(Car("car-1")), ParkingAssignment("car-1", "r1"))
        with self.assertRaises(ParkingError):
            lot.park(Car("car-2"))
        self.assertEqual(lot.check_car("moto-1"), ParkingAssignment("moto-1", "m1"))
        self.assertEqual(lot.unpark("moto-1"), ParkingAssignment("moto-1", "m1"))
        self.assertIsNone(lot.check_car("moto-1"))
        self.assertEqual(lot.park(Motorcycle("moto-2")).spot_id, "m1")

    def test_motorcycle_falls_back_to_regular(self):
        spots = [self.lot.park(Motorcycle(p)).spot_id for p in "ABC"]
        self.assertEqual(spots, ["m1", "m2", "r1"])
        with self.assertRaises(ParkingError):
            self.lot.park(Motorcycle("D"))

    def test_errors(self):
        self.lot.park(Motorcycle("A"))
        with self.assertRaises(ParkingError):
            self.lot.park(Motorcycle("A"))
        with self.assertRaises(ParkingError):
            self.lot.unpark("B")
        self.assertIsNone(self.lot.check_car("B"))
        self.lot.unpark("A")
        with self.assertRaises(ParkingError):
            self.lot.unpark("A")
        with self.assertRaises(ValueError):
            self.lot.park(Bus("B"))


class GarageTests(unittest.TestCase):
    def setUp(self):
        self.rates = HourlyRate({Motorcycle: 100, Car: 300})
        self.garage = ParkingGarage([row("a", "bccccc")], self.rates)

    def test_example_4_tickets_fees_and_log(self):
        g = self.garage
        t1 = g.check_in(Car("C1"), 10)
        t2 = g.check_in(Motorcycle("M1"), 20)
        self.assertEqual((t1.ticket_id, t1.slot_ids, t1.entry_minute), ("T1", ("a1",), 10))
        self.assertEqual(t2.ticket_id, "T2")
        self.assertEqual(g.available_slots(0, CAR), 4)
        receipt = g.check_out("T1", 71)
        self.assertEqual((receipt.exit_minute, receipt.fee_cents), (71, 600))
        self.assertEqual(g.available_slots(0, CAR), 5)
        self.assertEqual(
            g.events(),
            (
                ParkingEvent(10, "enter", "C1", ("a1",)),
                ParkingEvent(20, "enter", "M1", ("a0",)),
                ParkingEvent(71, "exit", "C1", ("a1",)),
            ),
        )

    def test_ticket_validation(self):
        g = self.garage
        g.check_in(Car("C1"), 10)
        for ticket_id in ("T0", "T2", ""):
            with self.subTest(ticket_id=ticket_id), self.assertRaises(ParkingError):
                g.check_out(ticket_id, 20)
        for ticket_id in (None, 1, ["T1"]):
            with self.subTest(ticket_id=ticket_id), self.assertRaises(ValueError):
                g.check_out(ticket_id, 20)
        with self.assertRaises(ValueError):
            g.check_out("T1", 9)
        with self.assertRaises(ValueError):
            g.check_in(Car("C2"), -1)
        g.check_out("T1", 10)
        with self.assertRaises(ParkingError):
            g.check_out("T1", 11)
        # The same car gets a new ticket, and the old one stays invalid.
        self.assertEqual(g.check_in(Car("C1"), 12).ticket_id, "T2")
        with self.assertRaises(ParkingError):
            g.check_out("T1", 13)

    def test_billing_error_keeps_the_bus_parked(self):
        g = self.garage
        ticket = g.check_in(Bus("B"), 0)
        self.assertEqual(ticket.slot_ids, ("a1", "a2", "a3", "a4", "a5"))
        for _ in range(2):  # a failed call must not use up the ticket
            with self.assertRaisesRegex(ValueError, "rate"):
                g.check_out(ticket.ticket_id, 5)
        self.assertEqual(g.available_slots(0, CAR), 0)
        self.assertEqual(len(g.events()), 1)

    def test_full_garage_leaves_no_trace(self):
        g = ParkingGarage([row("a", "c")], FlatRate(500))
        g.check_in(Car("C1"), 0)
        self.assertIsNone(g.check_in(Car("C2"), 1))
        self.assertEqual(len(g.events()), 1)
        self.assertEqual(g.check_out("T1", 2).fee_cents, 500)
        self.assertEqual(g.check_in(Car("C2"), 3).ticket_id, "T2")

    def test_hourly_rate_boundaries(self):
        for minutes, fee in [(0, 0), (1, 300), (60, 300), (61, 600), (120, 600)]:
            with self.subTest(minutes=minutes):
                self.assertEqual(self.rates.fee(Car("C"), minutes), fee)
        self.assertEqual(self.rates.fee(Motorcycle("M"), 61), 200)

    def test_other_strategies(self):
        plan = MembershipRate(["C1"], self.rates)
        self.assertEqual(plan.fee(Car("C1"), 500), 0)
        self.assertEqual(plan.fee(Car("C2"), 60), 300)
        self.assertEqual(FlatRate(250).fee(Car("C2"), 0), 250)

    def test_billing_input_errors(self):
        for strategy in (self.rates, FlatRate(1), MembershipRate(["C"], FlatRate(1))):
            with self.assertRaises(ValueError):
                strategy.fee(Car("C"), -1)
        with self.assertRaises(ValueError):
            FlatRate(-1)
        with self.assertRaises(ValueError):
            HourlyRate({Car: -5})


if __name__ == "__main__":
    unittest.main()
