import itertools
import random
import unittest

from solution import (
    is_correct_result,
    sort_garments,
    sort_size_labels,
    sort_sizes,
    sort_sizes_in_place,
)

FIVE = ["XS", "S", "M", "L", "XL"]


def brute_sort(labels, order):
    """Scan all the labels once for each entry of the order."""
    return [label for wanted in order for label in labels if label == wanted]


class SortSizesTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(sort_sizes("MSLMS"), "SSMML")
        self.assertEqual(sort_sizes("LLSSMM"), "SSMMLL")
        self.assertEqual(sort_sizes("MXLZS"), "SML")

    def test_edges(self):
        self.assertEqual(sort_sizes(""), "")
        self.assertEqual(sort_sizes("smlXZ"), "")
        self.assertEqual(sort_sizes("L"), "L")
        self.assertEqual(sort_sizes("LS"), "SL")
        self.assertEqual(sort_sizes("MMM"), "MMM")
        self.assertEqual(sort_sizes(" M\nS\u017f"), "SM")

    def test_letters_that_only_look_like_sizes(self):
        # Full-width S, Cyrillic Em, the Roman numerals 50 and 1000, and a zero byte.
        self.assertEqual(sort_sizes("L\uff33\u041c\u216c\u216f\x00S"), "SL")

    def test_invalid_type(self):
        for bad in (None, 5, ["S", "M"], b"SM"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sort_sizes(bad)

    def test_largest_input(self):
        self.assertEqual(
            sort_sizes("LMSX" * 25_000), "S" * 25_000 + "M" * 25_000 + "L" * 25_000
        )

    def test_random_against_brute_force(self):
        rng = random.Random(53)
        for _ in range(1500):
            sizes = "".join(rng.choice("SMLXs") for _ in range(rng.randint(0, 12)))
            self.assertEqual(sort_sizes(sizes), "".join(brute_sort(sizes, "SML")))


class SortSizeLabelsTest(unittest.TestCase):
    def test_example(self):
        labels = ["L", "XS", "XL", "M", "XS", "??"]
        self.assertEqual(sort_size_labels(labels, FIVE), ["XS", "XS", "M", "L", "XL"])
        self.assertEqual(labels, ["L", "XS", "XL", "M", "XS", "??"])

    def test_order_decides_not_the_alphabet(self):
        self.assertEqual(sort_size_labels(["S", "M", "L"], ["L", "S", "M"]), ["L", "S", "M"])
        self.assertEqual(sort_size_labels(["10", "9", "10"], ["9", "10"]), ["9", "10", "10"])

    def test_exact_match(self):
        self.assertEqual(sort_size_labels(["xl", " S", "", "X", "XL"], FIVE), ["XL"])

    def test_empty(self):
        self.assertEqual(sort_size_labels([], FIVE), [])
        self.assertEqual(sort_size_labels(["S"], []), [])

    def test_accepts_an_iterator(self):
        self.assertEqual(sort_size_labels(iter(["M", "S"]), FIVE), ["S", "M"])

    def test_invalid_inputs(self):
        for labels, order in (
            (["S"], ["S", "M", "S"]),
            (["S"], ["S", ""]),
            (["S"], ["S", 3]),
            (["S"], "SML"),
            ("XL", FIVE),
            (["S", None], FIVE),
            (["S", ["M"]], FIVE),
        ):
            with self.subTest(labels=labels, order=order), self.assertRaises(ValueError):
                sort_size_labels(labels, order)

    def test_random_against_brute_force(self):
        rng = random.Random(530)
        names = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "3XL"]
        for _ in range(1500):
            order = rng.sample(names, rng.randint(0, len(names)))
            labels = [rng.choice(names) for _ in range(rng.randint(0, 14))]
            result = sort_size_labels(labels, order)
            self.assertEqual(result, brute_sort(labels, order))
            self.assertIs(is_correct_result(labels, result, order), True)


