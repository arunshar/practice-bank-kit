"""Tests for j013. Run: practicebank test j013 --target solution"""
import random
import unittest

from solution import (
    contains_blocked_term,
    name_matches,
    validate_businesses,
    validate_phone_screen,
    validate_stream,
)

HEADER = "col1,col2,col3,col4,col5,col6\n"
PETS = "BIZ001,Pawsome Pets Inc.,pawsomepets.com,Pawsome,PAWSOME PETS INC,Premium pet supplies\n"


def one(row, part=5):
    """Run the validator on one raw CSV row."""
    return validate_businesses(HEADER + row, part)


def with_col5(text, part=2):
    """Run the validator on a row that is good except perhaps for col5."""
    return one(f"B1,Acme,a.com,Acme,{text},Things", part)


# ---- an independent, slow reference: no csv module, no sets, no rule table ----

def slow_rows(data):
    rows, row, field, quoted, i = [], [], "", False, 0
    while i < len(data):
        ch = data[i]
        if quoted:
            if ch == '"' and data[i + 1:i + 2] == '"':
                field += '"'
                i += 1
            elif ch == '"':
                quoted = False
            else:
                field += ch
        elif ch == '"' and field == "":
            quoted = True
        elif ch == ",":
            row.append(field)
            field = ""
        elif ch == "\n":
            rows.append(row + [field])
            row, field = [], ""
        else:
            field += ch
        i += 1
    rows.append(row + [field])
    return [r for r in rows if len(r) > 1 or r[0].strip()][1:]


def slow_words(text):
    out = []
    for word in text.lower().split():
        if word != "llc" and word != "inc" and word not in out:
            out.append(word)
    return out


def slow_match(name, others):
    wanted = slow_words(name)
    found = 0
    for word in wanted:
        for other in slow_words(others):
            if word == other:
                found += 1
                break
    return len(wanted) > 0 and found / len(wanted) >= 0.5


def slow_blocked(text):
    for term in ("online store", "ecommerce", "retail", "shop", "general merchandise"):
        for start in range(len(text)):
            if text[start:start + len(term)].lower() == term:
                return True
    return False


def slow_validate(data, part):
    lines = []
    for row in slow_rows(data):
        row = [f.strip() for f in row]
        name = row[1] if len(row) > 1 else ""
        errors = []
        if len(row) != 6 or "" in row:
            errors.append("ERROR_MISSING_FIELDS")
        else:
            if part >= 2 and len(row[4]) not in range(5, 32):
                errors.append("ERROR_INVALID_LENGTH")
            if part >= 3 and slow_blocked(row[4]):
                errors.append("ERROR_GENERIC_NAME")
            if part >= 4 and not slow_match(name, row[3] + " " + row[4]):
                errors.append("ERROR_NAME_MISMATCH")
        label = "VERIFIED" if not errors else errors[0] if part == 5 else "NOT VERIFIED"
        lines.append(label + ": " + name)
    return "\n".join(lines)


def slow_phone(data):
    lines = []
    for row in slow_rows(data):
        if len(row) < 2 or not row[1].strip():
            continue
        good = len(row) == 6 and all(f.strip() for f in row)
        good = good and 5 <= len(row[4]) <= 32 and not slow_blocked(row[4])
        good = good and slow_match(row[1], row[3])
        lines.append(("VERIFIED: " if good else "NOT VERIFIED: ") + row[1].strip())
    return "\n".join(lines)


