import random
import unittest

from solution import Translator, translate, translate_input


def text_form(pairs, sentence):
    """Build the text form of an input."""
    lines = [str(len(pairs))] + [f"{a} {b}" for a, b in pairs] + [sentence]
    return "\n".join(lines)


def brute_force(pairs, sentence):
    """Walk the characters and scan every pair for every word."""
    out, word = [], ""
    for ch in sentence + " ":
        if ch != " ":
            word += ch
            continue
        result = word
        for source, target in pairs:
            if source == word:
                result = target  # later pairs overwrite earlier ones
        out.append(result)
        word = ""
    return " ".join(out)


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        text = "2\nhello bonjour\nworld monde\nhello world"
        self.assertEqual(translate_input(text), "bonjour monde")

    def test_no_second_translation(self):
        self.assertEqual(translate_input("2\na b\nb c\na b"), "b c")

    def test_case_and_unknown(self):
        self.assertEqual(translate_input("1\ncat chat\nCat sees cat"), "Cat sees chat")

    def test_last_pair_and_punctuation(self):
        text = "2\nhi salut\nhi coucou\nhi hi!"
        self.assertEqual(translate_input(text), "coucou hi!")


class TranslateTests(unittest.TestCase):
    def test_swap(self):
        self.assertEqual(translate([("a", "b"), ("b", "a")], "a b a"), "b a b")

    def test_longer_chain_in_any_order(self):
        pairs = [("c", "d"), ("b", "c"), ("a", "b")]
        self.assertEqual(translate(pairs, "a b c d"), "b c d d")

    def test_whole_words_only(self):
        self.assertEqual(translate([("he", "il")], "he the hero"), "il the hero")

    def test_spaces_are_kept(self):
        self.assertEqual(translate([("a", "x")], "  a   b a "), "  x   b x ")

    def test_only_space_separates(self):
        self.assertEqual(translate([("a", "x")], "a\ta a"), "a\ta x")

    def test_empty_and_blank_sentences(self):
        self.assertEqual(translate([("a", "x")], ""), "")
        self.assertEqual(translate([("a", "x")], "   "), "   ")

    def test_no_mappings(self):
        self.assertEqual(translate([], "a b"), "a b")

    def test_non_ascii_words(self):
        self.assertEqual(translate([("café", "咖啡")], "café cafe"), "咖啡 cafe")

    def test_one_pass_over_an_iterator(self):
        self.assertEqual(translate(iter([("a", "x")]), "a"), "x")

    def test_invalid_mapping_words(self):
        for pair in [("", "x"), ("a", ""), ("a b", "x"), ("a", "x y")]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                translate([pair], "a")

    def test_size_limit(self):
        pairs = [(f"w{i}", f"t{i}") for i in range(100_000)]
        sentence = " ".join(f"w{i}" for i in range(99_999, -1, -1))
        expected = " ".join(f"t{i}" for i in range(99_999, -1, -1))
        self.assertEqual(translate(pairs, sentence), expected)


class InputTests(unittest.TestCase):
    def test_zero_mappings(self):
        self.assertEqual(translate_input("0\nhello world"), "hello world")

    def test_final_newline_and_crlf(self):
        self.assertEqual(translate_input("1\na x\na b\n"), "x b")
        self.assertEqual(translate_input("1\r\na x\r\na b\r\n"), "x b")

    def test_empty_sentence_line(self):
        self.assertEqual(translate_input("0\n"), "")
        self.assertEqual(translate_input("1\na x\n\n"), "")

    def test_sentence_spaces_are_kept(self):
        self.assertEqual(translate_input("1\na x\n  a  "), "  x  ")

    def test_spaces_in_header_and_mapping_lines(self):
        self.assertEqual(translate_input(" 1 \n  a   x  \na"), "x")

    def test_bad_count(self):
        for header in ["", " ", "-1", "+1", "1.0", "one", "\u0661", "\u00b2", "1_0"]:
            with self.subTest(header=header), self.assertRaises(ValueError):
                translate_input(header + "\na x\na")

    def test_missing_sentence_line(self):
        for text in ["0", "1\na x", "2\na x\na"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                translate_input(text)

    def test_bad_mapping_line(self):
        for line in ["a", "a x y", "", "a\tx"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                translate_input(f"1\n{line}\na")

    def test_text_after_sentence(self):
        with self.assertRaises(ValueError):
            translate_input("1\na x\na\nb y")


class AdversarialTests(unittest.TestCase):
    def test_count_far_beyond_the_text(self):
        for header in ["1000000000000000000", "9" * 5000]:
            with self.subTest(size=len(header)), self.assertRaises(ValueError):
                translate_input(header + "\na x\na")

    def test_carriage_return_inside_a_line_is_part_of_a_word(self):
        self.assertEqual(translate_input("1\na x\na\ra a"), "a\ra x")

    def test_identity_and_cycle_do_not_loop(self):
        pairs = [("a", "a"), ("b", "c"), ("c", "b")]
        self.assertEqual(translate(pairs, "a b c"), "a c b")

    def test_count_smaller_than_the_mapping_lines(self):
        with self.assertRaises(ValueError):
            translate_input("1\na x\nb y\na b")


class TranslatorTests(unittest.TestCase):
    def test_translate_and_replace(self):
        service = Translator([("a", "x")])
        self.assertEqual(service.version, 1)
        self.assertEqual(service.translate("a b"), "x b")
        service.replace_mappings([("b", "y")], 2)
        self.assertEqual(service.version, 2)
        self.assertEqual(service.translate("a b"), "a y")  # full replacement

    def test_old_or_equal_version_is_rejected(self):
        service = Translator([("a", "x")], version=5)
        for version in [5, 4]:
            with self.subTest(version=version), self.assertRaises(ValueError):
                service.replace_mappings([("a", "z")], version)
        self.assertEqual((service.version, service.translate("a")), (5, "x"))

    def test_invalid_pair_keeps_old_set(self):
        service = Translator([("a", "x")])
        with self.assertRaises(ValueError):
            service.replace_mappings([("a", "z"), ("b", "")], 2)
        self.assertEqual((service.version, service.translate("a b")), (1, "x b"))

    def test_batch_keeps_one_version_during_a_replacement(self):
        service = Translator([("a", "old")])

        def sentences():
            yield "a"
            service.replace_mappings([("a", "new")], 2)
            yield "a"

        self.assertEqual(service.translate_batch(sentences()), (1, ["old", "old"]))
        self.assertEqual(service.translate_batch(["a"]), (2, ["new"]))


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(145)
        words = ["a", "b", "ab", "A", "a.", "é"]
        for _ in range(3000):
            pairs = [
                (rng.choice(words), rng.choice(words))
                for _ in range(rng.randrange(8))
            ]
            sentence = "".join(
                rng.choice(words + [" ", " ", " "]) for _ in range(rng.randrange(14))
            )
            expected = brute_force(pairs, sentence)
            self.assertEqual(translate(pairs, sentence), expected, (pairs, sentence))
            self.assertEqual(translate_input(text_form(pairs, sentence)), expected)
            self.assertEqual(Translator(pairs).translate(sentence), expected)


if __name__ == "__main__":
    unittest.main()
