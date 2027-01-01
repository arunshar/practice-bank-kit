# g117: Count the evenings needed to read all chapters in order

**Metadata:** kind coding, topic two pointers and sliding window, roles SWE, level summer 2027 intern, round online assessment (problem 2 of 2), last asked November 2026, mentions 2, difficulty easy.

**Source:** a reported Google interview (Nov 2026). The mention count is the number of related discussions listed on the page. One dates from October 2026 and the other from November 2026. The page rates the frequency as low and marks the question as new. It shows no time limit. Problem 1 of the same assessment is g119.

## Problem

A reader wants to finish a book. You get two lists of whole minutes.

- `chapter[k]` is the time needed to read chapter `k`. The book has $M$ chapters.
- `evening[j]` is the time available on evening `j`. The reader has planned $N$ evenings.

The reader follows these rules.

1. Chapters are read in order, and none is skipped.
2. A chapter is started and finished on the same evening.
3. On each evening, the reader completes as many chapters as fit. A chapter is started only when the time left that evening is enough to finish it. Otherwise it waits for the next evening.

Return how many evenings pass until the book is finished. An evening on which nothing is read also counts. Return `-1` when the planned evenings are not enough.

The function to write is `evenings_needed(chapter: Sequence[int], evening: Sequence[int]) -> int`. The source gives the names of the two lists. The function name is mine.

## Examples

Examples 1 and 2 come from the source. The others are mine.

| # | chapter | evening | output | reason |
|---|---|---|---|---|
| 1 | `[3, 2, 1]` | `[2, 5, 3, 3]` | 3 | Evening 1 is too short. Evening 2 takes chapters 1 and 2, and evening 3 takes chapter 3. |
| 2 | `[5, 8, 5]` | `[9, 4, 5, 3, 8]` | -1 | Chapter 1 is read on evening 1 and chapter 2 on evening 5. Chapter 3 is never read. |
| 3 | `[4, 4]` | `[8]` | 1 | Both chapters fill the evening exactly. |
| 4 | `[1]` | `[0, 0, 1, 9]` | 3 | Two evenings have no reading time, and they still count. |
| 5 | `[2, 2]` | `[3, 1]` | -1 | The minute left on evening 1 cannot be used on evening 2. |
| 6 | `[6]` | `[5, 5, 5]` | -1 | No evening is long enough for the chapter. |

## Constraints

The source gives no limits on $M$, $N$ or the minutes. Ask for them.

## Variants

The source shows no variants. These two are mine, for practice.

1. **A chapter may continue:** The reader may stop in the middle of a chapter and go on the next evening. Write `evenings_needed_with_breaks(chapter, evening)`. Example 1 then gives 2, and example 2 gives 3.
2. **Equal evenings:** All evenings have the same length, and there are `evenings` of them. Return the shortest length in minutes that finishes the book under the base rules. Write `shortest_equal_evening(chapter, evenings)`. For `[5, 8, 5]`, the answer is 18 for one evening, 13 for two and 8 for three.

## Follow-ups

The source shows no follow-ups. These are mine, for practice.

1. Return which chapters are read on each evening. Write `reading_plan(chapter, evening)`. It returns one list of chapter indexes, counted from 0, for each evening up to the last one needed. Example 1 gives `[[], [0, 1], [2]]`. It returns `None` when the book cannot be finished.
2. Could the reader finish earlier by leaving a chapter that fits for a later evening?
3. The same long book is checked against many short schedules. Write the class `BookPlanner(chapter)` with the method `evenings_needed(evening)`.
4. What changes if the chapters may be read in any order?

## Assumptions

- **Chapter times:** Each one is an integer of at least 1. The source does not state this.
- **Evening times:** Each one is an integer of at least 0.
- **Empty book:** The answer is 0, and the plan is an empty list. The source does not show this case.
- **No evenings:** The answer is `-1` when the book has at least one chapter.
- **Equal evenings:** `evenings` is an integer of at least 1. An empty book needs 0 minutes.
- **Bad input:** A value outside these rules raises `ValueError`.
