# q008: Merged byte ranges after each file chunk arrives

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** intern in the one detailed report, untagged elsewhere | **Round:** online assessment on CodeSignal, one of two problems in 50 minutes | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged, treated as medium here

**Source:** a reported Roblox interview (Sep 2026). A question page and an interview report were read. The text input form and its limits come from a version of the task that was rebuilt from the report, so they may differ from the real assessment. The hint and test case panels were closed. Opinions on the difficulty differ. One commenter found it very hard, and the candidate in the interview report finished both problems in 20 minutes.

## Problem

A file is uploaded in pieces, and the pieces can land in any order. Each piece is described by two byte positions, `start` and `end`. It delivers every byte from `start` to `end`, with both ends included.

After each piece lands, report everything received so far as a list of ranges, sorted by start. The list must be as short as it can be. Two ranges become one when they share a byte, and also when one begins right after the other stops. In the source's terms, a range joins the one before it when `start <= previous_end + 1`.

The source does not confirm a function signature. This bank uses `merged_after_each(chunks)`, which returns one snapshot per chunk, in arrival order. Each snapshot is a list of `(start, end)` tuples, and later chunks must not change it.

This bank also exposes the same behavior one chunk at a time, through a class `ChunkTracker`:

- `add_chunk(start, end)` records one chunk.
- `ranges()` returns the current merged list.
- `range_count()` returns how many merged ranges there are.
- `received_bytes()` returns how many different bytes have arrived.

## Examples

These two examples come from the source.

**Example 1:** The chunks `[1, 3]` and `[4, 6]` end up as the single range `[1, 6]`.

**Example 2:**

| chunk that arrives | snapshot after it |
|---|---|
| `(1, 3)` | `[(1, 3)]` |
| `(7, 9)` | `[(1, 3), (7, 9)]` |
| `(4, 6)` | `[(1, 9)]` |
| `(12, 12)` | `[(1, 9), (12, 12)]` |

I wrote the next example to cover more cases.

**Example 3:**

| chunk that arrives | snapshot after it | reason |
|---|---|---|
| `(20, 29)` | `[(20, 29)]` | It is the first chunk. |
| `(0, 4)` | `[(0, 4), (20, 29)]` | It arrives late but sorts first. |
| `(6, 9)` | `[(0, 4), (6, 9), (20, 29)]` | Byte 5 is missing, so the first two stay apart. |
| `(22, 25)` | `[(0, 4), (6, 9), (20, 29)]` | These bytes were already here. |
| `(5, 5)` | `[(0, 9), (20, 29)]` | One byte closes the gap. |
| `(8, 40)` | `[(0, 40)]` | It overlaps the first range and covers the second. |

## Constraints

- The question page says that the input limits are not known.
- The rebuilt version gives $1 \le N \le 2 \cdot 10^5$ chunks and $0 \le start \le end \le 10^9$.
- One snapshot is due after every chunk.

## Variants

1. **Text input and output (from the source):** The first line holds `N`, and each of the next `N` lines holds `start end`. Print one line per chunk. Write each range as `[start,end]` with no space inside, and put one space between ranges. Example 2 prints the four lines `[1,3]`, `[1,3] [7,9]`, `[1,9]` and `[1,9] [12,12]`. Write `solve_text(text)`, which returns the printed text.
2. **Sizes only (mine):** After each chunk, report only the number of merged ranges and the number of different bytes received. Write `sizes_after_each(chunks)`. Example 2 gives `[(1, 3), (2, 6), (1, 9), (2, 10)]`.
3. **What is still missing (mine):** The file has `file_size` bytes, numbered from 0. Write `ChunkTracker.missing(file_size)`, which returns the sorted inclusive ranges that have not arrived. After Example 2, a size of 15 gives `[(0, 0), (10, 11), (13, 14)]`.
4. **End not included (mine):** Each chunk is `(start, stop)` and delivers the bytes from `start` up to `stop - 1`. Write `merged_after_each_half_open(chunks)`, and return ranges in the same form. The chunks `(0, 3)`, `(4, 6)`, `(3, 4)` and `(9, 9)` give `[(0, 3)]`, then `[(0, 3), (4, 6)]`, then `[(0, 6)]` twice.

## Follow-ups

The source reports no follow-up from an interviewer. Questions 1 to 4 come from topics in its notes, and the others are mine.

1. Offsets may reach the largest value of a fixed-width integer type. What can go wrong?
2. Why should each returned snapshot be a copy?
3. How would you guarantee a small worst-case time for recording a chunk, leaving the report aside?
4. How large can the total output be, and what would you offer the caller instead?
5. The connection drops. How does the client learn what to send again?
6. Two chunks cover the same byte with different contents. What should happen?
7. Several servers or threads receive chunks of the same file. What changes?
8. How would you test this in the time you have?

## Assumptions

1. **Touching rule:** `(1, 3)` and `(4, 6)` join, because no byte lies between them. `(1, 3)` and `(5, 6)` stay apart, because byte 4 is missing.
2. **Single byte:** `(5, 5)` is a valid chunk of one byte. No inclusive chunk is empty.
3. **Repeats:** Bytes that arrive again change nothing. A snapshot is still due for that chunk.
4. **Order:** Chunks can arrive in any order.
5. **No chunks:** `merged_after_each([])` returns `[]`.
6. **Bad chunks:** A negative offset, a `bool`, a value that is not a plain integer, a start above its end, or a chunk that is not a list or tuple of two values raises `ValueError`. A failed `add_chunk` leaves the tracker as it was.
7. **Limits:** The code does not enforce the limits of the rebuilt version, because they are not confirmed.
8. **Input safety:** The input is not changed.
9. **Text form:** Numbers are separated by any white space, and line breaks are not checked. Only the ASCII digits 0 to 9 are accepted. A count of 0, too few numbers or too many numbers raises `ValueError`. The returned text has no newline at the end.
10. **Missing ranges:** `file_size` may be 0. A received byte at or past `file_size` raises `ValueError`.
11. **Zero length, end not included:** `(9, 9)` holds no byte, so it changes nothing, and it still gets a snapshot. The chunks `(0, 3)` and `(3, 4)` join, because no byte lies between them.
