"""Tests for a087. Run with: practicebank test a087 --target solution"""

import random
import unittest

from solution import ParkingLot, Priority, Spot, SpotSize, Vehicle, VehicleType

S, M, L = SpotSize.SMALL, SpotSize.MEDIUM, SpotSize.LARGE


def moto(plate, electric=False):
    return Vehicle(plate, VehicleType.MOTORCYCLE, electric)


def car(plate, electric=False):
    return Vehicle(plate, VehicleType.CAR, electric)


def truck(plate, electric=False):
    return Vehicle(plate, VehicleType.TRUCK, electric)


class BruteLot:
    """Scan every spot and keep the best key."""

    def __init__(self, rows, size_first):
        self.rows = rows  # (id, size number, has charger)
        self.size_first = size_first
        self.held = {}

    def park(self, plate, need, electric):
        best = None
        for spot_id, size, charger in self.rows:
            if spot_id in self.held.values() or size < need:
                continue
            miss = int(charger != electric)
            key = (size, miss, spot_id) if self.size_first else (miss, size, spot_id)
            if best is None or key < best:
                best = key
        if best is None:
            return None
        self.held[plate] = best[2]
        return best[2]

    def leave(self, plate):
        return self.held.pop(plate)

    def free_count(self, size, charger):
        taken = set(self.held.values())
        return sum(
            1 for i, s, c in self.rows if i not in taken and s == size and c == charger
        )


class ExampleTests(unittest.TestCase):
    def test_example_1_smallest_fit(self):
        lot = ParkingLot([Spot(1, L), Spot(2, M), Spot(3, S), Spot(4, S)])
        self.assertEqual(lot.park(moto("M1")), 3)
        self.assertEqual(lot.park(car("C1")), 2)
        self.assertEqual(lot.park(car("C2")), 1)
        self.assertIsNone(lot.park(truck("T1")))
        self.assertEqual(lot.leave("C2"), 1)
        self.assertEqual(lot.park(truck("T1")), 1)
        self.assertEqual(lot.park(moto("M2")), 4)
        self.assertIsNone(lot.park(moto("M3")))

    def test_example_2_reuse_lowest_id(self):
        lot = ParkingLot([Spot(7, S), Spot(5, S), Spot(6, S)])
        self.assertEqual([lot.park(moto(p)) for p in "ABC"], [5, 6, 7])
        self.assertEqual(lot.leave("B"), 6)
        self.assertEqual(lot.leave("A"), 5)
        self.assertEqual([lot.park(moto(p)) for p in "DE"], [5, 6])

    def test_example_3_charging(self):
        lot = ParkingLot([Spot(1, M), Spot(2, M, True), Spot(3, M)])
        self.assertEqual(lot.park(car("E1", True)), 2)
        self.assertEqual(lot.park(car("E2", True)), 1)
        self.assertEqual(lot.park(car("G1")), 3)
        self.assertIsNone(lot.park(car("G2")))
        self.assertEqual(lot.leave("E1"), 2)
        self.assertEqual(lot.park(car("G2")), 2)

    def test_example_4_priority_order(self):
        spots = [Spot(1, M), Spot(2, L, True)]
        self.assertEqual(ParkingLot(spots).park(car("E", True)), 2)
        size_first = ParkingLot(spots, Priority.SIZE_FIRST)
        self.assertEqual(size_first.park(car("E", True)), 1)


class FitTests(unittest.TestCase):
    def test_each_type_against_each_single_spot(self):
        fits = {moto: (S, M, L), car: (M, L), truck: (L,)}
        for make, sizes in fits.items():
            for size in SpotSize:
                with self.subTest(make=make.__name__, size=size):
                    got = ParkingLot([Spot(9, size)]).park(make("X"))
                    self.assertEqual(got, 9 if size in sizes else None)

    def test_motorcycle_uses_sizes_in_order(self):
        lot = ParkingLot([Spot(1, L), Spot(2, M), Spot(3, S)])
        self.assertEqual([lot.park(moto(p)) for p in "ABCD"], [3, 2, 1, None])

    def test_empty_lot(self):
        lot = ParkingLot([])
        self.assertIsNone(lot.park(moto("A")))
        self.assertEqual(lot.free_count(S), 0)

    def test_no_relocation_after_leave(self):
        # The small spot is free, but motorcycle B stays in the medium spot.
        lot = ParkingLot([Spot(1, S), Spot(2, M)])
        lot.park(moto("A"))
        lot.park(moto("B"))
        lot.leave("A")
        self.assertIsNone(lot.park(car("C")))
        self.assertEqual(lot.spot_of("B"), 2)


