import random
import unittest

from solution import CardTable, cover_bin, join_same_brand, solve

CELL = 10**8
CELLS = 100


def rec(start, end, brand):
    return f"{start:010d},{end:010d},{brand}"


def out(bin_code, start, end, brand):
    return f"{bin_code}{start:010d},{bin_code}{end:010d},{brand}"


def brute_cells(bin_code, spans):
    """Paint 100 equal cells. spans holds (first_cell, last_cell, brand)."""
    owner = [None] * CELLS
    for index, (first, last, _) in enumerate(spans):
        for cell in range(first, last + 1):
            owner[cell] = index
    current = next(o for o in owner if o is not None)
    for cell in range(CELLS):
        if owner[cell] is None:
            owner[cell] = current
        current = owner[cell]
    result = []
    begin = 0
    for cell in range(1, CELLS + 1):
        if cell == CELLS or owner[cell] != owner[begin]:
            brand = spans[owner[begin]][2]
            result.append(out(bin_code, begin * CELL, cell * CELL - 1, brand))
            begin = cell
    return result


def random_spans(rng):
    spans = []
    cell = rng.choice([0, 0, rng.randrange(10)])
    while cell < CELLS:
        last = min(CELLS - 1, cell + rng.choice([0, 0, 1, 3, 12]))
        spans.append((cell, last, rng.choice(["VISA", "AMEX"])))
        cell = last + 1 + rng.choice([0, 0, 1, 7])
    rng.shuffle(spans)
    return spans


def records_of(spans):
    return [rec(a * CELL, (b + 1) * CELL - 1, brand) for a, b, brand in spans]


def fields(line):
    return line.split(",")


class SourceExamples(unittest.TestCase):
    def test_example_one(self):
        text = (
            "777777\n2\n"
            "1000000000,3999999999,VISA\n"
            "4000000000,5999999999,MASTERCARD\n"
        )
        self.assertEqual(
            solve(text),
            "7777770000000000,7777773999999999,VISA\n"
            "7777774000000000,7777779999999999,MASTERCARD",
        )

    def test_example_two(self):
        text = (
            "123456\n3\n"
            "5000000000,6000000000,AMEX\n"
            "1000000000,2000000000,VISA\n"
            "3000000000,4000000000,MASTERCARD"
        )
        self.assertEqual(
            solve(text),
            "1234560000000000,1234562999999999,VISA\n"
            "1234563000000000,1234564999999999,MASTERCARD\n"
            "1234565000000000,1234569999999999,AMEX",
        )

    def test_example_three(self):
        self.assertEqual(
            solve("000001\n1\n0000000007,0000000007,VISA"),
            "0000010000000000,0000019999999999,VISA",
        )


class Edges(unittest.TestCase):
    def test_full_cover_is_unchanged(self):
        got = cover_bin("424242", [rec(0, 9999999999, "VISA")])
        self.assertEqual(got, [out("424242", 0, 9999999999, "VISA")])

    def test_touching_and_one_number_gap(self):
        got = cover_bin("424242", [rec(0, 4, "A"), rec(5, 8, "B"), rec(10, 10, "C")])
        self.assertEqual(
            got,
            [
                out("424242", 0, 4, "A"),
                out("424242", 5, 9, "B"),
                out("424242", 10, 9999999999, "C"),
            ],
        )

    def test_extreme_points(self):
        got = cover_bin("424242", [rec(9999999999, 9999999999, "Z"), rec(0, 0, "A")])
        self.assertEqual(
            got,
            [
                out("424242", 0, 9999999998, "A"),
                out("424242", 9999999999, 9999999999, "Z"),
            ],
        )

    def test_equal_brands_stay_separate(self):
        got = cover_bin("424242", [rec(1, 2, "A"), rec(3, 4, "A")])
        self.assertEqual(len(got), 2)

    def test_spaces_are_ignored(self):
        text = "\n 424242 \r\n1\r\n 0000000001 , 0000000002 , VISA \r\n\n"
        self.assertEqual(solve(text), out("424242", 0, 9999999999, "VISA"))


