# m132: Department with the highest average item price

**Metadata:** kind: coding, topic: arrays, hashing and prefix sums, roles: Data Engineer, level: IC6, round: technical phone screen, reported month: Dec 2026, mentions: 1.

**Source:** a reported Meta interview (Dec 2026).

## Problem

An online grocery app keeps its catalog in a two-dimensional list. The first row is the header `["item", "department", "price"]`. Every later row describes one item with its name, its department and its price.

Find the department whose items have the highest average price. Return the department and that average as a tuple, such as `("fruit", 3.0)`. When several departments share the highest average, return the one that appeared first in the input.

**Text form:** The first input line is an integer `n`, which counts the items and not the header. Each of the next `n` lines is `item department price`, separated by spaces. Print the result as a Python tuple.

**Signatures used here:** `highest_average_department(table)` returns the tuple. `solve_text(text)` takes the whole text input and returns the printed string.

## Examples

**Example 1 (from the source):**

```
[["item", "department", "price"],
 ["apple", "fruit", 3.5],
 ["broccoli", "vegetable", 2],
 ["banana", "fruit", 2.5],
 ["carrot", "vegetable", 1]]
```

The result is `("fruit", 3.0)`.

**Example 2 (from the source, the same data as text):**

```
4
apple fruit 3.5
broccoli vegetable 2
banana fruit 2.5
carrot vegetable 1
```

The output is `('fruit', 3.0)`.

**Example 3 (mine, a tie):** The rows are `("kiwi", "fruit", 1)`, `("leek", "vegetable", 2)` and `("fig", "fruit", 3)` under the header. Both averages are 2.0, so the result is `("fruit", 2.0)`.

**Example 4 (mine, decimal prices):** The rows are `("a", "bakery", 0.2)`, `("b", "dairy", 0.1)`, `("c", "dairy", 0.2)` and `("d", "dairy", 0.3)`. Both averages are 0.2, so the result is `("bakery", 0.2)`.

## Constraints

- The source gives $1 \le n \le 10^5$.
- The source requires the first-appearance rule for ties.

## Variants

The source shows no variants. These three are mine, for practice.

1. **Full ranking:** `department_averages(table)` returns every `(department, average)` pair, highest first. Equal averages stay in first-appearance order.
2. **Items arriving over time:** `PriceBoard` offers `add(item, department, price)`, `best()` and `averages()`. `best()` can be called after any add, and `averages()` lists departments in first-appearance order.
3. **SQL:** The table is `items(id, item, department, price_cents)`. `id` records the input order and `price_cents` is an integer. Write `TOP_DEPARTMENT_SQL`, which returns the department and its average price in currency units.

## Follow-ups

The source shows no follow-ups. These are mine, for practice.

1. How do you make sure that two equal averages are treated as equal?
2. The rows do not fit in memory, or they sit on many machines. What changes?
3. Items can also be removed or repriced. How do you keep the answer current?
4. The interviewer asks for the median price instead of the average. What changes?
5. There are millions of departments and `best()` is called after every update. What changes?

## Assumptions

Each point below is my choice, unless it says that the source states it.

- "Appeared first" means the department whose first row comes earliest. Confirm this with the interviewer.
- Averages are compared as the exact values of the decimal prices as written. A float price stands for the shortest decimal that prints it.
- The returned average is a float and is not rounded to cents.
- A price is a finite number that is zero or more. A negative value, a boolean or a string is invalid. A price too large to hold in a float is invalid too.
- A table with a wrong header, a row without three fields or no item rows raises `ValueError`.
- Department names are compared exactly, so `Fruit` and `fruit` differ.
- A repeated item row counts each time.
- In the text form, names hold no spaces and a price is ASCII digits with an optional decimal part.
- In the text form, `n` must match the number of item lines. Blank lines at the end are ignored.
