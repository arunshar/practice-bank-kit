# g148: Jump game where each index can be taken for profit with a fixed jump, or skipped

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles SWE, level intern, round onsite coding (40 minutes), difficulty medium, frequency single report, reported Dec 2025 (the source shows no last-asked date, so this is the month of its related discussion), mentions 1.

**Source:** a reported Google interview (Dec 2025). The source stresses that the rules were not fully stated, so clarifying them is part of the task. The plain jump game is a different question, and g043 covers it.

## Problem

You get an array `cells`. Each entry is a pair `(jump_length, profit)`. You start at index 0. At index `i` you have two choices:

- **Take it:** You gain `profit` and land on index `i + 1 + jump_length`.
- **Skip it:** You gain nothing and move to index `i + 1`.

The jump is exact. You cannot choose a shorter one. Your path ends as soon as your position is past the last index.

Return the largest total profit. Write `max_profit(cells)`.

## Examples

The source gives no example values, so all of these are mine.

| # | cells | output | reason |
|---|---|---|---|
| 1 | `[(1, 4), (0, 5), (0, 3)]` | 8 | Skip index 0, then take 5 and 3. Taking index 0 first gives only 4 + 3 = 7. |
| 2 | `[(2, 10), (0, 3), (0, 4), (0, 5)]` | 15 | Take index 0 and land on index 3. Skipping index 0 gives only 12. |
| 3 | `[(5, 7)]` | 7 | A jump may land far past the end. |
| 4 | `[(0, -2), (0, 3)]` | 3 | Skip the loss. |
| 5 | `[(0, -2), (1, -3)]` | 0 | Skip everything. |
| 6 | `[]` | 0 | There is nothing to take. |

## Constraints

- The source gives no limits. I plan for up to $10^5$ entries.
- A jump length is an integer of at least 0. A negative one raises `ValueError`.
- A profit is any integer, so it may be negative.

## Variants

The source says that the meaning of a skip differs between versions of this question. It also warns about reading the jump as a range. These versions make both points concrete, and their exact rules are mine.

1. **Skips are limited:** You may skip at most `max_skips` times. With no skips left you must take every index that you land on. Write `max_profit_with_skip_limit(cells, max_skips)`. Example 1 gives 7 for a limit of 0 and 8 for a limit of 1. A limit of 0 also covers the reading in which a skip does not move you forward.
2. **The jump is a maximum, and there are no skips:** You must take every index that you land on, starting with index 0. From index `i` you may then move to any position from `i + 1` to `i + 1 + jump_length`. Write `max_profit_flexible_jump(cells)`. For `[(2, 10), (0, -3), (0, 4), (0, 5)]` the answer is 19, from indexes 0, 2 and 3.

## Follow-ups

The first two come from the questions that the source tells candidates to ask. The others are mine.

1. What changes if the jump is a maximum but skipping is still free?
2. Can a path visit an index twice? What if jumps could go backward?
3. Return the indexes to take as well. Write `max_profit_choices(cells)`, which returns `(total, taken)`.
4. Can you use less memory?
5. The entries arrive one at a time from the left. Can you still solve it?

## Assumptions

- **Start:** The path starts at index 0. An empty array gives 0.
- **Finish:** Any position past the last index ends the path, and it does not matter how far past it is. Skipping can always reach the end, so an answer always exists.
- **Skipping everything:** This is allowed in the base problem, so its answer is never negative. The two variants can give a negative answer.
- **Ties in `max_profit_choices`:** An index is skipped when taking it does not give a larger total. For `[(1, 4), (0, 4)]` the result is `(4, [1])`.
- **Negative limit:** `max_skips` below 0 raises `ValueError`.
