# i019: Put boxes into the warehouse

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer (SWE) | **Level:** not tagged | **Round:** phone screen, 60 minutes | **Reported month:** Jun 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Pinterest interview (Jun 2026). The page names LeetCode 1564 and gives only a short outline of the task. The interviewer's exact words, the input limits and the function signatures are not known.

## Problem

A warehouse is a row of rooms, and `warehouse[i]` is the height of room `i`. The only door is on the left, next to room 0. You also have a set of boxes, and `boxes[j]` is the height of box `j`. All heights are whole numbers.

You push boxes in from the left, one at a time and in any order you like. A box can enter or pass a room only when the box is no taller than that room. Each room holds at most one box, and a box cannot pass a room that already holds one. You may leave rooms empty and boxes outside.

Write `max_boxes(boxes, warehouse)`, which returns the largest number of boxes that you can put inside.

## Examples

These examples are mine, because the source prints no worked example for this part. The last column is for Variant 1.

| `boxes` | `warehouse` | `max_boxes` | Largest total height |
|---|---|---|---|
| `[2, 5, 3, 1]` | `[4, 6, 2, 3]` | `3` | `6` |
| `[1, 2, 3]` | `[3, 3]` | `2` | `5` |
| `[1, 2, 3]` | `[2, 3]` | `2` | `3` |
| `[4]` | `[5, 3, 6]` | `1` | `4` |
| `[9, 8]` | `[3, 5]` | `0` | `0` |

In the first row, the box of height 5 cannot pass room 0. In the third row, the box of height 3 cannot pass room 0 either, although room 1 is tall enough for it.

## Constraints

- The source says that heights are integers and gives no limits.
- I assume up to 100,000 boxes and 100,000 rooms, and heights from 1 to 1,000,000,000.

## Variants

1. **Total height (from the source):** Write `max_total_height(boxes, warehouse)`, which returns the largest possible sum of the heights of the boxes inside.
2. **Usable heights given directly (from the source's practice case):** Write `max_total_from_capacities(boxes, capacities)`. Each entry of `capacities` is the tallest box that one room can receive, with the path to that room already taken into account. The entries come in any order. For boxes `[1, 2, 3]` and capacities `[2, 3]` the answer is `5`. The source gives this input without an answer, so I worked out the `5`.
3. **Rooms offered one at a time (based on a note in the source):** Write a class `RoomFeed(boxes)`. Its method `offer(capacity)` gives one unused box to a new room and returns the height of that box, or `None` when no unused box fits. Its method `total()` returns the sum so far. A box cannot be moved later, and `total()` must be the largest possible sum for the capacities offered so far.
4. **A packing plan (mine):** Write `placement_plan(boxes, warehouse)`, which returns `(box height, room index)` pairs in the order in which a worker pushes the boxes. The plan must reach the largest total height.
5. **Two doors (mine, a known sequel to the public problem):** Write `max_boxes_two_doors(boxes, warehouse)`, where each box may enter from the left or from the right. For boxes `[4, 4, 1]` and warehouse `[5, 1, 4]` the answer is `3`, and one left door allows only `2`.

## Follow-ups

The first four come from the source, and the others are mine.

1. Now maximize the total height of the boxes inside. What changes?
2. Prove that replacing a chosen box with a smaller one that fits cannot raise the total height.
3. What does your code do when every box is too tall for every room?
4. Compare a method that sees all the rooms first with one that handles rooms as they arrive.
5. Does a packing with the largest total height also hold the largest number of boxes? Is the reverse true?
6. The warehouse gets a second door on the right. What changes?
7. A room may now hold a stack of boxes whose heights add up to at most its usable height. What happens to the problem?

## Assumptions

1. Each room holds at most one box. The page does not say this, and it comes from the public problem that the page names.
2. A box fits when its height is equal to the room height. Only a strictly taller box is blocked.
3. Boxes cannot be stacked, turned, or moved again after they are placed.
4. You choose the push order freely.
5. An empty `boxes` or an empty `warehouse` gives `0`, and the plan is `[]`.
6. Every height and capacity is an integer of at least 1. Anything else raises `ValueError`, including `0`, a negative number, a float and a Boolean.
7. The functions do not change their input lists.
8. Several plans can reach the same total, and any valid one is accepted. Room indices start at 0.
9. In the source's practice case, `[2, 3]` lists usable heights. The same numbers read as a raw `warehouse` give a total of `3`, as the third example shows.
