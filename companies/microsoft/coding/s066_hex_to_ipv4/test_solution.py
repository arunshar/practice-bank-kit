import random
import unittest

from solution import hex_to_ipv4, hex_to_ipv4_reversed, ipv4_to_hex


def brute_force(hex_text):
    """Search all 256 byte values for each pair of characters."""
    parts = []
    for start in (0, 2, 4, 6):
        pair = hex_text[start:start + 2].lower()
        for value in range(256):
            if "%02x" % value == pair:
                parts.append(str(value))
    return ".".join(parts)


BAD_HEX = [
    "", "C0A8011", "C0A801011", "0x7F0001", "C0A8010G", "g0A80101",
    " C0A8010", "C0A8010 ", "C0A80101\n", "+1+1+1+1", "-1000000",
    "1_010101", "C0.A8.01", "C0A8010\uff11", "\u0661\u0661000000",
]


class HexToIpv4Tests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(hex_to_ipv4("C0A80101"), "192.168.1.1")
        self.assertEqual(hex_to_ipv4("7F000001"), "127.0.0.1")
        self.assertEqual(hex_to_ipv4("00000000"), "0.0.0.0")

    def test_largest_address(self):
        self.assertEqual(hex_to_ipv4("ffffffff"), "255.255.255.255")
        self.assertEqual(hex_to_ipv4("FFFFFFFF"), "255.255.255.255")

    def test_mixed_case(self):
        self.assertEqual(hex_to_ipv4("c0A80a0B"), "192.168.10.11")

    def test_order_and_no_leading_zeros(self):
        self.assertEqual(hex_to_ipv4("01020304"), "1.2.3.4")
        self.assertEqual(hex_to_ipv4("0A090807"), "10.9.8.7")

    def test_every_byte_value_in_every_position(self):
        for value in range(256):
            for position in range(4):
                octets = [1, 2, 3, 4]
                octets[position] = value
                for template in ("%02x", "%02X"):
                    text = "".join(template % octet for octet in octets)
                    with self.subTest(text=text):
                        self.assertEqual(
                            hex_to_ipv4(text), ".".join(map(str, octets)))

    def test_bad_input(self):
        for text in BAD_HEX:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    hex_to_ipv4(text)

    def test_random_against_brute_force(self):
        rng = random.Random(66)
        for _ in range(1000):
            text = "".join(
                rng.choice("0123456789abcdefABCDEF") for _ in range(8))
            self.assertEqual(hex_to_ipv4(text), brute_force(text))


    def test_neighbors_of_the_valid_ranges(self):
        # These characters sit just outside 0-9, A-F and a-f in ASCII.
        for ch in "/:@G`g":
            for position in range(8):
                text = "0" * position + ch + "0" * (7 - position)
                with self.subTest(text=text):
                    with self.assertRaises(ValueError):
                        hex_to_ipv4(text)

    def test_characters_that_change_length_with_case(self):
        # The ligature "\ufb00" becomes "FF" in upper case.
        for text in ("\ufb00000000", "\ufb000000000", "0000000\u00df"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    hex_to_ipv4(text)


class ReversedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(hex_to_ipv4_reversed("0100007F"), "127.0.0.1")
        self.assertEqual(hex_to_ipv4_reversed("0101a8c0"), "192.168.1.1")
        self.assertEqual(hex_to_ipv4_reversed("01020304"), "4.3.2.1")

    def test_bad_input(self):
        for text in BAD_HEX:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    hex_to_ipv4_reversed(text)


class Ipv4ToHexTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(ipv4_to_hex("192.168.1.1"), "C0A80101")
        self.assertEqual(ipv4_to_hex("0.0.0.0"), "00000000")
        self.assertEqual(ipv4_to_hex("255.255.255.255"), "FFFFFFFF")

    def test_bad_input(self):
        bad = ["", "1.2.3", "1.2.3.4.5", "1..3.4", "1.2.3.", "256.0.0.0",
               "0.0.0.256", "-1.0.0.0", "+1.0.0.0", "01.2.3.4", "00.0.0.0",
               "1.2.3.0004", "a.b.c.d", " 1.2.3.4", "1.2.3.4 ",
               "\u0661.2.3.4", "\u00b2.2.3.4"]
        for address in bad:
            with self.subTest(address=address):
                with self.assertRaises(ValueError):
                    ipv4_to_hex(address)

    def test_random_round_trip(self):
        rng = random.Random(660)
        for _ in range(1000):
            text = "".join(rng.choice("0123456789ABCDEF") for _ in range(8))
            self.assertEqual(ipv4_to_hex(hex_to_ipv4(text)), text)


if __name__ == "__main__":
    unittest.main()
