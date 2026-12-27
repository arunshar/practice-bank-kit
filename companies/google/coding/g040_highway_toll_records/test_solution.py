import random
import unittest

from solution import (
    TollProcessor,
    parse_and_solve,
    per_vehicle_toll,
    total_toll,
    total_toll_multiday,
)

FARE = [[0, 5, 9], [4, 0, 3], [8, 2, 0]]


def brute_total(fare, records):
    """Brute force: for each record, scan backward for the plate's previous record."""
    total = 0
    for i, (plate, cp) in enumerate(records):
        for j in range(i - 1, -1, -1):
            if records[j][0] == plate:
                total += fare[records[j][1]][cp]
                break
    return total


class TestBase(unittest.TestCase):
    def test_example1(self):
        recs = [("A", 0), ("B", 2), ("A", 1), ("A", 2), ("B", 1), ("A", 0)]
        self.assertEqual(total_toll(FARE, recs), 18)

    def test_example2_same_checkpoint(self):
        self.assertEqual(total_toll(FARE, [("X", 1), ("X", 1)]), 0)

    def test_example3_each_once(self):
        self.assertEqual(total_toll(FARE, [("P", 0), ("Q", 1), ("R", 2)]), 0)

    def test_example4_large_values(self):
        n = 2
        fare = [[10**6] * n for _ in range(n)]
        recs = [("Z", i % n) for i in range(200_000)]
        self.assertEqual(total_toll(fare, recs), 199_999 * 10**6)
        self.assertGreater(total_toll(fare, recs), 2**31 - 1)

    def test_empty(self):
        self.assertEqual(total_toll(FARE, []), 0)

    def test_single(self):
        self.assertEqual(total_toll([[7]], [("A", 0)]), 0)

    def test_self_loop_nonzero(self):
        self.assertEqual(total_toll([[7]], [("A", 0), ("A", 0), ("A", 0)]), 14)

    def test_directed(self):
        self.assertEqual(total_toll(FARE, [("A", 0), ("A", 1)]), 5)
        self.assertEqual(total_toll(FARE, [("A", 1), ("A", 0)]), 4)

    def test_case_sensitive_plates(self):
        self.assertEqual(total_toll(FARE, [("ab", 0), ("AB", 1)]), 0)

    def test_randomized_vs_brute(self):
        rng = random.Random(40)
        for _ in range(300):
            n = rng.randint(1, 6)
            fare = [[rng.randint(0, 10**6) for _ in range(n)] for _ in range(n)]
            plates = [f"P{k}" for k in range(rng.randint(1, 5))]
            recs = [(rng.choice(plates), rng.randrange(n)) for _ in range(rng.randint(0, 40))]
            self.assertEqual(total_toll(fare, recs), brute_total(fare, recs))
            bills = per_vehicle_toll(fare, recs)
            self.assertEqual(sum(bills.values()), brute_total(fare, recs))
            for p in bills:
                sub = [r for r in recs if r[0] == p]
                self.assertEqual(bills[p], brute_total(fare, sub))


class TestVariants(unittest.TestCase):
    def test_per_vehicle(self):
        recs = [("A", 0), ("B", 2), ("A", 1), ("A", 2), ("B", 1), ("A", 0), ("C", 1)]
        self.assertEqual(per_vehicle_toll(FARE, recs), {"A": 16, "B": 2, "C": 0})

    def test_per_vehicle_empty(self):
        self.assertEqual(per_vehicle_toll(FARE, []), {})

    def test_streaming(self):
        p = TollProcessor(FARE)
        charges = [p.process(pl, cp) for pl, cp in
                   [("A", 0), ("B", 2), ("A", 1), ("A", 2), ("B", 1), ("A", 0)]]
        self.assertEqual(charges, [0, 0, 5, 3, 2, 8])
        self.assertEqual(p.total, 18)
        self.assertEqual(p.last_checkpoint("A"), 0)
        self.assertIsNone(p.last_checkpoint("nobody"))

    def test_streaming_bad_checkpoint(self):
        p = TollProcessor(FARE)
        with self.assertRaises(ValueError):
            p.process("A", 3)
        with self.assertRaises(ValueError):
            p.process("A", -1)

    def test_streaming_non_square(self):
        with self.assertRaises(ValueError):
            TollProcessor([[1, 2], [3]])

    def test_parse(self):
        text = "3 6\n0 5 9\n4 0 3\n8 2 0\nA 0\nB 2\nA 1\nA 2\nB 1\nA 0\n"
        self.assertEqual(parse_and_solve(text), 18)

    def test_parse_truncated(self):
        with self.assertRaises(ValueError):
            parse_and_solve("2 2\n0 1\n1 0\nA 0\n")
        with self.assertRaises(ValueError):
            parse_and_solve("")

    def test_parse_out_of_range(self):
        with self.assertRaises(ValueError):
            parse_and_solve("1 1\n0\nA 5\n")

    def test_multiday(self):
        recs = [(1, "A", 0), (1, "A", 1), (2, "A", 2), (2, "A", 0)]
        # Day 1: 5. Day 2: first is free, then fare[2][0] = 8.
        self.assertEqual(total_toll_multiday(FARE, recs), 13)

    def test_multiday_single_day_matches_base(self):
        rng = random.Random(7)
        recs = [(rng.choice("ABC"), rng.randrange(3)) for _ in range(50)]
        self.assertEqual(total_toll_multiday(FARE, [(0, p, c) for p, c in recs]),
                         total_toll(FARE, recs))

    def test_multiday_decreasing(self):
        with self.assertRaises(ValueError):
            total_toll_multiday(FARE, [(2, "A", 0), (1, "A", 1)])



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_max_scale_interleaved_plates(self):
        # 200,000 records over 1,000 plates, every fare at the 10^6 cap.
        n = 200
        fare = [[10**6] * n for _ in range(n)]
        records = [(f"P{i % 1000}", (i * 7) % n) for i in range(200_000)]
        self.assertEqual(total_toll(fare, records), (200_000 - 1000) * 10**6)
        self.assertGreater(total_toll(fare, records), 2**31 - 1)

    def test_parse_numeric_plates_and_single_checkpoint(self):
        text = "1 3\n7\n123 0\n0 0\n123 0\n"
        # Plate "123" pays fare[0][0] = 7 on its second record. Plate "0" is free.
        self.assertEqual(parse_and_solve(text), 7)

    def test_directed_round_trip_asymmetry(self):
        fare = [[0, 1], [100, 0]]
        self.assertEqual(total_toll(fare, [("A", 0), ("A", 1), ("A", 0)]), 101)
        self.assertEqual(total_toll(fare, [("A", 1), ("A", 0), ("A", 1)]), 101)
        self.assertEqual(total_toll(fare, [("A", 0), ("A", 1), ("B", 1), ("B", 0)]), 101)

if __name__ == "__main__":
    unittest.main()
