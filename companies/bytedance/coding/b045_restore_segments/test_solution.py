"""Tests for b045. Run with: practicebank test b045 --target solution"""
import itertools
import random
import unittest

from solution import count_splits, iter_splits, restore_ip_addresses, split_into_segments


def brute_force(digits, k, max_value=255):
    """Try every set of k - 1 cut positions and test each piece on its own.

    With a limit, a piece is legal when it is the plain text of some number in the range.
    This rule shares no code or idea with the solution.
    """
    if any(ch not in "0123456789" for ch in digits):
        return []
    legal = None if max_value is None else {str(v) for v in range(max_value + 1)}
    found = []
    for cuts in itertools.combinations(range(1, len(digits)), k - 1):
        bounds = (0,) + cuts + (len(digits),)
        pieces = [digits[a:b] for a, b in zip(bounds, bounds[1:])]
        if legal is None:
            good = all(p == "0" or (p and p[0] != "0") for p in pieces)
        else:
            good = all(p in legal for p in pieces)
        if good:
            found.append(".".join(pieces))
    return found


def compositions(total, k):
    """Count the ordered sums of k parts from 1 to 3 that give total."""
    row = [1] + [0] * total
    for _ in range(k):
        row = [sum(row[t - d] for d in (1, 2, 3) if t >= d) for t in range(total + 1)]
    return row[total]


class BaseTests(unittest.TestCase):
    def test_examples_from_question(self):
        cases = {
            "19216811": ["1.92.168.11", "19.2.168.11", "19.21.68.11", "19.216.8.11",
                         "19.216.81.1", "192.1.68.11", "192.16.8.11", "192.16.81.1",
                         "192.168.1.1"],
            "10203": ["1.0.20.3", "10.2.0.3"],
            "0000": ["0.0.0.0"],
            "255255255255": ["255.255.255.255"],
            "256256256256": [],
            "00000": [],
            "123": [],
            "12a4": [],
        }
        for digits, expected in cases.items():
            with self.subTest(digits=digits):
                self.assertEqual(restore_ip_addresses(digits), expected)

    def test_empty_and_wrong_lengths(self):
        for digits in ("", "1", "111", "1" * 13, "1" * 5000):
            with self.subTest(length=len(digits)):
                self.assertEqual(restore_ip_addresses(digits), [])

    def test_shortest_and_longest_lengths(self):
        self.assertEqual(restore_ip_addresses("1111"), ["1.1.1.1"])
        self.assertEqual(restore_ip_addresses("1" * 12), ["111.111.111.111"])

    def test_value_boundary_in_every_position(self):
        # 255 is allowed and 256 is not, whichever segment holds it.
        for position in range(4):
            for value, allowed in (("255", True), ("256", False), ("260", False), ("300", False)):
                pieces = ["111"] * 4
                pieces[position] = value
                with self.subTest(position=position, value=value):
                    expected = [".".join(pieces)] if allowed else []
                    self.assertEqual(restore_ip_addresses("".join(pieces)), expected)

    def test_leading_zero_rule(self):
        # The only cuts of 10011 with a segment "00", "001" or "01" must be missing.
        self.assertEqual(restore_ip_addresses("10011"), ["1.0.0.11", "10.0.1.1"])
        self.assertEqual(restore_ip_addresses("0111"), ["0.1.1.1"])
        self.assertEqual(restore_ip_addresses("1110"), ["1.1.1.0"])

    def test_non_ascii_digits_and_other_characters(self):
        arabic_one = "\u0661"
        fullwidth_one = "\uff11"
        superscript_two = "\u00b2"
        for digits in (arabic_one * 4, fullwidth_one * 4, "111" + superscript_two,
                       "1.1.1.1", " 1111", "1111\n", "-1111", "+111", "1_111", "11 11"):
            with self.subTest(digits=digits):
                self.assertEqual(restore_ip_addresses(digits), [])
                self.assertEqual(split_into_segments(digits, 4), [])
                self.assertEqual(split_into_segments(digits, 4, None), [])
                self.assertEqual(count_splits(digits, 4), 0)

    def test_nineteen_is_the_largest_possible_answer(self):
        # Every segment of a run of ones is valid, so the length alone decides the count.
        counts = [len(restore_ip_addresses("1" * n)) for n in range(4, 13)]
        self.assertEqual(counts, [1, 4, 10, 16, 19, 16, 10, 4, 1])

    def test_order_no_duplicates_and_round_trip(self):
        rng = random.Random(45)
        for _ in range(300):
            digits = "".join(rng.choice("0125") for _ in range(rng.randint(4, 12)))
            result = restore_ip_addresses(digits)
            lengths = [tuple(len(p) for p in a.split(".")) for a in result]
            self.assertEqual(lengths, sorted(lengths))
            self.assertEqual(len(result), len(set(result)))
            for address in result:
                self.assertEqual(address.replace(".", ""), digits)

    def test_random_against_brute_force(self):
        rng = random.Random(2045)
        for _ in range(2500):
            alphabet = rng.choice(["0123456789", "012", "0256", "01"])
            digits = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 13)))
            expected = brute_force(digits, 4)
            self.assertEqual(restore_ip_addresses(digits), expected, digits)
            self.assertEqual(split_into_segments(digits, 4), expected, digits)


