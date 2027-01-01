# h032: Boxes, keys and candies

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and tech screen, 45 minutes | **Reported:** Jun 2026 (last asked 2 Jun 2026) | **Mentions:** 1

**Source:** a reported Airbnb interview (Jun 2026). The page gives short rules and coaching notes. It shows no signature, no examples and no size limits.

## Problem

A house holds a set of boxes, and some of them lie inside other boxes. Each box contains:

- a number of candies,
- zero or more keys, where each key opens one specific box,
- zero or more child boxes.

Some boxes are open from the start and need no key. You may open any other box only after you have collected its key. You begin with one or more boxes. You keep opening boxes until nothing else can be opened. Return the largest number of candies that you can collect.

The object model is a large part of the grade. The interviewer expects an explicit `Box` class, and the class must stay separate from the code that explores the boxes. The interviewer also rewards questions about boxes and keys before you write code.

The signatures below are our choice:

- `Box(box_id, candies=0, keys=(), children=(), is_open=False)` describes one box. `keys` and `children` hold box ids.
- `max_candies(boxes, start_ids)` returns the total. `start_ids` names the boxes that you have at the beginning.

## Examples

The source gives no examples. All four examples are ours, and they follow the Assumptions section.

**Example 1:** You start with box 1.

| Box | Candies | Keys | Children | Open |
|---|---|---|---|---|
| 1 | 5 | 3 | 2, 3 | yes |
| 2 | 4 | none | none | no |
| 3 | 7 | 2 | none | no |

The answer is `16`. Box 1 gives the key for box 3, and box 3 gives the key for box 2, which you saw earlier.

**Example 2:** You start with box 1.

| Box | Candies | Keys | Children | Open |
|---|---|---|---|---|
| 1 | 1 | 9 | 2 | yes |
| 2 | 2 | none | none | yes |
| 9 | 50 | none | none | no |

The answer is `3`. You hold the key for box 9, but you never find box 9.

**Example 3:** Box 1 is open and holds 6 candies and box 2. Box 2 is locked, and it holds 10 candies and its own key. You start with box 1, and the answer is `6`.

**Example 4:** This one uses the array form from the Variants section.

```text
status          = [1, 0, 1, 0]
candies         = [3, 8, 2, 20]
keys            = [[], [], [1], []]
contained_boxes = [[1, 2], [3], [], []]
initial_boxes   = [0]
answer          = 13
```

Boxes 0, 2 and 1 open, in that order. Box 3 is found inside box 1, but it stays locked.

## Constraints

- The source gives no limits. Our code assumes that all boxes fit in memory.
- Nesting can be deep. The tests use a chain of 20,000 boxes.
- Candy counts are integers of zero or more.
- Box ids are unique integers. They do not need to be consecutive.

## Variants

The source shows no variants. These three are ours.

1. **Full report:** `explore(boxes, start_ids)` returns an `ExplorationReport` with the candy total, the ids of the opened boxes in order, and the sorted ids of the boxes that were found but stayed locked.
2. **Keys that work from anywhere:** `max_candies_remote_keys(boxes, start_ids)` lets a key open its box even when you have not found the box. The source leaves this point open. Example 2 then gives `53`.
3. **Array input:** `max_candies_from_arrays(status, candies, keys, contained_boxes, initial_boxes)` solves the same task for the public form of the problem, LeetCode 1298. Box `i` is open when `status[i]` is 1.

## Follow-ups

The source lists no follow-ups. One reader asked whether this was a front-end question or a data structures question, and no answer was shown. The tags describe a coding question with object design. These follow-ups are our guesses at what an interviewer could ask.

1. Why does the order of opening not change the total?
2. What happens when a box contains its own key, or when boxes contain each other in a cycle?
3. How would you report which boxes stayed locked?
4. How would the design change if one key could open many boxes?
5. How would you handle new boxes that arrive while the exploration runs?
6. What changes if a key breaks after one use?

## Assumptions

1. **Finding a box:** You must have both the box and a way to open it. The source says that a box opens when it is open at the start or you hold its key, and it does not say whether you must find the box first. We follow the public form, and Variant 2 covers the other reading.
2. **Start boxes:** One line of the source mentions a single open start box, and another line allows one or more. We accept any number, including zero, which gives 0 candies. A start box may be locked.
3. **Open boxes elsewhere:** An open box that lies inside a locked box is out of reach until the outer box opens. An open box that nobody finds gives nothing.
4. **Counting once:** Each box gives its candies one time. Repeated keys, repeated children, repeated start ids and cycles change nothing.
5. **Keys:** A key is never used up. You may keep a key for a box that you have not found yet. Some locked boxes may have no key anywhere, and they stay locked.
6. **Opening order in the report:** Boxes open in the order in which they become openable. Start boxes that need no key come first, in the given order. A locked start box opens only after you collect its key. After a box opens, its keys are handled in listed order, and then its children in listed order.
7. **Bad input:** A duplicate box id, a key or child or start id that names no box, and a negative candy count raise `ValueError`. The array form also rejects unequal lengths, a status other than 0 or 1, and negative indices.
