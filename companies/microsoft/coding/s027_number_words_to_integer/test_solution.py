import random
import unittest

from solution import (
    split_number_text,
    text_to_int,
    words_to_int,
    words_to_int_with_rules,
)

ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
ENGLISH = {word: i for i, word in enumerate(ONES)}
ENGLISH.update({word: 20 + 10 * i for i, word in enumerate(TENS)})
ENGLISH.update(
    hundred=100, thousand=10**3, million=10**6, billion=10**9, trillion=10**12
)
EN_SMALL = {"hundred"}
EN_GROUPS = {"thousand", "million", "billion", "trillion"}

CHINESE = {c: i for i, c in enumerate("零一二三四五六七八九十")}
CHINESE.update({"两": 2, "百": 100, "千": 1000, "万": 10**4, "亿": 10**8})
ZH_SMALL = {"十", "百", "千"}
ZH_GROUPS = {"万", "亿"}

JAPANESE = {c: i for i, c in enumerate("〇一二三四五六七八九十")}
JAPANESE.update({"百": 100, "千": 1000, "万": 10**4, "億": 10**8, "兆": 10**12})

FR_ONES = (
    "zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize "
    "quatorze quinze seize"
).split()
FRENCH = {word: i for i, word in enumerate(FR_ONES)}
FRENCH.update(vingt=20, trente=30, quarante=40, cinquante=50, soixante=60)
FRENCH.update(cent=100, mille=1000, million=10**6, millions=10**6, milliard=10**9)
FRENCH.update(vingts=20, cents=100, milliards=10**9)

INDIAN = dict(ENGLISH, lakh=10**5, crore=10**7)
SPANISH = {"dos": 2, "tres": 3, "doscientos": 200, "mil": 1000, "millones": 10**6}


