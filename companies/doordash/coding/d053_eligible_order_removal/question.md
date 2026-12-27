# d053: Remove eligible orders one at a time until none qualifies

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level untagged | round phone screen, Code Craft, 60 minutes | reported Dec 2025 | difficulty medium | mentions 1

The source is a reported DoorDash interview (Dec 2025). Only a short summary was available.

## Problem

You receive an ordered list of orders and an eligibility rule. The rule says whether one order qualifies right now.

Repeat the following steps. Pick an order that qualifies, append it to the output, and remove it from the list. The orders on both sides of it now touch each other, so one of them may newly qualify. Stop when no remaining order qualifies.

Return the removed orders in the order you removed them.

Write `removal_order(orders, eligible)`. The function `eligible(left, order, right)` receives an order and its current neighbors. A missing neighbor is `None`. When several orders qualify, remove the one that is closest to the front of the list.

## Examples

The source showed no examples. All examples below are mine.

Rule A: an order qualifies when its number is strictly larger than the number of every current neighbor. A lone order qualifies.

| Input | Output | Left over |
|---|---|---|
| `[1, 3, 2, 5, 4]` | `[3, 5, 4, 2, 1]` | `[]` |
| `[3, 2, 1, 5]` | `[3, 2, 5, 1]` | `[]` |
| `[2, 2]` | `[]` | `[2, 2]` |
| `[]` | `[]` | `[]` |

Rule B: an order qualifies when at least one current neighbor is within distance 1 of it.

| Input | Output | Left over |
|---|---|---|
| `[1, 2, 9]` | `[1]` | `[2, 9]` |
| `[0, 1, 2]` | `[0, 1]` | `[2]` |

## Constraints

- The list can hold 0 or more orders. No order is `None`.
- The rule depends only on the three values it receives, and it has no side effects.
- A removal can make a neighbor start to qualify. It can also make a neighbor stop qualifying.
- The rule may be expensive. The goal is a number of rule calls that grows linearly with the number of orders.

## Variants

The source says that other interviewers use other eligibility rules with the same structure. It names a distance threshold and time-window adjacency, without definitions. The exact definitions below are mine.

1. **Distance rule:** `within_distance(limit)` builds Rule B with distance `limit`. A gap equal to `limit` counts. An order with no neighbor does not qualify.
2. **Time-window rule:** `inside_time_window(window)` builds a rule over ready times. An order qualifies when every current neighbor is at most `window` away. A lone order qualifies.
3. **Longest waiting first (mine):** `removal_order_longest_waiting(orders, eligible)` removes the order that has waited longest since it started to qualify.
4. **Smallest key first (mine):** `removal_order_by_key(orders, eligible, key)` removes the qualifying order with the smallest `key(order)`.

## Follow-ups

1. The source asks you to improve the quadratic rescan to linear time.
2. What changes if a removal can make a neighbor stop qualifying? (mine)
3. Does the choice among qualifying orders change which orders are left over? (mine)
4. What changes if the rule looks at two orders on each side? (mine)
5. What changes if new orders arrive while you remove others? (mine)

## Assumptions

- **Rule shape:** The rule sees one order and its two current neighbors. The source leaves the rule open.
- **Choice among several:** The base function removes the qualifying order closest to the front. The source does not specify this.
- **Stopping:** The process stops when nothing qualifies. Orders can be left over, and they are not returned.
- **Losing eligibility:** An order is removed only if it qualifies at the moment of removal. The source does not discuss this case.
- **Ties and ends:** A distance equal to the limit or window counts. A missing neighbor is ignored by both built-in rules.
- **Bad input:** A `None` order raises `ValueError`. A negative or not-a-number limit or window raises `ValueError`.
- **Duplicates:** Equal orders are separate entries. Each one can be removed once.
- **Longest waiting:** Orders that qualify at the start wait in list order. After a removal, the left neighbor joins the line before the right neighbor. An order keeps its place while it is in line. If it does not qualify when its turn comes, it leaves the line and may join again later at the end.
- **Smallest key:** Equal keys are broken by position, with the front first. The key of an order never changes.
