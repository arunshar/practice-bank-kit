# j012: Transaction fee calculator (solution)

**Clarifying questions:**
- Do we round down, and does the rounding happen once at the end? We round down once, after the discount.
- Is the tier picked by the count before this payment or including it? The 11th completed payment gets 10%, so the number includes the current one.
- Do a merchant's sales in different countries share one count, and does the count ever reset? We use one shared count with no reset.
- Should a bad row stop the run or be skipped? We raise an error, because a silently dropped payment is worse.
- Does the output end with a newline? We end without one.

**Brute force:** Split the text into rows. For each completed row, look back over all earlier rows and count the completed ones of the same merchant. Then pick the tier and compute the fee. With $n$ rows this takes $O(n^2)$ time in Part 3. Parts 1 and 2 have no history, so a direct loop is already $O(n)$.

**Optimal approach:** The only fact that Part 3 needs from the past is one number per merchant, which is how many payments it has completed. Keep that number in a dictionary and update it while reading the rows once.

1. Read the header and find each column by name.
2. For each row, check the cell count and parse the amount.
3. If the status is not `payment_completed`, write a fee of 0 and leave the count alone.
4. Otherwise find the rule in the row's country, and use the default country when it is missing there.
5. Pick the tier from `count + 1`, compute the fee, round it down, and only then add 1 to the count.

The three parts share the reader, the fee formula and the writer. Each part then adds only its own rule, which keeps the change between parts small.

**Why it is optimal:** The output has one line for each of the $n$ payments, so any solution needs at least $\Omega(n)$ time to write it. The single pass takes $O(n)$ expected time when rows have bounded length, so no solution has a better growth rate.

**Complexity:** Let $n$ be the number of rows and $m$ the number of merchants with a completed payment. The time is $O(n)$ expected, because each row needs a constant number of dictionary operations. The counters use $O(m)$ space when `per_country` and `reset_monthly` are off. When either flag is on, the code keeps one counter for each distinct key, so there can be up to $n$ counters. This code also keeps the parsed rows and the output, which is $O(n)$ space.

**Variants:**

*Rule by status.* `calculate_status_fees` looks up `(country, provider, status)` and then `("default", provider, status)`. The status check of Part 2 disappears, because a free status is now a rule of `(0, 0)`. The source reports the fees 51 and 101 without the rates. Our test table uses 2.1% + 30 on 1000 cents, which gives 51, and 1.5% + 50 on 3400 cents, which gives 101. Those rates are only our choice that fits the two figures.

**Follow-ups:**

1. *Is the discount applied before or after rounding?* The order can change the fee by a cent. A 1650 cent `ie` card payment has a base of 51.35. With 10% off, rounding last gives $\lfloor 46.215 \rfloor = 46$. Rounding first gives $\lfloor 51 \times 0.9 \rfloor = 45$. I would ask, then keep the choice in one place. The flag is `round_first`.

2. *Do countries share one count?* Only the dictionary key changes. The shared version uses `merchant_id`, and the separate version uses `(merchant_id, buyer_country)`. The flag is `per_country`.

3. *Does the count reset each month?* Add the year and the month to the key. A new month then starts from zero with no reset step. The year matters, because January 2027 must not continue January 2026. I would also ask which time zone defines the month. The flag is `reset_monthly`.

4. *Are binary floats safe here?* They happen to work for the tables in this question. I compared `int()` on floats with exact arithmetic for all twelve rules of the Part 3 table, all four discounts, and every amount from 0 to 1,000,000 cents, and found no difference. Other rates do fail. A rate of 3.6% on 750 cents is exactly 27, but the float product is just below 27 and `int()` returns 26. Money code should use whole numbers, `Decimal` or `Fraction`. The solution builds the fraction from `str(rate)`, so 0.029 becomes exactly 29/1000. In a real system I would store the rate as integer basis points.

5. *What if the file is too large, or there are many files?* Read and write one row at a time, so memory holds only the $O(m)$ counters. For parallel work, send all rows of one merchant to the same worker and keep their order, because the count depends on order. Workers then share nothing. If the job can be retried, store the counters together with the last processed position, so that no payment is counted twice.

6. *How would you add pricing rules without editing the function?* Keep rules as data with a start date and an end date, and check the table when it loads. Look up the rule that was active on the payment date, so an old payment can be priced again with the same result. Save the rule version with each fee, so that support staff can explain any charge.

**Pitfalls:**
- Adding 1 before the lookup and then using `count + 1` moves every tier edge by one. Test payments 10, 11, 50, 51, 100 and 101.
- Counting failed or pending rows gives discounts too early.
- Rounding the base fee and then rounding the discounted fee can lose a cent.
- A country that is listed but lacks a provider still needs the default rule. Checking only for a missing country raises a `KeyError` there.
- `Fraction(0.029)` copies the float error. Use `Fraction("0.029")` or integers.
- `line.split(",")` breaks on a quoted cell that holds a comma, and on Windows line endings the last cell keeps a `\r`. Then `payment_completed\r` does not equal `payment_completed`, and every fee becomes 0. The `csv` module handles both cases. If the interviewer wants a hand-written split, say these limits aloud.
- `str.isdigit` accepts digits from other scripts, so the amount check compares against the ten ASCII digits.
- Exact output matters more than clever optimization in this round, according to several reports. Check the header, the column order and the final newline.
- Do not count on extra time. One candidate who used Java was told that interviewers judge speed less strictly for Java, but that is a single report.

**How to say it in the interview:**
1. "I will read the header into column names, turn each row into a small record, and keep parsing, pricing and output in separate helpers, because more parts are coming."
2. "Part 1 is a table lookup by provider and one formula. I will run the sample and check 102.5 becomes 102."
3. "Part 2 adds a status check and a regional lookup that falls back to the standard table. Only the pricing step changes."
4. "Part 3 needs history, but only one number per merchant. I look up the tier with the count plus one, compute the fee, and then add one for completed rows only."
5. "Before I code it, let me confirm three points: the discount comes before the rounding, all countries share one count, and the count does not reset."
6. "It is one pass over the rows, with one counter per merchant. I will test the tier edges, an empty input, a short row and an unknown provider, and I will use exact arithmetic because this is money."
