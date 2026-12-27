"""Tests for the parking lot app state. They import only from the module solution."""

import copy
import json
import random
import unittest

from solution import (
    DUPLICATE_PLATE,
    HOURLY_RATE_CENTS,
    INVALID_PLATE,
    INVALID_TYPE,
    LOT_FULL,
    MAX_PLATE_LENGTH,
    MS_PER_HOUR,
    NOT_PARKED,
    VEHICLE_TYPES,
    Dismiss,
    Leave,
    Park,
    ParkedVehicle,
    Receipt,
    SpotRow,
    create_lot,
    fee_cents,
    floor_stats,
    load_lot,
    next_state,
    normalize_plate,
    save_lot,
    search_by_plate,
    spot_rows,
)


def run(state, *actions):
    """Apply the actions in order and return the last state."""
    for action in actions:
        state = next_state(state, action)
    return state


def taken(state):
    """Return {spot id: plate} as the grid shows it."""
    return {r.spot_id: r.plate for r in spot_rows(state) if r.plate is not None}


class Examples(unittest.TestCase):
    def test_example_1_park_until_full(self):
        s = create_lot(2, 2)
        s = next_state(s, Park("abc-123", "car", 0))
        self.assertEqual((s.assigned_spot, s.error), ("F1-S1", None))
        s = next_state(s, Park("M 7", "motorcycle", 0))
        self.assertEqual(s.assigned_spot, "F1-S2")
        s = next_state(s, Park("ABC123", "truck", 0))
        self.assertEqual((s.assigned_spot, s.error), (None, DUPLICATE_PLATE))
        s = next_state(s, Park("T1", "truck", 0))
        self.assertEqual(s.assigned_spot, "F2-S1")
        s = next_state(s, Park("C2", "car", 0))
        self.assertEqual(s.assigned_spot, "F2-S2")
        s = next_state(s, Park("C3", "car", 0))
        self.assertEqual((s.assigned_spot, s.error), (None, LOT_FULL))
        s = next_state(s, Leave("m7", 0))
        self.assertEqual((s.error, s.receipt.spot_id), (None, "F1-S2"))
        s = next_state(s, Park("C3", "car", 0))
        self.assertEqual((s.assigned_spot, s.error), ("F1-S2", None))
        self.assertEqual(
            taken(s), {"F1-S1": "ABC123", "F1-S2": "C3", "F2-S1": "T1", "F2-S2": "C2"}
        )

    def test_example_2_two_fast_clicks(self):
        # Both actions exist before either one is applied, as with fast clicks.
        clicks = [Park("A1", "car", 5), Park("A1", "car", 5)]
        s = run(create_lot(1, 3), *clicks)
        self.assertEqual((taken(s), s.error), ({"F1-S1": "A1"}, DUPLICATE_PLATE))
        s = run(create_lot(1, 3), Park("A1", "car", 5), Park("B1", "car", 5))
        self.assertEqual(taken(s), {"F1-S1": "A1", "F1-S2": "B1"})

    def test_example_3_counts(self):
        s = run(create_lot(2, 2), Park("A", "car", 0), Park("B", "truck", 0), Park("C", "car", 0))
        first, second = floor_stats(s)
        self.assertEqual((first.floor, first.total, first.occupied, first.free), (1, 2, 2, 0))
        self.assertEqual(dict(first.by_type), {"car": 1, "motorcycle": 0, "truck": 1})
        self.assertEqual((second.floor, second.total, second.occupied, second.free), (2, 2, 1, 1))
        self.assertEqual(dict(second.by_type), {"car": 1, "motorcycle": 0, "truck": 0})

    def test_example_4_fee(self):
        s = run(create_lot(1, 1), Park("A1", "car", 1000), Leave("a-1", 1000 + MS_PER_HOUR + 1))
        self.assertEqual(s.receipt, Receipt("A1", "F1-S1", MS_PER_HOUR + 1, 600))
        self.assertEqual(taken(s), {})