class BadInput(unittest.TestCase):
    def test_bad_bin(self):
        for bad in ["12345", "1234567", "12345a", "-12345", "\u0661" * 6]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cover_bin(bad, [rec(0, 1, "A")])

    def test_bad_record(self):
        for bad in [
            "1,0000000002,A",
            "0000000001,00000000002,A",
            "-000000001,0000000002,A",
            "0000000001,000000000\u0662,A",
            "0000000003,0000000002,A",
            "0000000001,0000000002",
            "0000000001,0000000002,",
            "0000000001,0000000002,A,B",
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cover_bin("424242", [bad])

    def test_overlap(self):
        for pair in [
            [rec(1, 5, "A"), rec(5, 9, "B")],
            [rec(1, 9, "A"), rec(3, 4, "B")],
            [rec(1, 2, "A"), rec(1, 2, "A")],
        ]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                cover_bin("424242", pair)

    def test_empty_and_count(self):
        for text in [
            "",
            "424242",
            "424242\n0",
            "424242\n2\n" + rec(0, 1, "A"),
            "424242\n0\n" + rec(0, 1, "A"),
            "424242\n-1\n" + rec(0, 1, "A"),
            "424242\n\u0661\n" + rec(0, 1, "A"),
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)
        with self.assertRaises(ValueError):
            cover_bin("424242", [])


class Randomized(unittest.TestCase):
    def test_against_painting(self):
        rng = random.Random(62)
        for _ in range(500):
            spans = random_spans(rng)
            self.assertEqual(
                cover_bin("555555", records_of(spans)), brute_cells("555555", spans)
            )

    def test_lookup_against_painting(self):
        rng = random.Random(620)
        for _ in range(100):
            spans = random_spans(rng)
            table = CardTable("555555", records_of(spans))
            expected = [fields(line) for line in brute_cells("555555", spans)]
            probes = [0, CELLS * CELL - 1]
            for low, high, _ in expected:
                probes += [int(low[6:]), int(high[6:])]
            probes += [rng.randrange(CELLS * CELL) for _ in range(20)]
            for offset in probes:
                card = f"555555{offset:010d}"
                brand = next(b for lo, hi, b in expected if lo <= card <= hi)
                self.assertEqual(table.brand_of(card), brand)

    def test_join_against_brute_force(self):
        rng = random.Random(6200)
        for _ in range(200):
            plain = brute_cells("555555", random_spans(rng))
            expected = []
            for low, high, brand in map(fields, plain):
                if expected and expected[-1][2] == brand:
                    expected[-1][1] = high
                else:
                    expected.append([low, high, brand])
            self.assertEqual(
                join_same_brand(plain), [",".join(item) for item in expected]
            )


class Variants(unittest.TestCase):
    def test_join_keeps_separated_lines(self):
        apart = [out("424242", 0, 4, "A"), out("424242", 6, 9, "A")]
        self.assertEqual(join_same_brand(apart), apart)
        self.assertEqual(join_same_brand([]), [])

    def test_lookup_rejects_bad_numbers(self):
        table = CardTable("424242", [rec(0, 1, "A")])
        for bad in ["4242430000000000", "424242000000000", "424242000000000x"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                table.brand_of(bad)
        with self.assertRaises(ValueError):
            CardTable("42", [rec(0, 1, "A")])


class Scale(unittest.TestCase):
    def test_hundred_thousand_ranges(self):
        records = [rec(i * 100000, i * 100000 + 5, "A") for i in range(100000)]
        random.Random(1).shuffle(records)
        got = cover_bin("424242", records)
        self.assertEqual(len(got), 100000)
        self.assertEqual(got[1], out("424242", 100000, 199999, "A"))
        self.assertEqual(got[-1], out("424242", 9999900000, 9999999999, "A"))


class Adversarial(unittest.TestCase):
    def test_gap_stretches_the_lower_range_when_it_comes_later_in_input(self):
        got = cover_bin("000000", [rec(100, 200, "HIGH"), rec(10, 20, "LOW")])
        self.assertEqual(
            got,
            [out("000000", 0, 99, "LOW"), out("000000", 100, 9999999999, "HIGH")],
        )

    def test_lookup_on_both_sides_of_a_stretched_boundary(self):
        table = CardTable("000000", [rec(100, 200, "HIGH"), rec(10, 20, "LOW")])
        self.assertEqual(table.brand_of("0000000000000000"), "LOW")
        self.assertEqual(table.brand_of("0000000000000099"), "LOW")
        self.assertEqual(table.brand_of("0000000000000100"), "HIGH")
        self.assertEqual(table.brand_of("0000009999999999"), "HIGH")

    def test_blank_line_between_records_breaks_the_count(self):
        text = "424242\n2\n" + rec(0, 1, "A") + "\n\n" + rec(2, 3, "B")
        with self.assertRaises(ValueError):
            solve(text)


if __name__ == "__main__":
    unittest.main()