class GeneralTests(unittest.TestCase):
    def test_examples_from_question(self):
        self.assertEqual(split_into_segments("1234", 2), ["1.234", "12.34", "123.4"])
        self.assertEqual(split_into_segments("1234", 1), [])
        self.assertEqual(split_into_segments("1234", 1, None), ["1234"])
        self.assertEqual(split_into_segments("2560", 2), ["25.60"])
        self.assertEqual(split_into_segments("2560", 2, None), ["2.560", "25.60", "256.0"])

    def test_one_segment(self):
        for digits, limited, unlimited in (("0", ["0"], ["0"]), ("255", ["255"], ["255"]),
                                           ("256", [], ["256"]), ("00", [], []), ("012", [], [])):
            with self.subTest(digits=digits):
                self.assertEqual(split_into_segments(digits, 1), limited)
                self.assertEqual(split_into_segments(digits, 1, None), unlimited)

    def test_k_equal_to_length_and_above(self):
        self.assertEqual(split_into_segments("90210", 5), ["9.0.2.1.0"])
        self.assertEqual(split_into_segments("90210", 6), [])
        self.assertEqual(split_into_segments("", 1), [])
        self.assertEqual(count_splits("90210", 5), 1)
        self.assertEqual(count_splits("90210", 6), 0)
        self.assertEqual(count_splits("", 1), 0)

    def test_other_limits(self):
        self.assertEqual(split_into_segments("707", 3, 7), ["7.0.7"])
        self.assertEqual(split_into_segments("708", 3, 7), [])
        self.assertEqual(split_into_segments("000", 3, 0), ["0.0.0"])
        self.assertEqual(split_into_segments("001", 3, 0), [])
        self.assertEqual(split_into_segments("65535", 1, 65535), ["65535"])
        self.assertEqual(split_into_segments("65536", 1, 65535), [])

    def test_limit_far_above_every_value(self):
        # Python refuses to print a number of more than 4300 digits by default.
        self.assertEqual(split_into_segments("12", 1, 10 ** 5000), ["12"])
        self.assertEqual(count_splits("120", 2, 10 ** 5000), 2)
        # These limits stand on both sides of the largest value with 3 digits.
        for max_value in (998, 999, 1000, 1001):
            expected = [] if max_value == 998 else ["999"]
            self.assertEqual(split_into_segments("999", 1, max_value), expected)

    def test_every_short_string(self):
        for size in range(7):
            for chars in itertools.product("0256", repeat=size):
                digits = "".join(chars)
                self.assertEqual(restore_ip_addresses(digits), brute_force(digits, 4), digits)
                for k in range(1, size + 1):
                    expected = brute_force(digits, k, 25)
                    self.assertEqual(split_into_segments(digits, k, 25), expected, (digits, k))
                    self.assertEqual(count_splits(digits, k, 25), len(expected), (digits, k))

    def test_bad_arguments_raise_at_the_call(self):
        for function in (split_into_segments, iter_splits, count_splits):
            for k in (0, -1, -4):
                with self.subTest(function=function.__name__, k=k):
                    # iter_splits must raise here, before anyone asks for an item.
                    with self.assertRaises(ValueError):
                        function("1111", k)
                    with self.assertRaises(ValueError):
                        function("", k)
            with self.assertRaises(ValueError):
                function("1111", 4, -1)

    def test_random_against_brute_force(self):
        rng = random.Random(3045)
        for _ in range(2500):
            alphabet = rng.choice(["0123456789", "012", "0256", "01"])
            digits = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 10)))
            k = rng.randint(1, 8)
            max_value = rng.choice([None, 255, 255, 0, 1, 7, 9, 10, 12, 99, 100, 256, 2000])
            expected = brute_force(digits, k, max_value)
            label = (digits, k, max_value)
            self.assertEqual(split_into_segments(digits, k, max_value), expected, label)
            self.assertEqual(count_splits(digits, k, max_value), len(expected), label)

    def test_iterator_is_lazy(self):
        # There are far too many results to list, but the first two arrive at once.
        first_two = list(itertools.islice(iter_splits("1" * 60, 30), 2))
        self.assertEqual(first_two[0], ".".join(["1"] * 15 + ["111"] * 15))
        self.assertEqual(first_two[1], ".".join(["1"] * 14 + ["11", "11"] + ["111"] * 14))

    def test_count_of_a_huge_answer(self):
        self.assertEqual(count_splits("1" * 60, 30), compositions(60, 30))
        self.assertGreater(count_splits("1" * 60, 30), 10 ** 12)

    def test_dead_ends_are_not_explored(self):
        # At most two of the 40 zeros can join a segment that starts with 1, so the zeros touch
        # at least 39 segments. The 6 segments left cannot hold the other 39 ones. The length
        # check alone does not see this, and a search without the table would not finish.
        digits = "1" * 40 + "0" * 40
        self.assertEqual(split_into_segments(digits, 45), [])
        self.assertEqual(count_splits(digits, 45), 0)

    def test_large_k_does_not_hit_the_recursion_limit(self):
        digits = "7" * 1501
        self.assertEqual(count_splits(digits, 1500), 1500)
        self.assertEqual(next(iter_splits(digits, 1500)), "7." * 1499 + "77")

    def test_very_long_segment_without_a_limit(self):
        # int() rejects a text of more than 4300 digits by default, so no conversion is used.
        digits = "9" * 6000
        self.assertEqual(split_into_segments(digits, 1, None), [digits])
        self.assertEqual(count_splits(digits, 2, None), 5999)


if __name__ == "__main__":
    unittest.main()
