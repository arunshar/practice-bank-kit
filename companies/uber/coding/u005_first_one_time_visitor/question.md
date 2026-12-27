# u005: First visitor who has come exactly once

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level untagged, round phone screen (60 minutes, object-oriented design), reported May, Jun and Jul 2026, medium difficulty, medium frequency, 3 mentions. The source is a reported Uber interview (Jul 2026).

## Problem

A website receives customer visits one at a time, and the same customer can visit many times. Design a class that keeps up with this stream and supports two operations at any moment:

- `visit(customer_id)` records one visit by that customer.
- `firstUniqueVisitor()` considers only the customers who have visited exactly once so far. Among those, it returns the one whose visit came earliest. When there is no such customer, it returns a value that means "nobody".

The reference class is `VisitorTracker()`, and its value for "nobody" is `None`.

## Examples

**Example 1 (from the source):**

| Call | Result | Reason |
| --- | --- | --- |
| `visit(7)`, `visit(3)`, `visit(7)` | | |
| `firstUniqueVisitor()` | 3 | Customer 7 came twice, and customer 3 came once. |
| `visit(3)` | | |
| `firstUniqueVisitor()` | `None` | Both customers came twice. |

**Example 2 (mine):**

| Call | Result |
| --- | --- |
| `firstUniqueVisitor()` | `None` |
| `visit(1)`, `visit(2)`, `visit(3)`, `visit(2)` | |
| `firstUniqueVisitor()` | 1 |
| `visit(1)` | |
| `firstUniqueVisitor()` | 3 |
| `visit(1)` | |
| `firstUniqueVisitor()` | 3 |

## Constraints

- Both operations must take $O(1)$ amortized time.
- `firstUniqueVisitor()` must not scan the customers.
- The source gives no size limits for this form. Assume a long stream with calls of both kinds in any mix.

## Variants

1. **A queue of integers (from the source):** Write `FirstUnique(nums)`, which starts with the integers of `nums` in order.
   - `showFirstUnique()` returns the first value that occurs exactly once in the queue, or -1 when there is none.
   - `add(value)` appends one value.
   - The source suggests that you confirm these limits: `1 <= nums.length <= 10^5`, `1 <= nums[i], value <= 10^8`, and at most `5 * 10^4` calls in total.
   - The source gives this sequence. The start `[2, 3, 5]` shows 2. After `add(5)` it still shows 2. After `add(2)` it shows 3. After `add(3)` it shows -1.
2. **A named data structure (from the source):** A newer phone screen asks for the same two operations and tells you to build them on a doubly linked list. The list holds only the customers who are unique right now, and an ID leaves it at the second visit.

## Follow-ups

All three follow-ups come from the source. The interfaces are mine, so that you can practice them in code.

1. **Scale:** What changes at 10 million visits per second? The source expects a sketch of 2 to 3 minutes. For practice, write `ConcurrentVisitorTracker`, which has the same methods as `VisitorTracker` and accepts calls from many threads.
2. **Persistence:** How do you keep the data across a restart? For practice, write `DurableVisitorTracker(folder)`.
   - `visit(customer_id, event_number)` and `delete_customer(customer_id, event_number)` return `True` for a new event and `False` for a repeated one.
   - `firstUniqueVisitor()` works as before.
   - `compact()` shrinks the stored files without changing any answer, and `close()` releases them.
   - A new object on the same folder continues from the last event that returned, even when `close()` was never called.
3. **Deletion:** How do you delete a customer? For practice, add `delete_customer(customer_id)`. It returns `True` if the customer had at least one visit, and `False` otherwise.

## Assumptions

- **Nobody qualifies:** The source allows null or a sentinel. `firstUniqueVisitor()` returns `None`, and `showFirstUnique()` returns `NO_UNIQUE`, which is -1. An empty stream follows the same rule.
- **Valid IDs:** A customer ID is an `int` that is 0 or larger. A value in `FirstUnique` is an `int` that is 1 or larger. Anything else, including a `bool`, raises `ValueError`, and the object does not change.
- **Limits:** The code does not enforce the upper limits of variant 1. It also accepts an empty `nums`.
- **Meaning of unique:** The count covers all visits since the object was created or since the customer was deleted. A second visit ends uniqueness for good, unless the customer is deleted.
- **Ties:** Calls happen one after another, so two customers never share an arrival position. When calls from two threads overlap, either order is valid.
- **Reading:** A query does not remove the answer, so two queries in a row give the same result.
- **Deletion:** A delete erases the whole history of that customer. A later visit counts as a first visit and joins at the end of the order.
- **Event numbers:** They are integers that are 0 or larger, and one ordered sender assigns them in rising order. Gaps are allowed. A number that is not above the last recorded one is a repeat, and the object ignores it.
- **Durability:** One process with one thread owns the folder, and the folder already exists. When a write raises `OSError`, the answers do not change and the sender may send the same event again. The record may still have reached the disk. If the program restarts first, the event may then count already, and the repeat returns `False`.
