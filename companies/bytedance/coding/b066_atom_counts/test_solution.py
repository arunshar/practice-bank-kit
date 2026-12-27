"""Tests for b066. Run: practicebank test b066 --target solution"""

import itertools
import random
import re
import unittest

from solution import (
    count_atoms,
    count_atoms_hydrate,
    count_atoms_mixed_brackets,
    count_atoms_stack,
    count_of_atoms,
    format_counts,
    is_balanced,
)

BASE_METHODS = (count_atoms, count_atoms_stack)

COUNT = r"(?:[1-9][0-9]*)?"
UNIT = rf"(?:#|[A-Z][a-z]*{COUNT})"
INNER_GROUP = re.compile(rf"\({UNIT}+\){COUNT}")


def brute_is_valid(text: str) -> bool:
    """Replace innermost groups by '#' until none is left, then match."""
    if "#" in text:
        return False
    while True:
        shorter = INNER_GROUP.sub("#", text)
        if shorter == text:
            return re.fullmatch(f"{UNIT}+", text) is not None
        text = shorter


def brute_count(text: str) -> dict[str, int]:
    """Write every repeated group out in full, then add up plain elements."""
    pattern = re.compile(r"\(([^()]*)\)([0-9]*)")
    while "(" in text:
        # The separator keeps a count from joining the text of the next copy.
        text = pattern.sub(lambda m: (m[1] + ".") * int(m[2] or 1), text)
    totals: dict[str, int] = {}
    for name, digits in re.findall(r"([A-Z][a-z]*)([0-9]*)", text):
        totals[name] = totals.get(name, 0) + int(digits or 1)
    return totals


def random_formula(rng: random.Random, depth: int) -> str:
    """Build a valid formula with groups nested up to depth levels."""
    units = []
    for _ in range(rng.randint(1, 4)):
        if depth and rng.random() < 0.45:
            unit = "(" + random_formula(rng, depth - 1) + ")"
        else:
            unit = rng.choice(["H", "O", "C", "Co", "Ca", "Mg", "Uuo", "He"])
        units.append(unit + rng.choice(["", "", "1", "2", "3", "10", "12"]))
    return "".join(units)


class BaseProblem(unittest.TestCase):
    def check(self, formula: str, counts: dict[str, int], text: str) -> None:
        for method in BASE_METHODS:
            with self.subTest(formula=formula, method=method.__name__):
                self.assertEqual(method(formula), counts)
        self.assertEqual(count_of_atoms(formula), text)

    def test_source_example(self) -> None:
        self.check("H2(O(H)2)2", {"H": 6, "O": 2}, "H6O2")

    def test_own_examples(self) -> None:
        self.check("H2O", {"H": 2, "O": 1}, "H2O")
        self.check("Mg(OH)2", {"Mg": 1, "O": 2, "H": 2}, "H2MgO2")
        self.check("(C6H12O6)10", {"C": 60, "H": 120, "O": 60}, "C60H120O60")
        self.check("CoCO", {"Co": 1, "C": 1, "O": 1}, "CCoO")
        self.check("((H)2)3H", {"H": 7}, "H7")

    def test_smallest_and_touching_units(self) -> None:
        self.check("H", {"H": 1}, "H")
        self.check("(H)", {"H": 1}, "H")
        self.check("HH", {"H": 2}, "H2")
        self.check("(H)2(H)3", {"H": 5}, "H5")
        self.check("(H)(O)2", {"H": 1, "O": 2}, "HO2")

    def test_multiplier_ends_with_its_group(self) -> None:
        self.check("O(H)5O", {"O": 2, "H": 5}, "H5O2")
        self.check("(O(H)5O)2N", {"O": 4, "H": 10, "N": 1}, "H10NO4")

    def test_counts(self) -> None:
        self.check("H1", {"H": 1}, "H")
        self.check("H10", {"H": 10}, "H10")
        self.check("H1002(O)9", {"H": 1002, "O": 9}, "H1002O9")

    def test_first_and_last_letters_and_long_names(self) -> None:
        self.check("AzZaXyz2", {"Az": 1, "Za": 1, "Xyz": 2}, "AzXyz2Za")

    def test_sorted_order_of_shared_prefixes(self) -> None:
        self.assertEqual(count_of_atoms("ClCaCCo2"), "CCaClCo2")

    def test_format_counts(self) -> None:
        self.assertEqual(format_counts({"O": 1, "H": 2}), "H2O")
        self.assertEqual(format_counts({}), "")


