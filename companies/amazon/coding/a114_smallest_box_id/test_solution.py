import random
import unittest
from itertools import product

from solution import BoxIdStream, fewest_operations, smallest_box_ids, smallest_within

# (input, smallest string, fewest operations). The first answer is from the
# source. The other answers are our own.
EXAMPLES = [
    ("26547", "24677", 2),
    ("99999", "99999", 0),
    ("98765", "57899", 4),
    ("00000", "00000", 0),
    ("333", "333", 0),
    ("909", "099", 1),
    ("34892", "24599", 4),
    ("0482", "0259", 2),
    ("10", "02", 1),
    ("98", "89", 1),
    ("1129", "1129", 0),
]

BAD_INPUTS = ["12a", "-1", " 1", "1\n", "\u0661", "\u00b2", None, 12, ["1"], b"12"]


def explore(start, limit=None):
    """Breadth-first search over reachable strings: (smallest, distance)."""
    distance = {start: 0}
    frontier = [start]
    while frontier and (limit is None or distance[frontier[0]] < limit):
        following = []
        for text in frontier:
            for i, ch in enumerate(text):
                rest = text[:i] + text[i + 1:]
                new = str(min(int(ch) + 1, 9))
                for j in range(len(rest) + 1):
                    candidate = rest[:j] + new + rest[j:]
                    if candidate not in distance:
                        distance[candidate] = distance[text] + 1
                        following.append(candidate)
        frontier = following
    best = min(distance)
    return best, distance[best]


def stream_answer(text):
    stream = BoxIdStream()
    for ch in text:
        stream.append(ch)
    return stream.smallest()


class TestExamples(unittest.TestCase):
    def test_examples(self):
        for text, answer, moves in EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(smallest_box_ids(text), answer)
                self.assertEqual(fewest_operations(text), moves)
                self.assertEqual(stream_answer(text), answer)

    def test_examples_agree_with_search(self):
        for text, answer, moves in EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(explore(text, moves)[0], answer)
                if moves:
                    self.assertNotEqual(explore(text, moves - 1)[0], answer)


class TestEdges(unittest.TestCase):
    def check(self, text, answer, moves):
        self.assertEqual(smallest_box_ids(text), answer)
        self.assertEqual(fewest_operations(text), moves)
        self.assertEqual(stream_answer(text), answer)

    def test_empty_and_single(self):
        self.check("", "", 0)
        for ch in "0123456789":
            self.check(ch, ch, 0)

    def test_equal_digits_stay(self):
        self.check("5555", "5555", 0)
        self.check("9999", "9999", 0)
        self.check("2121", "1133", 2)

    def test_nine_is_capped(self):
        self.check("990", "099", 2)
        self.check("890", "099", 2)

    def test_moved_digit_meets_equal_kept_digit(self):
        # The 1 becomes 2 and joins the 2 that has nothing smaller after it.
        self.check("102", "022", 1)
        self.check("8998", "8899", 2)

    def test_only_the_last_digit_is_smaller(self):
        self.check("1234567890", "0234567899", 9)

    def test_leading_zeros_kept(self):
        self.check("000", "000", 0)
        self.check("9000", "0009", 1)

    def test_compare_with_original_digits(self):
        # The 1 becomes 2 but the 2 still moves, because the 0 is behind it.
        self.check("210", "023", 2)

    def test_large_input(self):
        n = 100_000
        self.check("1" * n + "0" * n, "0" * n + "2" * n, n)


class TestValidation(unittest.TestCase):
    def test_bad_strings(self):
        for bad in BAD_INPUTS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    smallest_box_ids(bad)
                with self.assertRaises(ValueError):
                    fewest_operations(bad)

    def test_bad_append_changes_nothing(self):
        stream = BoxIdStream()
        stream.append("3")
        for bad in BAD_INPUTS + ["", "10"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    stream.append(bad)
                self.assertEqual(stream.smallest(), "3")


class TestAgainstSearch(unittest.TestCase):
    def check(self, text):
        best, moves = explore(text)
        with self.subTest(text=text):
            self.assertEqual(smallest_box_ids(text), best)
            self.assertEqual(fewest_operations(text), moves)

    def test_every_short_string_of_high_digits(self):
        for length in range(6):
            for chars in product("789", repeat=length):
                self.check("".join(chars))

    def test_every_three_digit_mix_of_low_and_high(self):
        for chars in product("0189", repeat=3):
            self.check("".join(chars))

    def test_random_strings(self):
        rng = random.Random(114)
        for _ in range(40):
            self.check("".join(rng.choice("56789") for _ in range(4)))
        for _ in range(12):
            self.check("".join(rng.choice("0123456789") for _ in range(4)))
        for _ in range(12):
            self.check("".join(rng.choice("6789") for _ in range(5)))


class TestStream(unittest.TestCase):
    def test_every_prefix(self):
        rng = random.Random(411)
        for _ in range(60):
            text = "".join(rng.choice("0123456789") for _ in range(30))
            stream = BoxIdStream()
            self.assertEqual(stream.smallest(), "")
            for end, ch in enumerate(text, 1):
                stream.append(ch)
                self.assertEqual(stream.smallest(), smallest_box_ids(text[:end]))

    def test_streams_are_independent(self):
        first, second = BoxIdStream(), BoxIdStream()
        first.append("4")
        self.assertEqual(second.smallest(), "")


class TestLimited(unittest.TestCase):
    def test_source_example_by_limit(self):
        expected = ["26547", "25477", "24677", "24677"]
        for limit, answer in enumerate(expected):
            with self.subTest(limit=limit):
                self.assertEqual(smallest_within("26547", limit), answer)
                self.assertEqual(explore("26547", limit)[0], answer)

    def test_limit_above_length(self):
        self.assertEqual(smallest_within("98765", 99), "57899")
        self.assertEqual(smallest_within("", 3), "")

    def test_moved_nine_and_equal_digits(self):
        self.assertEqual(smallest_within("990", 1), "199")
        self.assertEqual(explore("990", 1)[0], "199")
        self.assertEqual(smallest_within("990", 2), "099")
        self.assertEqual(smallest_within("555", 2), "555")

    def test_random_against_search(self):
        rng = random.Random(1141)
        for _ in range(60):
            text = "".join(rng.choice("0125789") for _ in range(rng.randint(1, 5)))
            limit = rng.randint(0, 3)
            with self.subTest(text=text, limit=limit):
                self.assertEqual(smallest_within(text, limit), explore(text, limit)[0])

    def test_length_limit(self):
        self.assertEqual(smallest_within("1" * 15 + "0", 1), "1" * 14 + "02")
        with self.assertRaises(ValueError):
            smallest_within("1" * 17, 1)

    def test_bad_arguments(self):
        for bad in BAD_INPUTS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    smallest_within(bad, 1)
        for bad in (-1, 1.0, "1", None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    smallest_within("10", bad)


class TestReview(unittest.TestCase):
    def test_every_digit_but_the_last_must_move(self):
        self.assertEqual(smallest_box_ids("9876543210"), "0234567899")
        self.assertEqual(stream_answer("9876543210"), "0234567899")
        self.assertEqual(fewest_operations("9876543210"), 9)

    def test_no_moves_leaves_an_unsorted_id_alone(self):
        self.assertEqual(smallest_within("9021", 0), "9021")
        self.assertEqual(smallest_within("8887", 1), explore("8887", 1)[0])


if __name__ == "__main__":
    unittest.main()
