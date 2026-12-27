# d023: Fewest batches under a capacity and a time window

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** MLE. **Level:** PhD intern. **Round:** Code Craft coding round, 60 minutes. **Reported month:** untagged. **Mentions:** 1.

**Source:** a reported DoorDash interview (month untagged). Only a short summary was available, and its last words were cut off. The source gives the task and the two limits. Everything else on this page is marked as mine.

## Problem

You have a list of timepoints, such as `1, 3, 5, ...`. Each one is the moment when an item arrives. You also have a capacity `B` and a time window `W`.

Put every timepoint into exactly one batch. Each batch must follow two rules:

- It holds at most `B` items.
- Its latest timepoint is at most `W` time units after its earliest one.

Use as few batches as possible.

Write `batch_timepoints(timepoints, capacity, window)`, which returns the batches. Also write `count_batches(timepoints, capacity, window)`, which returns only how many there are.

## Examples

The source shows no worked example. It only lists the sample timepoints `1, 3, 5, ...`. All of these are mine.

| timepoints | B | W | batches | count |
|---|---|---|---|---|
| `[1, 3, 5, 7, 9]` | 3 | 4 | `[1, 3, 5]`, `[7, 9]` | 2 |
| `[1, 3, 5, 7, 9]` | 2 | 4 | `[1, 3]`, `[5, 7]`, `[9]` | 3 |
| `[1, 3, 5, 7, 9]` | 3 | 3 | `[1, 3]`, `[5, 7]`, `[9]` | 3 |
| `[5, 1, 3]` | 3 | 4 | `[1, 3, 5]` | 1 |
| `[2, 2, 2]` | 2 | 0 | `[2, 2]`, `[2]` | 2 |
| `[]` | 3 | 4 | none | 0 |

## Constraints

The source gives no limits. These are my working limits.

- There are 0 to 200,000 timepoints.
- Each timepoint is a whole number, and it may be negative.
- `B` is a whole number of at least 1.
- `W` is a whole number of at least 0.

## Variants

The source shows no variants. All four are mine.

1. **Live arrivals:** The timepoints arrive one at a time, in time order. Write a class `LiveBatcher(capacity, window)`. Its method `add(timepoint)` takes one arrival, `advance(now)` reports that time has passed, and `flush()` ends the stream. Each method returns the batch that it closed, or `None`. A full batch closes at once.
2. **Sizes, kept in order:** Each item is a pair `(timepoint, size)`, and `B` limits the total size of a batch. Items must leave in time order, so each batch is a run of neighbors in that order. Write `batch_sized_in_order(items, capacity, window)`, which returns the batches. For `[(0, 3), (0, 3), (0, 2), (0, 2)]`, `B = 5` and `W = 0`, it returns 3 batches.
3. **Sizes, any grouping:** The items are the same as in variant 2, but a batch may hold any items that fit. Write `count_sized_batches(items, capacity, window)` for at most 12 items. For the same input the result is 2.
4. **Own deadlines:** Each order is a pair `(ready, deadline)`. A dispatch happens at one moment and takes at most `B` orders. An order can leave at any moment from `ready` to `deadline`. Write `plan_dispatches(orders, capacity)`, which returns the fewest dispatches as pairs `(time, order_indices)`. For `[(0, 10), (1, 2), (2, 6), (9, 12)]` and `B = 2`, two dispatches are enough.

## Follow-ups

The source shows no follow-ups. All six are mine.

1. Can you find the count from simple formulas, without building the batches?
2. What changes if the input is already sorted, or if it is too large for memory?
3. In the live version, what do you do with an event that arrives late and out of order?
4. How would you split the work over many machines and still get the smallest count?
5. Is the fewest batches the right goal for a delivery or model-serving system?
6. How would you choose `B` and `W` for a model server that groups requests?

## Assumptions

1. **Return value:** The source does not say whether to return the batches or the count, so there is one function for each.
2. **Order of the input:** The source does not say that the input is sorted, so any order is accepted. The caller's list is not changed.
3. **Order of the output:** Batches are in time order, and the timepoints inside each batch go up. Several answers can share the smallest count, so the tests check the rules and the count when the grouping can differ.
4. **Touching the window:** A gap of exactly `W` is allowed. A gap of `W + 1` is not.
5. **Zero window:** With `W = 0`, only equal timepoints can share a batch.
6. **Duplicates:** Equal timepoints are separate items, and each one uses capacity.
7. **Empty input:** The result is an empty list and a count of 0.
8. **Bad values:** `ValueError` is raised for a capacity below 1, for a negative window, and for any value that is not a whole number. Booleans and floats count as bad values.
9. **Live arrivals:** A time earlier than any time already seen raises `ValueError`, and so does a bad value. The batcher is unchanged after an error. `advance(now)` closes the open batch only when `now` is more than `W` after its first item, because an item at exactly `W` could still join. After `flush()` the batcher can go on with later times.
10. **Sizes:** A size is a whole number of at least 1. A size above the capacity raises `ValueError`, because no batch can hold that item. In variant 2, items with equal timepoints keep their input order.
11. **Size limit in variant 3:** More than `MAX_ANY_GROUP_ITEMS` items raises `ValueError`.
12. **Own deadlines:** Both ends are included. A deadline before the ready time raises `ValueError`. Two dispatches may leave at the same moment. Order indices start at 0.
