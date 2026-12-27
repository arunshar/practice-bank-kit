# f018: Progressive tax owed on an income

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE
- **Level:** untagged
- **Round:** phone screen and onsite coding
- **Reported month:** Jun 2026 (last asked), with a second report from May 2026
- **Mentions:** 2
- **Difficulty:** easy
- **Source:** a reported Snowflake interview (Jun 2026).

**Source coverage:** The full question page was available. It gives the rules, two examples, the limits, a note about a class version, and one reader comment that reports a follow-up.

## Problem

A country taxes income in layers. You get the schedule as a list `brackets`. Each item is a pair `[upper_bound, tax_rate]` of integers.

- `upper_bound` is the highest income that the layer covers.
- `tax_rate` is the percentage charged on the money inside that layer.

The pairs are ordered by rising `upper_bound`, and no two bounds are equal. The first layer starts at 0. Every later layer starts where the one before it ends.

You also get an integer `income`. Each part of the income is taxed only at the rate of the layer that it falls in. Return the total tax.

Write `calculate_tax(brackets, income)`, which returns the tax as a number such as `2.65`.

## Examples

Examples 1 and 2 come from the source. Their explanations and Examples 3 to 5 are mine.

**Example 1 (source):**

```text
brackets = [[3, 50], [7, 10], [12, 25]], income = 10
output: 2.65
```

The first 3 units are taxed at 50%, the next 4 at 10%, and the last 3 at 25%. The tax is 1.50 + 0.40 + 0.75.

**Example 2 (source):**

```text
brackets = [[1, 0], [4, 25], [5, 50]], income = 2
output: 0.25
```

The first unit is free, and the second unit is taxed at 25%.

**Example 3 (mine):** There is no income.

```text
brackets = [[2, 50]], income = 0
output: 0.0
```

**Example 4 (mine):** The income is exactly a bound.

```text
brackets = [[3, 50], [7, 10], [12, 25]], income = 7
output: 1.9
```

**Example 5 (mine):** The income is above every bound, so the schedule has no rate for part of it.

```text
brackets = [[3, 50], [7, 10], [12, 25]], income = 13
output: ValueError
```

## Constraints

- `1 <= len(brackets) <= 100`
- `1 <= upper_bound <= 1000`
- `0 <= tax_rate <= 100`
- `0 <= income <= 1000`
- The upper bounds are strictly increasing.

## Variants

Variant 1 comes from the source. The source gives no method names for it, so the interface is mine. Variants 2 to 4 are mine.

1. **Object design round (`TaxCalculator`):** Build a class that holds the schedule and answers `tax(income)`. Write your own test cases. The arithmetic is the same.
2. **Exact result (`calculate_tax_cents`, `TaxCalculator.tax_cents`):** Return the tax as an integer number of hundredths of the income unit, so that no rounding can happen.
3. **Open top layer (`TaxCalculator(brackets, top_rate=...)`):** Charge `top_rate` percent on all money above the last bound.
4. **Itemized bill (`TaxCalculator.breakdown`):** Return one `(amount, tax_rate, tax_cents)` tuple for each layer that holds some of the income, from the lowest layer to the highest.

## Follow-ups

Follow-up 1 comes from the source. The others are mine.

1. The schedule is fixed and a very large number of requests arrive. How do you make each request faster?
2. The income is money with cents. How do you represent it, and when do you round?
3. The incomes are small integers, as in the stated limits. Can a request be faster still?
4. Tax rules change each year and depend on filing status. How does your class design handle that?
5. Many threads share one calculator. Is that safe?
6. You know the tax that was paid. How do you find the income?
7. Which test cases do you write for the class?

## Assumptions

- **Income above the last bound:** The source states no rate for it. The code raises `ValueError`, because a silent answer would undercharge. A caller who wants an open top layer passes `top_rate`.
- **Income equal to a bound:** The money up to and including the bound belongs to that layer. An income equal to the last bound is valid.
- **Zero income:** The tax is `0.0`, and the itemized bill is an empty list.
- **Rounding:** The source states no rule. The exact tax of an integer income has at most two decimals, so no rounding rule is needed. The function returns the float closest to the exact value.
- **Rates:** A rate may go up or down from one layer to the next. Example 1 does both.
- **Invalid input:** An empty schedule, an item that is not a pair, a bound below 1, bounds that are not strictly increasing, a rate outside 0 to 100, and a negative income all raise `ValueError`. A value that is not an `int` also raises `ValueError`, and this includes `bool` and `float`. The whole schedule is checked, even the layers above the income.
- **Size limits:** The upper limits of 100 layers and 1000 units are not enforced.
- **Later edits:** `TaxCalculator` keeps its own copy, so a later change to the caller's list has no effect.
