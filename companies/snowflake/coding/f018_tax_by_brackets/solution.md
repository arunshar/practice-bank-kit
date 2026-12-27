# f018: Progressive tax owed on an income (solution)

**Clarifying questions:**

- Is each rate applied only to the money inside its layer? Yes, and Example 1 confirms it.
- Can the income exceed the last bound? The source does not say. I raise an error, and I offer an optional top rate.
- Which layer holds an income that equals a bound? The bound is the highest income of its own layer, so it belongs there.
- How should the result be rounded? An integer income with integer percentages needs at most two decimals, so I keep the sum exact and convert once.
- Will I get one query or many queries on the same schedule? The answer decides whether preparation is useful.

**Brute force:** Tax each unit of income on its own. For every unit from 1 to `income`, scan the layers for the first bound that reaches it, and add that rate. With $n$ layers and income $I$ this takes $O(nI)$ time and $O(1)$ extra space. It works only for integer incomes, but it makes a good test oracle.

**Optimal approach:** Walk through the layers once and keep the lower edge of the current layer.

The key insight is that all units inside one layer cost the same, so a layer needs one multiplication. The amount inside a layer is `min(income, upper) - lower`. After each layer, `lower` becomes `upper`, and the walk stops when `lower` reaches the income.

I add `amount * rate` as an integer. One unit taxed at $r$ percent costs exactly $r$ hundredths, so the sum is the exact tax in cents. The code divides by 100 once at the end.

**Trace of Example 1:** The income is 10.

| Layer | Lower | Upper | Amount | Rate | Cents added | Total cents |
|---|---|---|---|---|---|---|
| 1 | 0 | 3 | 3 | 50 | 150 | 150 |
| 2 | 3 | 7 | 4 | 10 | 40 | 190 |
| 3 | 7 | 12 | 3 | 25 | 75 | 265 |

The result is $265 / 100 = 2.65$.

**Why it is correct:** Before each layer, the total equals the tax on the first `min(income, lower)` units. The step adds the tax on the units between `lower` and `min(income, upper)`, so the statement holds for the next layer. When the walk ends, `lower` is at least the income, because the income is not above the last bound. The total then covers all of the income.

**Why it is optimal:** Take an income equal to the last bound. Every layer has a width of at least 1, so changing any single rate changes the tax. An algorithm that skips one rate would return the same answer for two inputs with different answers. A single query therefore needs $\Omega(n)$ time in the worst case, and the walk takes $O(n)$.

**Complexity:** The schedule has $n$ layers.

| Operation | Time | Extra space |
|---|---|---|
| `calculate_tax`, `calculate_tax_cents` | $O(n)$ | $O(n)$ for the checked copy |
| `TaxCalculator(...)` | $O(n)$ | $O(n)$ |
| `tax`, `tax_cents` | $O(\log n)$ | $O(1)$ |
| `breakdown` | $O(\log n + k)$ for $k$ layers used | $O(k)$ for the answer |

The walk itself needs only $O(1)$ extra space. The checked copy keeps the validation in one place.

**Variants:**

1. **Class version:** The constructor validates the schedule once and prepares it. Each query then reads the prepared lists. Follow-up 1 explains the lists.
2. **Exact result:** `tax_cents` returns the integer sum. `tax` is a thin wrapper that divides by 100. Python's division of two integers gives the closest float, so `265 / 100 == 2.65` holds.
3. **Open top layer:** The prefix list already has an entry for the money above the last bound. The class only needs one more rate. The default `None` means that no rate exists, and `top_rate=0` means that the money is free of tax. The code tests `is not None` for this reason.
4. **Itemized bill:** Every layer below the last used one is full. The last used one holds the rest. The amounts add up to the income, and the taxes add up to `tax_cents`, which gives two useful checks.

**Follow-ups:**

1. **Many requests on one schedule:** A candidate reported this follow-up and answered it with prefix sums and binary search. Store `base[i]`, the full tax on all layers below layer `i`. For a query, find the first bound that is at least the income with `bisect_left`. The answer is `base[i] + (income - lower[i]) * rate[i]`. Preparation takes $O(n)$ time, and each query takes $O(\log n)$. For $q$ queries the total is $O(n + q \log n)$, compared with $O(nq)$ for repeated walks. Finding the bracket by comparisons alone needs at least $\lceil \log_2 n \rceil$ comparisons in the worst case, because there are $n$ possible results. The same candidate ran out of time with a bug left, so write the meaning of each list as a comment before you code. For Example 1 the lists are `upper = [3, 7, 12]`, `lower = [0, 3, 7, 12]` and `base = [0, 150, 190, 315]`.
2. **Income with cents:** Store the income as an integer number of cents. The product `amount * rate` is then in hundredths of a cent. Add everything exactly and round once at the end, by the rule that the tax authority gives. Rounding inside each layer can change the total. Python's `round` sends ties to the even digit, so use `decimal` with a named rounding mode when ties must go up.
3. **Small integer incomes:** Precompute the tax for every income from 0 to the largest bound $U$. This takes $O(U)$ time and space, and each query is one list access. It fits the stated limit of 1000. It does not fit incomes in the billions, where the prefix list is the better choice.
4. **Years and filing status:** Keep `TaxCalculator` as it is, with one schedule per object. Add a registry that maps `(year, status)` to a calculator. New rules then arrive as data, and the arithmetic does not change. A deduction is a separate step that lowers the income before the call.
5. **Threads:** The object is safe to share once the constructor has finished, because no method changes it. To change the rules, build a new calculator and replace the reference. Each request should read the reference once, so that it uses one version of the rules from start to end.
6. **Income from tax:** The tax never falls as income rises, so search `base` for the layer where the tax is reached. Then solve `income = lower + (tax - base) / rate` inside it. A layer with rate 0 maps many incomes to one tax, so agree on whether to return the smallest one or the whole range.
7. **Test cases:** I test both examples, zero income, each bound and the values next to it, the last bound, and one unit above it. I also test rates of 0 and 100, a single layer, every kind of invalid schedule, and later edits to the input list. A seeded random test compares every income with the unit-by-unit version.

**Pitfalls:**

- Applying one rate to the whole income is wrong. An income of 10 in Example 1 would give 2.50.
- Forgetting to subtract the lower edge taxes the same money more than once.
- `bisect_right` puts an income equal to the last bound one layer too far. That query then fails or reads a missing rate. At an inner bound both choices give the same tax, so a test on inner bounds alone does not find this bug.
- `base[i]` must exclude layer `i`. Including it counts part of the layer twice.
- Adding `amount * rate / 100` as floats collects rounding errors. Ten additions of 0.07 do not give 0.7.
- Without a check, the plain walk ignores money above the last bound and returns a tax that is too low.

**How to say it in the interview:**

1. "I will restate the rule with the first example. Three units pay 50%, four pay 10%, and three pay 25%, which gives 2.65."
2. "Two points are open. I will raise an error for income above the last bound, and I will keep the sum in integer cents."
3. "Each layer holds `min(income, upper) - lower` units. I walk through the layers and add amount times rate. This is linear in the number of layers."
4. "I will run both examples, then zero, an exact bound, the last bound, and one unit above it."
5. "If the schedule is fixed and there are many requests, I store the full tax below each layer. A binary search finds the layer, so a request takes logarithmic time."
6. "For the class version, the constructor validates and prepares, and the queries only read. That also makes the object safe to share between threads."