class Transitions(unittest.TestCase):
    def test_invalid_input(self):
        start = run(create_lot(1, 2), Park("A1", "car", 0))
        for bad in ("", "   ", "--", "A!1", "A\t1", "A" * (MAX_PLATE_LENGTH + 1), "A\u00b2", None, 7):
            for action in (Park(bad, "car", 0), Leave(bad, 0)):
                after = next_state(start, action)
                self.assertEqual((after.error, taken(after)), (INVALID_PLATE, {"F1-S1": "A1"}))
        for bad in ("", "Car", "boat", None, 3, ["car"]):
            after = next_state(start, Park("B1", bad, 0))
            self.assertEqual((after.error, taken(after)), (INVALID_TYPE, {"F1-S1": "A1"}))

    def test_error_order(self):
        full = run(create_lot(1, 1), Park("A1", "car", 0))
        self.assertEqual(next_state(full, Park("!", "boat", 0)).error, INVALID_PLATE)
        self.assertEqual(next_state(full, Park("A1", "boat", 0)).error, INVALID_TYPE)
        self.assertEqual(next_state(full, Park("A1", "car", 0)).error, DUPLICATE_PLATE)
        self.assertEqual(next_state(full, Park("B1", "car", 0)).error, LOT_FULL)

    def test_leave_twice_keeps_the_next_vehicle(self):
        s = run(
            create_lot(1, 1),
            Park("A1", "car", 0),
            Leave("A1", 1),
            Park("B1", "car", 2),
            Leave("A1", 3),
        )
        self.assertEqual((s.error, s.receipt, taken(s)), (NOT_PARKED, None, {"F1-S1": "B1"}))

    def test_messages_belong_to_the_latest_action(self):
        s = run(create_lot(1, 2), Park("A1", "car", 0), Park("A1", "car", 0))
        s = next_state(s, Park("B1", "car", 0))
        self.assertEqual((s.error, s.assigned_spot, s.receipt), (None, "F1-S2", None))
        s = next_state(s, Leave("A1", 0))
        self.assertEqual((s.error, s.assigned_spot), (None, None))
        self.assertIsNotNone(s.receipt)
        s = next_state(s, Park("A!", "car", 0))
        self.assertEqual((s.error, s.assigned_spot, s.receipt), (INVALID_PLATE, None, None))
        s = next_state(s, Dismiss())
        self.assertEqual((s.error, s.assigned_spot, s.receipt), (None, None, None))
        self.assertEqual(taken(s), {"F1-S2": "B1"})

    def test_input_state_is_unchanged_and_replay_is_equal(self):
        start = run(create_lot(2, 1), Park("A1", "car", 0))
        frozen = copy.deepcopy(start)
        for action in (Park("B1", "car", 1), Leave("A1", 1), Park("A1", "car", 1), Dismiss()):
            first, second = next_state(start, action), next_state(start, action)
            self.assertEqual(first, second)
            self.assertEqual(start, frozen)

    def test_programmer_errors(self):
        lot = create_lot(1, 1)
        for bad in ("park", None, object()):
            with self.assertRaises(ValueError):
                next_state(lot, bad)
        for bad in (-1, 1.5, True, None):
            with self.assertRaises(ValueError):
                next_state(lot, Park("A", "car", bad))
            with self.assertRaises(ValueError):
                next_state(lot, Leave("A", bad))
        for bad in (0, -1, 1.0, True, "2", None):
            with self.assertRaises(ValueError):
                create_lot(bad, 1)
            with self.assertRaises(ValueError):
                create_lot(1, bad)

    def test_plate_forms(self):
        self.assertEqual(normalize_plate(" ab-1 2 "), "AB12")
        self.assertEqual(normalize_plate("\u00e9\u6caa9"), "\u00c9\u6caa9")
        self.assertEqual(normalize_plate("A" * MAX_PLATE_LENGTH), "A" * MAX_PLATE_LENGTH)
        self.assertIsNone(normalize_plate("\u0663"))  # an Arabic-Indic digit

    def test_ids_are_stable_with_two_digit_numbers(self):
        rows = spot_rows(create_lot(2, 11))
        self.assertEqual(len({r.spot_id for r in rows}), 22)
        self.assertEqual(rows[10], SpotRow("F1-S11", 1, 11, None, None))
        self.assertEqual(rows[11], SpotRow("F2-S1", 2, 1, None, None))


