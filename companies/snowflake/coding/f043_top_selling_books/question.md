# f043: K top selling books

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Difficulty:** untagged | **Reported:** month untagged | **Mentions:** 1

**Source:** a reported Snowflake interview (month untagged). Only a title and a one-sentence summary were available. The summary asks for a structure that keeps running sales totals per book and reports the best sellers every time a total changes. I chose the interface, the examples, the limits, the variants and the follow-ups.

## Problem

A bookstore wants a live list of its best sellers. Sales arrive one at a time, and each one names a book and a number of copies. The total for a book is the sum of all copies sold so far.

Write a class `TopSellers(k)` with two methods.

- `record_sale(title, copies)` adds `copies` to the total of the book `title`. It then returns the titles of the `k` books with the highest totals, best first.
- `total(title)` returns the number of copies sold so far for that book, or 0 when the book has no sales.

When two books have the same total, the title that comes first in alphabetical order ranks first. When fewer than `k` books have sales, the result holds every book that has sales.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** `k = 2`

| Call | Result | Note |
|---|---|---|
| record_sale("Dune", 5) | ["Dune"] | Only one book has sales. |
| record_sale("Emma", 3) | ["Dune", "Emma"] | The totals are 5 and 3. |
| record_sale("Ulysses", 4) | ["Dune", "Ulysses"] | Emma has 3 copies and drops out. |
| record_sale("Emma", 3) | ["Emma", "Dune"] | Emma now has 6 copies. |
| total("Emma") | 6 | The two sales of 3 add up. |
| total("Beloved") | 0 | This book has no sales. |

**Example 2:** `k = 1`

| Call | Result | Note |
|---|---|---|
| record_sale("Emma", 2) | ["Emma"] | |
| record_sale("Dune", 2) | ["Dune"] | The totals tie, and "Dune" comes first alphabetically. |
| record_sale("Emma", 1) | ["Emma"] | The totals are 3 and 2. |

## Constraints

The source gives no limits. I chose these.

- 1 <= k <= 1,000
- There are up to 10^5 sales and up to 10^5 different books.
- 1 <= copies <= 10^6
- Each title is a non-empty string.

## Variants

The source shows no variants. These three are mine, and they cover the changes that an interviewer is likely to make.

- **Variant 1, returned copies:** Customers can bring books back, so a change can be negative. Write `TopSellersWithReturns(k)` with `record_change(title, change)`, which returns the new top list, and `total(title)`. A book whose total falls to 0 leaves the list. With k = 1 and the changes ("Dune", 5), ("Emma", 3), ("Dune", -4), the results are ["Dune"], ["Dune"] and ["Emma"].
- **Variant 2, recent sales only:** Only sales from the last `window` seconds count. Write `RecentTopSellers(k, window)` with `record_sale(time, title, copies)`, which returns the top list at that time, and `top(time)`, which returns it without a sale. With k = 1 and window = 10, the calls (0, "Dune", 5) and (4, "Emma", 3) both return ["Dune"]. Then `top(9)` returns ["Dune"] and `top(10)` returns ["Emma"].
- **Variant 3, k given at read time:** Each reader chooses a different `k`. Write `SalesRanking()` with `record_sale(title, copies)`, which returns nothing, `top(k)`, and `rank(title)`, which returns the position of a book with 1 as the best.

## Follow-ups

The source shows no follow-ups. These are mine.

1. Sales arrive much more often than anyone reads the list. What would you change?
2. The sales are spread over many servers. How do you find the exact global top `k`?
3. Many threads call `record_sale` at the same time. How do you keep the answer correct?
4. The process can crash. How do you avoid losing totals or counting a sale twice?
5. The sales are rows in a database table. How do you get the top `k` in SQL?
6. The number of different books no longer fits in memory. What can you still promise?

## Assumptions

1. **Return value:** The source does not say whether the result holds titles or totals. I return titles, best first, and `total` gives the number.
2. **Method names:** The source gives none, so all class and method names are mine.
3. **Ties:** Equal totals are ordered by title, smallest first, with Python's string order. That order compares code points, so "Zebra" comes before "apple". This rule also decides who gets the last place.
4. **Fewer than k books:** The result holds every book with a total above 0, with no padding.
5. **Size of a sale:** In the base problem and in Variants 2 and 3, `copies` must be an integer of at least 1. Zero, a negative number, a bool or a non-integer raises `ValueError`.
6. **Returns:** They occur only in Variant 1. A change of 0 raises `ValueError`. A change that would make a total negative also raises `ValueError`.
7. **Total of 0 in Variant 1:** The book is treated as if it had never been sold.
8. **Invalid arguments:** `k` and `window` must be integers of at least 1. A title must be a non-empty string. Anything else raises `ValueError`. A rejected call changes nothing.
9. **Title identity:** Two titles are the same book only when the strings are equal, including case and spaces.
10. **Window edge in Variant 2:** A sale at time `s` counts at time `t` when `t - s < window`. At `t = s + window` it no longer counts.
11. **Time in Variant 2:** Times are integers that never decrease over all calls. Equal times are fine. A smaller time raises `ValueError`.
12. **Rank in Variant 3:** Books with equal totals still get different ranks, by the title rule. `rank` raises `ValueError` for a book with no sales.
13. **Returned lists:** Each call returns a new list, so a caller may change it safely.