class SourceExamples(unittest.TestCase):
    def test_example_1_missing_information(self):
        data = (HEADER + PETS
                + "BIZ002,Bean Bliss Coffee,beanbliss.com,,,Artisan coffee roasters\n"
                + "BIZ003,,,,,\n"
                + "BIZ004,Tech Solutions,techsol.io,Tech,TECH SOLUTIONS,Software consulting")
        self.assertEqual(validate_businesses(data, 1),
                         "VERIFIED: Pawsome Pets Inc.\nNOT VERIFIED: Bean Bliss Coffee\n"
                         "NOT VERIFIED: \nVERIFIED: Tech Solutions")

    def test_example_2_length(self):
        data = (HEADER + PETS
                + "BIZ002,Bean Bliss Coffee,beanbliss.com,Bean,Bean,Artisan coffee roasters\n"
                + "BIZ003,Oakridge Furniture,oakridge.com,Oak,"
                  "OAKRIDGE CUSTOM WOODWORKING AND FURNITURE EMPORIUM,Custom furniture\n"
                + "BIZ004,Tech Solutions,techsol.io,Tech,ITCS,Software consulting")
        self.assertEqual(validate_businesses(data, 2),
                         "VERIFIED: Pawsome Pets Inc.\nNOT VERIFIED: Bean Bliss Coffee\n"
                         "NOT VERIFIED: Oakridge Furniture\nNOT VERIFIED: Tech Solutions")

    def test_example_3_blocked_words(self):
        data = (HEADER + PETS
                + "BIZ002,Global Goods Market,globalgoods.com,Global,ONLINE STORE,Various products\n"
                + "BIZ003,Northwest Tech,nwtech.com,NW Tech,NORTHWEST INNOVATION TECH,Technology solutions\n"
                + "BIZ004,Sweet Dreams,sweetdreams.com,Sweet,SWEET DREAMS CREAMERY,Ice cream shop")
        self.assertEqual(validate_businesses(data, 3),
                         "VERIFIED: Pawsome Pets Inc.\nNOT VERIFIED: Global Goods Market\n"
                         "VERIFIED: Northwest Tech\nVERIFIED: Sweet Dreams")

    def test_example_4_name_match(self):
        data = (HEADER
                + "BIZ001,land water,landwater.com,land,land water LLC,Environmental services\n"
                + "BIZ002,Acme Global Trading,acme.com,Acme,XYZ ENTERPRISES,Import export services\n"
                + "BIZ003,Maple Ridge Bakery,maplebakery.com,Maple,MAPLE RIDGE BAKERY LLC,Artisan baked goods\n"
                + "BIZ004,Innovation Labs Inc,innovlabs.com,Labs,INNOVATION RESEARCH,R&D services")
        self.assertEqual(validate_businesses(data, 4),
                         "VERIFIED: land water\nNOT VERIFIED: Acme Global Trading\n"
                         "VERIFIED: Maple Ridge Bakery\nVERIFIED: Innovation Labs Inc")

    def test_example_5_error_codes(self):
        data = (HEADER + PETS
                + "BIZ002,Bean Bliss Coffee,beanbliss.com,,,Artisan coffee roasters\n"
                + "BIZ003,Short Name,short.com,Short,SHRT,Products\n"
                + "BIZ004,Generic Store,generic.com,Store,RETAIL,Various items\n"
                + "BIZ005,Mismatched Corp,mismatch.com,Wrong,DIFFERENT BUSINESS,Services")
        self.assertEqual(validate_businesses(data),
                         "VERIFIED: Pawsome Pets Inc.\nERROR_MISSING_FIELDS: Bean Bliss Coffee\n"
                         "ERROR_INVALID_LENGTH: Short Name\nERROR_GENERIC_NAME: Generic Store\n"
                         "ERROR_NAME_MISMATCH: Mismatched Corp")


