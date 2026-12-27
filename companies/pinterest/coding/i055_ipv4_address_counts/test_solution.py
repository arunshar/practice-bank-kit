import ipaddress
import random
import unittest

from solution import (
    count_addresses,
    count_addresses_in_prose,
    count_from_urls,
    solve,
    top_addresses,
)


def is_token_char(char):
    return char.isalnum() or char in "_."


def reference_address(text):
    """True when the standard library accepts text as a dotted IPv4 address."""
    try:
        ipaddress.IPv4Address(text)
    except ValueError:
        return False
    return True


def brute_force(lines, prose=False):
    """Test every short substring of every line, then check its two neighbors."""
    found = []
    for line in lines:
        for start in range(len(line)):
            for end in range(start + 7, min(start + 15, len(line)) + 1):
                if not reference_address(line[start:end]):
                    continue
                if start > 0 and is_token_char(line[start - 1]):
                    continue
                after = end
                if prose:
                    while after < len(line) and line[after] == ".":
                        after += 1
                if after < len(line) and is_token_char(line[after]):
                    continue
                found.append(line[start:end])
    pairs = [(address, found.count(address)) for address in set(found)]
    pairs.sort()
    pairs.sort(key=lambda pair: pair[1], reverse=True)
    return pairs


def one(line):
    return count_addresses([line])


class SourceExamples(unittest.TestCase):
    def test_example_1(self):
        data = (
            "3\n"
            "source A: 10.0.0.1, invalid: 256.1.1.1\n"
            "source B: 10.0.0.1 and 192.168.1.20\n"
            "ignore x10.0.0.1 and 01.2.3.4\n"
        )
        self.assertEqual(solve(data), "10.0.0.1 2\n192.168.1.20 1")

    def test_example_2(self):
        data = "1\nclient=8.8.8.8; server=1.1.1.1; client=8.8.8.8"
        self.assertEqual(solve(data), "8.8.8.8 2\n1.1.1.1 1")


class Rules(unittest.TestCase):
    def test_range_ends(self):
        self.assertEqual(
            one("0.0.0.0 255.255.255.255"),
            [("0.0.0.0", 1), ("255.255.255.255", 1)],
        )

    def test_part_too_large_in_every_position(self):
        for text in ("256.1.1.1", "1.256.1.1", "1.1.256.1", "1.1.1.256", "1.1.1.999"):
            self.assertEqual(one(text), [], text)

    def test_leading_zero_in_every_position(self):
        for text in ("01.2.3.4", "1.02.3.4", "1.2.03.4", "1.2.3.04", "00.0.0.0"):
            self.assertEqual(one(text), [], text)

    def test_wrong_number_of_parts(self):
        for text in ("1.2.3", "1.2.3.4.5", "1..2.3", "1.2.3.", "1234", "..."):
            self.assertEqual(one(text), [], text)

    def test_longer_tokens_are_rejected(self):
        for text in (
            "x1.2.3.4",
            "1.2.3.4x",
            "_1.2.3.4",
            "1.2.3.4_",
            ".1.2.3.4",
            "1.2.3.4.",
            "11.2.3.4444",
            "\u00e91.2.3.4",
        ):
            self.assertEqual(one(text), [], text)

    def test_other_characters_end_a_token(self):
        for mark in " ,;:/-=()[]\"'\t":
            text = f"{mark}1.2.3.4{mark}1.2.3.4{mark}"
            self.assertEqual(one(text), [("1.2.3.4", 2)], repr(mark))

    def test_only_ascii_digits(self):
        # Arabic-Indic one, fullwidth one and superscript two.
        for digit in ("\u0661", "\uff11", "\u00b2"):
            self.assertEqual(one(f"1.2.3.{digit}"), [], repr(digit))
            self.assertEqual(one(f"{digit}.2.3.4"), [], repr(digit))

    def test_huge_digit_run(self):
        self.assertEqual(one("1.2.3." + "9" * 10_000), [])


class Order(unittest.TestCase):
    def test_count_before_address(self):
        self.assertEqual(
            one("1.1.1.1 9.9.9.9 9.9.9.9"), [("9.9.9.9", 2), ("1.1.1.1", 1)]
        )

    def test_tie_is_compared_as_text(self):
        self.assertEqual(
            one("10.0.0.2 10.0.0.10"), [("10.0.0.10", 1), ("10.0.0.2", 1)]
        )

    def test_counts_add_across_lines(self):
        self.assertEqual(
            count_addresses(["1.1.1.1", "", "1.1.1.1"]), [("1.1.1.1", 2)]
        )

    def test_address_does_not_cross_lines(self):
        self.assertEqual(count_addresses(["1.2.", "3.4"]), [])

    def test_accepts_a_generator(self):
        self.assertEqual(
            count_addresses(line for line in ["1.1.1.1"]), [("1.1.1.1", 1)]
        )


class SolveInput(unittest.TestCase):
    def test_no_address(self):
        self.assertEqual(solve("1\nnothing here\n"), "")

    def test_empty_text_line(self):
        self.assertEqual(solve("1\n\n"), "")

    def test_only_the_first_n_lines(self):
        self.assertEqual(solve("1\n1.1.1.1\n2.2.2.2\n"), "1.1.1.1 1")

    def test_windows_line_endings(self):
        self.assertEqual(solve("2\r\n1.1.1.1\r\n1.1.1.1\r\n"), "1.1.1.1 2")

    def test_bad_header(self):
        for data in ("", "\n", "0\n", "-1\n1.1.1.1\n", "x\n", "1.5\na\n", "\u0661\na\n"):
            with self.assertRaises(ValueError, msg=repr(data)):
                solve(data)

    def test_too_few_lines(self):
        for data in ("1", "1\n", "2\n1.1.1.1\n"):
            with self.assertRaises(ValueError, msg=repr(data)):
                solve(data)


