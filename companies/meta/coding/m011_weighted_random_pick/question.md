# m011: Pick a random index in proportion to its weight

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE, MLE, Infra Eng | **Level:** not stated (one reply under a report guesses E5) | **Round:** phone screen and onsite coding, 40 minutes | **Difficulty:** medium | **Reported month:** Aug 2026 | **Mentions:** 4

**Source:** a reported Meta interview (Aug 2026). The problem matches LeetCode 528.

## Problem

You receive a list `w` of positive integers. Entry `w[i]` is the weight of index `i`.

Build a class that takes the list once and then answers many calls to `pick_index()`. Each call returns one index at random, and index `i` must come up with probability `w[i] / sum(w)`. The calls are independent, so one result does not change the odds of the next one.

Two more methods make the answer testable. Picture a row of tickets numbered from 0 up to `sum(w) - 1`. Index 0 owns the first `w[0]` tickets, index 1 owns the next `w[1]` tickets, and so on. `index_for_ticket(ticket)` returns the owner of one ticket, and `total` returns `sum(w)`.

The names to implement are `WeightedPicker`, `FastWeightedPicker` (first follow-up), `CityPicker` and `run_city_draws` (city variant).

## Examples

These examples come from the source:

| Input | Result |
|---|---|
| `w = [1, 3]` | index 0 has probability 1/4, and index 1 has probability 3/4 |
| `w = [1, 1, 1, 1]` | each of the 4 indices has probability 1/4 |
| cities `A 1`, `B 3`, `C 6` with tickets `0 1 3 9` | `A`, `B`, `B`, `C` |

In the city example, A owns [0, 1), B owns [1, 4) and C owns [4, 10). The source also suggests `w = [1, 3, 4, 2]` as practice for the follow-up by hand, and it gives no worked result.

These examples are mine:

- For `w = [2, 3, 5]`, tickets `0 1 2 4 5 9` belong to indices `0 0 1 1 2 2`.
- For `w = [7]`, every call returns 0.

## Constraints

- The city variant states `1 <= n, q <= 2 * 10^5`, `1 <= populations[i] <= 10^9` and `0 <= ticket < sum(populations)`.
- The other sources say only that the weights are positive integers. This entry uses the city limits for them too.

## Variants

1. **City by population:** You receive city names and a population for each city. Draw a city with probability equal to its share of the total population. Draws are with replacement, so a drawn city stays in the pool. The candidate's own report gives this version in one short line, and the source adds the full statement.
2. **City draws as text:** The source uses fixed tickets so that a grader can check the output. The input is `n`, then `n` lines of `city population`, then `q`, then one line with `q` tickets. City names contain no spaces, and a space separates each name from its population. Print the chosen city for each ticket, one per line.

## Follow-ups

These follow-ups come from the source:

1. `pick_index()` now runs millions of times on the same weights. Make each draw faster. The source says that MLE and data infrastructure interviewers ask this directly.
2. Compare your two versions. When is the faster draw worth its extra cost?

These follow-ups are mine:

3. A weight can now change between draws. What do you do?
4. The weights arrive as a stream of unknown length, and you need one draw at the end. What do you do?
5. Weights may be zero or floating point. What changes?

## Assumptions

- **Intervals:** Each interval includes its left end and excludes its right end. A ticket that equals a boundary belongs to the index on the right.
- **Bad weights:** An empty list, a zero, a negative number, a float or a boolean raises `ValueError`. A zero-length interval therefore never exists.
- **Bad tickets:** A ticket below 0, a ticket at or above the total, or a ticket that is not an integer raises `ValueError`.
- **Input list:** The class copies the weights. Later edits to the caller's list have no effect.
- **Randomness:** The constructor accepts an optional `random.Random`, so a test can fix the seed.
- **Tickets in the faster class:** `FastWeightedPicker` may choose its own number of tickets, `ticket_count`, and may order them freely. Index `i` must own exactly the share `w[i] / sum(w)` of them.
- **Repeated city names:** Each input line is its own entry, so a repeated name can win through either line.
- **Text format:** Only ASCII blanks separate fields, so a no-break space can be part of a name. Numbers use the ten ASCII digits. A malformed input raises `ValueError`. The code accepts `q = 0` and returns an empty string, although the constraints start at 1.
