import random
import time
import unittest

from solution import (
    MORSE_CODE,
    all_decodings,
    can_decode,
    count_decodings,
    count_distinct_encodings,
    count_letter_readings,
    decode_text,
    encode_text,
    fewest_words_decoding,
)

# This table is typed separately, so that a typo in the module is caught.
LETTERS = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- "
    ".-. ... - ..- ...- .-- -..- -.-- --..".split()))
DIGITS = dict(zip(
    "0123456789",
    "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.".split()))
TABLE = {**LETTERS, **DIGITS}


def glue(word):
    return "".join(TABLE[c] for c in word)


def brute(signal, words):
    """Every decoding, by trying each word at the front with no memory."""
    if not signal:
        return [[]]
    found = []
    for word in sorted(set(words)):
        code = glue(word)
        if signal.startswith(code):
            found += [[word] + rest for rest in brute(signal[len(code):], words)]
    return found


class EncodeTests(unittest.TestCase):
    def test_table(self):
        self.assertEqual(MORSE_CODE, TABLE)

    def test_example_1(self):
        self.assertEqual(encode_text("Hi Bob"), ".... .. / -... --- -...")

    def test_digits(self):
        self.assertEqual(encode_text("r2 d2"), ".-. ..--- / -.. ..---")

    def test_blank_and_spacing(self):
        self.assertEqual(encode_text(""), "")
        self.assertEqual(encode_text(" \t "), "")
        self.assertEqual(encode_text("  e \n t "), ". / -")

    def test_unknown_characters(self):
        # The dotless i and the long s become ASCII letters under upper().
        # The last two are an Arabic-Indic digit and a superscript digit.
        for text in ["a!", "a/b", "\u0131", "\u017f", "\u00df", "\u0663", "\u00b2"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                encode_text(text)

    def test_custom_table(self):
        table = {"\u0436": "...-", "x": "."}
        self.assertEqual(encode_text("\u0436x", table), "...- .")
        self.assertEqual(decode_text("...- .", table), "\u0436x")
        self.assertEqual(all_decodings("...-.", ["x\u0436", "\u0436x"], table=table),
                         [["\u0436x"]])

    def test_lower_case_table_matches_either_case(self):
        table = {"a": ".-", "e": ".", "t": "-"}
        self.assertEqual(encode_text("Ate", table), ".- - .")
        self.assertEqual(all_decodings(".-", ["A", "ET", "et"], table=table),
                         [["a"], ["et"]])

    def test_table_with_both_cases_prefers_the_exact_match(self):
        table = {"a": ".", "A": "-"}
        self.assertEqual(encode_text("aA", table), ". -")
        self.assertEqual(count_distinct_encodings(["a", "A"], table), 2)

    def test_bad_tables(self):
        for table in [{}, {"A": ""}, {"A": "x"}, {"AB": "."}, {"": "."},
                      {" ": "."}, {"A": ".", "B": "."}]:
            with self.subTest(table=table):
                with self.assertRaises(ValueError):
                    encode_text("", table)
                with self.assertRaises(ValueError):
                    decode_text("", table)
                with self.assertRaises(ValueError):
                    can_decode("", [], table)


class DecodeTests(unittest.TestCase):
    def test_example_2(self):
        self.assertEqual(decode_text("-- . . - / .- - / -. --- --- -."),
                         "MEET AT NOON")

    def test_blank_and_spacing(self):
        self.assertEqual(decode_text(""), "")
        self.assertEqual(decode_text("   "), "")
        self.assertEqual(decode_text("  .   -/.- "), "ET A")

    def test_bad_messages(self):
        for morse in ["/", "/ .", ". /", ". // .", "......", ". x", "._",
                      "\uff0e", "\u2013", ".-/"]:
            with self.subTest(morse=morse), self.assertRaises(ValueError):
                decode_text(morse)

    def test_round_trip(self):
        rng = random.Random(34)
        chars = "".join(TABLE)
        for _ in range(300):
            words = ["".join(rng.choices(chars, k=rng.randint(1, 6)))
                     for _ in range(rng.randint(0, 5))]
            text = " ".join(words)
            expected = " / ".join(" ".join(TABLE[c] for c in w) for w in words)
            self.assertEqual(encode_text(text.lower()), expected)
            self.assertEqual(decode_text(expected), text)


class NoGapTests(unittest.TestCase):
    TEN = ["ten", "te", "n", "net"]

    def test_example_3(self):
        self.assertTrue(can_decode("-.-.", self.TEN))
        self.assertFalse(can_decode("-.-", self.TEN))

    def test_example_4(self):
        self.assertEqual(
            all_decodings("-.-.", self.TEN),
            [["N", "N"], ["N", "TE"], ["TE", "N"], ["TE", "TE"], ["TEN"]])

    def test_example_5(self):
        self.assertEqual(all_decodings("...---...", ["vms", "sos", "tea"]),
                         [["SOS"], ["VMS"]])

    def test_longest_first_would_fail(self):
        self.assertTrue(can_decode("..-", ["I", "E", "A"]))
        self.assertEqual(all_decodings("..-", ["I", "E", "A"]), [["E", "A"]])

    def test_shortest_first_would_fail(self):
        self.assertEqual(all_decodings("..-", ["E", "U"]), [["U"]])

    def test_empty_signal(self):
        for words in [[], ["sos"]]:
            self.assertTrue(can_decode("", words))
            self.assertEqual(all_decodings("", words), [[]])
            self.assertEqual(count_decodings("", words), 1)
            self.assertEqual(fewest_words_decoding("", words), [])

    def test_empty_dictionary(self):
        self.assertFalse(can_decode(".", []))
        self.assertEqual(all_decodings(".", []), [])
        self.assertEqual(count_decodings(".", []), 0)
        self.assertIsNone(fewest_words_decoding(".", []))

    def test_signal_shorter_than_word(self):
        self.assertFalse(can_decode("..", ["S"]))

    def test_repeats_and_case_count_once(self):
        self.assertEqual(all_decodings("...---...", ["sos", "SOS", "Sos"]), [["SOS"]])
        self.assertEqual(count_decodings("...---...", ["sos", "SOS"]), 1)

    def test_dictionary_may_be_an_iterator(self):
        self.assertEqual(all_decodings(".-", iter(["a", "e", "t"])),
                         [["A"], ["E", "T"]])

    def test_limit(self):
        full = all_decodings("-.-.", self.TEN)
        for limit in range(7):
            self.assertEqual(all_decodings("-.-.", self.TEN, limit), full[:limit])
        self.assertEqual(all_decodings("-.-.", self.TEN, 10**30), full)
        self.assertEqual(all_decodings("", [], 0), [])
        with self.assertRaises(ValueError):
            all_decodings(".", ["E"], -1)

    def test_invalid_inputs(self):
        for function in (can_decode, all_decodings, count_decodings,
                         fewest_words_decoding):
            for signal, words in [(". -", ["E"]), ("./-", ["E"]), ("x", ["E"]),
                                  (".", [""]), (".", ["E", "a b"]),
                                  (".", ["\u0131"]), (".", "E")]:
                with self.subTest(function=function.__name__, signal=signal,
                                  words=words), self.assertRaises(ValueError):
                    function(signal, words)

    def test_random_against_brute_force(self):
        rng = random.Random(804139140)
        solved = 0
        for _ in range(1500):
            letters = rng.choice(["ETIAN", "ETSOM", "".join(TABLE)])
            words = ["".join(rng.choices(letters, k=rng.randint(1, 3)))
                     for _ in range(rng.randint(0, 7))]
            if words and rng.random() < 0.6:
                signal = "".join(glue(rng.choice(words))
                                 for _ in range(rng.randint(1, 3)))[:14]
            else:
                signal = "".join(rng.choices(".-", k=rng.randint(0, 9)))
            expected = brute(signal, words)
            solved += bool(expected)
            self.assertEqual(all_decodings(signal, words), expected)
            self.assertEqual(expected, sorted(expected))
            self.assertEqual(can_decode(signal, words), bool(expected))
            self.assertEqual(count_decodings(signal, words), len(expected))
            shortest = min(expected, key=lambda s: (len(s), s), default=None)
            self.assertEqual(fewest_words_decoding(signal, words), shortest)
        self.assertGreater(solved, 300)
        self.assertLess(solved, 1400)


class LargeInputTests(unittest.TestCase):
    def test_dead_end_after_many_choices(self):
        signal = "." * 5000 + "-"
        started = time.perf_counter()
        self.assertFalse(can_decode(signal, ["E", "I", "S", "H"]))
        self.assertEqual(all_decodings(signal, ["E", "I", "S", "H"]), [])
        self.assertLess(time.perf_counter() - started, 3)

    def test_one_reading_among_many_dead_ends(self):
        # The only reading is the long word. "E" and "I" never cover the dash.
        long_word = "H" * 15 + "T"
        self.assertEqual(all_decodings("." * 60 + "-", ["E", "I", long_word]),
                         [[long_word]])

    def test_sentence_longer_than_the_recursion_limit(self):
        signal = "." * 5000
        self.assertEqual(all_decodings(signal, ["E"]), [["E"] * 5000])
        self.assertEqual(all_decodings(signal, ["E", "I"], 2),
                         [["E"] * 5000, ["E"] * 4998 + ["I"]])
        self.assertEqual(fewest_words_decoding(signal, ["E", "H"]), ["H"] * 1250)

    def test_count_without_listing(self):
        a, b = 1, 1
        for _ in range(299):
            a, b = b, a + b
        self.assertEqual(count_decodings("." * 300, ["E", "I"]), b)


class VariantTests(unittest.TestCase):
    def test_distinct_encodings(self):
        self.assertEqual(count_distinct_encodings(["gin", "zen", "gig", "msg"]), 2)
        self.assertEqual(count_distinct_encodings([]), 0)
        self.assertEqual(count_distinct_encodings(["a", "A", "et"]), 1)
        for words in [[""], ["a b"], "gin"]:
            with self.assertRaises(ValueError):
                count_distinct_encodings(words)

    def test_letter_readings(self):
        # "..." reads as EEE, EI, IE or S.
        self.assertEqual(count_letter_readings("..."), 4)
        self.assertEqual(count_letter_readings(""), 1)
        self.assertEqual(count_letter_readings(".-"), 2)
        with self.assertRaises(ValueError):
            count_letter_readings(". .")

    def test_letter_readings_random(self):
        rng = random.Random(7)
        for _ in range(60):
            signal = "".join(rng.choices(".-", k=rng.randint(0, 8)))
            self.assertEqual(count_letter_readings(signal),
                             len(brute(signal, TABLE)))

    def test_fewest_words(self):
        self.assertEqual(fewest_words_decoding("-.-.", ["ten", "te", "n"]), ["TEN"])
        self.assertEqual(fewest_words_decoding("-.-.", ["te", "n"]), ["N", "N"])
        self.assertIsNone(fewest_words_decoding("--", ["te", "n"]))


if __name__ == "__main__":
    unittest.main()
