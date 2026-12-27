# g029: Connected crop arrangement on a grid

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level early-career L3 | round phone screen (first online coding round, 45 minutes) | reported Oct 2026, last asked Oct 2026 | mentions 1

Source: a reported Google interview (Oct 2026). The report tags it as medium difficulty, with grid, array and greedy tags.

## Problem

A farm field is a grid with N rows and M columns. You have K crop types, numbered 1 to K, and crop i must occupy exactly count[i] cells. The counts add up to N times M, so every cell gets exactly one crop.

Plant the field so that the cells of each crop form a single connected group. Two cells are connected when they share an edge, so the four directions up, down, left and right count, and diagonal contact does not. The problem places no rule on how different crops touch each other. Return any layout that meets these rules.

## Examples

**Example 1:** Take N = 3, M = 4 and counts [5, 4, 3]. One valid answer is the grid below. Crop 1 fills row 0 and the right end of row 1, crop 2 bends from row 1 into row 2, and crop 3 fills the rest of row 2.

```
1111
2221
2333
```

**Example 2:** Take N = 1, M = 5 and counts [2, 3]. The answer `[[1, 1, 2, 2, 2]]` works, because each crop is a run of neighbouring cells in the single row.

**Example 3 (variant shapes):** Take N = 2 and M = 3, with 1 marking garden A and 2 marking garden B. In the side-by-side layout the rows are `11222`, `11222` and `  222`. Here A is the 2 by 2 square on the left, B is the 3 by 3 square on the right, both start at the top row, and the third row holds only B cells.

**Example 4 (variant shapes):** For the same sizes in the stacked layout, the rows are `11`, `11`, `222`, `222` and `222`. Here the 2 by 2 square sits directly on top of the 3 by 3 square, and both start at the left column.

## Variants

**Two square gardens:** The planting area is now two square gardens that touch along an edge. Garden A is N by N and garden B is M by M, so the counts add up to N squared plus M squared. Every crop must still form one connected group over the combined shape, and a group may cross from one garden into the other.

## Follow-ups

**Follow-up 1:** Explain why each crop is guaranteed to be connected in your layout.

**Follow-up 2:** Extend the solution to the two-square area. The interviewer expects you to ask which edges touch and how the squares are offset before you design the walk.

**Follow-up 3:** Show how the walk handles the crossing point between the two gardens, and test a crop that straddles that crossing.

**Follow-up 4:** Test K = 1, many crops of size 1, a single row or a single column, and both layouts of the two-square area.

**Follow-up 5 (likely extension):** Is there ever an input with no valid answer? Discuss what changes for an arbitrary planting shape.

## Assumptions

**Assumptions:**

- Every count is a non-negative integer. A crop with count 0 does not appear in the output, and it counts as trivially connected.
- If the counts do not add up to the number of cells, or a count is negative, the function raises a ValueError.
- The output is a list of rows, and each cell holds a crop label from 1 to K.
- An empty grid (N = 0 or M = 0) returns an empty layout when all counts are 0.
- In the variant, "side" means A on the left and B on the right with their top rows aligned. "stack" means A on top and B below with their left columns aligned. These are the two layouts in the record.
- Mirror images of these layouts (bottom-aligned, or B on the left) are handled by flipping the output, so the code does not list them separately.
- In the variant, the output grid is the bounding box of the two squares, and a cell outside both squares holds 0.
- Any valid layout is accepted, so the answer does not need to be unique, compact or pretty.
