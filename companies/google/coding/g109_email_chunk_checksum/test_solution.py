import random
import unittest

from solution import (
    build_verification,
    build_verification_with_rules,
    overlapping_verification,
    stream_verification,
)

# The table is typed out by hand so that the tests do not share code.
TABLE = {
    "a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "f": 5, "g": 6, "h": 7,
    "i": 8, "j": 9, "k": 10, "l": 11, "m": 12, "n": 13, "o": 14, "p": 15,
    "q": 16, "r": 17, "s": 18, "t": 19, "u": 20, "v": 21, "w": 22, "x": 23,
    "y": 24, "z": 25, ":": 26, "/": 27, ".": 28,
}
# Thirty distinct characters, so each of the indices 0 to 29 is visible.
DISTINCT = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123"


def pick(chunk, verification):
    total = 0
    for char in chunk:
        total += TABLE.get(char, 0)
    while total >= len(verification):
        total -= len(verification)
    return verification[total]


def brute(email, verification, k, unknown="error", keep_short=True):
    if unknown == "skip":
        email = "".join(c for c in email if c in TABLE)
    out, chunk = "", ""
    for char in email:
        chunk += char
        if len(chunk) == k:
            out += pick(chunk, verification)
            chunk = ""
    if chunk and keep_short:
        out += pick(chunk, verification)
    return out


class BaseTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(build_verification("abc", "xyz", 2), "yz")
        self.assertEqual(
            build_verification("http://a.b", "abcdefg", 3), "dfgb"
        )

    def test_every_table_entry(self):
        for char, value in TABLE.items():
            with self.subTest(char=char):
                self.assertEqual(
                    build_verification(char, DISTINCT, 1), DISTINCT[value]
                )

    def test_checksum_equal_to_length_wraps_to_start(self):
        self.assertEqual(build_verification("d", "pqr", 1), "p")
        self.assertEqual(build_verification("c", "pqr", 1), "r")

    def test_length_one_verification(self):
        self.assertEqual(build_verification("zzzz./", "Q", 2), "QQQ")

    def test_empty_email(self):
        self.assertEqual(build_verification("", "abc", 3), "")

    def test_exact_multiple_has_no_extra_character(self):
        self.assertEqual(build_verification("abab", "xyz", 2), "yy")

    def test_k_longer_than_email(self):
        self.assertEqual(build_verification("bb", "xyz", 10), "z")

    def test_bad_arguments(self):
        for k in (0, -1, True, 1.5, "2"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                build_verification("abc", "xyz", k)
        for email in ("abc", ""):
            with self.subTest(email=email), self.assertRaises(ValueError):
                build_verification(email, "", 2)

    def test_unsupported_characters(self):
        for char in ("A", "1", " ", "-", "@", "\n", "é", "\u0661"):
            with self.subTest(char=char), self.assertRaises(ValueError):
                build_verification("ab" + char, "xyz", 2)


class RuleTests(unittest.TestCase):
    def test_skip_removes_before_cutting(self):
        # Skipping gives "bb" and "b". Counting as 0 gives "b" and "bb".
        self.assertEqual(
            build_verification_with_rules("bAbb", DISTINCT, 2, "skip"), "CB"
        )
        self.assertEqual(
            build_verification_with_rules("bAbb", DISTINCT, 2, "zero"), "BC"
        )

    def test_drop_short_chunk(self):
        run = build_verification_with_rules
        self.assertEqual(run("abc", "xyz", 2, keep_short=False), "y")
        self.assertEqual(run("abcd", "xyz", 2, keep_short=False), "yz")
        self.assertEqual(run("a", "xyz", 2, keep_short=False), "")
        self.assertEqual(run("", "xyz", 2, keep_short=False), "")

    def test_dropped_characters_are_still_checked(self):
        with self.assertRaises(ValueError):
            build_verification_with_rules("abA", "xyz", 2, keep_short=False)

    def test_bad_rule_name(self):
        with self.assertRaises(ValueError):
            build_verification_with_rules("ab", "xyz", 2, "ignore")

    def test_random_against_brute_force(self):
        rng = random.Random(109)
        letters = list(TABLE) + list("A7 ")
        for _ in range(1500):
            email = "".join(rng.choices(letters, k=rng.randint(0, 30)))
            verification = DISTINCT[: rng.randint(1, 30)]
            k = rng.randint(1, 8)
            keep = rng.random() < 0.5
            for unknown in ("skip", "zero"):
                self.assertEqual(
                    build_verification_with_rules(
                        email, verification, k, unknown, keep
                    ),
                    brute(email, verification, k, unknown, keep),
                    (email, verification, k, unknown, keep),
                )
            clean = "".join(c for c in email if c in TABLE)
            self.assertEqual(
                build_verification(clean, verification, k),
                brute(clean, verification, k),
            )


class AdversarialTests(unittest.TestCase):
    def test_huge_chunk_size(self):
        self.assertEqual(build_verification("bb", "xyz", 10**18), "z")
        self.assertEqual(
            build_verification_with_rules("bb", "xyz", 10**18, keep_short=False), ""
        )
        self.assertEqual(overlapping_verification("bb", "xyz", 10**18), "")
        self.assertEqual(list(stream_verification(["bb"], "xyz", 10**18)), ["z"])

    def test_non_ascii_verification_and_lookalike_letters(self):
        self.assertEqual(build_verification("abc", "αβγ", 1), "αβγ")
        for char in ("\uff41", "\u0430", "\u212a"):  # fullwidth a, Cyrillic a, Kelvin
            with self.subTest(char=char), self.assertRaises(ValueError):
                build_verification(char, "xyz", 1)


class StreamTests(unittest.TestCase):
    def test_chunk_across_pieces(self):
        out = stream_verification(["a", "", "bc"], "xyz", 2)
        self.assertEqual(list(out), ["y", "z"])

    def test_output_arrives_before_the_next_piece(self):
        def pieces():
            yield "ab"
            raise AssertionError("read too far")

        self.assertEqual(next(stream_verification(pieces(), "xyz", 2)), "y")

    def test_errors(self):
        with self.assertRaises(ValueError):
            stream_verification([], "", 2)
        with self.assertRaises(ValueError):
            stream_verification([], "xyz", 0)
        with self.assertRaises(ValueError):
            list(stream_verification(["aA"], "xyz", 2))

    def test_random_splits(self):
        rng = random.Random(7)
        for _ in range(500):
            email = "".join(rng.choices(list(TABLE), k=rng.randint(0, 40)))
            verification = DISTINCT[: rng.randint(1, 30)]
            k = rng.randint(1, 9)
            pieces, start = [], 0
            while start < len(email):
                step = rng.randint(1, 6)
                pieces.append(email[start : start + step])
                start += step
            self.assertEqual(
                "".join(stream_verification(pieces, verification, k)),
                brute(email, verification, k),
            )


class OverlappingTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(overlapping_verification("abc", DISTINCT, 2), "BD")
        self.assertEqual(overlapping_verification("abc", DISTINCT, 3), "D")
        self.assertEqual(overlapping_verification("ab", DISTINCT, 3), "")
        self.assertEqual(overlapping_verification("", DISTINCT, 1), "")

    def test_errors(self):
        for email, verification, k in (
            ("A", "xyz", 2), ("ab", "", 1), ("ab", "xyz", 0)
        ):
            with self.subTest(k=k), self.assertRaises(ValueError):
                overlapping_verification(email, verification, k)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(1000):
            email = "".join(rng.choices(list(TABLE), k=rng.randint(0, 30)))
            verification = DISTINCT[: rng.randint(1, 30)]
            k = rng.randint(1, 8)
            expected = "".join(
                pick(email[i : i + k], verification)
                for i in range(len(email) - k + 1)
            )
            self.assertEqual(
                overlapping_verification(email, verification, k), expected
            )


if __name__ == "__main__":
    unittest.main()
