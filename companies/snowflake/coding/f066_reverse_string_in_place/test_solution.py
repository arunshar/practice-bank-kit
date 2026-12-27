"""Tests for f066. Run with: practicebank test f066 --target solution"""

import random
import tracemalloc
import unittest

from solution import reverse_range, reverse_string, reverse_utf8, rotate_left


def brute_reverse(items):
    """Build the reversed copy one item at a time."""
    result = []
    for item in items:
        result.insert(0, item)
    return result


def peak_extra_bytes(action):
    """Return the peak number of bytes that action allocates."""
    tracemalloc.start()
    try:
        action()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


class ReverseStringTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            (["s", "n", "o", "w"], ["w", "o", "n", "s"]),
            (["f", "l", "a", "k", "e"], ["e", "k", "a", "l", "f"]),
            (["A", " ", "b", "!"], ["!", "b", " ", "A"]),
            (["n", "o", "o", "n"], ["n", "o", "o", "n"]),
            (["x"], ["x"]),
            ([], []),
        ]
        for before, after in cases:
            with self.subTest(before=before):
                chars = list(before)
                self.assertIsNone(reverse_string(chars))
                self.assertEqual(chars, after)

    def test_two_and_three_characters(self):
        two, three = ["a", "b"], ["a", "b", "c"]
        reverse_string(two)
        reverse_string(three)
        self.assertEqual(two, ["b", "a"])
        self.assertEqual(three, ["c", "b", "a"])

    def test_str_is_rejected(self):
        for text in ("", "a", "abc"):
            with self.subTest(text=text), self.assertRaises(TypeError):
                reverse_string(text)

    def test_random_against_brute_force(self):
        rng = random.Random(66)
        for _ in range(1500):
            chars = [rng.choice("abAB 1!é") for _ in range(rng.randrange(25))]
            expected = brute_reverse(chars)
            reverse_string(chars)
            self.assertEqual(chars, expected)

    def test_long_input_uses_constant_memory(self):
        chars = ["a", "b", "c", "d"] * 50_000
        peak = peak_extra_bytes(lambda: reverse_string(chars))
        self.assertEqual(chars, ["d", "c", "b", "a"] * 50_000)
        self.assertLess(peak, 64_000)


class ReverseRangeTest(unittest.TestCase):
    def test_example(self):
        chars = ["a", "b", "c", "d", "e"]
        self.assertIsNone(reverse_range(chars, 1, 4))
        self.assertEqual(chars, ["a", "d", "c", "b", "e"])

    def test_every_range_of_short_lists(self):
        for n in range(8):
            original = list("abcdefgh"[:n])
            for start in range(n + 1):
                for stop in range(start, n + 1):
                    chars = list(original)
                    reverse_range(chars, start, stop)
                    expected = (original[:start]
                                + brute_reverse(original[start:stop])
                                + original[stop:])
                    self.assertEqual(chars, expected, (n, start, stop))

    def test_bad_bounds(self):
        for start, stop in [(-1, 2), (2, 1), (0, 4), (4, 4), (-2, -1), (0, -1)]:
            chars = ["a", "b", "c"]
            with self.subTest(start=start, stop=stop):
                with self.assertRaises(ValueError):
                    reverse_range(chars, start, stop)
                self.assertEqual(chars, ["a", "b", "c"])


class RotateLeftTest(unittest.TestCase):
    def test_example(self):
        chars = ["a", "b", "c", "d", "e"]
        self.assertIsNone(rotate_left(chars, 2))
        self.assertEqual(chars, ["c", "d", "e", "a", "b"])

    def test_against_moving_one_at_a_time(self):
        for n in range(8):
            for k in range(20):
                chars = list("abcdefgh"[:n])
                expected = list(chars)
                for _ in range(k):
                    if expected:
                        expected.append(expected.pop(0))
                rotate_left(chars, k)
                self.assertEqual(chars, expected, (n, k))

    def test_negative_amount(self):
        for chars in ([], ["a", "b"]):
            with self.subTest(chars=chars), self.assertRaises(ValueError):
                rotate_left(chars, -1)

    def test_long_input_uses_constant_memory(self):
        chars = ["a"] * 70_000 + ["b"] * 30_000
        peak = peak_extra_bytes(lambda: rotate_left(chars, 70_000))
        self.assertEqual(chars, ["b"] * 30_000 + ["a"] * 70_000)
        self.assertLess(peak, 64_000)