class ChargingTests(unittest.TestCase):
    def test_gas_vehicle_prefers_regular_even_when_larger(self):
        spots = [Spot(1, M, True), Spot(2, L)]
        self.assertEqual(ParkingLot(spots).park(car("G")), 2)
        self.assertEqual(ParkingLot(spots, Priority.SIZE_FIRST).park(car("G")), 1)

    def test_size_first_uses_charger_within_a_size(self):
        spots = [Spot(1, M), Spot(2, M, True)]
        lot = ParkingLot(spots, Priority.SIZE_FIRST)
        self.assertEqual(lot.park(car("E", True)), 2)
        lot = ParkingLot([Spot(1, M, True), Spot(2, M)], Priority.SIZE_FIRST)
        self.assertEqual(lot.park(car("G")), 2)

    def test_fallback_never_ignores_size(self):
        lot = ParkingLot([Spot(1, M, True), Spot(2, S, True)])
        self.assertIsNone(lot.park(truck("T", True)))
        self.assertEqual(lot.park(car("E", True)), 1)
        self.assertIsNone(lot.park(car("E2", True)))

    def test_charger_first_can_block_a_truck(self):
        spots = [Spot(1, M), Spot(2, L, True)]
        for priority, expected in ((Priority.CHARGER_FIRST, None), (Priority.SIZE_FIRST, 2)):
            lot = ParkingLot(spots, priority)
            lot.park(car("E", True))
            self.assertEqual(lot.park(truck("T")), expected)

    def test_freed_charger_stays_a_charger(self):
        lot = ParkingLot([Spot(1, M, True), Spot(2, M)])
        lot.park(car("E", True))
        lot.leave("E")
        self.assertEqual(lot.free_count(M, True), 1)
        self.assertEqual(lot.park(car("G")), 2)


class StateTests(unittest.TestCase):
    def test_spot_of_and_free_count(self):
        lot = ParkingLot([Spot(1, M), Spot(2, M, True), Spot(3, S)])
        self.assertEqual(lot.free_count(M), 2)
        self.assertEqual(lot.free_count(M, False), 1)
        self.assertEqual(lot.free_count(M, True), 1)
        self.assertEqual(lot.free_count(L), 0)
        self.assertIsNone(lot.spot_of("A"))
        lot.park(car("A"))
        self.assertEqual(lot.spot_of("A"), 1)
        self.assertEqual(lot.free_count(M), 1)
        lot.leave("A")
        self.assertIsNone(lot.spot_of("A"))
        self.assertEqual(lot.free_count(M), 2)

    def test_double_park_leaves_state_unchanged(self):
        lot = ParkingLot([Spot(1, S), Spot(2, S)])
        lot.park(moto("A"))
        with self.assertRaises(ValueError):
            lot.park(moto("A"))
        self.assertEqual(lot.spot_of("A"), 1)
        self.assertEqual(lot.free_count(S), 1)

    def test_leave_errors_and_double_leave(self):
        lot = ParkingLot([Spot(1, S)])
        with self.assertRaises(ValueError):
            lot.leave("A")
        lot.park(moto("A"))
        with self.assertRaises(ValueError):
            lot.leave("a")  # plates are compared exactly
        lot.leave("A")
        with self.assertRaises(ValueError):
            lot.leave("A")
        self.assertEqual(lot.free_count(S), 1)

    def test_rejected_vehicle_can_retry(self):
        lot = ParkingLot([Spot(1, L)])
        lot.park(truck("T1"))
        self.assertIsNone(lot.park(truck("T2")))
        self.assertIsNone(lot.spot_of("T2"))
        lot.leave("T1")
        self.assertEqual(lot.park(truck("T2")), 1)


class ValidationTests(unittest.TestCase):
    def test_bad_spots(self):
        for bad_id in (0, -1, True, 1.0, "1", None):
            with self.subTest(bad_id=bad_id), self.assertRaises(ValueError):
                Spot(bad_id, S)
        with self.assertRaises(ValueError):
            Spot(1, 1)
        with self.assertRaises(ValueError):
            Spot(1, S, 1)

    def test_bad_vehicles(self):
        for plate in ("", "  ", None, 7):
            with self.subTest(plate=plate), self.assertRaises(ValueError):
                moto(plate)
        with self.assertRaises(ValueError):
            Vehicle("A", "car")
        with self.assertRaises(ValueError):
            Vehicle("A", VehicleType.CAR, 1)

    def test_bad_lot_arguments(self):
        with self.assertRaises(ValueError):
            ParkingLot([Spot(1, S), Spot(1, L)])  # same id, different size
        with self.assertRaises(ValueError):
            ParkingLot([(1, S)])
        with self.assertRaises(ValueError):
            ParkingLot([], "size_first")
        lot = ParkingLot([Spot(1, S)])
        with self.assertRaises(ValueError):
            lot.park("A")
        with self.assertRaises(ValueError):
            lot.free_count(1)
        with self.assertRaises(ValueError):
            lot.free_count(S, 1)


