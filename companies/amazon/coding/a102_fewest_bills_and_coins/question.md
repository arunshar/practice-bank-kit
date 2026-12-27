# a102: Fewest bills and coins for an amount

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not given | **Round:** onsite coding | **Reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** easy | **Frequency:** single report

**Source:** a reported Amazon interview (Jun 2026). The full question page was available. The denominations, the 6.35 example and both source follow-ups come from the source. The interface, the limits and everything marked as mine are my additions.

## Problem

A cashier has to hand over an exact amount of money. The cashier can use 20, 10, 5 and 1 dollar bills, and coins worth 0.25, 0.10, 0.05 and 0.01 dollars. There are as many of each as needed.

Return the smallest number of bills and coins that add up to the amount.

Implement these three functions:

- `parse_cents(amount)` returns the amount as a whole number of cents, so `"6.35"` gives 635.
- `min_pieces(amount)` returns the smallest total number of bills and coins.
- `pieces_used(amount)` returns which bills and coins reach that smallest total. The result maps each value in cents to its count, lists only the values that are used, and goes from the largest value to the smallest.

The amount is a decimal string of dollars, such as `"6.35"`.

## Examples

**Example 1 (from the source):** The amount `6.35` takes one 5, one 1, one 0.25 and one 0.10. The source gives the pieces, so the total is 4.

```text
min_pieces("6.35")  -> 4
pieces_used("6.35") -> {500: 1, 100: 1, 25: 1, 10: 1}
```

The other examples are mine.

**Example 2:** Nothing has to be paid.

```text
min_pieces("0.00")  -> 0
pieces_used("0.00") -> {}
```

**Example 3:** The amount is one cent below a 20 dollar bill.

```text
min_pieces("19.99")  -> 15
pieces_used("19.99") -> {1000: 1, 500: 1, 100: 4, 25: 3, 10: 2, 1: 4}
```

**Example 4:** The largest bill can be used many times.

```text
min_pieces("60.05")  -> 4
pieces_used("60.05") -> {2000: 3, 5: 1}
```

## Constraints

The source gives no limits. These are mine.

- The amount is at least 0 and has at most two digits after the decimal point.
- `min_pieces` and `pieces_used` must stay fast for amounts in the billions of dollars.
- In the two variants and in `make_change`, the amount is at most 10,000 cents. The variants have at most 20 different values.

## Variants

The source's limited drawer is its second follow-up, so it appears under Follow-ups. I added these two variants because they are natural next steps.

**Variant A (mine), any set of values:** The values are now an input, given as positive whole cents. Implement `min_pieces_any(cents, values)`. It returns the smallest number of pieces, or `None` when the amount cannot be made exactly.

```text
min_pieces_any(30, [25, 10, 1]) -> 3
min_pieces_any(6, [4, 3, 1])    -> 2
min_pieces_any(7, [5, 3])       -> None
```

**Variant B (mine), a drawer with limited stock:** The drawer holds a fixed number of each value. Implement `min_pieces_limited(cents, drawer)`, where `drawer` maps a value in cents to the number available. It returns the smallest number of pieces, or `None` when the drawer cannot make the amount exactly.

```text
min_pieces_limited(30, {25: 1, 10: 3})       -> 3
min_pieces_limited(30, {25: 1, 10: 2})       -> None
min_pieces_limited(30, {25: 1, 10: 2, 1: 5}) -> 6
```

## Follow-ups

1. **From the source:** Add a `break` that leaves the loop as soon as the remaining amount is 0. Where does the program continue after the `break` runs? Implement `denominations_examined(amount)`, which returns how many of the eight values are looked at, from the largest down, before nothing is left to pay. For `6.35` the answer is 6. The function is mine and makes the early stop testable.
2. **From the source:** The drawer now holds a limited number of each bill and coin. Pay the amount exactly from the drawer, or report `cannot make change`. Implement `make_change(amount, drawer)`, where `drawer` maps a value in cents to the number available. It returns the pieces as `{value in cents: count}`, with as few pieces as possible, or the string `CANNOT_MAKE_CHANGE`, which is `"cannot make change"`. The interface and these examples are mine.

```text
make_change("0.30", {25: 1, 10: 3})       -> {10: 3}
make_change("0.30", {25: 1, 10: 2})       -> "cannot make change"
make_change("0.40", {25: 1, 10: 4, 1: 15}) -> {10: 4}
make_change("1.05", {100: 1, 25: 3, 10: 4, 1: 5}) -> {100: 1, 1: 5}
```

3. **Mine:** What goes wrong if the amount is stored as a floating point number?
4. **Mine:** How do you know that your answer to the base problem is the smallest one, and which property of these eight values does that depend on?
5. **Mine:** What changes if the store stops using the 0.05 coin?

## Assumptions

- **Input type:** The amount is a string with one or more ASCII digits, then optionally a point and one or two ASCII digits. So `"6"`, `"6.3"` and `"6.30"` are valid, and `"6.3"` means 6.30.
- **Invalid input:** Anything else raises `ValueError`. That covers a sign, a currency symbol, a comma, spaces, `".35"`, `"6."`, a third decimal digit, non-ASCII digits and a value that is not a string.
- **Exact payment:** The pieces must add up to the amount exactly, with no overpaying and no rounding.
- **Zero:** An amount of 0 takes 0 pieces, gives an empty mapping and examines 0 values.
- **Ties:** For the eight standard values no two different sets tie for the smallest total, so `pieces_used` has one correct answer. The solution proves this. The variants return only the count, so ties do not matter there. In `make_change` a limited drawer can allow ties, and the next rule settles them.
- **Early stop:** The loop stops when the remaining amount is exactly 0. A value counts as examined even when it is too large to use.
- **Drawer tie:** Among answers with equally few pieces, compare the counts from the largest value down. The first difference decides, and the answer with more of that value wins.
- **Drawer input:** Each key is one of the eight values in cents, and each count is an integer of at least 0. A missing value has a count of 0. Anything else raises `ValueError`.
- **Drawer result:** The result lists only the values that are used, from the largest to the smallest. An amount of 0 gives an empty mapping. The call does not change the drawer that was passed in.
- **Fewest pieces from a drawer:** The source asks to respect the stock and to report failure. I also require the fewest pieces, to match the base problem.
- **Variant A input:** Each value is a positive integer, and repeated values have no effect. An empty list can make only the amount 0.
- **Variant B input:** Each value is a positive integer and each count is an integer of at least 0. A count of 0 means that the value is not available.
- **Variant amounts:** The amount is an integer number of cents of at least 0. Both variants raise `ValueError` for any input that breaks these rules, and `True` and `False` do not count as integers.
