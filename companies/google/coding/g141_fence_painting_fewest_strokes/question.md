# g141: Fewest brush strokes that paint a fence of uneven planks

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE (Gemini team), level not stated, round phone screen and onsite coding, 45 minutes, last asked Apr 2026, mentions 1, difficulty medium.

**Source:** a reported Google interview (Apr 2026). The page rates the frequency as a single report. It lists both the phone screen and the onsite coding round as the stage.

## Problem

A fence is a row of $n$ planks that stand side by side. Every plank is 1 unit wide, and plank $i$ has height `a[i]`. Your brush is also 1 unit wide. Each stroke costs 1, and there are two kinds.

- **Vertical stroke:** It paints one whole plank from the ground to its top.
- **Horizontal stroke:** You pick a row $h$ and a block of neighboring planks. The stroke paints row $h$ on all of them. It is legal only when every plank in the block has a height of at least $h$.

Return the smallest number of strokes that paints the whole fence. Painting a spot twice is allowed.

The function to write is `min_paint_strokes(heights: Sequence[int]) -> int`.

## Examples

Example 1 comes from the source. The others are mine.

| # | heights | output | one best plan |
|---|---|---|---|
| 1 | `[2, 2, 1, 2, 1]` | 3 | Row 1 across planks 1 to 5, row 2 across planks 1 and 2, and a vertical stroke on plank 4 |
| 2 | `[5]` | 1 | One vertical stroke |
| 3 | `[3, 3]` | 2 | Two vertical strokes, because three rows cost more |
| 4 | `[2, 0, 2]` | 2 | Two vertical strokes, because no stroke can cross the plank of height 0 |
| 5 | `[4, 1, 1, 1, 4]` | 3 | Row 1 across the whole fence, and a vertical stroke on each end |

## Constraints

- The source gives no limits. I design for $n$ up to $10^6$ and for heights up to $10^9$, so the work may not depend on the heights.
- Heights are non-negative integers.

## Variants

1. **Horizontal strokes only (mine, the same task as LC 1526):** Vertical strokes are not allowed. Write `fewest_horizontal_strokes(heights)`.
2. **A plain first version (mine):** Write `min_paint_strokes_short(heights)`. It solves the main problem, and it may assume that the fence has at most a few hundred distinct heights.

## Follow-ups

The first follow-up is from the source. The others are mine, for practice.

1. The source asks what changes when the brush has width $W$ in place of 1, and it describes this as a limit on the horizontal width. I read it as follows: a horizontal stroke covers at most $W$ neighboring planks. Write `min_paint_strokes_limited(heights, max_length)`. An exact method that is slow for many distinct heights is enough, and my tests use at most four distinct positive heights there.
2. Return the strokes themselves. Write `paint_plan(heights)`, which returns a list of `Stroke(kind, left, right, height)`.
3. A vertical stroke costs $v$ and a horizontal stroke costs $c$. What changes?
4. What is the running time of your solution on a fence whose heights rise like a staircase?

**Example for follow-up 1 (mine):** `[2, 2, 1, 2, 1]` with at most 4 planks for each horizontal stroke gives 4. The bottom row now needs two strokes, and no other plan does better.

## Assumptions

- **Height 0:** Such a plank needs no paint, and no horizontal stroke can cross it. The source does not cover this case.
- **Empty fence:** The answer is 0.
- **Bad input:** A negative height raises `ValueError`, and so does a `max_length` below 1. The code does not check that heights are integers.
- **Several best plans:** `paint_plan` may return any smallest set. Mine uses vertical strokes when both choices cost the same, which gives the source's plan in Example 1.
- **Plank numbers:** `paint_plan` counts planks from 1, as the source does.
