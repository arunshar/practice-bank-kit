import copy
import csv
import io
import random
import unittest

from solution import (
    Dataset,
    InvalidRow,
    count_stop_words,
    count_stop_words_by_word,
    iter_csv,
    parse_csv,
    process_dataset,
    remove_banned_words,
    to_csv,
    validate_rows,
)

SAMPLE = (
    "id,business,summary,notes\n"
    "1,Acme Shop,The best scam shop in town,Ships to the US\n"
    "2,,Handmade soap,Small batch\n"
    '3,Blue Cafe,"Coffee, tea and the scam-free pastry",Open at noon\n'
    '4,Corner Books,Used books,"  "\n'
)
STOPS = ["the", "to", "at", "in", "and"]


def one(text):
    """A dataset with one row and one column named t."""
    return Dataset(["t"], [{"t": text}])


def cleaned(text, banned, **options):
    return remove_banned_words(one(text), ["t"], banned, **options).rows[0]["t"]


# ---- brute force helpers, written without the solution's method

def split_words(text):
    """List of (piece, is_word) pairs, built one character at a time."""
    pieces = []
    for char in text:
        is_word = char.isalnum() or char == "_"
        if pieces and pieces[-1][1] == is_word:
            pieces[-1][0] += char
        else:
            pieces.append([char, is_word])
    return pieces


def brute_clean(text, banned, mask):
    out, hit = "", False
    for piece, is_word in split_words(text):
        if is_word and any(piece.casefold() == b.casefold() for b in banned):
            hit = True
            out += "" if mask is None else mask * len(piece)
        else:
            out += piece
    return " ".join(out.split()) if hit and mask is None else out


def brute_count(texts, stops):
    folded = []
    for stop in stops:
        if stop.casefold() not in folded:
            folded.append(stop.casefold())
    return sum(
        1 for text in texts for piece, is_word in split_words(text)
        for stop in folded if is_word and piece.casefold() == stop
    )


