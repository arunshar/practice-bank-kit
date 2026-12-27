# h037: Inventory order allocator with the oldest batches first

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level mid level | difficulty untagged | frequency untagged | round virtual onsite, coding round | reported Aug 2026 | mentions 1

**Source:** This is a reported Airbnb interview (Aug 2026). The candidate remembered only a few lines: an order quantity and the existing stock are passed in, the early stock must be used first, and the output carries reference ids. The source page expands those lines into a full statement with a line format, limits and one example. The report does not confirm that the interview used that exact format.

## Problem

One customer order asks for `quantity` units of a product. The warehouse holds that product in batches. Each batch has a unique `reference_id` and a number of available units, and the batches are given from the oldest to the newest.

Fill the order from the oldest stock first. A newer batch may be touched only when every older batch is used up. Report how many units come from each batch that you use. If the whole stock is too small, use all of it and report how many units are still missing.

Write two functions:

1. `allocate_order(quantity, batches)` takes a list of `(reference_id, available)` pairs. It returns the pair `(allocations, unfulfilled)`. The first part is a list of `(reference_id, allocated)` pairs in the order of allocation, and the second part is the number of missing units.
2. `run_order(text)` does the same job for the line format of the source, and it returns the text to print.

The line format is:

- Line 1 holds the order quantity `Q`.
- Line 2 holds the number of batches `N`.
- Each of the next `N` lines holds `reference_id quantity`, from the oldest batch to the newest.
- The output has one line `reference_id allocated_quantity` for each batch that is used.
- When the stock is too small, one last line `UNFULFILLED remaining_quantity` follows.
- Nothing is printed when `Q` is 0.

## Examples

**Example 1 (from the source):**

```
input
12
3
A 5
B 10
C 8

output
A 5
B 7
```

Batch A gives all 5 units, batch B gives the other 7, and batch C is not touched. The function call `allocate_order(12, [("A", 5), ("B", 10), ("C", 8)])` returns `([("A", 5), ("B", 7)], 0)`.

The next examples were written for this bank.

| Quantity | Batches | Result |
|---|---|---|
| 30 | A 5, B 10, C 8 | `([("A", 5), ("B", 10), ("C", 8)], 7)`, and the text ends with `UNFULFILLED 7` |
| 5 | A 5, B 10 | `([("A", 5)], 0)` |
| 4 | A 0, B 10 | `([("B", 4)], 0)` |
| 0 | A 5 | `([], 0)`, and the text is empty |
| 3 | no batches | `([], 3)`, and the text is `UNFULFILLED 3` |

## Constraints

These limits come from the source.

- $0 \le Q \le 10^{18}$
- $0 \le N \le 2 \times 10^5$
- Each batch quantity is between 0 and $10^{18}$.
- Each `reference_id` is unique and contains no spaces.

## Variants

The source shows no variants. A list of coding problems on the source has the same question under a shorter title, with no added detail. These three variants were added for this bank, and `solution.py` implements all of them.

1. **All or nothing:** The customer refuses a partial shipment. `allocate_order(quantity, batches, all_or_nothing=True)` allocates nothing when the stock is too small, and it then reports the full quantity as missing. With the batches of Example 1, a quantity of 30 gives `([], 30)`.
2. **Batches in any order:** Each batch is `(reference_id, available, received_at)` and the list is not ordered. Write `allocate_unordered(quantity, batches)`. For example, a quantity of 12 with `[("C", 8, 30), ("A", 5, 10), ("B", 10, 20)]` gives `([("A", 5), ("B", 7)], 0)`.
3. **Many orders over time:** Write a class `OrderAllocator(batches=())` that keeps the stock between calls.
   - `receive(reference_id, available)` adds a batch that is newer than all earlier ones.
   - `allocate(quantity, all_or_nothing=False)` fills one order, removes those units from the stock, and returns the same pair as above.
   - `total_available()` returns the number of units left.
   - `remaining_batches()` returns the `(reference_id, available)` pairs that still hold units, from the oldest to the newest.

   With the batches of Example 1, `allocate(12)` gives `([("A", 5), ("B", 7)], 0)`. A second `allocate(12)` then gives `([("B", 3), ("C", 8)], 1)`.

## Follow-ups

The source shows no follow-ups, and the real round may have had some. Later readers asked whether the question is as simple as it looks, and nobody answered. These questions were added for this bank as likely next steps.

1. Is there a hidden difficulty here, or is the problem as simple as it looks?
2. What goes wrong with such large quantities in a language with 64-bit integers, or in JavaScript?
3. How would you answer many "what if the order were this large" questions against one fixed stock?
4. A customer cancels an order. How do you put the units back?
5. Two orders arrive at the same time on different servers. How do you stop them from taking the same units?
6. How would you do this for many products, or for batches that expire?

## Assumptions

- **Order of the input:** In the base problem the list order is the age order, and the first batch is the oldest. No dates are given.
- **Exact fit:** An order that ends exactly at the end of a batch does not touch the next batch, and nothing is reported as missing.
- **Zero allocations:** A batch with 0 units is skipped and gets no output line. This follows the rule that only used batches are printed.
- **Zero order:** A quantity of 0 gives an empty result, and the batches are still checked for validity.
- **Equal times:** In the second variant, batches with the same `received_at` keep their input order. `received_at` is any integer, and it may be negative.
- **Bad values:** A quantity that is negative or is not an integer raises `ValueError`, and `True` and `False` do not count as integers. An id that is empty, is not a string or contains whitespace raises `ValueError`. A repeated id also raises `ValueError`.
- **Ids in the class:** An id stays taken after its batch is used up, because it must remain traceable. A failed call leaves the stock unchanged.
- **Upper limits:** The code does not reject values above $10^{18}$.
- **Text input:** Numbers use only the ASCII digits 0 to 9, with no sign. The number of batch lines must equal `N`, and blank lines are accepted only at the end. Anything else raises `ValueError`. Input that is completely blank gives an empty result, as in the source.
- **Text output:** Lines are joined with a newline, and there is no newline after the last one.
- **The word UNFULFILLED as an id:** The source does not forbid it. The text output would then be ambiguous, but the function result would not, so the code accepts it.
- **Input data:** The functions do not change the lists that the caller passes in.
