import random
import unittest
from fractions import Fraction
from math import floor

from solution import (
    AdjustedSalaryTaxCalculator,
    BenefitsTable,
    BracketTax,
    CostBreakdown,
    CostCalculator,
    Employee,
    LocationTable,
    MissingEntryError,
    NestedBenefitsTable,
    PercentageTax,
    PercentLocationTable,
    payroll_total,
    payroll_total_by,
)

BENEFITS = {
    ("L4", "SDE"): 1_500_000,
    ("L5", "SDE"): 2_000_000,
    ("L5", "Manager"): 2_500_000,
}
LOCATIONS = {"Austin": 0, "Seattle": 1_200_000, "Remote": -900_000}
MULTIPLIERS = {"Austin": 10_000, "Seattle": 11_000, "Remote": 9_000}


def person(salary, level="L4", title="SDE", location="Austin", employee_id="e1"):
    return Employee(employee_id, salary, level, title, location)


def example_calculator(kind=CostCalculator):
    return kind(PercentageTax(1_000), BenefitsTable(BENEFITS), LocationTable(LOCATIONS))


def zero_benefits():
    return BenefitsTable({("L4", "SDE"): 0})


class LevelAllowance:
    """A cost part that the calculator was not written for."""

    def __init__(self, amounts):
        self.amounts = amounts

    def amount(self, employee):
        return self.amounts[employee.level]


def half_up(value):
    return floor(value + Fraction(1, 2))


def brute_find(rows, key):
    for row_key, value in rows:
        if row_key == key:
            return value
    raise AssertionError("the test built an employee with no table row")


def brute_tax(salary, brackets):
    """Exact fractions, band by band from the top down."""
    tax, top = Fraction(0), salary
    for start, rate in reversed(brackets):
        if top > start:
            tax += (top - start) * Fraction(rate, 10_000)
            top = start
    return half_up(tax)


class ExampleTests(unittest.TestCase):
    def test_table_examples(self):
        calculator = example_calculator()
        cases = [
            (person(10_000_000), (10_000_000, 1_000_000, 1_500_000, 0), 12_500_000),
            (
                person(15_000_000, "L5", "SDE", "Seattle"),
                (15_000_000, 1_500_000, 2_000_000, 1_200_000),
                19_700_000,
            ),
            (
                person(15_000_000, "L5", "Manager", "Remote"),
                (15_000_000, 1_500_000, 2_500_000, -900_000),
                18_100_000,
            ),
        ]
        for employee, parts, total in cases:
            with self.subTest(employee=employee):
                result = calculator.breakdown(employee)
                self.assertEqual(result, CostBreakdown(*parts))
                self.assertEqual(result.total_cents, total)
                self.assertEqual(calculator.total_cost(employee), total)

    def test_rounding_example(self):
        calculator = CostCalculator(
            PercentageTax(1_000), zero_benefits(), LocationTable({"Austin": 0})
        )
        result = calculator.breakdown(person(105))
        self.assertEqual(result, CostBreakdown(105, 11, 0, 0))
        self.assertEqual(result.total_cents, 116)

    def test_missing_entry_examples(self):
        for employee in (
            person(100, level="L6"),
            person(100, title="Manager"),
            person(100, location="Mars"),
        ):
            with self.subTest(employee=employee):
                with self.assertRaises(MissingEntryError):
                    example_calculator().total_cost(employee)

    def test_percent_location_example(self):
        calculator = CostCalculator(
            PercentageTax(1_000),
            BenefitsTable(BENEFITS),
            PercentLocationTable(MULTIPLIERS),
        )
        seattle = person(15_000_000, "L5", "SDE", "Seattle")
        remote = person(15_000_000, "L5", "Manager", "Remote")
        self.assertEqual(
            calculator.breakdown(seattle),
            CostBreakdown(15_000_000, 1_500_000, 2_000_000, 1_500_000),
        )
        self.assertEqual(calculator.total_cost(remote), 17_500_000)

    def test_adjusted_salary_tax_example(self):
        calculator = example_calculator(AdjustedSalaryTaxCalculator)
        seattle = person(15_000_000, "L5", "SDE", "Seattle")
        self.assertEqual(
            calculator.breakdown(seattle),
            CostBreakdown(15_000_000, 1_620_000, 2_000_000, 1_200_000),
        )
        self.assertEqual(calculator.total_cost(seattle), 19_820_000)


