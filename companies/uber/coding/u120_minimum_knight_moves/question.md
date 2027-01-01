# u120: Fewest knight moves on an endless board

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: SWE | level: untagged | round: online assessment | reported month: Mar 2026 (last asked 28 Mar 2026) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Mar 2026). A full question page was available, and it lists no related reports. Parts of the answer are reused from the databricks bank (t023), which asks the question on a board with edges.

## Problem

A chess board has no edges, so its coordinates run over all integers, negative ones included. A knight stands on the square `(0, 0)`.

One knight move shifts the knight by two squares along one axis and by one square along the other axis. This gives eight possible moves from every square.

Given two integers `x` and `y`, return the fewest moves that take the knight to the square `(x, y)`. A route always exists.

Write `min_knight_moves(x, y) -> int`.

## Examples

Examples 1 to 4 come from the source. The others and the reasons are mine.

| # | `x` | `y` | Result | Reason |
|---|---|---|---|---|
| 1 | 2 | 1 | 1 | This is a single knight move. |
| 2 | 5 | 5 | 4 | No route has fewer moves. |
| 3 | 0 | 0 | 0 | The knight is already there. |
| 4 | 1 | 1 | 2 | One route goes through `(2, -1)`. |
| 5 | 1 | 0 | 3 | A neighboring square takes three moves. |
| 6 | 2 | 2 | 4 | No two moves add up to this target. |
| 7 | -2 | -1 | 1 | The target may have negative coordinates. |

## Constraints

These come from the source.

- `-300 <= x, y <= 300`
- `0 <= |x| + |y| <= 300`

## Variants

The source lists no variants. These three are mine.

1. **Blocked squares:** The knight may not land on the squares in `blocked`, which is a finite list. It may jump over them. Write `min_knight_moves_with_blocked(x, y, blocked)`, which returns `-1` when no route exists. For the target `(1, 1)`, blocking `(2, -1)` keeps the answer at 2. Blocking `(2, -1)` and `(-1, 2)` raises it to 4.
2. **Huge coordinates:** The coordinates can be as large as $10^{18}$ in size. Write `min_knight_moves_huge(x, y)`. For `(2 * 10**18, 0)` the answer is `10**18`.
3. **Show the route:** Return the squares of one shortest route, with `(0, 0)` first and the target last. Write `shortest_knight_route(x, y)`. Any shortest route is accepted.

## Follow-ups

The first one comes from the source. The others are mine.

1. The target is far away. How can you look at far fewer squares and still be sure of the answer?
2. Why is your answer the smallest number of moves?
3. Many queries arrive, all from `(0, 0)` and all inside the source's limits. What do you precompute?
4. What changes when each landing square has its own cost?
5. What changes when the board has edges?
6. What changes when the piece moves by `(p, q)` squares and no longer by `(1, 2)`?

## Assumptions

- **Order of the coordinates:** The moves are symmetric, so swapping `x` and `y` does not change the answer.
- **Bad input:** A coordinate that is not an integer raises `ValueError`. Booleans and floats are not accepted.
- **Limits:** The code does not enforce the limits of 300. `min_knight_moves` becomes slow for targets that are much farther away.
- **Blocked start or target:** The result is `-1` when `(0, 0)` or the target is blocked, even when they are the same square.
- **Blocked list:** It may repeat a square. Each entry is a tuple or a list of two integers, and anything else raises `ValueError`.
- **Jumping:** Only the landing square matters.
