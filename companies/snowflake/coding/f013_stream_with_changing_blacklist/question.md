# f013: Stream filter with a changing blacklist

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round phone screen | reported Oct 2026 and Jun 2026 | mentions 2 | difficulty medium | frequency low

**Source:** a reported Snowflake interview (Oct 2026). The full question page was available. It gives the statement, one follow-up and one short trace. It gives no numeric limits, and it warns that the trace is terse.

## Problem

Integers arrive one at a time on a stream. A blacklist says which integers must be held back, and the blacklist changes while the stream is running. Build the class that connects the two.

Write a class `BlacklistStream(emit)`. The argument `emit` is a function that the class calls to send a value out.

- `process_filter(value)` flips the blacklist status of `value`. A value that is not on the blacklist goes on it, and a value that is on it comes off.
- `process_input(value)` delivers one value from the stream. If the value is not on the blacklist at that moment, the class calls `emit(value)`. Otherwise it sends nothing.

The two calls can be mixed in any order. The interviewer expects the whole class from you, and also your own test cases.

The source names the methods `processFilter`, `processInput` and `emit`. The Python names and the class names here are mine.

## Examples

**Example 1 (mine, base problem):** The first six rows are the calls of the source trace, read as flips. I added the last two rows.

| Call | Values sent |
|---|---|
| `process_filter(1)` | none |
| `process_filter(2)` | none |
| `process_input(1)` | none, because 1 is on the blacklist |
| `process_input(3)` | 3 |
| `process_filter(1)` | none, because the base class sends values only on input |
| `process_filter(3)` | none |
| `process_input(1)` | 1 |
| `process_input(3)` | none |

**Example 2 (mine, base problem):** The calls `process_input(5)`, `process_input(5)`, `process_filter(5)`, `process_input(5)`, `process_filter(5)`, `process_input(5)` send 5, 5 and 5. Only the third arrival is held back.

**Example 3 (from the source, for variant 1):** The source prints three rows, with time running from left to right.

```text
processFilter   +1   +2        -1   +3
processInput          1    3
emit                            +3   +1   -3
```

The source does not explain the columns. This table is my reading of them. A plus sign on a filter call means that the value goes on the blacklist. A plus sign on an output means that the value is visible.

| Call in variant 1 | Output |
|---|---|
| `process_filter(True, 1)` | none |
| `process_filter(True, 2)` | none |
| `process_input(1)` | none |
| `process_input(3)` | `emit(True, 3)` |
| `process_filter(False, 1)` | `emit(True, 1)` |
| `process_filter(True, 3)` | `emit(False, 3)` |

## Constraints

- The source gives no sizes. I use up to $10^6$ calls as a working size, so one call must not get slower as the history grows.
- Values are integers of any sign, and 0 is a normal value.
- The class must answer each call before the next one arrives. It cannot look ahead.

## Variants

1. **Filter edits also produce output (the follow-up in the source):** The signatures become `processFilter(boolean updateFlag, int value)`, `processInput(int value)` and `emit(boolean updateFlag, int value)`. The flag on the filter call says whether the value is added or removed, so there is no flip any more. A filter edit can now change whether an earlier input value is visible, and the class must report that change.
   - `emit(false, value)` reports that a value which already arrived has just become blocked.
   - `emit(true, value)` reports that a value which already arrived and was blocked is visible again.

   Write `BlacklistUpdateStream(emit)` with `process_filter(update_flag, value)` and `process_input(value)`. Example 3 is the source's test for it.

2. **Report how many copies change (mine):** The reader of the output keeps every copy of a value, so it must know how many copies appear or disappear. Write `BlacklistCountStream(emit)` with the same two methods as variant 1. It calls `emit(update_flag, value, copies)`. An input that passes reports 1 copy. A filter edit reports all copies that have arrived so far.

   The calls `process_input(7)`, `process_input(7)`, `process_filter(True, 7)`, `process_input(7)`, `process_filter(False, 7)` give `(True, 7, 1)`, `(True, 7, 1)`, `(False, 7, 2)` and `(True, 7, 3)`.

## Follow-ups

This one comes from the source, and variant 1 holds its full text:

1. How does the class change when filter edits must report values that already arrived?

These are mine:

2. What should happen when the same value arrives again while it is already visible?
3. The stream never ends, and memory is limited. What can you give up?
4. Several threads call `process_filter` and `process_input`. How do you keep the output correct?
5. One machine is not enough. How do you split the work?
6. The process crashes and restarts. What must be saved so that the output stays correct?
7. One update changes thousands of blacklist entries together. What should the reader see?

## Assumptions

- **Flip or signed edit:** The source describes the base filter call as a flip, but its trace has signs. The base class flips, because its call has no flag. Variant 1 uses the flag.
- **Meaning of the flag:** On `process_filter`, `True` adds the value to the blacklist and `False` removes it. On `emit`, `True` means visible and `False` means blocked. The two flags therefore have opposite signs for the same event, which matches the source trace.
- **Trace order:** The order in example 3 comes from the column positions. The source does not confirm it.
- **Which rule the trace follows:** The trace has output on filter edits, so it belongs to variant 1 and not to the base problem.
- **Input in variant 1:** A visible arrival calls `emit(True, value)`. The trace shows this for 3.
- **Meaning of "already arrived":** A value counts as arrived even when it was blocked at that moment. The trace shows this for 1.
- **Edits with no effect:** Adding a value that is already on the blacklist sends nothing, and removing a value that is not on it sends nothing.
- **Values that never arrived:** A filter edit for such a value sends nothing, but the edit still takes effect.
- **Repeated inputs:** Every visible arrival is sent again, in the base class and in both variants. A filter edit in variant 1 sends one call for each value, however many times the value arrived.
- **Blocked arrivals in variant 2:** They count as copies, so they appear in the next report that makes the value visible.
- **Input types:** A value that is not an integer raises `ValueError`, and so does a boolean. A flag that is not a boolean raises `ValueError`. An `emit` argument that cannot be called raises `ValueError`. A rejected call changes nothing and sends nothing.
- **Order of update and output:** The class updates its own state first and then calls `emit`. An error inside `emit` reaches the caller, and the state change stays.
- **Threads:** The classes serve one thread. Follow-up 4 covers more.