class LookupTests(unittest.TestCase):
    def test_pair_is_one_key(self):
        nested = {"L4": {"SDE": 1_500_000}, "L5": {"SDE": 2_000_000, "Manager": 2_500_000}}
        for table in (BenefitsTable(BENEFITS), NestedBenefitsTable(nested)):
            self.assertEqual(table.lookup("L5", "Manager"), 2_500_000)
            for level, title in [("L4", "Manager"), ("SDE", "L4"), ("l4", "SDE"), ("L9", "SDE")]:
                with self.subTest(table=type(table).__name__, level=level, title=title):
                    with self.assertRaises(MissingEntryError):
                        table.lookup(level, title)

    def test_missing_location(self):
        for table in (LocationTable({"Austin": 1}), PercentLocationTable(MULTIPLIERS)):
            with self.assertRaises(MissingEntryError):
                table.adjustment("austin", 100)

    def test_empty_tables_are_allowed(self):
        for table in (BenefitsTable({}), NestedBenefitsTable({})):
            with self.assertRaises(MissingEntryError):
                table.lookup("L4", "SDE")
        with self.assertRaises(MissingEntryError):
            LocationTable({}).adjustment("Austin", 1)

    def test_tables_copy_their_input(self):
        benefits, places = dict(BENEFITS), dict(LOCATIONS)
        nested, factors = {"L4": {"SDE": 3}}, {"Austin": 20_000}
        bands = [(0, 1_000)]
        table, locations = BenefitsTable(benefits), LocationTable(places)
        nested_table, percent = NestedBenefitsTable(nested), PercentLocationTable(factors)
        tax = BracketTax(bands)
        benefits[("L4", "SDE")] = 7
        places["Austin"] = 1
        nested["L4"]["SDE"] = 9
        factors["Austin"] = 1
        bands.append((10, 0))
        self.assertEqual(table.lookup("L4", "SDE"), 1_500_000)
        self.assertEqual(locations.adjustment("Austin", 100), 0)
        self.assertEqual(nested_table.lookup("L4", "SDE"), 3)
        self.assertEqual(percent.adjustment("Austin", 100), 100)
        self.assertEqual(tax.tax(100), 10)


class RoundingAndLimitTests(unittest.TestCase):
    def test_half_a_cent_rounds_up(self):
        # At 50%, 1 cent gives exactly 0.5 and 5 cents give exactly 2.5.
        self.assertEqual(PercentageTax(5_000).tax(1), 1)
        self.assertEqual(PercentageTax(5_000).tax(5), 3)
        self.assertEqual(PercentageTax(4_999).tax(1), 0)
        self.assertEqual(PercentLocationTable({"A": 5_000}).adjustment("A", 5), -2)
        self.assertEqual(PercentLocationTable({"A": 4_999}).adjustment("A", 1), -1)

    def test_zero_values_and_rate_ends(self):
        self.assertEqual(example_calculator().total_cost(person(0)), 1_500_000)
        self.assertEqual(PercentageTax(0).tax(999), 0)
        self.assertEqual(PercentageTax(10_000).tax(999), 999)
        self.assertEqual(PercentLocationTable({"A": 1}).adjustment("A", 10_000), -9_999)

    def test_very_large_salary_is_exact(self):
        salary = 10**30 + 10
        self.assertEqual(PercentageTax(1_000).tax(salary), 10**29 + 1)

    def test_total_may_reach_zero_but_not_go_below(self):
        def calculator(amount):
            return CostCalculator(
                PercentageTax(0), zero_benefits(), LocationTable({"Austin": amount})
            )

        self.assertEqual(calculator(-300).total_cost(person(300)), 0)
        with self.assertRaises(ValueError):
            calculator(-301).total_cost(person(300))

    def test_a_deduction_may_exceed_the_salary(self):
        # Tax and benefits keep the total at or above 0.
        calculator = CostCalculator(
            PercentageTax(1_000),
            BenefitsTable({("L4", "SDE"): 500}),
            LocationTable({"Austin": -1_200}),
        )
        self.assertEqual(calculator.total_cost(person(1_000)), 400)

    def test_adjusted_tax_needs_a_salary_of_zero_or_more(self):
        def calculator(amount):
            return AdjustedSalaryTaxCalculator(
                PercentageTax(1_000),
                BenefitsTable({("L4", "SDE"): 500}),
                LocationTable({"Austin": amount}),
            )

        self.assertEqual(calculator(-300).total_cost(person(300)), 500)
        with self.assertRaises(ValueError):
            calculator(-301).total_cost(person(300))