class MalformedText(unittest.TestCase):
    def test_rejected(self) -> None:
        bad = [
            "", "()", "H()", "(())", "()2", "(", ")", "(H", "H)", "H2)", "((H)",
            "(H))", ")H(", "2", "2H", "(2H)", "(2)", "h", "hH", "(h)", "H2o",
            "(H)o", "H0", "H02", "(H)0", "(H)01", "H O", " H", "H ", "H-1",
            "H\n", "[H]2", "{H}", "H.O", "H\u00b2", "H\u0662", "H\uff12",
            "\u00c9", "H\u00e9", "\u0397",
        ]
        for formula in bad:
            for method in (*BASE_METHODS, count_of_atoms):
                with self.subTest(formula=formula, method=method.__name__):
                    with self.assertRaises(ValueError):
                        method(formula)

    def test_every_short_string(self) -> None:
        """Compare acceptance and counts on all strings up to 6 characters."""
        for length in range(7):
            for chars in itertools.product("Ha()20", repeat=length):
                text = "".join(chars)
                expected = brute_count(text) if brute_is_valid(text) else None
                for method in BASE_METHODS:
                    try:
                        actual = method(text)
                    except ValueError:
                        actual = None
                    if actual != expected:
                        self.fail(f"{method.__name__}({text!r}): {actual} != {expected}")


class LargeInputs(unittest.TestCase):
    def test_random_against_brute_force(self) -> None:
        rng = random.Random(66)
        for _ in range(1500):
            formula = random_formula(rng, 3)
            expected = brute_count(formula)
            for method in (*BASE_METHODS, count_atoms_mixed_brackets, count_atoms_hydrate):
                self.assertEqual(method(formula), expected, (method.__name__, formula))
            text = "".join(
                name + ("" if total == 1 else str(total))
                for name, total in sorted(expected.items())
            )
            self.assertEqual(count_of_atoms(formula), text, formula)

    def test_deep_nesting(self) -> None:
        depth = 49_999
        formula = "(" * depth + "H2" + ")" * depth
        for method in BASE_METHODS:
            self.assertEqual(method(formula), {"H": 2})

    def test_large_products(self) -> None:
        formula = "(" * 100 + "H" + ")9" * 100
        for method in BASE_METHODS:
            self.assertEqual(method(formula), {"H": 9**100})

    def test_deep_groups_side_by_side(self) -> None:
        # Many deep groups with several names each, so every merge has work to do.
        group = "(" * 60 + "HeOCaC" + ")" * 60
        expected = {"He": 40, "O": 40, "Ca": 40, "C": 40}
        for method in BASE_METHODS:
            self.assertEqual(method((group + "2") * 20), expected)

    def test_long_name_and_long_count(self) -> None:
        name = "H" + "e" * 50_000
        for method in BASE_METHODS:
            self.assertEqual(method(name + "9" * 4000), {name: 10**4000 - 1})

    def test_long_flat_formula(self) -> None:
        for method in BASE_METHODS:
            self.assertEqual(method("HO2" * 33_000), {"H": 33_000, "O": 66_000})


class Variants(unittest.TestCase):
    def test_mixed_brackets(self) -> None:
        self.assertEqual(
            count_atoms_mixed_brackets("K4[ON(SO3)2]2"),
            {"K": 4, "O": 14, "N": 2, "S": 4},
        )
        self.assertEqual(
            count_atoms_mixed_brackets("{[Co(NH3)4(OH)2]3Co}(SO4)3"),
            {"Co": 4, "N": 12, "H": 42, "O": 18, "S": 3},
        )

    def test_mixed_brackets_rejected(self) -> None:
        for formula in ["(H]", "[H)", "([H)]", "{H", "H}", "[]", "{()}", "[2H]", ""]:
            with self.subTest(formula=formula), self.assertRaises(ValueError):
                count_atoms_mixed_brackets(formula)

    def test_hydrate(self) -> None:
        self.assertEqual(
            count_atoms_hydrate("CuSO4\u00b75H2O"),
            {"Cu": 1, "S": 1, "O": 9, "H": 10},
        )
        self.assertEqual(count_atoms_hydrate("2H2O"), {"H": 4, "O": 2})
        self.assertEqual(count_atoms_hydrate("12(H)2\u00b7H"), {"H": 25})

    def test_hydrate_rejected(self) -> None:
        for formula in ["", "\u00b7", "H\u00b7", "\u00b7H", "H\u00b75", "0H", "02H", "H.O"]:
            with self.subTest(formula=formula), self.assertRaises(ValueError):
                count_atoms_hydrate(formula)

    def test_is_balanced(self) -> None:
        self.assertTrue(is_balanced("2H2 + O2 = 2H2O"))
        self.assertTrue(is_balanced("2H2+O2=2H2O"))
        self.assertTrue(is_balanced("CH4 + 2O2 = CO2 + 2H2O"))
        self.assertFalse(is_balanced("H2 + O2 = H2O"))
        self.assertFalse(is_balanced("H2 = H2 + O2"))
        self.assertFalse(is_balanced("H2 + O2 = H2"))

    def test_is_balanced_rejected(self) -> None:
        for equation in ["", "H2", "H=H=H", "=H", "H=", "H+=H", "Na+ = Na", "0H=0O", "2 H = 2H",
                         "H\t= H", "H\n=H", "H =\u00a0H"]:
            with self.subTest(equation=equation), self.assertRaises(ValueError):
                is_balanced(equation)


if __name__ == "__main__":
    unittest.main()