class Variants(unittest.TestCase):
    def test_search(self):
        s = run(create_lot(2, 2), Park("AB12", "car", 0), Park("XB1", "truck", 0), Park("ZZ", "car", 0))
        self.assertEqual([r.spot_id for r in search_by_plate(s, "b-1")], ["F1-S1", "F1-S2"])
        self.assertEqual(search_by_plate(s, "zz"), [SpotRow("F2-S1", 2, 1, "ZZ", "car")])
        self.assertEqual(search_by_plate(s, "Q"), [])
        self.assertEqual(len(search_by_plate(s, " ")), 3)

    def test_fee_boundaries(self):
        for kind in VEHICLE_TYPES:
            rate = HOURLY_RATE_CENTS[kind]
            for ms, hours in ((0, 0), (1, 1), (MS_PER_HOUR, 1), (MS_PER_HOUR + 1, 2), (24 * MS_PER_HOUR, 24)):
                self.assertEqual(fee_cents(kind, ms), hours * rate)
        for args in (("boat", 1), ("car", -1), ("car", 1.5), (None, 1)):
            with self.assertRaises(ValueError):
                fee_cents(*args)

    def test_clock_that_moved_back(self):
        s = run(create_lot(1, 1), Park("A1", "car", 100), Leave("A1", 40))
        self.assertEqual((s.receipt.duration_ms, s.receipt.fee_cents, taken(s)), (0, 0, {}))

    def test_save_and_load(self):
        s = run(create_lot(2, 2), Park("A1", "car", 5), Park("\u6caa1", "truck", 6), Park("A1", "car", 7))
        back = load_lot(save_lot(s), 2, 2)
        self.assertEqual(back, next_state(s, Dismiss()))
        self.assertEqual(back.vehicles["F1-S1"], ParkedVehicle("A1", "car", 5))

    def test_load_rejects_bad_text(self):
        empty = create_lot(1, 2)
        for text in (None, "", "{", "[]", "null", "[" * 100_000, "{}"):
            self.assertEqual(load_lot(text, 1, 2), empty)
        good = json.loads(save_lot(run(empty, Park("A1", "car", 5), Park("B1", "car", 5))))
        self.assertEqual(len(load_lot(json.dumps(good), 1, 2).vehicles), 2)
        self.assertEqual(load_lot(json.dumps(good), 1, 3), create_lot(1, 3))
        self.assertEqual(load_lot(json.dumps(good), 2, 2), create_lot(2, 2))

        def broken(change):
            data = copy.deepcopy(good)
            change(data)
            return json.dumps(data)

        changes = [
            lambda d: d.update(version=2),
            lambda d: d.update(floors=True),
            lambda d: d.update(vehicles=[]),
            lambda d: d["vehicles"].update({"F1-S3": {"plate": "C1", "type": "car", "enteredAt": 1}}),
            lambda d: d["vehicles"].update({"F1-S0": {"plate": "C1", "type": "car", "enteredAt": 1}}),
            lambda d: d["vehicles"].update({"F1-S2": 4}),
            lambda d: d["vehicles"]["F1-S2"].update(plate="A1"),
            lambda d: d["vehicles"]["F1-S2"].update(plate="b1"),
            lambda d: d["vehicles"]["F1-S2"].pop("plate"),
            lambda d: d["vehicles"]["F1-S2"].update(type="boat"),
            lambda d: d["vehicles"]["F1-S2"].update(enteredAt=-1),
            lambda d: d["vehicles"]["F1-S2"].update(enteredAt="5"),
        ]
        for i, change in enumerate(changes):
            with self.subTest(change=i):
                self.assertEqual(load_lot(broken(change), 1, 2), empty)


