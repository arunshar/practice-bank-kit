# f023: Closest person and cake in a ternary array

**Metadata:** kind coding | topic two pointers and sliding window | difficulty medium | roles SWE | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Snowflake interview (month not stated). Only a short summary was available, and its last sentence was cut off. The details below follow the standard form of the problem and the related page for f003, which covers the same array. The function names are my choices.

## Problem

A line of cells is given as a list of integers. Each cell holds one of three values:

- `0` is an empty cell.
- `1` is a person.
- `2` is a cake.

The distance between two cells is the difference between their indices. Write `closest_person_cake(cells)`. It returns the smallest distance between any person and any cake. It returns `-1` when the line has no person or no cake.

Interviewers often give no signature and no sample input for this kind of task, so settle both before you code. You are also expected to write your own test cases.

## Examples

The first row comes from the source, on the related page for f003. The other rows are mine.

| `cells` | Result | Reason |
|---|---|---|
| `[0, 1, 0, 0, 2, 0, 1]` | `2` | The person at index 6 and the cake at index 4 are the closest pair. |
| `[2, 0, 0, 1, 0, 2]` | `2` | The person at index 3 is closer to the cake at index 5. |
| `[2, 1]` | `1` | The two cells touch. |
| `[1, 1, 0, 0]` | `-1` | There is no cake. |

## Constraints

- The source gives no size limits. I use up to $10^6$ cells as a working size.
- An empty list is valid.
- The input does not change.
- Any number of people and cakes can appear, and the two counts can differ.

## Variants

All three variants come from the related page for f003 in the source.

1. **Nearest opposite:** Write `nearest_opposite_distances(cells)`. It returns, for each person, the distance to the nearest cake, and for each cake, the distance to the nearest person. An empty cell gives `None`. For `[0, 1, 0, 0, 2, 0, 1]` the result is `[None, 3, None, None, 2, None, 2]` (my example).
2. **Smallest total:** Give every person a different cake so that the total distance is as small as possible. This cannot be done when there are more people than cakes. Write `best_assignment(cells)`, which returns a dictionary from person index to cake index, or `None` when it cannot be done.
3. **Cake of one person:** Write `assigned_cake(cells, person)`. It returns the cake that the person at that index gets in the assignment of variant 2.

For people at `[0, 3]` and cakes at `[2, 5]`, the line is `[1, 0, 2, 1, 0, 2]`. The smallest total is 4, from the pairs `(0, 2)` and `(3, 5)`. The source gives these numbers.

## Follow-ups

Follow-up 1 comes from the source card for this question. Follow-up 2 comes from the related page. Follow-ups 3 to 6 are mine.

1. **Match the closest pair again and again:** Find the closest person and cake, add their distance to a total, and remove both from the line. The other cells keep their indices. Repeat this and return the total. You may assume that the closest pair is unique at every step. Write `closest_pairs_total(cells)`, and write `closest_pairs_first(cells)` for the `(person, cake)` pairs in the order in which they were taken. For `[1, 0, 2, 1, 0, 2]` the pairs are `(3, 2)` and then `(0, 5)`, so the total is 6. The source gives these numbers.
2. **Which objective:** Does the method of follow-up 1 give the smallest possible total? Which of the two does the interviewer want?
3. **Check the promise:** Write `closest_pair_is_always_unique(cells)`. It returns whether the promise of follow-up 1 holds for a line. For `[1, 2, 1]` the result is `False`. What can go wrong when the promise is broken?
4. **Streaming input:** The cells arrive one at a time, and you must report the smallest distance so far after each cell. What do you need to store?
5. **Large input:** The line is stored in several blocks on different machines. How do you answer the base question?
6. **Circular line:** The last cell is next to the first cell. What changes in the base question?

## Assumptions

- **One kind is missing:** The source leaves this open. `closest_person_cake` returns `-1`. In `nearest_opposite_distances`, a person or a cake with no opposite gets `-1`.
- **Touching cells:** Neighboring cells have distance 1. A person and a cake never share a cell, so distance 0 does not occur.
- **Ties in the base task:** Several pairs may share the smallest distance. Only the distance is returned, so the tie does not matter.
- **End of the matching:** The end of the source sentence was cut off. I stop when no person or no cake is left. Anyone left over adds nothing to the total. The total is 0 when no pair exists.
- **Distances after a removal:** The removed cells become empty. The line does not close up, so all distances stay the same.
- **Broken promise:** If two pairs tie, I take the smaller person index, and then the smaller cake index. The source promises that this does not happen.
- **No steps:** `closest_pair_is_always_unique` returns `True` when the line has no pair to match.
- **Which objective:** The source card asks for the closest pair each time, so follow-up 1 uses that rule. The smallest total is a separate task, in variant 2.
- **More people than cakes:** `best_assignment` returns `None` and `assigned_cake` returns `-1`. With no people, `best_assignment` returns an empty dictionary.
- **Ties in the best assignment:** Write the cakes in order of person index, and choose the smallest list. For `[1, 1, 2, 2]`, person 0 gets cake 2 and person 1 gets cake 3.
- **Bad input:** A value other than the integers 0, 1 and 2 raises `ValueError`. A boolean or a float is also rejected. In `assigned_cake`, an index that is negative, too large, or not a person raises `ValueError`.
