# u027: Earliest time all riders become connected

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: untagged | round: phone screen and onsite coding | reported month: May 2026 (last asked 22 May 2026) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (May 2026). The full statement was available. The follow-up on blocks was only a short note.

## Problem

You get a log of shared rides. Each entry is `[timestamp, riderA, riderB]`, and it says that these two riders shared a ride at that time. All three fields are strings. The log is already in time order.

Two riders are connected when they shared a ride, or when a chain of shared rides links them through other riders.

Consider every rider whose name appears anywhere in the log, including riders who first appear near the end. Return the earliest timestamp at which all of them are connected to each other. Return the string `"-1"` when that never happens.

Implement `earliest_full_connection(logs)`. It returns a string.

## Examples

**Example 1 (from the source):** The answer is `"5"`. The ride at time 5 joins the last two groups.

```text
[["1","Alice","Boo"], ["2","Charlie","Dan"], ["3","Bob","Charlie"], ["4","Alice","Evel"], ["5","Bob","Alice"]]
```

**Example 2 (from the source):** The answer is `"-1"`. The groups {Alice, Boo, Evel} and {Bob, Charlie, Dan} are still apart at the end.

```text
[["1","Alice","Boo"], ["2","Charlie","Dan"], ["3","Bob","Charlie"], ["4","Alice","Evel"], ["5","Bob","Dan"]]
```

Boo and Bob are two different riders in both examples.

**Example 3 (mine):** The answer is `"9"`. A and B are connected at time 1, but C also counts and joins only at time 9.

```text
[["1","A","B"], ["2","A","B"], ["9","C","B"]]
```

## Constraints

- The log has 1 to $10^5$ entries, and each entry has exactly 3 fields.
- Every timestamp and every rider name has 1 to 20 characters.
- The two riders of one entry are different.
- The entries are sorted by strictly increasing timestamp.

## Variants

1. **Rides arrive one at a time (mine):** Build `RideStream` with `add_ride(timestamp, rider_a, rider_b)` and `answer()`. After each ride, `answer()` returns the base answer for the rides received so far. The source does not ask for this.

## Follow-ups

1. **Blocks (from the source):** The stream can also hold entries such as `["1670000541","Bob","Dan","blocked"]`, so a link between two riders can disappear. Return the earliest timestamp at which all riders are connected. Implement `earliest_full_connection_with_blocks(logs, block_is_permanent=False)`.
2. **A connection that lasts (mine):** With blocks, the riders can become connected and then split again. Return the earliest timestamp from which they stay connected until the end of the log. Implement `start_of_lasting_connection(logs, block_is_permanent=False)`.

## Assumptions

- **Timestamps:** A timestamp is a non-negative whole number written with the digits 0 to 9. The source examples fit this, but the source does not state it. The order is numeric, so `"9"` comes before `"10"`. The answer is returned exactly as it was written, including any leading zeros.
- **Ties:** Two entries never share a timestamp. Equal or decreasing timestamps raise `ValueError`, and `"5"` equals `"05"`.
- **Same moment:** An entry takes effect at its own timestamp, so the ride that completes the connection gives the answer.
- **Names:** Names are compared exactly, so `"bob"` and `"Bob"` are different riders. Accents and spaces are not normalized.
- **Empty log:** The constraints exclude it. The code returns `"-1"` because there is no timestamp to return.
- **Bad entries:** A wrong number of fields, an empty name, a field that is not a string, or a rider paired with themself raises `ValueError`. The code does not enforce the limits of $10^5$ entries and 20 characters.
- **Meaning of a block:** The source does not define it. The default is that a block removes the direct link between the two riders, and a later ride between them creates a new link. With `block_is_permanent=True`, later rides between that pair create no link. In both cases the two riders can stay connected through other riders.
- **Repeated rides:** Any number of rides between one pair makes one link, so one block removes it.
- **Block without a link:** It removes nothing. Under the permanent rule it still stops later links between that pair.
- **Riders named only in a block:** They appear in the log, so they count.
- **First or lasting:** Follow-up 1 returns the first moment of full connection, even when a later block breaks it.
- **When the log is known:** Both follow-ups receive the whole log before they answer.