class ReverseUtf8Test(unittest.TestCase):
    def check(self, text):
        data = bytearray(text.encode("utf-8"))
        self.assertIsNone(reverse_utf8(data))
        self.assertEqual(data.decode("utf-8"), "".join(brute_reverse(text)))

    def test_example_and_edges(self):
        for text in ["aé€", "", "a", "€", "\U0001F600", "a\U0001F600b", "éé"]:
            with self.subTest(text=text):
                self.check(text)

    def test_smallest_and_largest_code_point_of_each_width(self):
        self.check("\x00\x7f\x80\u07ff\u0800\uffff\U00010000\U0010ffff")

    def test_random_against_brute_force(self):
        rng = random.Random(660)
        alphabet = "ab é߀漢\U0001F600\U00010348"
        for _ in range(1500):
            self.check("".join(rng.choice(alphabet)
                               for _ in range(rng.randrange(20))))

    def test_invalid_bytes_leave_the_buffer_unchanged(self):
        bad_inputs = [
            b"\x80",              # continuation byte with no lead byte
            b"ab\xe2\x82",        # the last character is cut off
            b"\xc3a",             # lead byte with no continuation byte
            b"\xc0\xaf",          # longer than needed for its code point
            b"\xed\xa0\x80",      # surrogate
            b"a" * 5000 + b"\xff",
        ]
        for raw in bad_inputs:
            data = bytearray(raw)
            with self.subTest(tail=raw[-4:]):
                with self.assertRaises(ValueError):
                    reverse_utf8(data)
                self.assertEqual(data, raw)

    def test_long_input_uses_constant_memory(self):
        # Three-byte characters do not line up with power-of-two block sizes.
        data = bytearray(("€" * 40_000 + "ab").encode("utf-8"))
        peak = peak_extra_bytes(lambda: reverse_utf8(data))
        self.assertEqual(data, ("ba" + "€" * 40_000).encode("utf-8"))
        self.assertLess(peak, 64_000)


class ImmutableInputTest(unittest.TestCase):
    def test_every_list_function_rejects_a_str(self):
        # Empty and one-character inputs need no swap, so they must be checked.
        for text in ("", "a", "aa", "abc"):
            with self.subTest(text=text):
                with self.assertRaises(TypeError):
                    reverse_range(text, 0, len(text))
                with self.assertRaises(TypeError):
                    rotate_left(text, 0)

    def test_utf8_needs_a_bytearray(self):
        for data in (b"", b"a", b"abc", "", "abc", [97]):
            with self.subTest(data=data), self.assertRaises(TypeError):
                reverse_utf8(data)


class AdversarialTest(unittest.TestCase):
    def test_combining_mark_is_its_own_code_point(self):
        data = bytearray("e\u0301x".encode("utf-8"))
        reverse_utf8(data)
        self.assertEqual(data.decode("utf-8"), "x\u0301e")

    def test_bad_byte_on_each_side_of_a_check_block(self):
        for size in (1022, 1023, 1024, 1025, 2048):
            raw = b"a" * size + b"\xe2\x82"
            data = bytearray(raw)
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    reverse_utf8(data)
                self.assertEqual(data, raw)

    def test_non_ascii_digits_and_multi_character_items(self):
        chars = ["\u0663", "1", "\uff12", "xy", ""]
        reverse_string(chars)
        self.assertEqual(chars, ["", "xy", "\uff12", "1", "\u0663"])

    def test_rotation_by_a_huge_multiple(self):
        chars = ["a", "b", "c"]
        rotate_left(chars, 3 * 10**30)
        self.assertEqual(chars, ["a", "b", "c"])
        rotate_left(chars, 3 * 10**30 + 1)
        self.assertEqual(chars, ["b", "c", "a"])


if __name__ == "__main__":
    unittest.main()