class IsCorrectResultTest(unittest.TestCase):
    def test_correct(self):
        self.assertIs(is_correct_result(["M", "S", "?"], ["S", "M"], FIVE), True)
        self.assertIs(is_correct_result(["S", "S"], ["S", "S"], FIVE), True)
        self.assertIs(is_correct_result([], [], FIVE), True)
        self.assertIs(is_correct_result(["?"], [], FIVE), True)

    def test_wrong(self):
        labels = ["M", "S", "?", "M"]
        for result in (
            ["M", "S", "M"],            # out of order
            ["S", "M"],                 # one label lost
            ["S", "M", "M", "M"],       # one label invented
            ["S", "S", "M"],            # right length, wrong counts
            ["S", "M", "M", "?"],       # unknown label kept
            ["S", "M", "M", "XL"],
            [],
        ):
            with self.subTest(result=result):
                self.assertIs(is_correct_result(labels, result, FIVE), False)

    def test_invalid_inputs(self):
        for labels, result, order in (
            ("S", ["S"], FIVE),
            (["S"], "S", FIVE),
            (["S"], ["S"], "SML"),
            (["S"], ["S"], ["S", "S"]),
            ([1], [], FIVE),
            (["S"], ["S", 1], FIVE),
        ):
            with self.subTest(labels=labels, result=result), self.assertRaises(ValueError):
                is_correct_result(labels, result, order)

    def test_random_against_brute_force(self):
        rng = random.Random(531)
        seen = set()
        for _ in range(4000):
            labels = [rng.choice("SM?") for _ in range(rng.randint(0, 3))]
            result = [rng.choice("SM?") for _ in range(rng.randint(0, 3))]
            expected = result == brute_sort(labels, ["S", "M"])
            seen.add(expected)
            self.assertIs(is_correct_result(labels, result, ["S", "M"]), expected)
        self.assertEqual(seen, {True, False})


class SortInPlaceTest(unittest.TestCase):
    def test_same_list_and_no_return_value(self):
        sizes = ["M", "S", "L", "M", "S"]
        alias = sizes
        self.assertIsNone(sort_sizes_in_place(sizes))
        self.assertIs(sizes, alias)
        self.assertEqual(sizes, ["S", "S", "M", "M", "L"])

    def test_empty(self):
        sizes = []
        sort_sizes_in_place(sizes)
        self.assertEqual(sizes, [])

    def test_unknown_leaves_the_list_alone(self):
        for bad in ("X", "s", "", "SM", None, 0):
            sizes = ["L", "S", bad]
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sort_sizes_in_place(sizes)
            self.assertEqual(sizes, ["L", "S", bad])

    def test_plain_string_is_rejected(self):
        for bad in ("", "MMM", "LS"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sort_sizes_in_place(bad)

    def test_every_list_up_to_seven_entries(self):
        for length in range(8):
            for entries in itertools.product("SML", repeat=length):
                sizes = list(entries)
                sort_sizes_in_place(sizes)
                self.assertEqual(sizes, brute_sort(entries, "SML"), entries)

    def test_random_against_brute_force(self):
        rng = random.Random(532)
        for _ in range(2000):
            sizes = [rng.choice("SML") for _ in range(rng.randint(0, 9))]
            expected = brute_sort(sizes, "SML")
            sort_sizes_in_place(sizes)
            self.assertEqual(sizes, expected)


class SortGarmentsTest(unittest.TestCase):
    def test_ties_keep_input_order(self):
        garments = [("tee", "M"), ("coat", "XS"), ("cap", "?"), ("bag", "M"), ("sock", "XS")]
        self.assertEqual(
            sort_garments(garments, FIVE),
            [("coat", "XS"), ("sock", "XS"), ("tee", "M"), ("bag", "M")],
        )
        self.assertEqual(garments[0], ("tee", "M"))

    def test_empty(self):
        self.assertEqual(sort_garments([], FIVE), [])
        self.assertEqual(sort_garments([("tee", "M")], []), [])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            sort_garments([("tee", 4)], FIVE)
        with self.assertRaises(ValueError):
            sort_garments([("tee", "M")], ["M", "M"])

    def test_random_against_brute_force(self):
        rng = random.Random(533)
        for _ in range(1000):
            garments = [
                (str(i), rng.choice(FIVE + ["?"])) for i in range(rng.randint(0, 12))
            ]
            expected = [g for size in FIVE for g in garments if g[1] == size]
            self.assertEqual(sort_garments(garments, FIVE), expected)


if __name__ == "__main__":
    unittest.main()
