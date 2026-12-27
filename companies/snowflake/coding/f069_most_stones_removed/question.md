# f069: Most stones removed with same row or column

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: not reported | level: not reported | round: not reported | reported month: not reported | difficulty: untagged | mentions: 1

**Source:** a reported Snowflake interview (month not given). Only the title was available. The task below follows the well-known public form of the problem. The function names, the variants and the follow-ups are mine.

## Problem

You are given a list of stones on a flat grid. Each stone sits at an integer point `(x, y)`, and no two stones share a point.

You may take stones away one at a time. A stone may be taken away only if at least one other stone that is still on the grid has the same `x` or the same `y`. The other stone may be any distance away, and stones in between do not matter.

Write `most_stones_removed(stones)`, which returns the largest number of stones that you can take away.

## Examples

The source shows no examples. The first three come from the well-known public form of the problem, and the last three are mine.

| stones | answer | why |
|---|---|---|
| `[[0,0],[0,1],[1,0],[1,2],[2,1],[2,2]]` | 5 | One good order is (2,2), (2,1), (1,2), (1,0), (0,1). Only (0,0) stays. |
| `[[0,0],[0,2],[1,1],[2,0],[2,2]]` | 3 | (1,1) never has a partner, and one of the four corner stones must stay. |
| `[[0,0]]` | 0 | A single stone has no partner. |
| `[]` | 0 | There is nothing to take away. |
| `[[1,2],[2,1]]` | 0 | The numbers repeat, but no `x` equals an `x` and no `y` equals a `y`. |
| `[[-1,5],[-1,900],[7,900]]` | 2 | Take (-1,5) first, and then take (-1,900). |

## Constraints

The source gives no limits. The public form usually has these limits.

- `1 <= len(stones) <= 1000`
- `0 <= x, y <= 10,000`
- All points are distinct.

My working limits are wider. The code should handle an empty list, any integer coordinate and about 100,000 stones.

## Variants

The source lists no variants. These three are mine.

1. **Show the moves:** `removal_order(stones)` returns one legal sequence of removals that has the largest possible length. Any legal sequence of that length is accepted.
2. **Stones arrive one by one:** `removals_after_each_arrival(stones)` returns a list. Entry `i` is the answer to the base problem for the first `i + 1` stones. Example 1 gives `[0, 1, 2, 3, 4, 5]`.
3. **Stones have values:** `most_value_removed(stones, values)` returns the largest total value that you can take away. `values[i]` is a nonnegative integer that belongs to `stones[i]`. For stones `[[0,0],[0,1],[5,5]]` with values `[4, 9, 100]`, the answer is 9.

## Follow-ups

The source lists no follow-ups. These are mine, and they are likely ones.

1. Why does your count never exceed what a real sequence of moves can reach, and why can no sequence beat it?
2. What changes if coordinates go up to $10^9$ or can be negative?
3. What is the smallest number of new stones that you must add so that all stones but one can be taken away?
4. What changes if stones live in three dimensions and one equal coordinate is enough?
5. What would you do if stones can also be deleted by an outside event, and you need the answer after every event?
6. What would you do if the stones do not fit on one machine?

## Assumptions

- **The task itself:** Only the title is known, so I use the well-known public form.
- **Sharing a line:** Two stones are partners when their `x` values are equal or their `y` values are equal. Diagonals and near misses do not count, and distance does not matter.
- **Stones in between:** A stone between two partners does not block them.
- **Axes are separate:** An `x` of 3 has no relation to a `y` of 3.
- **Timing:** The partner must still be on the grid at the moment of the removal.
- **Repeated points:** The rules forbid two stones on one point, so a repeated point raises `ValueError`.
- **Empty input:** The answer is 0, the move list is empty and the list of answers per arrival is empty.
- **Bad input:** A stone that is not a pair of integers raises `ValueError`. A `bool` does not count as an integer.
- **Coordinate range:** Any integer is legal, and that includes negative ones.
- **Values:** `values` must have the same length as `stones`. A missing, negative or non-integer value raises `ValueError`. Zero is legal.
- **Input safety:** The functions do not change their inputs.