class ParseTests(unittest.TestCase):
    def test_simple_and_final_line_end(self):
        self.assertEqual(parse_csv("a,b\n1,2"), [["a", "b"], ["1", "2"]])
        self.assertEqual(parse_csv("a,b\n1,2\n"), [["a", "b"], ["1", "2"]])

    def test_empty_fields_at_each_position(self):
        self.assertEqual(parse_csv(",a\na,\n,\na,,b"), [["", "a"], ["a", ""], ["", ""], ["a", "", "b"]])
        self.assertEqual(parse_csv('""\n'), [[""]])

    def test_quotes(self):
        self.assertEqual(parse_csv('"a,b","c\nd","e""f",""'), [["a,b", "c\nd", 'e"f', ""]])
        self.assertEqual(parse_csv('5" pipe,x'), [['5" pipe', "x"]])
        self.assertEqual(parse_csv('"a\r\nb"\r\nc'), [["a\r\nb"], ["c"]])

    def test_line_ends_and_blank_lines(self):
        self.assertEqual(parse_csv("a\r\nb\rc\n\n\r\n\rd"), [["a"], ["b"], ["c"], ["d"]])
        self.assertEqual(parse_csv(""), [])
        self.assertEqual(parse_csv("\n\n"), [])
        self.assertEqual(parse_csv("a\n \n"), [["a"], [" "]])

    def test_byte_order_mark(self):
        self.assertEqual(parse_csv("\ufeffid,x\n\ufeff1,2"), [["id", "x"], ["\ufeff1", "2"]])
        self.assertEqual(parse_csv('\ufeff"id",x'), [["id", "x"]])

    def test_broken_quoting(self):
        for bad in ('"abc', 'a\n"b\nc', '"a"b', '"a" ,b', '"'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_csv(bad)

    def test_random_text_against_the_csv_module(self):
        rng = random.Random(21)
        checked = errors = 0
        for _ in range(6000):
            text = "".join(rng.choice('ab ,,"""\n\r') for _ in range(rng.randrange(14)))
            try:
                expected = [r for r in csv.reader(io.StringIO(text, newline=""), strict=True) if r]
            except csv.Error:
                errors += 1
                with self.assertRaises(ValueError, msg=repr(text)):
                    parse_csv(text)
                continue
            checked += 1
            self.assertEqual(parse_csv(text), expected, repr(text))
        self.assertGreater(checked, 500)
        self.assertGreater(errors, 500)

    def test_chunks_may_be_cut_anywhere(self):
        text = '\ufeffa,b\r\n"x\r\n""y""",2\r\n\r\n3,"4"\r\n'
        expected = [["a", "b"], ['x\r\n"y"', "2"], ["3", "4"]]
        for first in range(len(text) + 1):
            for second in range(first, len(text) + 1):
                chunks = [text[:first], text[first:second], text[second:]]
                self.assertEqual(list(iter_csv(chunks)), expected)

    def test_records_come_out_before_the_input_ends(self):
        def chunks():
            yield "a,b\n1,"
            raise RuntimeError("read too far")

        self.assertEqual(next(iter(iter_csv(chunks()))), ["a", "b"])

    def test_round_trip(self):
        rng = random.Random(5)
        for _ in range(500):
            columns = ["a", 'b,"', "c\n"][: rng.randint(1, 3)]
            rows = [
                {c: "".join(rng.choice('x ,"\n\r\ufeff') for _ in range(rng.randrange(4))) for c in columns}
                for _ in range(rng.randrange(4))
            ]
            text = to_csv(Dataset(columns, rows))
            self.assertEqual(parse_csv(text), [columns] + [[r[c] for c in columns] for r in rows])

    def test_plain_output_text(self):
        self.assertEqual(to_csv(Dataset(["a", "b"], [{"a": "1", "b": "x,y"}])), 'a,b\n1,"x,y"\n')


class ValidateTests(unittest.TestCase):
    def test_example(self):
        dataset, invalid = validate_rows(SAMPLE)
        self.assertEqual(dataset.columns, ["id", "business", "summary", "notes"])
        self.assertEqual([row["id"] for row in dataset.rows], ["1", "3"])
        self.assertEqual(dataset.rows[1]["summary"], "Coffee, tea and the scam-free pastry")
        self.assertEqual(invalid, [InvalidRow(2, ("business",), 0), InvalidRow(4, ("notes",), 0)])

    def test_blank_rule(self):
        text = 'a,b\n1, \n2,""\n3, x \n'
        dataset, invalid = validate_rows(text)
        self.assertEqual(dataset.rows, [{"a": "3", "b": " x "}])
        self.assertEqual([bad.row_number for bad in invalid], [1, 2])
        dataset, invalid = validate_rows(text, blank_is_empty=False)
        self.assertEqual([row["b"] for row in dataset.rows], [" ", " x "])
        self.assertEqual(invalid, [InvalidRow(2, ("b",), 0)])

    def test_wrong_field_count(self):
        _, invalid = validate_rows("a,b,c\n1\n1,2,3,4,5\n,2,3,\n")
        self.assertEqual(
            invalid,
            [InvalidRow(1, ("b", "c"), 0), InvalidRow(2, (), 2), InvalidRow(3, ("a",), 1)],
        )

    def test_blank_lines_get_no_number(self):
        dataset, invalid = validate_rows("a,b\n\n1,2\n\n3,\n")
        self.assertEqual(len(dataset.rows), 1)
        self.assertEqual(invalid, [InvalidRow(2, ("b",), 0)])

    def test_header_only(self):
        self.assertEqual(validate_rows("a,b\n"), (Dataset(["a", "b"], []), []))

    def test_bad_header(self):
        for bad in ("", "\n\n", "a,,b\n1,2,3", "a, \n1,2", "a,b,a\n1,2,3"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_rows(bad)


    def test_last_line_that_ends_with_a_comma(self):
        for text in ("a,b\n1,2\n3,", "a,b\n1,2\n3,\n", 'a,b\n1,2\n3,""'):
            with self.subTest(text=text):
                dataset, invalid = validate_rows(text)
                self.assertEqual(dataset.rows, [{"a": "1", "b": "2"}])
                self.assertEqual(invalid, [InvalidRow(2, ("b",), 0)])

    def test_exact_width_is_not_surplus(self):
        self.assertEqual(validate_rows("a\n1\n1,\n")[1], [InvalidRow(2, (), 1)])


class BannedTests(unittest.TestCase):
    def test_example(self):
        dataset, _ = validate_rows(SAMPLE)
        gone = remove_banned_words(dataset, ["summary"], ["scam"])
        self.assertEqual(
            [row["summary"] for row in gone.rows],
            ["The best shop in town", "Coffee, tea and the -free pastry"],
        )
        masked = remove_banned_words(dataset, ["summary"], ["scam"], mask="*")
        self.assertEqual(
            [row["summary"] for row in masked.rows],
            ["The best **** shop in town", "Coffee, tea and the ****-free pastry"],
        )

    def test_whole_words_only(self):
        for text in ("Scammers beware", "xscam", "scam_1", "scam2"):
            self.assertEqual(cleaned(text, ["scam"]), text)

    def test_case(self):
        self.assertEqual(cleaned("SCAM Scam scam ok", ["sCam"]), "ok")
        self.assertEqual(cleaned("SCAM scam ok", ["scam"], case_sensitive=True), "SCAM ok")
        self.assertEqual(cleaned("STRASSE x", ["straße"]), "x")

    def test_other_scripts(self):
        # Digits and letters of any script belong to a word, so 1 and \u0661 are two words.
        self.assertEqual(cleaned("1 \u0661 x\u0661", ["\u0661"]), "1 x\u0661")
        # The mask keeps the length of the original word, although its folded form is longer.
        self.assertEqual(cleaned("Stra\u00dfe", ["STRASSE"], mask="*"), "******")

    def test_neighbors_of_a_removed_word_do_not_join(self):
        self.assertEqual(cleaned("sc-scam-am sc scam am", ["scam"]), "sc--am sc am")

    def test_spacing(self):
        self.assertEqual(cleaned("  keep   this  ", ["scam"]), "  keep   this  ")
        self.assertEqual(cleaned(" a  scam \t b ", ["scam"]), "a b")
        self.assertEqual(cleaned(" a  scam  b ", ["scam"], mask="#"), " a  ####  b ")
        self.assertEqual(cleaned("no scam, ok", ["scam"]), "no , ok")
        self.assertEqual(cleaned("scam", ["scam"]), "")

    def test_only_named_columns_change_and_input_is_kept(self):
        dataset = Dataset(["a", "b"], [{"a": "bad x", "b": "bad y"}])
        before = copy.deepcopy(dataset)
        result = remove_banned_words(dataset, ["b"], ["bad", "bad"])
        self.assertEqual(result.rows, [{"a": "bad x", "b": "y"}])
        self.assertEqual(dataset, before)
        self.assertEqual(remove_banned_words(dataset, ["a", "b"], []), before)
        self.assertEqual(remove_banned_words(dataset, [], ["bad"]), before)

    def test_bad_arguments(self):
        dataset = one("x")
        for words in ([""], ["wire fraud"], ["don't"], [" the"], ["a\n"], "scam"):
            with self.subTest(words=words), self.assertRaises(ValueError):
                remove_banned_words(dataset, ["t"], words)
        for mask in ("", "**", "x", "_", "7", " "):
            with self.subTest(mask=mask), self.assertRaises(ValueError):
                remove_banned_words(dataset, ["t"], ["scam"], mask=mask)
        for columns in (["nope"], ["t", "t"], "t"):
            with self.subTest(columns=columns), self.assertRaises(ValueError):
                remove_banned_words(dataset, columns, ["scam"])
        with self.assertRaises(ValueError):
            remove_banned_words(Dataset(["t"], []), ["nope"], [])


class StopWordTests(unittest.TestCase):
    def test_example(self):
        dataset, _ = validate_rows(SAMPLE)
        self.assertEqual(count_stop_words(dataset, ["summary", "notes"], STOPS), 7)
        self.assertEqual(
            count_stop_words_by_word(dataset, ["summary", "notes"], STOPS),
            {"the": 3, "in": 1, "to": 1, "and": 1, "at": 1},
        )

    def test_repeats_case_and_duplicates_in_the_list(self):
        dataset = one("The the THE, other")
        self.assertEqual(count_stop_words(dataset, ["t"], ["the", "The"]), 3)
        self.assertEqual(count_stop_words(dataset, ["t"], ["the"], case_sensitive=True), 1)
        self.assertEqual(
            count_stop_words_by_word(dataset, ["t"], ["the", "The"], case_sensitive=True),
            {"the": 1, "The": 1},
        )

    def test_apostrophe_splits(self):
        self.assertEqual(count_stop_words(one("don't"), ["t"], ["t"]), 1)

    def test_words_do_not_join_across_columns(self):
        dataset = Dataset(["a", "b"], [{"a": "th", "b": "e the"}])
        self.assertEqual(count_stop_words(dataset, ["a", "b"], ["the"]), 1)

    def test_nothing_to_count(self):
        self.assertEqual(count_stop_words(one("a b"), ["t"], []), 0)
        self.assertEqual(count_stop_words(Dataset(["t"], []), ["t"], ["a"]), 0)
        self.assertEqual(count_stop_words_by_word(one("b"), ["t"], ["a"]), {})

    def test_bad_arguments(self):
        for columns, words in ((["x"], ["a"]), (["t", "t"], ["a"]), ("t", ["a"]),
                               (["t"], ["a b"]), (["t"], "the")):
            with self.subTest(columns=columns, words=words), self.assertRaises(ValueError):
                count_stop_words(one("a"), columns, words)


class PipelineTests(unittest.TestCase):
    def test_example(self):
        report = process_dataset(SAMPLE, ["summary"], ["scam"], ["summary", "notes"], STOPS, mask="*")
        self.assertEqual([bad.row_number for bad in report.invalid_rows], [2, 4])
        self.assertEqual(report.dataset.rows[0]["summary"], "The best **** shop in town")
        self.assertEqual(report.stop_word_total, 7)

    def test_word_on_both_lists_is_not_counted(self):
        report = process_dataset("a,b\nthe x,the y\n", ["a"], ["the"], ["a", "b"], ["the"])
        self.assertEqual(report.stop_word_total, 1)

    def test_invalid_rows_are_not_counted_and_emptied_rows_stay(self):
        report = process_dataset("a,b\nthe,\nbad,the\n", ["a"], ["bad"], ["a", "b"], ["the"])
        self.assertEqual(report.stop_word_total, 1)
        self.assertEqual(report.dataset.rows, [{"a": "", "b": "the"}])
        self.assertEqual(report.invalid_rows, [InvalidRow(1, ("b",), 0)])

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        vocabulary = ["a", "A", "ab", "AB", "é", "É", "ß", "ss", "b_1", "9", "٣"]
        for _ in range(1500):
            def text():
                return "".join(
                    rng.choice(vocabulary) if rng.random() < 0.5 else rng.choice(" ,-'\n\"")
                    for _ in range(rng.randrange(9))
                )
            rows = [{"p": text(), "q": text()} for _ in range(rng.randrange(4))]
            banned = rng.sample(vocabulary, rng.randrange(4))
            stops = rng.sample(vocabulary, rng.randrange(5))
            mask = rng.choice([None, "*"])
            report = process_dataset(
                to_csv(Dataset(["p", "q"], rows)), ["p"], banned, ["p", "q"], stops, mask=mask
            )
            kept = [r for r in rows if r["p"].strip() and r["q"].strip()]
            expected = [{"p": brute_clean(r["p"], banned, mask), "q": r["q"]} for r in kept]
            self.assertEqual(report.dataset.rows, expected)
            self.assertEqual(len(report.invalid_rows), len(rows) - len(kept))
            self.assertEqual(
                report.stop_word_total,
                brute_count([r[c] for r in expected for c in ("p", "q")], stops),
            )
            again = remove_banned_words(report.dataset, ["p"], banned, mask=mask)
            self.assertEqual(again, report.dataset)

    def test_large_input(self):
        banned = [f"w{i}" for i in range(10_000)]
        text = "a,b\n" + "w5 keep w9999 the,the end\n" * 20_000
        report = process_dataset(text, ["a"], banned, ["a", "b"], ["the"])
        self.assertEqual(report.dataset.rows[-1], {"a": "keep the", "b": "the end"})
        self.assertEqual(report.stop_word_total, 40_000)


if __name__ == "__main__":
    unittest.main()
