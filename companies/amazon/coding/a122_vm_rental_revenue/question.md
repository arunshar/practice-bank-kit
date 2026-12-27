# a122: Virtual machine rental revenue

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** not given | **Round:** online assessment, 40 minutes | **Reported month:** Jan 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Amazon interview (Jan 2026). It is a single report. The source gave the rules, one example, and some notes on follow-ups. The function names, limits, variants and the other examples are mine.

## Problem

A cloud provider offers `n` types of virtual machine. The list `stock` says how many units of each type are free at the start. Then `customers` people arrive one at a time, and each person rents one unit. The source calls these two inputs `inventory` and `m`.

- The person takes a unit of the type that has the most free units at that moment. Any of the tied types may be taken.
- The price is the largest current stock plus the smallest current stock that is not zero.
- The stock of the rented type then falls by one, and the next person arrives.

Write `rental_revenue(stock, customers)` and return the total of all prices.

## Examples

The first example is from the source.

| stock | customers | Output |
|---|---|---|
| `[3, 5]` | 4 | 26 |

| Person | Stock before | Largest | Smallest | Price |
|---|---|---|---|---|
| 1 | `[3, 5]` | 5 | 3 | 8 |
| 2 | `[3, 4]` | 4 | 3 | 7 |
| 3 | `[3, 3]` | 3 | 3 | 6 |
| 4 | `[3, 2]` | 3 | 2 | 5 |

The source rents the second type at person 3, so its final stock is `[2, 2]`. Either tied type gives the same total.

The examples below are mine.

| stock | customers | Output |
|---|---|---|
| `[3, 1, 2]` | 4 | 12 |
| `[1, 2]` | 3 | 7 |
| `[4]` | 3 | 18 |
| `[2, 2]` | 2 | 7 |
| `[0, 3]` | 2 | 10 |
| `[1, 1]` | 5 | 4 |

This is the full trace of the first row in my table.

| Person | Stock before | Largest | Smallest | Price |
|---|---|---|---|---|
| 1 | `[3, 1, 2]` | 3 | 1 | 4 |
| 2 | `[2, 1, 2]` | 2 | 1 | 3 |
| 3 | `[1, 1, 2]` | 2 | 1 | 3 |
| 4 | `[1, 1, 1]` | 1 | 1 | 2 |

In the row for `[0, 3]`, the sold-out type is ignored, so the prices are 3 + 3 and 2 + 2. In the row for `[1, 1]`, only two people find a unit.

## Constraints

The source gave no limits. These are mine.

- $0 \le n \le 10^5$
- $0 \le$ `customers` $\le 10^5$
- $0 \le$ `stock[i]` $\le 10^9$

## Variants

The source showed no variants. All of these are mine.

1. **Sold-out types count:** A type with zero units now sets the smallest stock to 0. The bank's name is `rental_revenue_empty_counts(stock, customers)`. For `[1, 2]` and 3 people, the answer is 6. For `[0, 3]` and 2 people, it is 5.
2. **Report each rental:** Return one pair `(type index, price)` for each person who gets a unit. The bank's name is `rental_schedule(stock, customers)`. For `[3, 1, 2]` and 4 people, the answer is `[(0, 4), (0, 3), (2, 3), (0, 2)]`.

## Follow-ups

Follow-ups 2, 5, 6 and 7 come from notes in the source. Their wording, names and limits are mine. The others are mine.

1. **Huge numbers:** `customers` and every stock value can now reach $10^{18}$. The bank's name is `rental_revenue_bulk(stock, customers)`.
2. **Restocking:** Units can be added between rentals. The bank's name is `RentalDesk(stock)`, with `rent()`, `restock(index, units)` and the attribute `revenue`.
3. **Is the rule best for the provider?** The price formula stays the same, but the provider may now choose which type each person gets. Does renting from the largest stock still give the most revenue?
4. **Many servers:** Several servers rent from the same stock at the same time. How do you keep the prices and the stock correct?
5. **Small stock, very many people:** Each stock value is at most $10^6$, and `customers` can reach $10^{18}$. Can the running time stop depending on `customers`? The bank's name is `rental_revenue_small_stock(stock, customers)`.
6. **Tied types:** `k` types share the largest stock `M`. A colleague bills the next `k` people at `M` plus the smallest stock, all in one step. When is this wrong?
7. **Cost of your solution:** State the running time. Say what it costs to know the smallest stock after each rental, and why.

## Assumptions

- **Smallest stock:** Only types with at least one unit count. The source says this, and variant 1 is my change to the rule.
- **More people than units:** The source does not cover this case. A person who finds nothing pays nothing.
- **Time of the price:** Both numbers are read before the unit leaves.
- **One type left:** The same type is both the largest and the smallest, so the price is twice its stock.
- **Ties:** The source allows any tied type, and the total is the same in any order. Where the output names a type, the lowest index wins.
- **No units left:** The total stays as it is once every unit is rented.
- **Empty input:** An empty `stock`, a list of zeros, or zero customers gives 0.
- **No returns:** A rented unit does not come back during the run.
- **Restocking:** The source only asks what changes if rentals also restock. I read it as units being added to one type between rentals.
- **Small stock limit:** `rental_revenue_small_stock` raises `ValueError` when a stock value is above $10^6$.
- **Invalid input:** A negative number, a bool or a value that is not an int raises `ValueError`. In `restock`, an index outside `0` to `n - 1` or an amount below 1 also raises it.
- **Size of the result:** The exact integer is returned, without a modulus.
- **Sold-out desk:** `rent()` returns `None` when nothing is left, and a later restock makes that type available again.
- **Input list:** The caller's list is never changed.