class ExtraPartTests(unittest.TestCase):
    def test_new_parts_need_no_change(self):
        calculator = CostCalculator(
            PercentageTax(1_000),
            BenefitsTable(BENEFITS),
            LocationTable(LOCATIONS),
            [LevelAllowance({"L4": 70}), LevelAllowance({"L4": -5})],
        )
        result = calculator.breakdown(person(1_000))
        self.assertEqual(result, CostBreakdown(1_000, 100, 1_500_000, 0, 65))
        self.assertEqual(calculator.total_cost(person(1_000)), 1_501_165)


class ValidationTests(unittest.TestCase):
    def assert_rejects(self, build, values):
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build(value)

    def test_employee(self):
        self.assert_rejects(person, [-1, 1.0, True, "100", None])
        for field in ("level", "title", "location", "employee_id"):
            self.assert_rejects(
                lambda value, f=field: person(100, **{f: value}), ["", "  ", 0, None]
            )

    def test_benefits_table(self):
        self.assert_rejects(
            BenefitsTable,
            [
                {("L4", "SDE"): -1},
                {("L4", "SDE"): 1.5},
                {("L4", "SDE"): False},
                {("", "SDE"): 1},
                {("L4", " "): 1},
                {("L4",): 1},
                {"L4": 1},
            ],
        )

    def test_nested_benefits_table(self):
        self.assert_rejects(
            NestedBenefitsTable,
            [
                {"L4": {"SDE": -1}},
                {"L4": {"SDE": 1.5}},
                {"": {"SDE": 1}},
                {"L4": {" ": 1}},
                {"L4": 1},
            ],
        )

    def test_location_tables(self):
        self.assert_rejects(LocationTable, [{"A": 1.5}, {"A": True}, {" ": 1}])
        self.assert_rejects(
            PercentLocationTable,
            [{"A": 0}, {"A": -1}, {"A": 1.1}, {"A": True}, {"": 1}],
        )

    def test_tax_rates(self):
        self.assert_rejects(PercentageTax, [-1, 10_001, 0.1, True, None])

    def test_brackets(self):
        self.assert_rejects(
            BracketTax,
            [
                [],
                [(1, 100)],
                [(-1, 100)],
                [(0, 100), (0, 200)],
                [(0, 100), (50, 200), (40, 300)],
                [(0, -1)],
                [(0, 10_001)],
                [(0, 100), (5.0, 100)],
            ],
        )

    def test_salary_given_to_a_policy(self):
        for value in (-1, 1.5, True):
            for call in (
                PercentageTax(100).tax,
                BracketTax([(0, 100)]).tax,
                lambda v: LocationTable({"A": 100}).adjustment("A", v),
                lambda v: PercentLocationTable({"A": 100}).adjustment("A", v),
            ):
                with self.assertRaises(ValueError):
                    call(value)