class OwnExamplesAndOrder(unittest.TestCase):
    def test_example_6_comma_inside_quotes(self):
        self.assertEqual(one('B1,"Smith, Jones, and Co",sj.com,Smith,"SMITH, JONES, LEGAL",Law'),
                         "VERIFIED: Smith, Jones, and Co")

    def test_example_7_first_failure_wins(self):
        row = "B1,Acme,a.com,Other,THE BIGGEST RETAIL SHOP IN THE WHOLE TOWN,Things"
        self.assertEqual(one(row), "ERROR_INVALID_LENGTH: Acme")

    def test_missing_field_beats_every_other_failure(self):
        self.assertEqual(one("B1,Acme,,Other,SHOP,Things"), "ERROR_MISSING_FIELDS: Acme")

    def test_blocked_word_beats_mismatch(self):
        self.assertEqual(one("B1,Acme,a.com,Other,SHOP FRONT,Things"), "ERROR_GENERIC_NAME: Acme")

    def test_each_part_adds_only_its_own_rule(self):
        self.assertEqual(one("B1,Acme,a.com,x,SHRT,y", 1), "VERIFIED: Acme")
        self.assertEqual(one("B1,Acme,a.com,x,RETAIL,y", 2), "VERIFIED: Acme")
        self.assertEqual(one("B1,Acme,a.com,x,OTHER,y", 3), "VERIFIED: Acme")
        self.assertEqual(one("B1,Acme,a.com,x,OTHER,y", 4), "NOT VERIFIED: Acme")

    def test_bad_part_is_rejected(self):
        for part in (0, -1, 6, 2.0, "3", None, True):
            with self.subTest(part=part):
                with self.assertRaises(ValueError):
                    validate_businesses(HEADER + PETS, part)
                with self.assertRaises(ValueError):
                    validate_stream([HEADER, PETS], part)  # fails at the call