def english(n):
    if n < 20:
        return [ONES[n]]
    if n < 100:
        return [TENS[n // 10 - 2]] + ([ONES[n % 10]] if n % 10 else [])
    for unit, name in (
        (10**12, "trillion"), (10**9, "billion"), (10**6, "million"),
        (1000, "thousand"), (100, "hundred"),
    ):
        if n >= unit:
            tail = english(n % unit) if n % unit else []
            return english(n // unit) + [name] + tail


def chinese(n):
    if n < 10:
        return "零一二三四五六七八九"[n]
    for unit, name in ((10**8, "亿"), (10**4, "万"), (1000, "千"), (100, "百"), (10, "十")):
        if n >= unit:
            rest = n % unit
            gap = "零" if 0 < rest < unit // 10 else ""
            return chinese(n // unit) + name + gap + (chinese(rest) if rest else "")


def japanese(n):
    if n < 10:
        return "〇一二三四五六七八九"[n]
    for unit, name in ((10**12, "兆"), (10**8, "億"), (10**4, "万")):
        if n >= unit:
            return japanese(n // unit) + name + (japanese(n % unit) if n % unit else "")
    for unit, name in ((1000, "千"), (100, "百"), (10, "十")):
        if n >= unit:
            head = "" if n // unit == 1 else japanese(n // unit)
            return head + name + (japanese(n % unit) if n % unit else "")


def french(n):
    """Standard French of France, without the word "et"."""
    if n < 17:
        return [FR_ONES[n]]
    if n < 20:
        return ["dix", FR_ONES[n - 10]]
    if n < 70:
        ten = ["vingt", "trente", "quarante", "cinquante", "soixante"][n // 10 - 2]
        return [ten] + ([FR_ONES[n % 10]] if n % 10 else [])
    if n < 80:
        return ["soixante"] + french(n - 60)
    if n < 100:
        return ["quatre", "vingt"] + (french(n - 80) if n > 80 else [])
    for unit, name in ((10**9, "milliard"), (10**6, "million"), (1000, "mille"), (100, "cent")):
        if n >= unit:
            head = [] if n // unit == 1 and unit <= 1000 else french(n // unit)
            return head + [name] + (french(n % unit) if n % unit else [])


def reference(numbers):
    """Brute force: split at the largest word. Return None for a bad input."""

    def parts(seq):
        if not seq:
            return []
        top = max(seq)
        if seq.count(top) > 1:
            raise ValueError
        at = seq.index(top)
        left, right = parts(seq[:at]), parts(seq[at + 1:])
        if right and right[0] >= top:
            raise ValueError
        return [(sum(left) if left else 1) * top] + right

    if numbers == [0]:
        return 0
    if not numbers or numbers[0] == 0 or numbers[-1] == 0:
        return None
    for before, middle, after in zip(numbers, numbers[1:], numbers[2:]):
        # A zero must sit between two words that go from large to small.
        if middle == 0 and not before > after > 0:
            return None
    try:
        return sum(parts([v for v in numbers if v]))
    except ValueError:
        return None


class ExampleTests(unittest.TestCase):
    def test_source_word_values(self):
        for word, value in (("one", 1), ("two", 2), ("eleven", 11)):
            self.assertEqual(words_to_int([word], ENGLISH), value)
        self.assertEqual(words_to_int(["万"], CHINESE), 10**4)
        self.assertEqual(words_to_int(["亿"], CHINESE), 10**8)

    def test_question_examples(self):
        cases = (
            ("one hundred twenty three", ENGLISH, 123),
            ("two million three hundred thousand forty five", ENGLISH, 2300045),
            ("三 百 二 十 一", CHINESE, 321),
            ("一 亿 二 千 三 百 万 零 五", CHINESE, 123000005),
            ("一 万 亿", CHINESE, 10**12),
            ("三 億 五 千 万", JAPANESE, 350000000),
            ("quatre vingt dix neuf", FRENCH, 99),
            ("one trillion two thousand million", ENGLISH, 1002000000000),
            ("zero", ENGLISH, 0),
        )
        for text, values, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(words_to_int(text.split(), values), expected)

    def test_text_examples(self):
        self.assertEqual(
            text_to_int("One hundred and twenty-three", ENGLISH, {"and"}), 123
        )
        self.assertEqual(text_to_int("一亿二千三百万零五", CHINESE), 123000005)


class RulesTests(unittest.TestCase):
    def en(self, text):
        return words_to_int_with_rules(text.split(), ENGLISH, EN_SMALL, EN_GROUPS)

    def zh(self, text):
        return words_to_int_with_rules(list(text), CHINESE, ZH_SMALL, ZH_GROUPS)

    def test_basic(self):
        self.assertEqual(self.en("zero"), 0)
        self.assertEqual(self.en("two million three hundred thousand forty five"), 2300045)
        self.assertEqual(self.en("thousand"), 1000)
        self.assertEqual(self.zh("十五"), 15)
        self.assertEqual(self.zh("一亿二千三百万零五"), 123000005)

    def test_large_group_after_small_group(self):
        self.assertEqual(self.zh("一万亿"), 10**12)
        self.assertEqual(self.zh("一万二千亿三千万"), 1200030000000)

    def test_errors(self):
        for bad in ("", "one foo", "one thousand two thousand",
                    "one trillion two thousand million"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.en(bad)

    def test_round_trip(self):
        rng = random.Random(1)
        for _ in range(2000):
            n = rng.randrange(10 ** rng.randint(1, 15))
            self.assertEqual(self.en(" ".join(english(n))), n)
            self.assertEqual(self.zh(chinese(n)), n)


class MappingOnlyTests(unittest.TestCase):
    def test_every_small_number(self):
        for n in range(12000):
            self.assertEqual(words_to_int(english(n), ENGLISH), n)
            self.assertEqual(words_to_int(chinese(n), CHINESE), n)
            self.assertEqual(words_to_int(japanese(n), JAPANESE), n)
            self.assertEqual(words_to_int(french(n), FRENCH), n)

    def test_random_large_numbers(self):
        rng = random.Random(2)
        for _ in range(3000):
            n = rng.randrange(10 ** rng.randint(4, 15))
            self.assertEqual(words_to_int(english(n), ENGLISH), n)
            self.assertEqual(words_to_int(chinese(n), CHINESE), n)
            self.assertEqual(words_to_int(japanese(n), JAPANESE), n)
            n %= 10**12
            self.assertEqual(words_to_int(french(n), FRENCH), n)

    def test_implicit_one(self):
        self.assertEqual(words_to_int(["hundred"], ENGLISH), 100)
        self.assertEqual(words_to_int("十五", CHINESE), 15)
        self.assertEqual(words_to_int(["mille", "cent"], FRENCH), 1100)

    def test_other_grouping_systems(self):
        cases = (
            ("two crore thirty lakh five thousand", INDIAN, 23005000),
            ("five hundred lakh crore", INDIAN, 5 * 10**14),
            ("twelve hundred thousand", ENGLISH, 1200000),
            ("dos mil doscientos tres millones", SPANISH, 2203000000),
        )
        for text, values, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(words_to_int(text.split(), values), expected)

    def test_rejects_bad_sequences(self):
        bad = (
            "", "foo", "five five", "hundred hundred",
            "million million", "one thousand two thousand",
            "one thousand twenty hundred", "one hundred one hundred",
        )
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                words_to_int(text.split(), ENGLISH)

    def test_nested_groups_and_size_limits(self):
        self.assertEqual(words_to_int("三千万亿", CHINESE), 3 * 10**15)
        self.assertEqual(words_to_int("一亿零一万", CHINESE), 100010000)
        self.assertEqual(
            words_to_int("one thousand two hundred crore".split(), INDIAN), 12 * 10**9
        )
        # "ten eleven" builds 110, which does not fit after "hundred".
        with self.assertRaises(ValueError):
            words_to_int("one hundred ten eleven".split(), ENGLISH)

    def test_boundary_after_a_unit(self):
        values = {"nine": 9, "ten": 10, "eleven": 11, "hundred": 100}
        self.assertEqual(words_to_int(["hundred", "nine", "eleven"], values), 199)
        with self.assertRaises(ValueError):  # exactly 100 after "hundred"
            words_to_int(["hundred", "ten", "x"], {"ten": 2, "x": 50, "hundred": 100})

    def test_documented_limit_of_values_alone(self):
        # French "quatre vingt" is 80, so English "four twenty" gives 80 too.
        self.assertEqual(words_to_int(["quatre", "vingt"], FRENCH), 80)
        self.assertEqual(words_to_int(["four", "twenty"], ENGLISH), 80)
        self.assertEqual(words_to_int(["one", "two"], ENGLISH), 2)

    def test_whole_word_entry_for_inverted_numbers(self):
        german = {"zwei": 2, "vierundzwanzig": 24, "hundert": 100, "tausend": 1000}
        self.assertEqual(text_to_int("zweihundertvierundzwanzig", german), 224)
        self.assertEqual(text_to_int("vierundzwanzigtausend", german), 24000)

    def test_zero_rules(self):
        self.assertEqual(words_to_int("一万零一十", CHINESE), 10010)
        self.assertEqual(words_to_int("一万零十", CHINESE), 10010)
        self.assertEqual(words_to_int("一百零五万", CHINESE), 1050000)
        for bad in ("零零", "零五", "五零", "一百零零五", "二零千", "一零五"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                words_to_int(bad, CHINESE)

    def test_bad_mapping_values(self):
        for value in (-1, True, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                words_to_int(["w"], {"w": value})

    def test_random_sequences_against_brute_force(self):
        rng = random.Random(3)
        pool = [0, 1, 2, 5, 9, 10, 11, 20, 60, 100, 1000, 10**4, 10**6, 10**8]
        values = {str(v): v for v in pool}
        accepted = rejected = 0
        for _ in range(60000):
            numbers = [rng.choice(pool) for _ in range(rng.randint(1, 7))]
            expected = reference(numbers)
            words = [str(v) for v in numbers]
            if expected is None:
                rejected += 1
                with self.assertRaises(ValueError, msg=numbers):
                    words_to_int(words, values)
            else:
                accepted += 1
                self.assertEqual(words_to_int(words, values), expected, numbers)
        self.assertGreater(accepted, 5000)
        self.assertGreater(rejected, 5000)

    def test_long_input_and_big_result(self):
        values = {f"u{i}": 10**i for i in range(3000)}
        falling = [f"u{i}" for i in range(2999, -1, -1)]
        self.assertEqual(words_to_int(falling, values), (10**3000 - 1) // 9)
        rising = [f"u{i}" for i in range(0, 200)]
        self.assertEqual(words_to_int(rising, values), 10 ** sum(range(200)))


class TextTests(unittest.TestCase):
    def test_no_gaps(self):
        self.assertEqual(
            split_number_text("onehundredandsixtyseven", ENGLISH, {"and"}),
            ["one", "hundred", "sixty", "seven"],
        )

    def test_longest_word_first_but_only_if_the_rest_reads(self):
        values = {"a": 1, "ab": 2, "bc": 3, "c": 4}
        self.assertEqual(split_number_text("abc", values), ["ab", "c"])
        self.assertEqual(split_number_text("abbc", values), ["ab", "bc"])
        del values["c"]
        self.assertEqual(split_number_text("abc", values), ["a", "bc"])

    def test_case_accents_and_separators(self):
        self.assertEqual(text_to_int("  TWENTY\u2011Three ", ENGLISH), 23)
        self.assertEqual(text_to_int("one million, two", ENGLISH), 1000002)
        self.assertEqual(text_to_int("Ze\u0301ro", FRENCH), 0)  # split accent
        self.assertEqual(split_number_text("ONE", {"One": 1}), ["One"])
        self.assertEqual(text_to_int("quatre-vingt et un", FRENCH, {"et"}), 81)

    def test_hyphen_is_only_a_separator(self):
        self.assertEqual(text_to_int("-five", ENGLISH), 5)
        self.assertEqual(text_to_int("twenty--five-", ENGLISH), 25)

    def test_number_word_wins_over_filler(self):
        self.assertEqual(split_number_text("one", {"one": 1}, {"one"}), ["one"])

    def test_errors(self):
        for bad in ("", "   ", "and", "one x", "onex", "1", "\u0661"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                text_to_int(bad, ENGLISH, {"and"})
        with self.assertRaises(ValueError):
            split_number_text("a", {"a": 1, "A": 2})

    def test_random_text_round_trip(self):
        rng = random.Random(4)
        for _ in range(1500):
            n = rng.randrange(10 ** rng.randint(1, 12))
            glue = rng.choice([" ", "-", "", " and "])
            self.assertEqual(text_to_int(glue.join(english(n)), ENGLISH, {"and"}), n)
            self.assertEqual(text_to_int(chinese(n), CHINESE), n)

    def test_long_text(self):
        with self.assertRaises(ValueError):
            text_to_int("one" * 20000 + "x", ENGLISH)


if __name__ == "__main__":
    unittest.main()