class FetchVariant(unittest.TestCase):
    def test_combines_two_responses(self):
        pages = {"a": {"log": "1.1.1.1"}, "b": {"log": "1.1.1.1 2.2.2.2"}}
        calls = []

        def fetch(url, headers):
            calls.append((url, dict(headers)))
            headers["touched"] = "yes"
            return pages[url]

        headers = {"Accept": "application/json"}
        result = count_from_urls(["a", "b"], headers, "log", fetch)
        self.assertEqual(result, [("1.1.1.1", 2), ("2.2.2.2", 1)])
        self.assertEqual(calls, [("a", headers), ("b", headers)])
        self.assertEqual(headers, {"Accept": "application/json"})

    def test_responses_do_not_merge_into_one_token(self):
        pages = {"a": {"log": "1.1.1.1"}, "b": {"log": "2.2.2.2"}}
        result = count_from_urls(["a", "b"], {}, "log", lambda u, h: pages[u])
        self.assertEqual(result, [("1.1.1.1", 1), ("2.2.2.2", 1)])

    def test_no_urls(self):
        self.assertEqual(count_from_urls([], {}, "log", lambda u, h: {}), [])

    def test_missing_or_wrong_field(self):
        for page in ({}, {"log": None}, {"log": ["1.1.1.1"]}):
            with self.assertRaises(ValueError, msg=repr(page)):
                count_from_urls(["a"], {}, "log", lambda u, h: page)

    def test_fetch_error_is_passed_on(self):
        def fetch(url, headers):
            raise TimeoutError(url)

        with self.assertRaises(TimeoutError):
            count_from_urls(["a"], {}, "log", fetch)


class ProseVariant(unittest.TestCase):
    def test_end_dots(self):
        self.assertEqual(
            count_addresses_in_prose(["Up: 10.0.0.1. Down: 10.0.0.2..."]),
            [("10.0.0.1", 1), ("10.0.0.2", 1)],
        )

    def test_other_rules_stay(self):
        lines = [".1.2.3.4 1.2.3.4.5. 1.2.3.4.x 01.2.3.4."]
        self.assertEqual(count_addresses_in_prose(lines), [])


class TopVariant(unittest.TestCase):
    LINES = ["3.3.3.3 2.2.2.2 3.3.3.3 1.1.1.1"]

    def test_values_of_k(self):
        full = [("3.3.3.3", 2), ("1.1.1.1", 1), ("2.2.2.2", 1)]
        for k in range(5):
            self.assertEqual(top_addresses(self.LINES, k), full[:k], k)

    def test_negative_k(self):
        with self.assertRaises(ValueError):
            top_addresses(self.LINES, -1)


class Randomized(unittest.TestCase):
    PIECES = [
        "0", "1", "2", "5", "6", "9", "00", "25", "255", "256",
        ".", ".", ".", " ", ":", "a", "_", "\u0661",
        "1.2.3.4", "10.0.0.1", "255.255.255.255",
    ]

    def random_line(self, rng):
        if rng.random() < 0.5:
            return "".join(rng.choice(self.PIECES) for _ in range(rng.randint(0, 14)))
        parts = ["0", "1", "01", "10", "99", "199", "249", "255", "256", "300"]
        chunks = []
        for _ in range(rng.randint(1, 4)):
            size = rng.choice([3, 4, 4, 4, 4, 5])
            chunks.append(".".join(rng.choice(parts) for _ in range(size)))
            chunks.append(rng.choice([" ", " ", ",", ".", "..", "x", "-", ""]))
        return "".join(chunks)

    def test_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(1500):
            lines = [self.random_line(rng) for _ in range(rng.randint(1, 4))]
            expected = brute_force(lines)
            self.assertEqual(count_addresses(lines), expected, lines)
            self.assertEqual(
                count_addresses_in_prose(lines), brute_force(lines, prose=True), lines
            )
            k = rng.randint(0, 4)
            self.assertEqual(top_addresses(lines, k), expected[:k], lines)


class Large(unittest.TestCase):
    def test_full_size_input(self):
        lines = ["1.2.3.4 "] * 100_000
        self.assertEqual(count_addresses(lines), [("1.2.3.4", 100_000)])

    def test_one_long_token(self):
        self.assertEqual(one("1." * 500_000), [])


class Adversarial(unittest.TestCase):
    def test_minus_sign_is_not_part_of_the_token(self):
        self.assertEqual(one("-1.2.3.4 1.2.3.-4"), [("1.2.3.4", 1)])

    def test_repeated_url_is_counted_each_time(self):
        calls = []

        def fetch(url, headers):
            calls.append(headers.pop("A", None))
            return {"log": "1.1.1.1"}

        result = count_from_urls(["a", "a"], {"A": "1"}, "log", fetch)
        self.assertEqual(result, [("1.1.1.1", 2)])
        self.assertEqual(calls, ["1", "1"])


if __name__ == "__main__":
    unittest.main()
