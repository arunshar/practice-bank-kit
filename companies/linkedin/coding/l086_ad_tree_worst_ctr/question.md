# l086: Ad hierarchy with click and impression statistics

kind: coding | topic: trees, tries and linked lists | roles: not stated | level: not stated | round: Software Engineer phone screen (from a linked post title) | reported: Nov 2026 (date of that post title, not confirmed) | mentions: 1

Source: a reported LinkedIn interview (Nov 2026).

## Problem

An advertising account is organized as a tree. A Campaign can hold AdGroups and Ads. An AdGroup can hold Ads. The leaves of the tree are Ads.

Build a data structure with three operations.

1. `add_ad_entity(node_id, parent_id)` registers a Campaign, AdGroup or Ad under its parent. A root is registered with the parent id `-`.
2. `consume_event(node_id, date, event_type)` records one `CLICK` or one `IMPRESSION` on an Ad for a date. The event also counts toward every ancestor of that Ad. Counts are kept separately for each date.
3. `get_worst_k(node_id, date, k)` looks at the Ads in the subtree of `node_id`. It returns the ids of the `k` Ads with the lowest CTR (click-through rate, clicks divided by impressions) on that date. The result is ordered by CTR from low to high, and equal CTRs are ordered by id from low to high. An Ad with no impressions on that date has CTR 0. A leaf queried directly is its own subtree. When the subtree has fewer than `k` Ads, all of them are returned.

Write the three operations as methods of a class named `AdTree`. The program form reads standard input. The first line is the number of operations `n`. Each of the next `n` lines is one of these:

```
ADD nodeId parentId
EVENT id date type
WORST nodeId date k
```

Each `WORST` line prints one line of comma-separated ids. Write `run_commands(text) -> str` for this form. It takes the whole input as one string and returns the output lines joined with newlines, without a final newline.

## Examples

**Example 1 (from the source):**

```
13
ADD C -
ADD G1 C
ADD A1 C
ADD A2 G1
ADD A3 G1
EVENT A1 2024-01-01 IMPRESSION
EVENT A1 2024-01-01 IMPRESSION
EVENT A1 2024-01-01 CLICK
EVENT A2 2024-01-01 IMPRESSION
EVENT A3 2024-01-01 IMPRESSION
EVENT A3 2024-01-01 CLICK
WORST C 2024-01-01 2
WORST G1 2024-01-01 1
```

Output:

```
A2,A1
A2
```

On that date A1 has CTR 0.5, A2 has CTR 0 and A3 has CTR 1.

**Example 2 (mine):** Continue from example 1 and ask `WORST C 2024-01-02 5`. No Ad has an event on that date, so every CTR is 0. The output is `A1,A2,A3`.

**Example 3 (mine):** Ask `WORST A3 2024-01-01 4`. A3 is a leaf, so the output is `A3`.

## Constraints

- There are at most $10^5$ nodes.
- There are at most $2 \times 10^5$ operations.
- $k \le 10^5$.

## Variants

The source shows no variant. The program form with standard input is part of the source statement. One practice version was added for this bank. Write `ReadHeavyAdTree`, a subclass of `AdTree` with the same behavior, for the case in follow-up 1.

## Follow-ups

The source shows no follow-up. These are practice questions that I added.

1. Queries on the Campaign are far more frequent than events, and `k` is small. How do you make `get_worst_k` cheaper?
2. Many threads call `consume_event` and `get_worst_k` at the same time. What can go wrong, and what do you change?
3. The query should cover a range of dates, such as the last 7 days. How do you answer it?
4. The events arrive as a stream that is too large for one machine. How do you split the work?

## Assumptions

The source does not settle these points, so each one is a stated choice.

- **Leaf:** `ADD` carries no node type. A node with no children at the time of a query counts as an Ad. An AdGroup or Campaign that is still empty therefore appears as an Ad with CTR 0.
- **Events:** An event is accepted only on a node with no children. An event on any other node raises `ValueError`.
- **Late children:** A node that already has events cannot receive a child. The call raises `ValueError`.
- **Bad ids:** An unknown node, an unknown parent, a repeated `ADD`, an empty id and the id `-` raise `ValueError`.
- **Roots:** Several roots (several Campaigns) are allowed.
- **Depth:** The tree may be deeper than three levels, and the code does not check node types.
- **Event type:** Only the exact strings `CLICK` and `IMPRESSION` are valid. Anything else raises `ValueError`.
- **Date:** A date is a non-empty string, and two dates match only when the strings are equal.
- **Zero impressions:** The CTR is 0 even if the Ad has clicks on that date.
- **More clicks than impressions:** The input is accepted, and the CTR is then above 1.
- **Ties:** Equal fractions such as 1/2 and 2/4 tie. Ids compare as plain strings, so `A10` comes before `A2`.
- **k:** `k = 0` returns an empty list, which prints as an empty line. A negative `k` raises `ValueError`.
- **Totals:** `get_stats(node_id, date)` returns `(clicks, impressions)` for any node. I added it so that the roll-up to ancestors can be observed.
- **Input:** The number of operation lines must equal `n`. Blank lines at the end are ignored. A wrong count or a malformed line raises `ValueError`.