class BracketTaxTests(unittest.TestCase):
    def test_example_and_edges(self):
        tax = BracketTax([(0, 1_000), (10_000, 500)])
        for salary, expected in [
            (0, 0),
            (9_990, 999),
            (10_000, 1_000),
            (10_020, 1_001),
            (15_000, 1_250),
        ]:
            with self.subTest(salary=salary):
                self.assertEqual(tax.tax(salary), expected)

    def test_bands_are_summed_before_rounding(self):
        # Each band gives 0.5 cents. Rounding each band would give 2.
        self.assertEqual(BracketTax([(0, 5_000), (1, 5_000)]).tax(2), 1)

    def test_cap_on_the_taxed_salary(self):
        tax = BracketTax([(0, 620), (1_000_000, 0)])
        self.assertEqual(tax.tax(1_000_000), 62_000)
        self.assertEqual(tax.tax(9_000_000), 62_000)

    def test_one_band_equals_the_flat_rate(self):
        for salary in range(200):
            self.assertEqual(
                BracketTax([(0, 765)]).tax(salary), PercentageTax(765).tax(salary)
            )


class PayrollTests(unittest.TestCase):
    def setUp(self):
        self.staff = [
            person(10_000_000, employee_id="a"),
            person(15_000_000, "L5", "SDE", "Seattle", "b"),
            person(15_000_000, "L5", "Manager", "Remote", "c"),
        ]

    def test_totals(self):
        calculator = example_calculator()
        self.assertEqual(payroll_total(self.staff, calculator), 50_300_000)
        self.assertEqual(payroll_total(iter(self.staff), calculator), 50_300_000)
        expected = {
            "level": {"L4": 12_500_000, "L5": 37_800_000},
            "title": {"SDE": 32_200_000, "Manager": 18_100_000},
            "location": {
                "Austin": 12_500_000,
                "Seattle": 19_700_000,
                "Remote": 18_100_000,
            },
        }
        for field, totals in expected.items():
            with self.subTest(field=field):
                self.assertEqual(
                    payroll_total_by(iter(self.staff), calculator, field), totals
                )

    def test_empty_company(self):
        self.assertEqual(payroll_total([], example_calculator()), 0)
        self.assertEqual(payroll_total_by([], example_calculator(), "level"), {})

    def test_bad_calls(self):
        calculator = example_calculator()
        repeated = self.staff + [person(1, employee_id="a")]
        with self.assertRaises(ValueError):
            payroll_total(repeated, calculator)
        with self.assertRaises(ValueError):
            payroll_total_by(repeated, calculator, "level")
        for field in ("salary", "employee_id", ""):
            with self.assertRaises(ValueError):
                payroll_total_by([], calculator, field)
        unknown = self.staff + [person(1, location="Mars", employee_id="z")]
        with self.assertRaises(MissingEntryError):
            payroll_total(unknown, calculator)


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(89)
        for _ in range(400):
            benefit_rows = [
                ((level, title), rng.randrange(1_000))
                for level in ("L4", "L5", "L6")
                for title in ("SDE", "Manager")
            ]
            percent = rng.random() < 0.3
            adjusted_tax = rng.random() < 0.3
            low, high = (1, 20_001) if percent else (-300, 301)
            place_rows = [(c, rng.randrange(low, high)) for c in "ABC"]
            starts = [0] + sorted(rng.sample(range(1, 400), rng.randrange(4)))
            brackets = [
                (s, rng.choice([0, 500, 5_000, 10_000, rng.randrange(10_001)]))
                for s in starts
            ]
            policy = BracketTax(brackets)
            if len(brackets) == 1:
                policy = PercentageTax(brackets[0][1])
            places = PercentLocationTable if percent else LocationTable
            kind = AdjustedSalaryTaxCalculator if adjusted_tax else CostCalculator
            calculator = kind(
                policy, BenefitsTable(dict(benefit_rows)), places(dict(place_rows))
            )
            staff, total, by_place, failed = [], 0, {}, False
            for i in range(rng.randrange(8)):
                (level, title), _ = rng.choice(benefit_rows)
                place, _ = rng.choice(place_rows)
                salary = rng.randrange(500)
                employee = Employee(str(i), salary, level, title, place)
                value = brute_find(place_rows, place)
                adjustment = (
                    half_up(Fraction(salary * value, 10_000)) - salary if percent else value
                )
                taxable = salary + adjustment if adjusted_tax else salary
                benefits = brute_find(benefit_rows, (level, title))
                tax = brute_tax(taxable, brackets) if taxable >= 0 else 0
                cost = salary + tax + benefits + adjustment
                if taxable < 0 or cost < 0:
                    with self.assertRaises(ValueError):
                        calculator.breakdown(employee)
                    staff.append(employee)
                    failed = True
                    continue
                self.assertEqual(
                    calculator.breakdown(employee),
                    CostBreakdown(salary, tax, benefits, adjustment),
                )
                staff.append(employee)
                total += cost
                by_place[place] = by_place.get(place, 0) + cost
            if failed:
                with self.assertRaises(ValueError):
                    payroll_total(staff, calculator)
                continue
            self.assertEqual(payroll_total(staff, calculator), total)
            self.assertEqual(
                payroll_total_by(staff, calculator, "location"), by_place
            )


