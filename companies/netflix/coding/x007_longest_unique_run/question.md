# x007: Longest contiguous run without repeats

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: Software Engineer (Member, Commerce and Games) | level: L4 and L5, one report not stated | round: phone screen, coding round of about 60 minutes, part 2 | reported month: Jan 2026 and Mar 2026 | mentions: 3 | difficulty: not tagged

**Source:** reported Netflix interviews (Jan 2026 and Mar 2026). A trend guide (Apr 2026) also counts this question 3 times. Two reports have a full statement, and the January report shows only code and comments. The answer is reused from the ByteDance bank (b012) and extended.

## Problem

You receive a sequence of items, such as the shows that a member watched, in order. Find the longest contiguous block in which no item appears twice.

A block must be contiguous. You cannot skip an item in the middle to avoid a repeat.

The reports ask for the answer in three forms:

1. **Show names, length (Mar 2026):** The items are show names. The program reads a count `N` on line 1 and `N` names separated by spaces on line 2. It prints the length of the longest block.
2. **Show ids, block (Jan 2026):** The items are integer show ids in a list. The function returns the block itself as a list.
3. **Characters, length (Mar 2026):** The items are the characters of a string. The function returns the length, and the interviewer may ask for the substring.

**Functions to write:**

- `longest_unique_length(items) -> int` returns the length for a list or a string.
- `longest_unique_block(items)` returns the block itself, with the same type as the input.
- `answer_for_input(text) -> int` takes the whole program input of form 1 and returns the number to print.

## Examples

These show name examples come from the source:

| Line 1 | Line 2 | Answer | Block |
|---|---|---|---|
| `5` | `A B C A D` | 4 | `B C A D` |
| `6` | `A A A A A A` | 1 | `A` |
| `0` | (blank) | 0 | (empty) |
| `7` | `A B C D E F G` | 7 | the whole line |
| `8` | `A B C B B D E F` | 4 | `B D E F` |

The source prints 5 for the last row, with the block `C B D E F`. That is an error in the source, because those five names are not next to each other in the input.

These string examples come from the source. The blocks are mine:

| String | Answer | First longest block |
|---|---|---|
| `abcabcbb` | 3 | `abc` |
| `bbbbb` | 1 | `b` |
| `pwwkew` | 3 | `wke` |
| (empty) | 0 | (empty) |
| `dvdf` | 3 | `vdf` |

The January report shows no examples for the id form. These are mine:

| Ids | Block |
|---|---|
| `[1, 2, 2, 1]` | `[1, 2]` |
| `[1, 2, 1, 3, 4, 3]` | `[2, 1, 3, 4]` |
| `[7, 7]` | `[7]` |

## Constraints

- The number of show names is from 0 to $2 \cdot 10^5$.
- The string length is from 1 to $2 \cdot 10^5$ in the source, but one of its own sample tests uses the empty string.
- The source asks for about $O(n)$ time. This includes the work of building the returned block.
- The source gives no limit on the ids, on the name length or on the number of different items.

## Variants

The first variant comes from the source, and the other two are mine. The tests cover all three.

1. **From characters to names:** The rule moves from "no repeated character" to "no repeated name or identifier". The source gives no formal statement for each version. The functions above accept both kinds of input.
2. **Small ids:** Every id is an integer from 0 to `id_count - 1`, and `id_count` is small. Write `longest_unique_length_small_ids(ids, id_count)`, which returns the length and keeps very little extra memory.
3. **At most k copies:** Write `longest_at_most_k_copies(items, k)`. It returns the length of the longest block in which no item appears more than `k` times.

The question x021 (longest_same_show_run) covers the opposite rule, where every item in the block is the same. The January report asked it just before this one.

## Follow-ups

The first comes from the January report. The second is adapted from the part 3 discussion of a March report, and the rest are mine.

1. "Can you do better?" The January interviewer asked this after a correct answer, and the feedback asked for shorter and cleaner code. Write `longest_unique_block_alt(items)` as a second version with the same result.
2. Explain in detail what a bit mask is, and show that it can solve this problem. A March candidate described such an exchange. A later correction by the same candidate places it in part 3, which is x010 (no_shared_letters), so expect it there first.
3. The viewing events arrive in batches and never end. How do you keep the answer current? The tests use a class `LongestUniqueStream`, whose method `feed(batch)` returns the best length so far.
4. The history is spread over many machines. How do you combine partial answers?
5. Two names differ only in case or in spaces. Are they the same show?

## Assumptions

1. **Equality:** Two items are the same when Python's `==` says so, and a NaN is not a valid item. Names are case sensitive, and one character is one Unicode code point.
2. **Items:** Every item is hashable. A show id may be any integer, including zero and negative numbers.
3. **Empty input:** The length is 0, and the block is empty.
4. **Ties:** The block that starts first wins. The code in the January report does the same.
5. **Touching copies:** Two equal neighbors can never share a block, so `[7, 7]` gives a block of one item.
6. **Result:** For a list, the returned block is a new list. The input is never changed.
7. **Line 1 of the program form:** `N` uses only the digits 0 to 9, and spaces around it are allowed. A sign, any other character or an empty line raises `ValueError`.
8. **Line 2 of the program form:** Only the space separates names, and several spaces in a row count as one separator. The number of names must equal `N`, or the function raises `ValueError`. The line may be missing when `N` is 0.
9. **After line 2:** Blank lines are allowed, and other text raises `ValueError`. Both `\n` and `\r\n` end a line.
10. **Limits:** The code does not reject input that is longer than the stated limit.
11. **Small ids:** An id outside the range, a bool or a value that is not an int raises `ValueError`. A negative `id_count` also raises it.
12. **k copies:** `k = 0` gives 0, and a negative `k` raises `ValueError`.
13. **Stream:** A batch may be empty, and a block may cross batch borders.
