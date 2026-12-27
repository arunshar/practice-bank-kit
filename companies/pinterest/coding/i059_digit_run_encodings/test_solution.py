import random
import unittest
from itertools import islice, product

from solution import (
    all_encodings, count_encodings, decode, encoding_at, encodings_without_splits,
    equivalent_encodings, iter_encodings, pair_encodings, shortest_encoding,
)


def brute_pairs(text, max_count):
    """Try every pair at the front of the remaining text."""
    if not text:
        return [[]]
    out = []
    for c in range(1, min(max_count, len(text)) + 1):
        if text[:c] == text[0] * c:
            out += [[(c, text[0])] + rest for rest in brute_pairs(text[c:], max_count)]
    return out


def brute(text):
    return sorted("".join(f"{c}{d}" for c, d in p) for p in brute_pairs(text, 9))


class SourceExamples(unittest.TestCase):
    def test_forward(self):
        self.assertEqual(decode("2345"), "335555")

    def test_split_of_one_run(self):
        self.assertIn("45", all_encodings("5555"))
        self.assertIn("1535", all_encodings("5555"))
        self.assertEqual(decode("1535"), "5555")

    def test_target_is_listed(self):
        self.assertIn("2345", all_encodings("335555"))


class Base(unittest.TestCase):
    def test_hand_lists(self):
        self.assertEqual(all_encodings("333"), ["131313", "1323", "2313", "33"])
        self.assertEqual(all_encodings("5555"), [
            "15151515", "151525", "152515", "1535", "251515", "2525", "3515", "45"])
        got = all_encodings("335555")
        self.assertEqual((len(got), got[0], got[-1]), (16, "131315151515", "2345"))

    def test_small(self):
        self.assertEqual(all_encodings(""), [""])
        self.assertEqual(all_encodings("7"), ["17"])
        self.assertEqual(all_encodings("12"), ["1112"])
        self.assertEqual(all_encodings("00"), ["1010", "20"])
        self.assertEqual(all_encodings("121"), ["111211"])

    def test_nine_and_ten(self):
        nine = all_encodings("4" * 9)
        self.assertEqual((len(nine), nine[-1]), (256, "94"))
        ten = all_encodings("4" * 10)
        self.assertEqual(len(ten), 511)
        self.assertEqual(ten[-1], "9414")
        self.assertTrue(all(decode(s) == "4" * 10 for s in ten))

    def test_bad_input(self):
        for bad in ("a", "1 1", "-1", "\u0663", "\u00b2"):
            for fn in (all_encodings, iter_encodings, count_encodings,
                       shortest_encoding, encodings_without_splits, pair_encodings):
                with self.assertRaises(ValueError):
                    fn(bad)
            with self.assertRaises(ValueError):
                encoding_at(bad, 0)

    def test_decode(self):
        self.assertEqual(decode(""), "")
        self.assertEqual(decode("10"), "0")
        self.assertEqual(decode("90"), "000000000")
        for bad in ("2", "234", "05", "1503", "1a", "\u00b25", "2\u0663"):
            with self.assertRaises(ValueError):
                decode(bad)


class Variants(unittest.TestCase):
    def test_equivalent(self):
        self.assertEqual(equivalent_encodings("1535"), all_encodings("5555"))
        self.assertEqual(len(equivalent_encodings("2345")), 16)
        with self.assertRaises(ValueError):
            equivalent_encodings("123")

    def test_long_input_is_lazy(self):
        text = "8" * 5000
        first, second = islice(iter_encodings(text), 2)
        self.assertEqual(first, "18" * 5000)
        self.assertEqual(second, "18" * 4998 + "28")
        self.assertEqual(encoding_at(text, 0), first)
        self.assertEqual(decode(encoding_at(text, count_encodings(text) - 1)), text)

    def test_counts(self):
        self.assertEqual(count_encodings(""), 1)
        self.assertEqual(count_encodings("335555"), 16)
        self.assertEqual(count_encodings("1" * 10), 511)
        self.assertEqual(count_encodings("12" * 3000), 1)
        self.assertEqual(count_encodings("1" * 9 + "2" * 9), 256 * 256)

    def test_index_range(self):
        for index in (-1, 4):
            with self.assertRaises(ValueError):
                encoding_at("333", index)
        self.assertEqual(encoding_at("333", 3), "33")
        self.assertEqual(encoding_at("", 0), "")

    def test_shortest(self):
        self.assertEqual(shortest_encoding(""), "")
        self.assertEqual(shortest_encoding("2" * 9), "92")
        self.assertEqual(shortest_encoding("2" * 10), "1292")
        self.assertEqual(shortest_encoding("2" * 18), "9292")
        self.assertEqual(shortest_encoding("2" * 19 + "3"), "12929213")

    def test_without_splits(self):
        self.assertEqual(encodings_without_splits("335555"), ["2345"])
        self.assertEqual(encodings_without_splits(""), [""])
        self.assertEqual(encodings_without_splits("6" * 9), ["96"])
        self.assertEqual(encodings_without_splits("6" * 10), [])

    def test_pairs(self):
        self.assertEqual(pair_encodings(""), [[]])
        self.assertEqual(pair_encodings("55"), [[(1, "5"), (1, "5")], [(2, "5")]])
        long_run = pair_encodings("7" * 11)
        self.assertEqual(len(long_run), 1024)
        self.assertEqual(long_run[-1], [(11, "7")])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(59)
        for _ in range(400):
            text = "".join(rng.choice("012") * rng.randint(1, 4)
                           for _ in range(rng.randint(0, 3)))
            want = brute(text)
            self.assertEqual(all_encodings(text), want)
            self.assertEqual(count_encodings(text), len(want))
            index = rng.randrange(len(want))
            self.assertEqual(encoding_at(text, index), want[index])
            self.assertEqual(shortest_encoding(text),
                             min(want, key=lambda s: (len(s), s)))
            no_split = [s for s in want
                        if all(a != b for a, b in zip(s[1::2], s[3::2]))]
            self.assertEqual(encodings_without_splits(text), no_split)
            self.assertEqual(pair_encodings(text),
                             sorted(brute_pairs(text, len(text))))

    def test_long_runs_against_brute_force(self):
        for length in (9, 10, 11, 12):
            text = "3" * length + "4"
            want = brute(text)
            self.assertEqual(all_encodings(text), want)
            self.assertEqual([encoding_at(text, i) for i in range(0, len(want), 97)],
                             want[::97])

    def test_every_encoded_string_of_length_four(self):
        for chars in product("0129", repeat=4):
            s = "".join(chars)
            if "0" in (s[0], s[2]):
                with self.assertRaises(ValueError):
                    decode(s)
            else:
                text = int(s[0]) * s[1] + int(s[2]) * s[3]
                self.assertEqual(decode(s), text)
                if len(text) <= 11:
                    self.assertIn(s, equivalent_encodings(s))


class Adversarial(unittest.TestCase):
    def test_equal_digits_apart_are_separate_stretches(self):
        self.assertEqual(
            all_encodings("55655"),
            ["1515161515", "15151625", "25161515", "251625"])

    def test_long_inputs_need_no_recursion(self):
        text = "12" * 50_000
        self.assertEqual(count_encodings(text), 1)
        self.assertEqual(all_encodings(text), ["1112" * 50_000])
        self.assertEqual(pair_encodings(text), [[(1, "1"), (1, "2")] * 50_000])


if __name__ == "__main__":
    unittest.main()