class RandomAgainstBruteForce(unittest.TestCase):
    def test_random_runs(self):
        rng = random.Random(63)
        kinds = list(VEHICLE_TYPES)
        plates = ["P%d" % i for i in range(9)]
        for _ in range(150):
            floors, width = rng.randint(1, 3), rng.randint(1, 3)
            grid = [[None] * width for _ in range(floors)]  # brute force lot
            state, now = create_lot(floors, width), 0
            for _ in range(40):
                now += rng.choice((0, 1, MS_PER_HOUR // 2, MS_PER_HOUR))
                plate, kind = rng.choice(plates), rng.choice(kinds)
                cells = [(f, n) for f in range(floors) for n in range(width)]
                here = [c for c in cells if grid[c[0]][c[1]] and grid[c[0]][c[1]][0] == plate]
                free = [c for c in cells if grid[c[0]][c[1]] is None]
                error = spot = receipt = None
                if rng.random() < 0.6:
                    state = next_state(state, Park(plate.lower(), kind, now))
                    if here:
                        error = DUPLICATE_PLATE
                    elif not free:
                        error = LOT_FULL
                    else:
                        f, n = free[0]
                        grid[f][n] = (plate, kind, now)
                        spot = "F%d-S%d" % (f + 1, n + 1)
                else:
                    state = next_state(state, Leave(plate, now))
                    if not here:
                        error = NOT_PARKED
                    else:
                        f, n = here[0]
                        _, old_kind, entered = grid[f][n]
                        grid[f][n] = None
                        hours = 0
                        while hours * MS_PER_HOUR < now - entered:
                            hours += 1
                        receipt = Receipt(
                            plate,
                            "F%d-S%d" % (f + 1, n + 1),
                            now - entered,
                            hours * HOURLY_RATE_CENTS[old_kind],
                        )
                self.assertEqual((state.error, state.assigned_spot, state.receipt), (error, spot, receipt))
                expected = [
                    SpotRow("F%d-S%d" % (f + 1, n + 1), f + 1, n + 1, *(grid[f][n] or (None, None))[:2])
                    for f, n in cells
                ]
                self.assertEqual(spot_rows(state), expected)
                for f, stats in enumerate(floor_stats(state)):
                    parked = [c for c in grid[f] if c]
                    self.assertEqual((stats.occupied, stats.free), (len(parked), width - len(parked)))
                    for k in kinds:
                        self.assertEqual(stats.by_type[k], sum(c[1] == k for c in parked))
                if rng.random() < 0.1:
                    state = load_lot(save_lot(state), floors, width)


class Adversarial(unittest.TestCase):
    def test_length_is_checked_after_upper_case(self):
        # The upper case of the German sharp s has two letters.
        self.assertEqual(normalize_plate("\u00df" * 5), "S" * 10)
        self.assertIsNone(normalize_plate("\u00df" * 6))
        s = run(create_lot(1, 2), Park("\u00df1", "car", 0), Park("ss1", "car", 0))
        self.assertEqual((s.error, taken(s)), (DUPLICATE_PLATE, {"F1-S1": "SS1"}))

    def test_loaded_lot_fills_the_lowest_gap(self):
        s = create_lot(2, 2)
        for plate in ("A", "B", "C", "D"):
            s = next_state(s, Park(plate, "car", 0))
        s = load_lot(save_lot(run(s, Leave("C", 1), Leave("B", 1))), 2, 2)
        s = next_state(s, Park("E", "truck", 2))
        self.assertEqual(s.assigned_spot, "F1-S2")
        s = next_state(s, Park("F", "truck", 2))
        self.assertEqual(s.assigned_spot, "F2-S1")
        self.assertEqual(next_state(s, Park("G", "car", 2)).error, LOT_FULL)

    def test_return_visit_is_priced_from_the_new_entry(self):
        s = run(create_lot(1, 1), Park("A", "truck", 0), Leave("A", 5 * MS_PER_HOUR),
                Park("A", "car", 6 * MS_PER_HOUR), Leave("A", 7 * MS_PER_HOUR))
        self.assertEqual(s.receipt, Receipt("A", "F1-S1", MS_PER_HOUR, 300))


if __name__ == "__main__":
    unittest.main()
