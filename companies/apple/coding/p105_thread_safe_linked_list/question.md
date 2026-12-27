# p105: Linked list with concurrent insert, delete and read

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, Infra Eng | **Level:** ICT4 | **Round:** virtual onsite, the coding half of a round that opened with a behavioral prompt | **Difficulty:** hard | **Reported:** Nov 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Nov 2026). Only a short summary was available. It names the three operations and asks for thread safety. It gives no signatures, ordering rule, examples or limits.

**Round context:** The other half of the same round was a behavioral prompt about a time you simplified a system.

## Problem

Build a linked list that many threads can use at the same time. It offers three operations, `insert`, `delete` and `read`, and all three must be thread safe.

The source says nothing more, so I chose this interface for practice. Write a class `SharedList`. A new list is empty.

- `insert(value, index=0)` puts `value` into the list so that it ends up at position `index`. Position 0 is the front. An index equal to the length adds the value at the back. It returns `None`.
- `delete(value)` removes the first item from the front that matches `value`. It returns `True` if it removed an item and `False` otherwise.
- `read()` returns a new Python list of all values from front to back, as they stood at one single moment during the call.

Every call must look as if it happened all at once, at some moment between its start and its return.

You must build the linked nodes yourself. Do not store the values in a Python list, deque or other ready-made container.

## Examples

The source shows no examples. Both examples are mine.

**Example 1:** One thread makes these calls on a new list.

| Step | Call | Result | List afterwards |
|---|---|---|---|
| 1 | read() | [] | empty |
| 2 | insert("b") | None | b |
| 3 | insert("a") | None | a, b |
| 4 | insert("c", 2) | None | a, b, c |
| 5 | insert("b", 3) | None | a, b, c, b |
| 6 | delete("b") | True | a, c, b |
| 7 | delete("z") | False | a, c, b |
| 8 | insert("x", 5) | IndexError | a, c, b |
| 9 | read() | ["a", "c", "b"] | a, c, b |

**Example 2:** Four threads share one new list. Thread `t` calls `insert((t, i))` for `i` from 0 to 499. Afterwards `read()` returns 2,000 different pairs. For each thread, its pairs appear with `i` going down from front to back.

## Constraints

- The source gives no size or thread limits.
- Any Python object may be a value, including `None`, and equal values may repeat.
- A value matches when it is the same object as the argument or compares equal to it.
- A comparison of two values may be slow or may raise an error. An error reaches the caller, the list stays unchanged, and later calls still work.
- My practice rule: a slow call far down the list must not hold up work that ends before it. Suppose a `delete` is stuck while comparing the value at position `k`, and no other call is in progress. A new call to `insert(x, i)` with `i < k` from another thread must still finish.

## Variants

- **Variant 1, one call at a time (from the source):** Write `OneLockList` with the same three methods. No call makes progress on the list while another call is inside it. Then compare how much threads wait for each other in the two designs.

## Follow-ups

Follow-ups 1 to 3 come from the source, which names the topics but not the exact wording. The others are mine.

1. Why does each `insert` and `delete` hold exactly the locks that it holds?
2. How do contention and safety behave under high concurrency?
3. How does one lock for the whole list compare with one lock for each node?
4. Why can your design not deadlock?
5. How would you test it?
6. Most calls are `read`. How would you stop readers from waiting for each other?
7. Could you build the list without any lock?

## Assumptions

- **Interface:** The source writes the three names with no arguments. I chose insert by position, delete by value and read of the whole list.
- **Order:** The list keeps the order that the positions give. It is not sorted.
- **Index errors:** A negative index, a boolean or a value that is not an `int` raises `ValueError`. An index past the back raises `IndexError`. In both cases the list does not change.
- **When the index counts:** The position refers to the list as it is at the moment the call takes effect. It may differ from the list the caller read earlier.
- **Matching:** The rule is the same as in `list.remove`, so one `nan` object matches itself and does not match another `nan` object.
- **Callbacks:** A comparison must not call back into the same list. Such a call may wait forever.
- **Python build:** The code uses `threading.Lock` and does not rely on the global interpreter lock for safety.
- **Failures:** A thread is not killed in the middle of a call. Signals and `KeyboardInterrupt` between two lock steps are out of scope.
