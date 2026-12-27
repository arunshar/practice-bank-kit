import os
import random
import tempfile
import unittest
from datetime import date
from decimal import Decimal

from solution import (
    DIFFERENT_BALANCE,
    MATCH,
    MISSING_IN_FIRST,
    MISSING_IN_SECOND,
    NOT_MATCH,
    explain_mismatches,
    format_reconciliation,
    latest_balance,
    latest_balances,
    load_balance_csv,
    main,
    parse_balance_csv,
    reconcile_month,
)

HEADER = "Bank Name,Account Name,Start Date,End Date,Balance\n"
SOURCE = (
    HEADER
    + "HSBC,123456,2021-12-01,2021-12-31,150\n"
    + "HSBC,123456,2019-05-1,2019-05-31,200\n"
    + "BA,566376374,2021-12-01,2021-12-31,300\n"
)
# The report did not keep the second table, so this one is made up.
SECOND = (
    HEADER
    + "BA,566376374,2021-12-01,2021-12-31,310\n"
    + "HSBC,123456,2021-12-01,2021-12-31,150\n"
)


def table(*lines):
    return parse_balance_csv(HEADER + "\n".join(lines))


def labels(rows):
    return [(r.bank, r.account, r.label) for r in rows]


class ParseTests(unittest.TestCase):
    def test_source_rows(self):
        rows = parse_balance_csv(SOURCE)
        self.assertEqual(len(rows), 3)
        self.assertEqual(
            tuple(rows[1]),
            ("HSBC", "123456", date(2019, 5, 1), date(2019, 5, 31), Decimal("200")),
        )

    def test_quotes_spaces_blank_lines_bom_crlf(self):
        text = "\ufeff" + HEADER + '\n"Smith, Lee", 007 ,2021-1-1,2021-1-31,-5.50\n   \n'
        rows = parse_balance_csv(text.replace("\n", "\r\n"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].bank, "Smith, Lee")
        self.assertEqual(rows[0].account, "007")
        self.assertEqual(rows[0].balance, Decimal("-5.50"))

    def test_header_only_and_no_header(self):
        self.assertEqual(parse_balance_csv(HEADER), [])
        for text in ("", "\n\n", "HSBC,1,2021-12-01,2021-12-31,150\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_balance_csv(text)

    def test_reordered_extra_and_duplicate_columns(self):
        rows = parse_balance_csv(
            "Balance,Note,End Date,Start Date,Account Name,Bank Name\n"
            "9,x,2021-12-31,2021-12-01,1,A\n"
        )
        self.assertEqual((rows[0].bank, rows[0].balance), ("A", Decimal("9")))
        with self.assertRaises(ValueError):
            parse_balance_csv(HEADER.strip() + ",Balance\nA,1,2021-12-01,2021-12-31,1,2")

    def test_bad_rows(self):
        bad = [
            "A,1,2021-12-01,2021-12-31",
            "A,1,,2021-12-01,2021-12-31,5",
            ",1,2021-12-01,2021-12-31,5",
            "A,,2021-12-01,2021-12-31,5",
            "A,1,2021-02-01,2021-02-30,5",
            "A,1,2021/12/01,2021-12-31,5",
            "A,1,2021-12-31,2021-12-01,5",
            "A,1,2021-12-01,2021-12-3\u0661,5",
            "A,1,2021-12-01,2021-12-31,",
            "A,1,2021-12-01,2021-12-31,NaN",
            "A,1,2021-12-01,2021-12-31,1e3",
            'A,1,2021-12-01,2021-12-31,"1,500"',
            "A,1,2021-12-01,2021-12-31,\u0665",
            '"A,1,2021-12-01,2021-12-31,5',
        ]
        for line in bad:
            with self.subTest(line=line), self.assertRaises(ValueError):
                table(line)

    def test_quotes_belong_next_to_the_commas(self):
        for line in ('"A" ,1,2021-12-01,2021-12-31,5', ' "A, B",1,2021-12-01,2021-12-31,5'):
            with self.subTest(line=line), self.assertRaises(ValueError):
                table(line)
        self.assertEqual(table('" A ",1,2021-12-01,2021-12-31,5')[0].bank, "A")

    def test_one_day_range_is_valid(self):
        self.assertEqual(len(table("A,1,2021-12-31,2021-12-31,5")), 1)

    def test_column_names(self):
        text = "Institution,Acct,Start Date,As Of,Amount\nHSBC,123456,2021-12-01,2021-12-31,150\n"
        names = {
            "Bank Name": "Institution",
            "Account Name": "Acct",
            "End Date": "As Of",
            "Balance": "Amount",
        }
        second = parse_balance_csv(text, names)
        rows = reconcile_month(parse_balance_csv(SOURCE), second, "2021-12")
        self.assertEqual([r.label for r in rows], [MATCH, NOT_MATCH])
        with self.assertRaises(ValueError):
            parse_balance_csv(text)
        with self.assertRaises(ValueError):
            parse_balance_csv(text, {"Bank": "Institution"})
        with self.assertRaises(ValueError):
            parse_balance_csv(SOURCE, {"Start Date": "End Date"})


class LatestTests(unittest.TestCase):
    def test_source_example_in_every_order(self):
        rows = parse_balance_csv(SOURCE)
        for order in (rows, rows[::-1], rows[1:] + rows[:1]):
            self.assertEqual(latest_balance(order, "HSBC", "123456"), "150")
            self.assertEqual(latest_balance(order, "BA", "566376374"), "300")

    def test_dates_compare_as_dates(self):
        # As text, "2021-9-30" is greater than "2021-10-31".
        rows = table("A,1,2021-9-1,2021-9-30,1", "A,1,2021-10-1,2021-10-31,2")
        self.assertEqual(latest_balance(rows, "A", "1"), "2")

    def test_date_field(self):
        rows = table("A,1,2021-01-01,2021-12-31,1", "A,1,2021-06-01,2021-06-30,2")
        self.assertEqual(latest_balance(rows, "A", "1"), "1")
        self.assertEqual(latest_balance(rows, "A", "1", "start_date"), "2")
        self.assertEqual(latest_balances(rows, "start_date"), {("A", "1"): "2"})
        for bad in ("End Date", "", "balance"):
            with self.assertRaises(ValueError):
                latest_balance(rows, "A", "1", bad)

    def test_missing_account(self):
        rows = parse_balance_csv(SOURCE)
        for bank, account in (("HSBC", "566376374"), ("hsbc", "123456"), ("HSBC", "0123456")):
            with self.subTest(bank=bank, account=account), self.assertRaises(LookupError):
                latest_balance(rows, bank, account)
        with self.assertRaises(LookupError):
            latest_balance([], "A", "1")

    def test_ties(self):
        same = table("A,1,2021-12-01,2021-12-31,5.0", "A,1,2021-12-15,2021-12-31,5.00")
        self.assertEqual(latest_balance(same, "A", "1"), "5.0")
        clash = table("A,1,2021-12-01,2021-12-31,5", "A,1,2021-12-15,2021-12-31,6")
        with self.assertRaises(ValueError):
            latest_balance(clash, "A", "1")
        with self.assertRaises(ValueError):
            latest_balances(clash)

    def test_old_or_foreign_conflict_does_not_matter(self):
        new = "A,1,2022-01-01,2022-01-31,7"
        clash = ["A,1,2021-12-01,2021-12-31,5", "A,1,2021-12-01,2021-12-31,6"]
        self.assertEqual(latest_balance(table(new, *clash), "A", "1"), "7")
        self.assertEqual(latest_balance(table(*clash, new), "A", "1"), "7")
        rows = table(*clash, "B,1,2021-12-01,2021-12-31,8")
        self.assertEqual(latest_balance(rows, "B", "1"), "8")

    def test_format(self):
        for text, shown in (
            ("150.50", "150.50"),
            ("-3", "-3"),
            ("-0.00", "0.00"),
            ("0.00000001", "0.00000001"),
            ("12345678901234567890123456789012.01", "12345678901234567890123456789012.01"),
        ):
            rows = table(f"A,1,2021-12-01,2021-12-31,{text}")
            self.assertEqual(latest_balance(rows, "A", "1"), shown)

    def test_all_accounts(self):
        self.assertEqual(
            latest_balances(parse_balance_csv(SOURCE)),
            {("HSBC", "123456"): "150", ("BA", "566376374"): "300"},
        )


class ReconcileTests(unittest.TestCase):
    def test_source_sketch(self):
        rows = reconcile_month(parse_balance_csv(SOURCE), parse_balance_csv(SECOND), "2021-12")
        self.assertEqual(
            format_reconciliation(rows),
            "Bank Name,Account Name,End Date,Balance,Match\n"
            "HSBC,123456,2021-12-31,150,Match\n"
            "BA,566376374,2021-12-31,300,Not Match",
        )

    def test_equal_values_and_big_values(self):
        big = "1" * 40
        first = table("A,1,2021-12-01,2021-12-31,150", f"A,2,2021-12-01,2021-12-31,{big}")
        second = table("A,1,2021-12-01,2021-12-30,150.00", f"A,2,2021-12-01,2021-12-31,{big}.1")
        rows = reconcile_month(first, second, "2021-12")
        self.assertEqual([r.label for r in rows], [MATCH, NOT_MATCH])
        self.assertEqual(rows[0].end_date, date(2021, 12, 31))
        self.assertEqual(explain_mismatches(first, second, "2021-12")[0].difference, Decimal("-0.1"))

    def test_difference_is_exact(self):
        first = table("A,1,2021-12-01,2021-12-31," + "1" * 40)
        second = table("A,1,2021-12-01,2021-12-31,0.1")
        self.assertEqual(
            explain_mismatches(first, second, "2021-12")[0].difference,
            Decimal("1" * 39 + "0.9"),
        )

    def test_missing_sides_and_order(self):
        first = table(
            "Z,1,2021-12-01,2021-12-31,0",
            "A,1,2021-12-01,2021-12-31,4",
        )
        second = table(
            "Y,9,2021-12-01,2021-12-30,7",
            "A,1,2021-12-01,2021-12-31,4",
            "B,9,2021-12-01,2021-12-31,8",
        )
        rows = reconcile_month(first, second, "2021-12")
        self.assertEqual(
            labels(rows),
            [("Z", "1", NOT_MATCH), ("A", "1", MATCH), ("Y", "9", NOT_MATCH), ("B", "9", NOT_MATCH)],
        )
        self.assertEqual((rows[2].end_date, rows[2].balance), (date(2021, 12, 30), Decimal("7")))
        self.assertEqual(
            [tuple(m) for m in explain_mismatches(first, second, "2021-12")],
            [
                ("Z", "1", MISSING_IN_SECOND, Decimal("0"), None, None),
                ("Y", "9", MISSING_IN_FIRST, None, Decimal("7"), None),
                ("B", "9", MISSING_IN_FIRST, None, Decimal("8"), None),
            ],
        )

    def test_same_account_at_two_banks(self):
        first = table("A,1,2021-12-01,2021-12-31,5", "B,1,2021-12-01,2021-12-31,6")
        second = table("A,1,2021-12-01,2021-12-31,6", "B,1,2021-12-01,2021-12-31,6")
        rows = reconcile_month(first, second, "2021-12")
        self.assertEqual([r.label for r in rows], [NOT_MATCH, MATCH])
        details = explain_mismatches(first, second, "2021-12")
        self.assertEqual(
            [tuple(m) for m in details],
            [("A", "1", DIFFERENT_BALANCE, Decimal("5"), Decimal("6"), Decimal("-1"))],
        )

    def test_month_comes_from_end_date(self):
        rows = table(
            "A,1,2021-11-15,2021-12-01,1",
            "A,2,2021-12-15,2022-01-01,2",
            "A,3,2020-12-01,2020-12-31,3",
            "A,4,2021-10-01,2021-11-30,4",
        )
        got = reconcile_month(rows, rows, "2021-12")
        self.assertEqual(labels(got), [("A", "1", MATCH)])
        self.assertEqual(labels(reconcile_month(rows, rows, "2022-01")), [("A", "2", MATCH)])
        self.assertEqual(reconcile_month(rows, rows, "2025-01"), [])
        self.assertEqual(
            format_reconciliation([]), "Bank Name,Account Name,End Date,Balance,Match"
        )

    def test_several_rows_in_month(self):
        first = table(
            "A,1,2021-12-16,2021-12-31,9",
            "A,1,2021-12-01,2021-12-15,5",
            "A,1,2021-12-01,2021-12-31,9.0",
        )
        second = table("A,1,2021-12-01,2021-12-31,9")
        self.assertEqual([r.label for r in reconcile_month(first, second, "2021-12")], [MATCH])
        clash = table("A,1,2021-12-01,2021-12-31,9", "A,1,2021-12-01,2021-12-31,8")
        for pair in ((clash, second), (second, clash)):
            with self.assertRaises(ValueError):
                reconcile_month(*pair, "2021-12")
            with self.assertRaises(ValueError):
                explain_mismatches(*pair, "2021-12")
        self.assertEqual(reconcile_month(clash, second, "2021-11"), [])

    def test_last_day_of_february_and_year_boundary(self):
        rows = table("A,1,2024-02-01,2024-02-29,-1", "A,1,2024-02-29,2024-03-01,2",
                     "A,1,2022-12-01,2023-02-28,3")
        got = reconcile_month(rows, rows, "2024-02")
        self.assertEqual([(r.end_date, r.balance) for r in got], [(date(2024, 2, 29), Decimal(-1))])
        with self.assertRaises(ValueError):
            table("A,1,2023-02-01,2023-02-29,1")

    def test_conflict_stays_when_the_first_value_returns(self):
        rows = table(*(f"A,1,2021-12-01,2021-12-31,{value}" for value in (5, 6, 5)))
        with self.assertRaises(ValueError):
            latest_balance(rows, "A", "1")
        with self.assertRaises(ValueError):
            reconcile_month(rows, [], "2021-12")

    def test_zero_is_not_a_missing_balance(self):
        zero = table("A,1,2021-12-01,2021-12-31,0")
        self.assertEqual([r.label for r in reconcile_month(zero, [], "2021-12")], [NOT_MATCH])
        self.assertEqual([r.label for r in reconcile_month([], zero, "2021-12")], [NOT_MATCH])
        minus = table("A,1,2021-12-01,2021-12-31,-0.0")
        self.assertEqual([r.label for r in reconcile_month(zero, minus, "2021-12")], [MATCH])

    def test_bad_month(self):
        for month in ("2021-13", "2021-00", "0000-01", "2021-1", "2021-12-01", "", "-021-12"):
            with self.subTest(month=month), self.assertRaises(ValueError):
                reconcile_month([], [], month)

    def test_output_quoting(self):
        rows = table('"Smith, Lee",1,2021-3-1,2021-3-5,2')
        self.assertEqual(
            format_reconciliation(reconcile_month(rows, rows, "2021-03")).split("\n")[1],
            '"Smith, Lee",1,2021-03-05,2,Match',
        )


class MainTests(unittest.TestCase):
    def test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            one, two = os.path.join(folder, "one.csv"), os.path.join(folder, "two.csv")
            for path, text in ((one, SOURCE), (two, SECOND)):
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(text)
            self.assertEqual(load_balance_csv(one), parse_balance_csv(SOURCE))
            self.assertEqual(main(["latest", one, "HSBC", "123456"]), "150")
            report = main(["reconcile", one, two, "2021-12"])
            self.assertEqual(report.split("\n")[2], "BA,566376374,2021-12-31,300,Not Match")
        for bad in ([], ["latest", "x"], ["other", "a", "b", "c"]):
            with self.assertRaises(ValueError):
                main(bad)


# ------------------------------------------------ brute force, plain rescans


def brute_close(rows, key):
    """The balance on the greatest end date, None if absent, "clash" if unclear."""
    own = [r for r in rows if (r.bank, r.account) == key]
    if not own:
        return None
    last = max(r.end_date for r in own)
    values = {r.balance for r in own if r.end_date == last}
    return values.pop() if len(values) == 1 else "clash"


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(33)
        clashes = matches = 0

        def make():
            lines = []
            for _ in range(rng.randint(0, 9)):
                month, day = rng.randint(11, 12), rng.choice((1, 2, 28, 30))
                lines.append(
                    f"{rng.choice('AB')},{rng.randint(1, 3)},2021-{rng.randint(1, 10)}-1,"
                    f"2021-{month}-{day},{rng.randint(0, 2)}"
                )
            return table(*lines)

        for _ in range(3000):
            first, second = make(), make()
            for key in {(r.bank, r.account) for r in first}:
                want = brute_close(first, key)
                if want == "clash":
                    with self.assertRaises(ValueError):
                        latest_balance(first, *key)
                else:
                    self.assertEqual(latest_balance(first, *key), str(want))

            left = [r for r in first if r.end_date.month == 12]
            right = [r for r in second if r.end_date.month == 12]
            keys = []
            for r in left + right:
                if (r.bank, r.account) not in keys:
                    keys.append((r.bank, r.account))
            pairs = [(brute_close(left, k), brute_close(right, k)) for k in keys]
            if any("clash" in pair for pair in pairs):
                clashes += 1
                with self.assertRaises(ValueError):
                    reconcile_month(first, second, "2021-12")
                continue
            want_rows = [
                (*k, a if a is not None else b, MATCH if a == b else NOT_MATCH)
                for k, (a, b) in zip(keys, pairs)
            ]
            got = reconcile_month(first, second, "2021-12")
            self.assertEqual([(r.bank, r.account, r.balance, r.label) for r in got], want_rows)
            matches += sum(r.label == MATCH for r in got)
            self.assertEqual(
                [(m.bank, m.account) for m in explain_mismatches(first, second, "2021-12")],
                [(r.bank, r.account) for r in got if r.label == NOT_MATCH],
            )
        self.assertGreater(clashes, 50)
        self.assertGreater(matches, 50)


if __name__ == "__main__":
    unittest.main()
