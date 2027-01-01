import random
import unittest

from solution import (
    SpellingCounter,
    count_exact_case_spellings,
    count_symbol_spellings,
    list_symbol_spellings,
)

# The 118 element symbols, one period per line.
TABLE = """
H He
Li Be B C N O F Ne
Na Mg Al Si P S Cl Ar
K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr
Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe
Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn
Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og
""".split()

# The source lists these four spellings of Physics.
PHYSICS = [
    "P H Y Si C S",
    "P H Y Si Cs",
    "P H Y S I C S",
    "P H Y S I Cs",
]

# (word, answer) with the full table
WORDS = [
    ("Physics", 4),
    ("Bacon", 3),
    ("Genius", 2),
    ("Ice", 1),
    ("Jazz", 0),
    ("Pi", 1),
    ("He", 1),
    ("h", 1),
    ("e", 0),
    ("He" * 2, 1),
    ("Cs", 2),
    ("csc", 3),
    ("Physicsq", 0),
    ("qPhysics", 0),
    ("", 1),
]


def brute(symbols, word):
    """Try every set of cut positions, ignoring case."""
    known = {symbol.lower() for symbol in symbols}
    if not word:
        return [[]]
    found = []
    for mask in range(1 << (len(word) - 1)):
        pieces = [word[0].lower()]
        for i, letter in enumerate(word.lower()[1:]):
            if mask >> i & 1:
                pieces.append(letter)
            else:
                pieces[-1] += letter
        if all(piece in known for piece in pieces):
            found.append([piece[0].upper() + piece[1:] for piece in pieces])
    return sorted(found, key=lambda pieces: [len(piece) for piece in pieces])


def count_by_letters(symbols, word):
    counter, answer = SpellingCounter(symbols), 1
    for letter in word:
        answer = counter.add(letter)
    return answer


COUNTERS = (count_symbol_spellings, count_by_letters)


class BaseTests(unittest.TestCase):
    def test_table(self):
        self.assertEqual(len(TABLE), 118)
        self.assertEqual(len(set(TABLE)), 118)
        self.assertEqual({len(symbol) for symbol in TABLE}, {1, 2})

    def test_source_example(self):
        for counter in COUNTERS:
            self.assertEqual(counter(TABLE, "Physics"), 4)
        found = list_symbol_spellings(TABLE, "Physics")
        self.assertEqual(sorted(" ".join(pieces) for pieces in found), sorted(PHYSICS))

    def test_words(self):
        for word, answer in WORDS:
            with self.subTest(word=word):
                self.assertEqual(len(brute(TABLE, word)), answer)
                for counter in COUNTERS:
                    self.assertEqual(counter(TABLE, word), answer)

    def test_case_is_ignored(self):
        for word in ("physics", "PHYSICS", "pHySiCs"):
            for counter in COUNTERS:
                self.assertEqual(counter(TABLE, word), 4)
        self.assertEqual(count_symbol_spellings(["CO", "Co", "co"], "cO"), 1)

    def test_symbol_collections(self):
        self.assertEqual(count_symbol_spellings([], "He"), 0)
        self.assertEqual(count_symbol_spellings([], ""), 1)
        self.assertEqual(count_by_letters([], "He"), 0)
        self.assertEqual(count_symbol_spellings(["C", "C", "O"], "CO"), 1)
        self.assertEqual(count_symbol_spellings((s for s in ["C", "O"]), "CO"), 1)

    def test_one_and_two_letter_symbols_that_overlap(self):
        # The n can end In, start Ni, or stand alone.
        symbols = ["N", "I", "Ni", "In"]
        for counter in COUNTERS:
            self.assertEqual(counter(symbols, "ini"), 3)
            self.assertEqual(counter(["Ni", "In"], "ini"), 0)
            self.assertEqual(counter(["Ni", "In"], "inni"), 1)
        self.assertEqual(
            list_symbol_spellings(symbols, "ini"), [["I", "N", "I"], ["I", "Ni"], ["In", "I"]]
        )

    def test_count_after_each_letter(self):
        # The count can go from 0 back to 1, but never after a letter that fits nowhere.
        for word, answers in [("coo", [0, 1, 0]), ("coco", [0, 1, 0, 1]), ("coqco", [0, 1, 0, 0, 0])]:
            counter = SpellingCounter(["Co"])
            self.assertEqual([counter.add(letter) for letter in word], answers)
            self.assertEqual(
                [count_symbol_spellings(["Co"], word[:i + 1]) for i in range(len(word))], answers
            )

    def test_longer_symbols_are_allowed(self):
        symbols = ["U", "Uu", "Uue", "E"]
        for counter in COUNTERS:
            self.assertEqual(counter(symbols, "uue"), 3)
            self.assertEqual(counter(["Uue"], "uu"), 0)

    def test_bad_input(self):
        functions = (
            count_symbol_spellings,
            count_exact_case_spellings,
            list_symbol_spellings,
        )
        for function in functions:
            # The last two look like k and s after a change of case.
            for word in ("He2", "H e", "H-e", "\u212a", "\u017f", None, 5):
                with self.subTest(word=word), self.assertRaises(ValueError):
                    function(TABLE, word)
            for symbols in ("He", ["H", ""], ["H", "2"], ["\u212a"], [5], [["H"]]):
                with self.subTest(symbols=symbols), self.assertRaises(ValueError):
                    function(symbols, "He")
        for letter in ("", "He", "2", "\u212a", None):
            with self.subTest(letter=letter), self.assertRaises(ValueError):
                SpellingCounter(TABLE).add(letter)
        with self.assertRaises(ValueError):
            SpellingCounter("He")

    def test_random_against_every_cut(self):
        rng = random.Random(120)
        positive = 0
        for _ in range(1500):
            letters = rng.choice(["cs", "nio", "bcon"])
            symbols = [
                "".join(rng.choices(letters, k=rng.choice([1, 1, 2, 2, 3])))
                for _ in range(rng.randint(0, 12))
            ]
            word = "".join(rng.choices(letters, k=rng.randint(0, 8)))
            word = rng.choice([word, word.upper(), word.capitalize()])
            expected = brute(symbols, word)
            positive += len(expected) > 1
            with self.subTest(symbols=symbols, word=word):
                for counter in COUNTERS:
                    self.assertEqual(counter(symbols, word), len(expected))
                self.assertEqual(list_symbol_spellings(symbols, word), expected)
        self.assertGreater(positive, 200)


