# u101: Completion rate for a slice of orders, then root cause

kind: coding | topic: arrays, hashing and prefix sums | roles: MLE | level: not given | round: onsite coding | reported: Mar 2026 (last asked 2026-03-24) | mentions: 1 (single report) | difficulty: easy

This is a reported Uber interview (Mar 2026).

## Problem

You have a small table of orders. Each order has an `order_id`, a `city`, an `order_type` and a `status`.

Return the completion rate for one city and one order type. Before you code, say what the numerator is and what the denominator is. Then name the edge cases that you guard against.

The interviewer cares more about clear reasoning than about pandas syntax. You may treat the table as a list of dictionaries or as a dictionary of dictionaries.

A short case study follows. The completion rate turns out to be low, and you are asked why and what to do.

The signatures are:

- `completion_rate(rows, city, order_type) -> float`, where `rows` holds one dictionary per order.
- `completion_rate_dict(data, city, order_type) -> float`, where the values of `data` are the order dictionaries.
- `completion_rate_pandas(df, city, order_type) -> float`, where `df` is a pandas DataFrame (optional).

## Examples

The source shows these four rows as an illustration of the schema. It prints no expected output.

| order_id | city | order_type | status |
|---|---|---|---|
| 1 | SF | grocery | completed |
| 2 | SF | grocery | cancelled |
| 3 | SF | ride | completed |
| 4 | NYC | grocery | failed |

The expected results below are mine. They follow the rules in the Assumptions section.

| city | order_type | result |
|---|---|---|
| SF | grocery | 0.5 |
| SF | ride | 1.0 |
| NYC | grocery | 0.0 |
| NYC | ride | 0.0 (no such order) |

## Constraints

- The source gives no limits on the number of rows or on the values.

## Variants

- The table is a list of row dictionaries.
- The table is a dictionary of row dictionaries.
- The table is a pandas DataFrame.
- The denominator holds only orders that have reached a final state (`completion_rate_terminal`). The source raises this choice. The function name is mine.
- Report the completion numbers for each value of one column, such as each city (`completion_breakdown`). This is my addition, built from the investigation follow-up.

## Follow-ups

1. Which orders belong in the denominator?
2. If the completion rate is low, what could cause it?
3. How would you investigate the root cause?
4. What product, operational or ML changes would you try?

The next four are mine, for practice.

5. The overall rate fell, but the rate rose in every segment. How can that happen?
6. A slice has only a few orders. How much do you trust its rate?
7. Many different slices are queried on the same table. What changes?
8. The log holds one row per status change, so an order appears several times. What do you do?

## Assumptions

- **Numerator:** It counts the rows in the slice whose status is exactly `completed`.
- **Denominator:** It counts all rows in the slice, whatever their status. This follows the source's default for toy data.
- **Final states:** In `completion_rate_terminal`, the final states are `completed`, `cancelled` and `failed`. The states `pending` and `in_progress` are left out. Any other status in the slice raises `ValueError`. The list of final states is my choice.
- **Empty slice:** The result is `0.0`, as in the source's sample code. This also applies when the table is empty, or when no order in the slice has reached a final state.
- **Matching:** City, order type and status are compared exactly. Case and spaces matter, so `sf` does not match `SF`.
- **Missing fields:** Every row must have `city`, `order_type` and `status`. A row without one of them raises `ValueError`, even if it lies outside the slice. A DataFrame without one of these columns also raises `ValueError`.
- **Null values:** A null status in the slice counts in the denominator and not in the numerator. A null city or order type matches no query string.
- **One row per order:** Each order appears once. The functions do not remove duplicate `order_id` values.
- **Breakdown result:** `completion_breakdown(rows, field)` returns `{value: (completed, total, rate)}` for the rows it is given. An empty table gives `{}`. A row without `field` or `status` raises `ValueError`.