class AdversarialTests(unittest.TestCase):
    def test_tax_applies_to_the_base_salary(self):
        # Taxing the adjusted salary would give 19,820,000 cents.
        employee = person(15_000_000, "L5", "SDE", "Seattle")
        self.assertEqual(example_calculator().total_cost(employee), 19_700_000)

    def test_joined_names_do_not_collide(self):
        table = BenefitsTable({("L1", "0X"): 1, ("L10", "X"): 2})
        self.assertEqual(table.lookup("L1", "0X"), 1)
        self.assertEqual(table.lookup("L10", "X"), 2)

    def test_one_cent_around_each_band_start(self):
        tax = BracketTax([(0, 0), (100, 10_000), (200, 0), (300, 5_000)])
        cases = [(99, 0), (100, 0), (101, 1), (199, 99), (200, 100), (201, 100),
                 (300, 100), (301, 101), (302, 101), (303, 102)]
        for salary, expected in cases:
            with self.subTest(salary=salary):
                self.assertEqual(tax.tax(salary), expected)

    def test_policies_can_be_mixed(self):
        calculator = CostCalculator(
            BracketTax([(0, 1_000), (1_000, 0)]),
            NestedBenefitsTable({"L4": {"SDE": 0}}),
            PercentLocationTable({"Austin": 5_000}),
        )
        self.assertEqual(
            calculator.breakdown(person(3_000)), CostBreakdown(3_000, 100, 0, -1_500)
        )

    def test_grouping_stops_on_a_missing_entry(self):
        staff = [person(1, employee_id="a"), person(1, location="Mars", employee_id="b")]
        with self.assertRaises(MissingEntryError):
            payroll_total_by(staff, example_calculator(), "title")

    def test_an_extra_part_must_return_whole_cents(self):
        for bad in (0.5, float("nan"), True, None, "5"):
            calculator = CostCalculator(
                PercentageTax(1_000),
                BenefitsTable(BENEFITS),
                LocationTable(LOCATIONS),
                [LevelAllowance({"L4": bad})],
            )
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    calculator.total_cost(person(1_000))

    def test_non_ascii_names_match_exactly(self):
        table = LocationTable({"Z\u00fcrich": 7, "Zu\u0308rich": 9, "3": 1})
        self.assertEqual(table.adjustment("Z\u00fcrich", 0), 7)
        self.assertEqual(table.adjustment("Zu\u0308rich", 0), 9)
        with self.assertRaises(MissingEntryError):
            table.adjustment("\u0663", 0)


if __name__ == "__main__":
    unittest.main()