class SizeTests(unittest.TestCase):
    def test_largest_counts(self):
        # Every single letter and every pair of neighbors in cscs... is a symbol.
        previous, current = 1, 1
        counter = SpellingCounter(TABLE)
        for n in range(1, 2001):
            self.assertEqual(counter.add("cs"[(n - 1) % 2]), current)
            if n == 91:
                self.assertLess(current, 2**63)
            if n == 92:
                self.assertGreater(current, 2**63)
            previous, current = current, previous + current
        self.assertEqual(count_symbol_spellings(TABLE, "cs" * 1000), previous)

    def test_dead_end_after_many_choices(self):
        # Walking all the choices before the last letter would never finish.
        self.assertEqual(list_symbol_spellings(TABLE, "cs" * 200 + "q"), [])
        self.assertEqual(count_symbol_spellings(TABLE, "cs" * 200 + "q"), 0)

    def test_long_word_with_one_spelling(self):
        self.assertEqual(list_symbol_spellings(TABLE, "h" * 5000), [["H"] * 5000])


class ExactCaseTests(unittest.TestCase):
    def test_small_cases(self):
        for word, answer in [
            ("Physics", 0),
            ("PHYSICS", 1),
            ("PHYSiCs", 1),
            ("CO", 1),
            ("Co", 1),
            ("co", 0),
            ("", 1),
        ]:
            with self.subTest(word=word):
                self.assertEqual(count_exact_case_spellings(TABLE, word), answer)
        self.assertEqual(count_exact_case_spellings(["a", "aa"], "aaa"), 3)
        self.assertEqual(count_exact_case_spellings(["A", "aa"], "aaa"), 0)

    def test_real_symbols_give_at_most_one(self):
        rng = random.Random(12)
        for _ in range(300):
            pieces = rng.choices(TABLE, k=rng.randint(0, 8))
            self.assertEqual(count_exact_case_spellings(TABLE, "".join(pieces)), 1)


class ListTests(unittest.TestCase):
    def test_order_and_capitals(self):
        self.assertEqual(
            list_symbol_spellings(TABLE, "BACON"),
            [["B", "Ac", "O", "N"], ["Ba", "C", "O", "N"], ["Ba", "Co", "N"]],
        )
        self.assertEqual(list_symbol_spellings(TABLE, "Jazz"), [])
        self.assertEqual(list_symbol_spellings(TABLE, ""), [[]])
        self.assertEqual(list_symbol_spellings([], "He"), [])


if __name__ == "__main__":
    unittest.main()
