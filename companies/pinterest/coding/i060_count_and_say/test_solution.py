import random
import re
import unittest
from itertools import islice

from solution import count_and_say, iter_term, say, term_from


def brute_say(digits):
    """Describe a digit string with a regular expression."""
    return "".join(
        str(len(m.group(0))) + m.group(1) for m in re.finditer(r"([0-9])\1*", digits)
    )


def brute_term(seed, n):
    return seed if n == 1 else brute_say(brute_term(seed, n - 1))


FIRST_TERMS = [
    "1", "11", "21", "1211", "111221", "312211", "13112221", "1113213211",
    "31131211131221", "13211311123113112211",
]


class CountAndSayTest(unittest.TestCase):
    def test_first_terms(self):
        for n, expected in enumerate(FIRST_TERMS, start=1):
            self.assertEqual(count_and_say(n), expected, n)

    def test_all_terms_against_brute(self):
        for n in range(1, 31):
            self.assertEqual(count_and_say(n), brute_term("1", n), n)

    def test_limits(self):
        self.assertEqual(len(count_and_say(30)), 4462)
        for bad in (0, -1, 31, True, 2.0, "3", None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                count_and_say(bad)

    def test_only_three_digits_and_short_runs(self):
        for n in range(1, 31):
            term = count_and_say(n)
            self.assertLessEqual(set(term), set("123"))
            self.assertIsNone(re.search(r"([0-9])\1{3}", term))


class SayTest(unittest.TestCase):
    def test_cases(self):
        cases = {
            "": "", "7": "17", "000": "30", "22": "22", "1221": "112211",
            "3322251": "23321511", "1" * 9: "91", "1" * 10: "101", "1" * 12: "121",
            "21": "1211", "1" * 121: "1211",
        }
        for digits, expected in cases.items():
            self.assertEqual(say(digits), expected, digits)

    def test_rejects_non_digits(self):
        for bad in ("a", "1 1", "-1", "1\n", "\u00b2", "\u0661", 11, None, ["1"]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                say(bad)

    def test_random_against_brute(self):
        rng = random.Random(60)
        for _ in range(2000):
            alphabet = rng.choice(["1", "12", "123", "0123456789"])
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 30)))
            self.assertEqual(say(text), brute_say(text), text)


class TermFromTest(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(term_from("3", 1), "3")
        self.assertEqual(term_from("3", 3), "1113")
        self.assertEqual(term_from("22", 30), "22")
        self.assertEqual(term_from("0", 2), "10")
        self.assertEqual(term_from("1" * 100, 2), "1001")

    def test_rejects_bad_input(self):
        for seed, n in (("", 1), ("1" * 101, 1), ("x", 1), ("1", 0), ("1", 31)):
            with self.assertRaises(ValueError, msg=(seed[:5], n)):
                term_from(seed, n)

    def test_rejects_wrong_types_and_other_scripts(self):
        # Fullwidth, Arabic-Indic and superscript digits pass str.isdigit.
        for seed in (None, 1, ["1"], b"1", "\uff11", "1\u0661", "\u00b9", "1 "):
            with self.assertRaises(ValueError, msg=repr(seed)):
                term_from(seed, 2)

    def test_largest_seed_and_index(self):
        self.assertEqual(term_from("2" * 100, 1), "2" * 100)
        self.assertEqual(term_from("2" * 100, 2), "1002")
        self.assertEqual(term_from("2" * 100, 3), "112012")

    def test_random_against_brute(self):
        rng = random.Random(61)
        for _ in range(300):
            seed = "".join(rng.choice("0123") for _ in range(rng.randint(1, 8)))
            n = rng.randint(1, 10)
            self.assertEqual(term_from(seed, n), brute_term(seed, n), (seed, n))


class IterTermTest(unittest.TestCase):
    def test_matches_whole_terms(self):
        for n in range(1, 26):
            self.assertEqual("".join(iter_term(n)), brute_term("1", n), n)

    def test_prefix_of_a_large_term(self):
        # Describing a prefix of term 99 must give the start of term 100.
        # The last run of the prefix may be cut, so its two characters are dropped.
        before = "".join(islice(iter_term(99), 500))
        expected = brute_say(before)[:-2]
        self.assertEqual("".join(islice(iter_term(100), len(expected))), expected)

    def test_largest_n_under_a_deep_caller(self):
        # All 99 stages must still work when the caller is 500 frames deep.
        expected = "".join(islice(iter_term(100), 2000))

        def at_depth(k):
            if k == 0:
                return "".join(islice(iter_term(100), 2000))
            return at_depth(k - 1)

        self.assertEqual(at_depth(500), expected)

    def test_iterators_are_independent(self):
        first, second = iter_term(10), iter_term(10)
        head = "".join(islice(first, 5))
        self.assertEqual("".join(second), brute_term("1", 10))
        self.assertEqual(head + "".join(first), brute_term("1", 10))

    def test_bad_n_raises_at_call(self):
        for bad in (0, -3, 101, False, 1.5):
            with self.assertRaises(ValueError, msg=repr(bad)):
                iter_term(bad)


if __name__ == "__main__":
    unittest.main()