class RowsAndFields(unittest.TestCase):
    def test_no_business_rows(self):
        for data in ("", "\n \n", HEADER, HEADER.strip()):
            with self.subTest(data=data):
                self.assertEqual(validate_businesses(data), "")

    def test_blank_lines_are_skipped_anywhere(self):
        data = "\n  \n" + HEADER + "\n" + PETS + "   \n\n" + PETS + "\n\n"
        self.assertEqual(validate_businesses(data),
                         "VERIFIED: Pawsome Pets Inc.\nVERIFIED: Pawsome Pets Inc.")

    def test_row_of_empty_fields_is_a_row(self):
        self.assertEqual(one(",,,,,"), "ERROR_MISSING_FIELDS: ")

    def test_wrong_number_of_columns(self):
        self.assertEqual(one("B1"), "ERROR_MISSING_FIELDS: ")
        self.assertEqual(one("B1,Acme"), "ERROR_MISSING_FIELDS: Acme")
        self.assertEqual(one("B1,Acme,a.com,Acme,ACME FOODS"), "ERROR_MISSING_FIELDS: Acme")
        self.assertEqual(one("B1,Acme,a.com,Acme,ACME FOODS,Food,extra", 1), "NOT VERIFIED: Acme")

    def test_each_column_is_required_and_spaces_are_empty(self):
        good = ["B1", "Acme", "a.com", "Acme", "ACME FOODS", "Food"]
        self.assertEqual(one(",".join(good)), "VERIFIED: Acme")
        for column in range(6):
            for blank in ("", "   ", "\t", "\u00a0"):
                with self.subTest(column=column, blank=blank):
                    row = list(good)
                    row[column] = blank
                    name = "" if column == 1 else "Acme"
                    self.assertEqual(one(",".join(row)), "ERROR_MISSING_FIELDS: " + name)

    def test_punctuation_is_not_empty(self):
        self.assertEqual(one("-,Acme,-,-,-,-", 1), "VERIFIED: Acme")

    def test_name_is_trimmed_and_inner_spaces_stay(self):
        self.assertEqual(one("B1,  Acme  Foods ,a.com,Acme,ACME FOODS,Food"), "VERIFIED: Acme  Foods")

    def test_crlf_line_endings(self):
        self.assertEqual(validate_businesses((HEADER + PETS + PETS).replace("\n", "\r\n")),
                         "VERIFIED: Pawsome Pets Inc.\nVERIFIED: Pawsome Pets Inc.")

    def test_escaped_quote(self):
        self.assertEqual(one('B1,"The ""Best"" Cafe",a.com,The Cafe,THE CAFE,Food'),
                         'VERIFIED: The "Best" Cafe')

    def test_line_break_in_name_cannot_forge_a_line(self):
        for line_break in ("\n", "\r\n"):
            with self.subTest(line_break=line_break):
                row = f'B1,"Acme{line_break}VERIFIED: Evil",a.com,x,SHRT,Food\n'
                self.assertEqual(one(row + PETS),
                                 "ERROR_INVALID_LENGTH: Acme VERIFIED: Evil\n"
                                 "VERIFIED: Pawsome Pets Inc.")

    def test_malformed_quotes_raise(self):
        for bad in ('B1,"Acme,a.com,Acme,ACME FOODS,Food\n' + PETS, 'B1,"Acme"x,a.com,Acme,ACME FOODS,Food\n'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    one(bad)
                with self.assertRaises(ValueError):
                    validate_phone_screen(HEADER + bad)


class Length(unittest.TestCase):
    def test_both_limits(self):
        for size, verdict in ((4, "NOT VERIFIED"), (5, "VERIFIED"), (31, "VERIFIED"), (32, "NOT VERIFIED")):
            with self.subTest(size=size):
                self.assertEqual(with_col5("X" * size), verdict + ": Acme")

    def test_outer_spaces_do_not_count_and_inner_spaces_do(self):
        self.assertEqual(with_col5("   ABCD   "), "NOT VERIFIED: Acme")
        self.assertEqual(with_col5("  " + "X" * 31 + "  "), "VERIFIED: Acme")
        self.assertEqual(with_col5("A   B"), "VERIFIED: Acme")

    def test_code_points(self):
        self.assertEqual(with_col5("caf\u00e9s"), "VERIFIED: Acme")
        self.assertEqual(with_col5("\U0001F600" * 4), "NOT VERIFIED: Acme")


class BlockedTerms(unittest.TestCase):
    def test_every_term_in_any_case(self):
        for term in ("ONLINE STORE", "ECOMMERCE", "RETAIL", "SHOP", "GENERAL MERCHANDISE"):
            for text in (term, term.lower(), term.title(), "MY " + term + " CO"):
                with self.subTest(text=text):
                    self.assertTrue(contains_blocked_term(text))
                    self.assertTrue(contains_blocked_term(text, whole_word=True))

    def test_inside_a_longer_word(self):
        for text in ("WORKSHOP", "Shopping", "RETAILER", "shop2go"):
            with self.subTest(text=text):
                self.assertTrue(contains_blocked_term(text))
                self.assertFalse(contains_blocked_term(text, whole_word=True))

    def test_edges_of_a_whole_word(self):
        for text in ("pet-shop", "pet_shop_1", "(shop)", "WORKSHOP SHOP"):
            with self.subTest(text=text):
                self.assertTrue(contains_blocked_term(text, whole_word=True))

    def test_clean_text(self):
        for text in ("", "ONLINE", "STORE", "GENERAL GOODS", "ONLINE  STORE", "S HOP"):
            with self.subTest(text=text):
                self.assertFalse(contains_blocked_term(text))
                self.assertFalse(contains_blocked_term(text, whole_word=True))

    def test_other_columns_are_not_checked(self):
        self.assertEqual(one("SHOP,Shop Acme,shop.com,Shop,ACME FOODS,Retail"), "VERIFIED: Shop Acme")


class NameMatch(unittest.TestCase):
    def test_exactly_half_passes_and_less_fails(self):
        self.assertTrue(name_matches("red blue", "red", "x"))
        self.assertTrue(name_matches("a b c d", "a", "b"))
        self.assertFalse(name_matches("a b c", "a", "x"))
        self.assertFalse(name_matches("a b c d e", "a", "b"))

    def test_words_must_be_equal_and_case_is_ignored(self):
        self.assertTrue(name_matches("ACME", "", "acme"))
        self.assertFalse(name_matches("Oak", "Oakridge", "OAKS"))

    def test_repeated_words_count_once(self):
        self.assertTrue(name_matches("New New York", "York", "x"))
        self.assertFalse(name_matches("a a b c", "a", "a"))

    def test_same_word_in_both_descriptions_counts_once(self):
        self.assertFalse(name_matches("a b c", "a", "a"))

    def test_suffixes(self):
        self.assertTrue(name_matches("Acme Foods LLC", "acme", "x"))
        self.assertTrue(name_matches("Acme Foods INC", "acme", "x"))
        self.assertFalse(name_matches("Acme Foods Inc.", "acme", "x"))
        self.assertFalse(name_matches("Acme Incline LLCs", "acme", "x"))

    def test_only_suffixes_left(self):
        for name in ("Inc", "LLC", "llc INC", ""):
            with self.subTest(name=name):
                self.assertFalse(name_matches(name, "Inc LLC", "Inc LLC"))
        self.assertEqual(one("B1,Inc,a.com,Inc,INC LLC,Food"), "ERROR_NAME_MISMATCH: Inc")

    def test_ignore_punctuation(self):
        self.assertFalse(name_matches("Jerry's", "x", "BEN JERRYS"))
        self.assertTrue(name_matches("Ben & Jerry's", "x", "BEN JERRYS", ignore_punctuation=True))
        self.assertTrue(name_matches("Jerry's", "x", "BEN JERRYS", ignore_punctuation=True))
        self.assertTrue(name_matches("Ben & Jerry's", "x", "BEN SCOOPS", ignore_punctuation=True))
        self.assertFalse(name_matches("Ben & Jerry's", "x", "BEN SCOOPS"))
        self.assertTrue(name_matches("Acme Foods Inc.", "acme", "x", ignore_punctuation=True))
        self.assertTrue(name_matches("Acme Foods L.L.C.", "acme", "x", ignore_punctuation=True))
        self.assertFalse(name_matches("& -", "& -", "& -", ignore_punctuation=True))

    def test_accents_written_in_two_ways(self):
        self.assertFalse(name_matches("Caf\u00e9", "Cafe\u0301", "x"))
        self.assertTrue(name_matches("Caf\u00e9", "Cafe\u0301", "x", ignore_punctuation=True))
        self.assertFalse(name_matches("Caf\u00e9", "Cafe", "x", ignore_punctuation=True))


class PhoneScreen(unittest.TestCase):
    def phone(self, row, **options):
        return validate_phone_screen(HEADER + row, **options)

    def test_nameless_rows_are_skipped(self):
        good = "B0,Tech Solutions,techsol.io,Tech,TECH SOLUTIONS,Software consulting\n"
        data = HEADER + "B1,,,,,\nB2\nB3,  ,a,b,c,d\n" + good + "B4,Acme,,Acme,ACME FOODS,Food\nB5,Bolt"
        self.assertEqual(validate_phone_screen(data),
                         "VERIFIED: Tech Solutions\nNOT VERIFIED: Acme\nNOT VERIFIED: Bolt")

    def test_length_counts_outer_spaces_up_to_32(self):
        for text, verdict in (("X" * 4, "NOT VERIFIED"), ("X" * 5, "VERIFIED"), (" XXX ", "VERIFIED"),
                              ("X" * 32, "VERIFIED"), ("X" * 33, "NOT VERIFIED"),
                              ("X" * 32 + " ", "NOT VERIFIED"), ("      ", "NOT VERIFIED")):
            with self.subTest(text=text):
                self.assertEqual(self.phone(f"B1,Acme,a.com,Acme,{text},Food"), verdict + ": Acme")

    def test_only_the_short_description_can_match(self):
        self.assertEqual(self.phone("B1,Acme,a.com,Other,ACME FOODS,Food"), "NOT VERIFIED: Acme")
        self.assertEqual(self.phone(PETS), "NOT VERIFIED: Pawsome Pets Inc.")  # 1 word of 3
        self.assertEqual(self.phone("B1,Acme Foods LLC,a.com,Acme,OTHER,Food"), "VERIFIED: Acme Foods LLC")

    def test_whole_word_option(self):
        row = "B1,Acme,a.com,Acme,ACME WORKSHOP,Food"
        self.assertEqual(self.phone(row), "NOT VERIFIED: Acme")
        self.assertEqual(self.phone(row, whole_word=True), "VERIFIED: Acme")
        self.assertEqual(self.phone("B1,Acme,a.com,Acme,ACME SHOP,Food", whole_word=True), "NOT VERIFIED: Acme")


class Stream(unittest.TestCase):
    def test_results_arrive_before_the_input_ends(self):
        def endless():
            yield HEADER
            while True:
                yield PETS

        output = validate_stream(endless())
        self.assertEqual([next(output) for _ in range(3)], ["VERIFIED: Pawsome Pets Inc."] * 3)

    def test_quoted_field_may_cross_lines(self):
        lines = [HEADER, 'B1,"Acme\n', 'Foods",a.com,Acme,ACME FOODS,Food\n']
        self.assertEqual(list(validate_stream(lines)), ["VERIFIED: Acme Foods"])


class Randomized(unittest.TestCase):
    def test_against_the_slow_reference(self):
        rng = random.Random(13)
        words = ["acme", "ACME", "Foods", "foods", "Inc", "LLC", "inc.", "Shop", "work", "workshop",
                 "online", "store", "Retail", "a", "bb", "ridge", "&", "x,y", 'q"t', " ", ""]
        seen = set()
        for _ in range(1500):
            lines = [HEADER.strip()]
            for _ in range(rng.randint(0, 6)):
                if rng.random() < 0.05:
                    lines.append(rng.choice(["", "  "]))
                    continue
                count = 6 if rng.random() < 0.93 else rng.randint(1, 8)
                row = []
                for column in range(count):
                    size = rng.randint(1, 3) if column != 4 else rng.randint(1, 7)
                    text = " ".join(rng.choice(words) for _ in range(size))
                    if not text.strip() and rng.random() < 0.8:
                        text = "acme"
                    if "," in text or '"' in text:
                        text = '"' + text.replace('"', '""') + '"'
                    row.append(text)
                lines.append(",".join(row))
            data = "\n".join(lines)
            for part in range(1, 6):
                expected = slow_validate(data, part)
                self.assertEqual(validate_businesses(data, part), expected, (part, data))
            seen.update(line.split(":")[0] for line in expected.split("\n") if line)
            self.assertEqual(validate_phone_screen(data), slow_phone(data), data)
        self.assertEqual(len(seen), 5)  # the generator reaches every Part 5 label


class Adversarial(unittest.TestCase):
    def test_empty_quoted_line_is_blank_but_commas_are_a_row(self):
        self.assertEqual(one('""\n' + PETS), "VERIFIED: Pawsome Pets Inc.")
        self.assertEqual(one(",\n" + PETS), "ERROR_MISSING_FIELDS: \nVERIFIED: Pawsome Pets Inc.")

    def test_duplicate_businesses_each_get_a_line(self):
        self.assertEqual(one(PETS * 3), "\n".join(["VERIFIED: Pawsome Pets Inc."] * 3))

    def test_match_edges_with_odd_counts(self):
        # Two of three passes, two of five fails, and three of five passes.
        self.assertTrue(name_matches("a b c", "a", "b"))
        self.assertFalse(name_matches("a b c d e", "a", "b"))
        self.assertTrue(name_matches("a b c d e", "a b", "c"))

    def test_blocked_term_needs_its_exact_space(self):
        self.assertFalse(contains_blocked_term("ONLINE  STORE"))
        self.assertFalse(contains_blocked_term("ONLINESTORE"))
        self.assertTrue(contains_blocked_term("my online stores"))
        self.assertFalse(contains_blocked_term("my online stores", whole_word=True))

    def test_non_ascii_digits_are_plain_text(self):
        self.assertFalse(name_matches("Cafe 24", "\u0662\u0664", "x"))
        self.assertTrue(name_matches("Cafe 24", "24", "x"))


if __name__ == "__main__":
    unittest.main()
