# j033: Bank balance reconciliation from CSV (solution)

The source leaves several rules open. This solution follows the choices in the Assumptions list of question.md.

**Clarifying questions:**
- Does "latest" mean the greatest end date or the greatest start date? We use the end date.
- Should the function return a number or a string, and in which format? We return the plain number as text.
- What should happen when the account does not exist? We raise an error, because zero is a real balance.
- Can two rows for one account share the latest date and disagree? We raise an error in that case.
- Does each row cover one full month? We do not assume it, and the end date decides the month.
- Which columns does the second file have? We assume the same five fields, and a mapping handles other names.
- Does an account that only one file has appear in the report? It appears as `Not Match`.
- Which balance does a `Not Match` row show? It shows the balance from the first table.

**Brute force:** For Part 1, collect the account's rows, sort them by date and take the last one. This costs $O(n \log n)$ time and $O(n)$ space. For Part 2, rescan both tables for each account. With $n$ and $m$ rows and $k$ accounts this costs $O(k(n + m))$ time. The test file uses rescans as its reference.

**Optimal approach:** The key insight is that both parts need the same small step: keep one closing row per account. Part 1 runs that step over one account's rows. Part 2 runs it over the rows of one month in each table, and then it compares two dictionaries.

1. Read the text with the `csv` module, find the columns by header name and turn each row into a typed record. Dates become `date` values, and balances become `Decimal` values.
2. Scan the records and keep the row with the greatest date for each `(bank, account)`. Mark the account as conflicted when another row has the same date and a different balance. Clear the mark when a newer date arrives.
3. For Part 2, keep only the rows whose end date lies in the requested month, and do step 2 for each table.
4. Walk over the accounts of the first dictionary, and then over the accounts that only the second one has. Label a row `Match` only when both sides exist and their balances are equal.
5. Format the rows in a separate function, so a change in the expected text does not touch the comparison.

**Why it is optimal:** Suppose that a correct algorithm skips one row of the input. That row could hold a newer date for the queried account, or another balance for the requested month. The answer would then change, but the algorithm would give the same output. So each row must be read, and $\Omega(n + m)$ time is needed. The scan reaches this bound in expectation, because dictionary operations take expected constant time.

**Complexity:** Let $n$ and $m$ be the row counts and $k$ the number of accounts with a row in the month. Field lengths count as constant.

| Step | Time | Extra space |
|---|---|---|
| Parse one file | $O(n)$ | $O(n)$ for the records |
| One latest query on parsed rows | $O(n)$ | $O(1)$ |
| Reconcile one month on parsed rows | $O(n + m)$ expected | $O(k)$ |
| Format the report | $O(k)$ | $O(k)$ |

**Variants:**
1. **Many queries:** `latest_balances` runs the same scan over all accounts. It takes $O(n)$ expected time once, and each later lookup takes expected constant time. One conflicted account makes the whole call fail. A service would more likely return the good accounts together with a list of the conflicts.
2. **Other column names:** The parser translates the names at the edge of the program. The lookup and the comparison see only `BalanceRecord`, so they do not change.
3. **Explain each mismatch:** `explain_mismatches` uses the same pairing as the report, so the two results agree on which accounts failed. The pairing returns `None` for a missing side, which keeps a missing balance apart from a balance of zero.

**Follow-ups:**
1. **The interviewer and the tests disagree:** I run the provided tests before I write logic, so the mismatch shows up in the first minutes. I then show the failing expectation and ask which one is binding. The computation returns a `Decimal` inside, and one small function formats it, so either answer costs one line. The report says that an interviewer accepted the integer after the tests showed the mismatch.
2. **A range that crosses a month:** The end date rule fits a closing balance, because the number describes the last day. If the balance were an average over the range, I would need the daily values. I would not split one number between two months without a rule from the owner of the data.
3. **Files too large for memory:** The scan reads one row at a time, so the parser can become a generator. Memory then grows with the number of accounts in the month. If that is still too much, I split both files into parts by a hash of `(bank, account)` and reconcile each pair of parts. An account always lands in the same part of both files. The report order then needs a final sort.
4. **Several currencies:** I add the currency to the record and to the key. Two balances in different currencies are never compared as plain numbers. A conversion would need an agreed rate and date, so I would keep it out of the match rule.
5. **Small differences:** Exact equality stays the default. If the business accepts a tolerance, I make it an explicit parameter for each currency and I still report the difference. Many small differences in one direction can point to a rounding error, so I would also report their total.
6. **A monthly production job:** I store each input file unchanged with a checksum, and I store the report with the checksums and the code version. A second run on the same inputs then gives the same report. I would alert on conflicts, on missing accounts and on an unusual share of mismatches. People should resolve the mismatches, and the job should not edit balances.

**Notes from the report:**
- Questions can use up a lot of the round, because the interviewer and the second person who watches may not agree on the rules. Settle the return type and the input shape first, and write the agreed rules in a comment.
- The report suggests an index by `(bank, account, year, month)`. The code filters to one month first, so `(bank, account)` is enough as the key. For many months, use the longer key and build the index once.

**Pitfalls:**
- Dates compared as text go wrong. The text `2021-9-30` sorts after `2021-10-31`, and the source input has a day without padding.
- `split(",")` breaks on a quoted bank name that contains a comma.
- `int(account)` turns `007` into `7` and can merge two accounts.
- Binary floats cannot hold most cent values exactly, so an equality test on computed values can fail. `Decimal` built from the text keeps the value.
- `Decimal` subtraction rounds to 28 digits by default. The code raises the precision before it computes a difference.
- A key of the account alone merges two banks that use the same account number.
- A filter on the month alone mixes December 2020 with December 2021.
- A plain dictionary assignment lets the last duplicate win without any warning.
- A missing balance replaced by zero creates a false match with a real zero.
- The additional comma in the recalled HSBC row should not be copied into the expected output. It shifts the date into the balance column.
- One candidate copied the Part 1 `main()` into Part 2, hit a file path error and lost the rest of the time. Load the files and print the row counts before you write the comparison.

**How to say it in the interview:**
1. "First I will run the starter tests, so that I see the exact return format they expect."
2. "I have three questions: which date defines latest, what I return for a missing account, and what I do when two rows on the same date disagree."
3. "I will parse into typed records with a real CSV reader. Accounts stay text, dates become dates, and balances become decimals."
4. "For the latest balance I scan once and keep the row with the greatest end date. That is linear time."
5. "For the reconciliation I keep one closing row per bank and account for the month in each table. Then I compare the two maps, and an account that is missing on one side is not a match."
6. "I test equal and unequal balances, one account number at two banks, the same month in another year, a missing row and a duplicate. Formatting sits in its own function, so I can adjust it quickly."
