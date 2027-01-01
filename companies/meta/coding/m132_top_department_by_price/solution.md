# m132: solution

**Clarifying questions:**

- Does "appeared first" mean the first row of the department?
- How are prices stored? Integer cents, decimals and floats behave differently in a tie.
- Should the average be rounded before I return it or compare it?
- Can a price be missing, negative or text?
- Can the list hold only the header?
- Are department names already cleaned for case and spaces?

**Brute force:** Collect the distinct departments in order. For each one, scan all rows again and average the matching prices. This costs $O(nk)$ time for $k$ departments, which is $O(n^2)$ when every item has its own department. It uses $O(k)$ extra space.

**Optimal approach:** Read the rows once. Keep a running sum and count for each department in a dictionary. Then pick the largest sum divided by count.

The key point is that an average can be rebuilt from a sum and a count, and both update in one step. A Python dictionary keeps keys in insertion order. `max` returns the first of several equal maxima, so the tie rule needs no extra code.

Float sums depend on rounding at each addition. For example, `(0.1 + 0.2 + 0.3) / 3` gives `0.20000000000000004`, which beats a true tie at `0.2`. The code therefore sums exact decimal values with `fractions.Fraction`. In an interview, integer cents do the same job when prices have at most two decimals.

**Why it is optimal:** Any row that is never read could carry a price large enough to change the answer. So a correct method must read all $n$ rows, which takes $\Omega(n)$ time. The one-pass method matches that bound when each price has a bounded number of digits.

**Complexity:** The time is $O(n + k)$ expected, which is $O(n)$ because $k \le n$. The extra space is $O(k)$. These counts treat one exact addition as constant time, which holds for prices with bounded digits.

**Variants:**

- **Full ranking:** Sort the $k$ averages from high to low, for $O(n + k \log k)$ total time. Python's sort is stable, so ties keep first-appearance order.
- **Items arriving over time:** `add` updates one sum and count in $O(1)$ expected time. `best` scans the departments in $O(k)$.
- **SQL:** Group by department, order by the average from high to low, then by `MIN(id)`, and keep one row. A table has no built-in row order, so the tie rule needs the `id` column.

The tests run the query in SQLite. The query divides the exact integer sum by the count, so it rounds once. Multiplying by `1.0` avoids integer division. The sum and count are exact below $2^{53}$, so equal averages divide to the same float. Writing `AVG(price_cents) / 100.0` would round twice and can change the last digit. Two different averages that are extremely close could still round to one float when prices are very large.

In PostgreSQL, the same query computes in `numeric`, so the result arrives as a decimal value and not as a float. The `id` column would be declared `BIGINT GENERATED ALWAYS AS IDENTITY`. I have not run the query in PostgreSQL.

**Follow-ups:**

1. **Equal averages:** Store prices as integer cents or exact decimals. Compare $s_1 c_2$ with $s_2 c_1$, where $s$ is a sum and $c$ is a count. This needs no division. A small tolerance is risky, because tolerance equality is not transitive.
2. **Data too large for one machine:** Each worker emits (department, sum, count, first row position). Merging adds the sums and counts and takes the smallest position. Do not average the worker averages, because the workers hold different counts. Workers should combine locally before the shuffle, which also limits the effect of a skewed department.
3. **Removals and repricing:** Keep each item's department and price under its id. A removal subtracts from the sum and count, and a price change applies the difference. Delete a department when its count reaches zero. Ask how the first-appearance position should change after the earliest row is removed.
4. **Median:** A sum and count are no longer enough. For one batch, keep the prices per department and select the middle value, using $O(n)$ space. For a stream, keep two heaps per department. Across many machines, use an approximate quantile sketch if a small error is acceptable.
5. **Many departments and frequent queries:** Keep a heap that puts the higher average first and, between equal averages, the earlier first position first. In Python, this is a `heapq` min-heap of (negated average, first position, department). Push a new entry on each update and discard stale entries when they reach the top. An update then costs $O(\log m)$ amortized for $m$ heap entries. Rebuild the heap when stale entries far outnumber the departments.

**Pitfalls:**

- Treating the header as an item row.
- Comparing sums or single highest prices when the question asks for averages.
- Using `>=` in a manual loop, which hands a tie to the later department.
- Rounding before the comparison, which can create a false tie.
- Summing floats and then testing two averages for equality.
- Sorting by department name, which changes the tie rule.
- Returning a list when the question asks for a tuple.

**How to say it in the interview:**

1. "I will restate it: skip the header, average the prices per department, and return the top name with its average."
2. "I want to confirm the tie rule and how prices are stored."
3. "Scanning once per department is $O(nk)$. One pass with a sum and count per department is $O(n)$."
4. "I will use a dictionary, which keeps first-appearance order, and `max` keeps the first maximum."
5. "I will trace the example: fruit is 6 over 2, and vegetable is 3 over 2."
6. "For exact ties I would use integer cents. At larger scale I would merge sums and counts, not averages."

**Note on the source:** The source example is consistent with its stated rules. The source gave no hint and no solution, so the approach here is mine.
