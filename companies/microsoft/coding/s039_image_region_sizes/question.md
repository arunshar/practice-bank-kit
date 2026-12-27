# s039: Sizes of connected foreground regions in a binary image

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Microsoft interview (Sep 2026). The full question write-up was available. It gives the task, the signature, one follow-up and short notes, but no worked examples and no size limits.

**Round note:** The same problem came up in two rounds of one loop. It was the coding half of a round that began with behavioral questions, and it also followed a resume discussion in another round.

## Problem

An image is a rectangular matrix of 0s and 1s. A 1 is a foreground pixel and a 0 is a background pixel.

Two foreground pixels are neighbors when they share a side, so a pixel has at most four neighbors. Pixels that meet only at a corner are not neighbors. A region is a largest possible group of foreground pixels in which you can go from any pixel to any other through neighbors.

Return the number of pixels in every region. Read the image from top to bottom, and read each row from left to right. The sizes must follow the order in which this reading first meets each region.

The signature in the source is `int[] GetRegionSizes(int[][] image)`. In Python, write `get_region_sizes(image)`, which returns a list of integers.

## Examples

The source shows no examples. All of these are mine, and the tests check each one.

| Image (rows from top to bottom) | Answer | Reason |
|---|---|---|
| `001`, `101`, `101`, `110` | `[3, 4]` | The right region is met first, in row 0. The left region is met in row 1. |
| `101`, `111` | `[5]` | The two arms join in the second row, so there is one region. |
| `10`, `01` | `[1, 1]` | The pixels meet only at a corner. |
| `111`, `111` | `[6]` | The whole image is one region. |
| `00`, `00` | `[]` | There is no foreground. |
| an image with no rows | `[]` | There are no pixels. |

## Constraints

- The matrix is rectangular, and every value is 0 or 1.
- The source gives no limit on the size. Its follow-up asks about large images.

## Variants

The first variant comes from the preparation advice in the source. The other two are mine.

1. **Self-calling version:** Write the search as a function that calls itself. Implement `get_region_sizes_small(image)`, which accepts at most `SMALL_IMAGE_PIXELS` pixels and raises `ValueError` for a larger image. The answers match `get_region_sizes`.
2. **Corners also join pixels:** A pixel now has up to eight neighbors. Implement `get_region_sizes_with_corners(image)`. The image `10`, `01` now gives `[2]`.
3. **Rows arrive one at a time:** The image is too large to hold in memory, and an iterator supplies its rows from top to bottom. Implement `get_region_sizes_from_rows(rows)`, which returns the same list after the last row.

## Follow-ups

The first follow-up comes from the source, and the others are mine.

1. What is wrong with a recursive depth-first search, and how would you fix it?
2. Why do the sizes come out in the required order without a sort?
3. May you change the input image, and what would that save?
4. How would you return the sizes when the image is split over many machines?
5. Which tests would you write first?

## Assumptions

1. **Touching rule:** Pixels join only through a shared side. A corner touch does not join them, except in Variant 2. Opposite edges of the image do not connect.
2. **Empty input:** The source names the empty image as a test but gives no answer for it. An image with no rows, or with rows of length 0, returns `[]`.
3. **No foreground:** The answer is `[]`.
4. **Equal sizes:** Every region gets its own entry, so equal sizes repeat. Order depends only on the first pixel of each region.
5. **Bad input:** Rows of different lengths raise `ValueError`. So does any value other than the integers 0 and 1, which includes `True`, `1.0`, `"1"` and `-1`.
6. **Input changes:** The functions do not change the image.
7. **Small limit:** `SMALL_IMAGE_PIXELS` is 400. This is my choice, and it stays below the default Python recursion limit of 1000.
8. **Rows variant:** The width is the length of the first row. The iterator is read once. The answer may grow with the number of regions, so only the image itself must stay out of memory.
