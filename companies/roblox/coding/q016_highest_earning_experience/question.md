# q016: Experience with the highest running profit

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE | level: untagged | round: untagged, 45 minutes | reported month: untagged | mentions: 1 | difficulty: untagged, about medium

**Source:** This is a reported Roblox interview (month not given). Only a short summary was available. It gives the two operations and what a query returns. The class interface, the limits, all examples, all variants and all follow-ups below were written for this bank.

## Problem

Roblox players spend money inside many experiences. Your program receives a stream of operations and must always know which experience has earned the most so far.

Write a class `ProfitTracker` with these operations.

- `ProfitTracker()` starts with no experiences.
- `update(name: str, delta: int) -> None` adds `delta` to the running profit of the experience `name`. A name that has not been seen before starts from 0. The delta may be negative, for example after a refund.
- `top() -> Optional[str]` returns the name of the experience whose running profit is the largest at that moment. It returns `None` when there is no experience yet. When several experiences share the largest profit, it returns the name that comes first in string order.

Updates and queries can arrive in any order, and both are frequent.

For automated checks, `run_operations(operations)` starts with an empty tracker and takes a list of operations. Each one is `["update", name, delta]` or `["top"]`. It returns the answers of the `top` operations in order.

## Examples

All of these examples were written for this bank. The source shows none.

**Example 1 (the leader changes):**

```text
update("Obby", 50)
update("Tycoon", 70)
top()  -> "Tycoon"      Tycoon 70, Obby 50
update("Obby", 30)
top()  -> "Obby"        Obby 80, Tycoon 70
update("Obby", -40)
top()  -> "Tycoon"      Tycoon 70, Obby 40
```

**Example 2 (an empty tracker and negative totals):**

```text
top()  -> None
update("Maze", -5)
top()  -> "Maze"
update("Race", -2)
top()  -> "Race"        Race -2, Maze -5
```

**Example 3 (ties):**

```text
update("Pets", 10)
update("Pet", 10)
top()  -> "Pet"         both have 10, and "Pet" comes first
update("Zoo", 0)
update("Pet", -10)
update("Pets", -10)
top()  -> "Pet"         all three have 0
```

**Example 4 (variant 1, `ProfitBoard`):** The totals are a = 5, b = 9, c = 5 and d = 1.

```text
top_k(3)   -> ["b", "a", "c"]
remove("b")
top_k(10)  -> ["a", "c", "d"]
```

**Example 5 (variant 4, `WindowedProfitTracker(10)`):**

```text
update(0, "a", 100)
update(4, "b", 30)
top(9)   -> "a"
top(10)  -> "b"         the update at time 0 has left the window
top(14)  -> None
```

## Constraints

The source gives no limits. This bank uses the following working limits.

- There are up to 200,000 operations and up to 100,000 different names.
- Names are non-empty strings of at most 50 characters.
- Each delta is an integer between $-10^9$ and $10^9$. Totals are exact integers.
- Scanning every experience on every query is too slow at this size.

## Variants

The source reports no variants. These were written for this bank as likely extensions.

1. **Top k and removal:** `ProfitBoard` has the same `update` and `top`. It adds `total(name)`, `remove(name)` and `top_k(k)`, which returns the best `k` names in order under the same tie rule. A removed experience may come back later and then starts again from 0.
2. **Limited memory:** The service runs for months, and some periods have many updates and no query. After every call on `ProfitBoard`, the number of records kept for queries (`record_count()`) must be at most twice the number of present experiences.
3. **No slow call:** `SteadyProfitTracker` has the same contract as `ProfitTracker`. It serves a caller that cannot accept a single slow query, even when the average query is fast.
4. **Recent profit only:** `WindowedProfitTracker(window)` has `update(time, name, delta)` and `top(time)`. A query counts only the updates at times `u` with `time - u < window`. An experience with no update in the window does not take part.

## Follow-ups

The source reports no follow-ups. These were written for this bank.

1. What gets simpler when no delta is ever negative?
2. How does the answer change if a tie should go to the experience that reached the total first?
3. Many threads call `update` and `top` at the same time. What do you lock?
4. The stream is too large for one machine. How do you split the work and still answer `top`?
5. The stream may deliver the same update twice. How do you keep the totals right?
6. How would you test this class?

## Assumptions

1. **Delta sign:** A delta may be negative, zero or positive. The summary speaks of changes to a running profit and does not exclude losses. Confirm this first, because it decides how hard the problem is.
2. **Tie rule:** Equal totals go to the smaller name under Python string comparison. That comparison is by code point, so `"Z"` comes before `"a"`, and `"Pet"` comes before `"Pets"`.
3. **Empty tracker:** `top()` returns `None` before the first update. It does not raise an error.
4. **Zero or negative leader:** An experience with a total of zero or less still counts, and it can be the answer.
5. **Zero delta:** A zero delta on a new name creates the experience with a total of 0. On a known name it changes nothing.
6. **Numbers:** Deltas are integers, such as whole Robux or cents. A float, a Boolean or any other type raises `ValueError`. The code does not enforce the size limit.
7. **Names:** An empty name or a value that is not a string raises `ValueError`. Case matters, and the code does not enforce the length limit.
8. **Failed calls:** A call that raises an error leaves the tracker unchanged.
9. **Queries:** A query never changes any total, so two queries in a row give the same answer.
10. **Unknown names in variant 1:** `total` and `remove` raise `ValueError` for a name that is not present.
11. **Top k size:** `k` must be an integer of at least 1. A larger `k` than the number of experiences returns all of them, and an empty board returns `[]`.
12. **Window edge:** An update at time `u` has expired at time `u + window` exactly. The window must be an integer of at least 1.
13. **Window clock:** Times are integers and never go down across `update` and `top` calls. Equal times are fine, and an earlier time raises `ValueError`.
