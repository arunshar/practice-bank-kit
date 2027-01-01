# j033: Bank balance reconciliation from CSV

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** untagged | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Reported:** Sep 2026 | **Mentions:** 1

**Source:** a reported Stripe interview (Sep 2026). The report is partial. It does not give the columns of the second file, the exact output formats or the content of Part 3. The function names and the error rules below are mine.

## Problem

You work with CSV files of bank statements. Each row gives one account's balance for one date range. The columns are `Bank Name,Account Name,Start Date,End Date,Balance`.

**Part 1, latest balance:** The starter code has a `main()` and a function header. Complete the function that takes a bank name and an account name and returns the latest balance of that account. The same bank and account can have rows from different years. The provided tests expect a formatted string. The prompt leaves open which date decides "latest" and whether every row covers a full month, so you must ask.

- `parse_balance_csv(text, column_names=None) -> list[BalanceRecord]` reads the CSV text.
- `latest_balance(records, bank, account, date_field="end_date") -> str` answers the query.

**Part 2, monthly reconciliation:** A second CSV holds similar balance data. For a requested month, compare the two tables. An account matches when both tables show the same balance for the same bank and account in that month. Output one row per account with the bank name, account name, end date, balance and a label, which is `Match` or `Not Match`.

- `reconcile_month(first, second, month) -> list[ReconciliationRow]` compares the records. The month looks like `"2021-12"`.
- `format_reconciliation(rows) -> str` writes the report as CSV text.

This part may open in an empty editor. You may bring your Part 1 code with you, and the interviewer was flexible about how the input is represented. `load_balance_csv(path)` and `main(arguments)` make the program run on real files.

**Part 3:** The interview had a third part, but the report does not describe it. Variant 3 below is my own stand-in for practice.

## Examples

**Part 1 input (from the source):**

```
Bank Name,Account Name,Start Date,End Date,Balance
HSBC,123456,2021-12-01,2021-12-31,150
HSBC,123456,2019-05-1,2019-05-31,200
BA,566376374,2021-12-01,2021-12-31,300
```

The source gives no expected results for this input. Under the assumptions below, `latest_balance` returns `"150"` for `HSBC, 123456` and `"300"` for `BA, 566376374`. One start date in the input has a day with a single digit.

**Part 2 output for December 2021 (from the source, recalled by the candidate):**

```
Bank Name,Account Name,End Date,Balance,Match
HSBC,123456,,2021-12-31,150,Match
BA,566376374,2021-12-31,300,Not Match
```

The HSBC row has one comma too many for the five-column header. The source keeps it as the candidate remembered it and warns that it does not settle the format.

**Part 2 complete example (mine):** The source does not have the second table, so I made one up.

```
Bank Name,Account Name,Start Date,End Date,Balance
BA,566376374,2021-12-01,2021-12-31,310
HSBC,123456,2021-12-01,2021-12-31,150
```

With the Part 1 input as the first table and the month `2021-12`, the report is:

```
Bank Name,Account Name,End Date,Balance,Match
HSBC,123456,2021-12-31,150,Match
BA,566376374,2021-12-31,300,Not Match
```

## Practice drills

The source suggests three short drills. I restate them here.

1. **15 minutes:** Write the parser and the latest lookup for the Part 1 input. Shuffle the rows, and make the date column an explicit choice.
2. **20 minutes:** Make small tables for the reconciliation. Cover equal and unequal balances, one account number at two banks, two years, a missing row and a duplicate. Write your month rule and duplicate rule down first.
3. **10 minutes:** Call the loader and the formatter from a new, empty program. Check the number of columns and the return type.

## Constraints

- The source states no size limits.
- Each file fits in memory.
- Bank names and account names are text. An account such as `007` keeps its zeros.
- A balance is an exact decimal number, and it may be negative.
- The code uses only the standard library.

## Variants

The source lists no variants. These three are mine.

1. **Many queries:** Write `latest_balances(records, date_field="end_date")`. It returns the latest balance of every account at once, keyed by `(bank, account)`.
2. **A second file with other column names:** `parse_balance_csv` accepts `column_names`, which maps a standard column name to the name in this file. For example, `{"Balance": "Amount"}` reads the balance from a column called `Amount`. A key that is not one of the five standard names raises `ValueError`. A mapping that leaves two standard names on the same file column also raises `ValueError`.
3. **Explain each mismatch (practice Part 3):** Write `explain_mismatches(first, second, month) -> list[Mismatch]`. For each account that does not match, say whether the balances differ, the first table lacks the account or the second table lacks it. The reasons are the texts `Different Balance`, `Missing In First` and `Missing In Second`. Give both balances, and give the difference (first minus second) when both exist.

## Follow-ups

The source lists no follow-ups. These are mine.

1. The interviewer says that the function returns an integer, but the tests expect a string. What do you do?
2. How would you treat a statement range that crosses a month boundary?
3. What changes when the files are too large for memory?
4. How would you support several currencies?
5. How would you treat small differences, such as one cent?
6. How would you run this every month in production?

## Assumptions

1. **Latest:** The greatest end date decides, because a statement balance describes the end of its range. The caller can choose `"start_date"` instead. Any other `date_field` raises `ValueError`.
2. **Tie on the latest date:** Rows with equal balances agree, and the first one in file order supplies the text. Rows with different balances raise `ValueError`. A conflict on an older date does not matter.
3. **Missing account:** `latest_balance` raises `LookupError`. It never returns zero for missing data. Names are compared exactly, with upper and lower case kept.
4. **Return format:** The result is the plain number as text, with the decimals from the file. The value `150` gives `"150"`, and `150.50` gives `"150.50"`. A negative zero loses its sign.
5. **Month of a row:** A row belongs to the month that contains its end date. A row from 15 December to 1 January belongs only to January. The start date plays no role here, and rows need not cover a full month.
6. **Several rows in one month:** The row with the greatest end date in that month counts, as in Part 1. The tie rule from item 2 applies, and a conflict in either table raises `ValueError`.
7. **Accounts in the report:** Every account with a row in that month in at least one table appears once. An account that only one table has is `Not Match`. An account with no row in that month does not appear.
8. **Values in a report row:** The end date and balance come from the first table. They come from the second table when only it has the account.
9. **Row order:** Accounts of the first table come first, in the order of their first row in that month. Accounts that only the second table has follow in the same way.
10. **Equality:** Balances are compared as exact numbers, so `150` equals `150.00`. The two end dates may differ within the month.
11. **Output:** The report has five columns, and I treat the additional comma in the sketch as a memory slip. Dates are padded, as in `2021-05-01`. A name that contains a comma is quoted. The text has no newline at the end.
12. **Second file:** It has the same five fields, possibly under other column names.
13. **Input checks:** The header must hold each needed column exactly once, in any order, and other columns are ignored. Spaces around a plain field are removed, and blank lines are skipped. A quoted field must have its quotes next to the commas. A row raises `ValueError` when it has the wrong number of fields, an empty bank or account, a bad date, a bad balance, or a start date after its end date. Equal start and end dates are valid.
14. **Number and date text:** Only the ten ASCII digits count. A month or day may have one or two digits in the file. A balance has no currency sign, thousands comma or exponent. The month argument must have the form `YYYY-MM`.