class RandomTests(unittest.TestCase):
    def test_against_full_scan(self):
        rng = random.Random(87)
        kinds = [
            (VehicleType.MOTORCYCLE, 1),
            (VehicleType.CAR, 2),
            (VehicleType.TRUCK, 3),
        ]
        for case in range(300):
            size_first = case % 2 == 1
            ids = rng.sample(range(1, 60), rng.randint(0, 12))
            rows = [(i, rng.randint(1, 3), rng.random() < 0.5) for i in ids]
            lot = ParkingLot(
                [Spot(i, SpotSize(s), c) for i, s, c in rows],
                Priority.SIZE_FIRST if size_first else Priority.CHARGER_FIRST,
            )
            brute = BruteLot(rows, size_first)
            for step in range(60):
                if brute.held and rng.random() < 0.45:
                    plate = rng.choice(sorted(brute.held))
                    self.assertEqual(lot.leave(plate), brute.leave(plate))
                else:
                    kind, need = rng.choice(kinds)
                    electric = rng.random() < 0.5
                    plate = f"P{step}"
                    self.assertEqual(
                        lot.park(Vehicle(plate, kind, electric)),
                        brute.park(plate, need, electric),
                    )
                for size in SpotSize:
                    for charger in (False, True):
                        self.assertEqual(
                            lot.free_count(size, charger),
                            brute.free_count(int(size), charger),
                        )

    def test_large_lot(self):
        n = 50_000
        lot = ParkingLot([Spot(i, S) for i in range(n, 0, -1)])
        for i in range(1, n + 1):
            self.assertEqual(lot.park(moto(f"A{i}")), i)
        for i in range(n, 0, -1):
            lot.leave(f"A{i}")
        self.assertEqual(lot.park(moto("Z")), 1)


class AdversarialTests(unittest.TestCase):
    def test_arrivals_only_fill_whenever_a_full_assignment_exists(self):
        # The solution claims this for smallest fit when no vehicle leaves.
        rng = random.Random(870)
        makers = {1: moto, 2: car, 3: truck}
        for _ in range(500):
            sizes = [rng.randint(1, 3) for _ in range(rng.randint(1, 8))]
            # Each need is at most the size of its own spot, so all can park.
            needs = [rng.randint(1, s) for s in sizes]
            rng.shuffle(needs)
            spots = [
                Spot(i, SpotSize(s), rng.random() < 0.5)
                for i, s in enumerate(sizes, 1)
            ]
            lot = ParkingLot(spots, Priority.SIZE_FIRST)
            got = [
                lot.park(makers[need](f"P{i}", rng.random() < 0.5))
                for i, need in enumerate(needs)
            ]
            self.assertEqual(sorted(got), list(range(1, len(sizes) + 1)))

    def test_all_six_groups_in_both_orders(self):
        spots = [
            Spot(6, S), Spot(5, S, True), Spot(4, M),
            Spot(3, M, True), Spot(2, L), Spot(1, L, True),
        ]
        cases = [
            (Priority.CHARGER_FIRST, True, [5, 3, 1, 6, 4, 2]),
            (Priority.CHARGER_FIRST, False, [6, 4, 2, 5, 3, 1]),
            (Priority.SIZE_FIRST, True, [5, 6, 3, 4, 1, 2]),
            (Priority.SIZE_FIRST, False, [6, 5, 4, 3, 2, 1]),
        ]
        for priority, electric, expected in cases:
            with self.subTest(priority=priority, electric=electric):
                lot = ParkingLot(iter(spots), priority)
                got = [lot.park(moto(f"P{i}", electric)) for i in range(7)]
                self.assertEqual(got, expected + [None])

    def test_same_plate_with_another_type_is_still_parked(self):
        lot = ParkingLot([Spot(1, L), Spot(2, L)])
        lot.park(car("\u4eacA1"))
        with self.assertRaises(ValueError):
            lot.park(truck("\u4eacA1", True))
        self.assertEqual(lot.free_count(L), 1)


if __name__ == "__main__":
    unittest.main()
