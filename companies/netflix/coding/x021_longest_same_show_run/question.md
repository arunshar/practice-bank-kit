# x021: Longest run of the same show

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: Software Engineer (Member, Commerce and Games) | level: L5 | round: technical screen, coding round of about 60 minutes, problem 1 | reported month: Jan 2026 | mentions: 1 | difficulty: not tagged, and the candidate passed it on the first try in about 15 minutes

**Source:** a reported Netflix interview (Jan 2026). The report shows only a short title and the candidate's code for this problem. The statement below follows from those two. Every example, limit and assumption is mine, and so is every variant except the first.

## Problem

You receive a list of integer show ids, such as the shows that a member watched, in order. A block is a group of neighboring entries. Find the longest block in which every entry is the same show, and return its length.

A block must be contiguous. The same show may come back later in the list, and the two groups do not add up.

**Function to write:** `longest_same_run(shows) -> int`

## Examples

The source shows no examples. All of these are mine:

| Shows | Answer | Reason |
|---|---|---|
| `[5, 5, 2, 2, 2, 5]` | 3 | Show 2 fills three neighboring entries. |
| `[7, 7, 1, 7, 7, 7]` | 3 | The entry 1 splits show 7 into groups of two and three. |
| `[1, 2, 1, 2]` | 1 | No two neighbors are equal. |
| `[4, 4, 4, 4]` | 4 | The whole list is one block. |
| `[9]` | 1 | One entry is a block of length 1. |
| `[]` | 0 | There is no block. |

## Constraints

The source gives no limits. I choose these:

- The list holds between 0 and $2 \cdot 10^5$ ids.
- An id may be any integer, including zero and negative numbers.
- Your method should be fast enough for the longest list.

## Variants

The first variant comes from one line in a trend guide (Apr 2026), and its exact rule is my reading. The other three are mine. The tests cover all four.

1. **Consecutive ids:** The guide speaks of the longest run of unique or consecutive elements, without a statement. Under one reading, each entry must be exactly one larger than the entry before it. Write `longest_step_up_run(shows)`, which returns that length. `[3, 4, 5, 5, 6]` gives 3.
2. **Which show and where:** Write `longest_same_run_details(shows)`. It returns `(show, start, length)` for the best block, or `None` for an empty list. `[5, 5, 2, 2, 2, 5]` gives `(2, 2, 3)`.
3. **One answer per show:** Write `longest_run_per_show(shows)`. It returns a dictionary from each show to the length of its own longest block. `[5, 5, 2, 5]` gives `{5: 2, 2: 1}`.
4. **Expensive reads:** The list allows access by index, but each read is slow. Write `longest_same_run_fewer_reads(shows)`, which returns the same length as the base function. It should leave many entries unread when a long block appears early.

## Follow-ups

The first one comes from the report. The rest are mine.

1. Problem 2 of the same round asks for the longest block in which no show repeats. That is x007 (longest_unique_run). What stays the same, and what changes?
2. "Can you do better?" The interviewer asked this about problem 2, so expect it here as well.
3. The viewing events arrive in batches and never end. How do you keep the answer current? The tests use a class `SameRunStream`, whose method `feed(batch)` returns the best length so far.
4. The history is split into consecutive parts on many machines. How do you combine partial answers? The tests use `longest_same_run_in_parts(parts)`, which returns the answer for the joined history.
5. The block may contain at most `k` entries of other shows. What changes?

## Assumptions

1. **Empty input:** The length is 0, the details are `None`, and the dictionary is empty.
2. **Ties:** The block that starts first wins in `longest_same_run_details`. A tie does not affect the functions that return only a length.
3. **Touching groups:** Two neighboring groups of different shows never join. Two groups of one show with another show between them stay separate.
4. **Ids:** Every id must be an `int`. A `bool`, a float, a string or `None` raises `ValueError`. Zero and negative ids are ordinary ids.
5. **Expensive reads:** Checking an entry would require reading it, so this variant does not check the ids. The caller promises that they are integers.
6. **Order:** The list is already in viewing order. The report does not say this, and I would confirm it.
7. **Consecutive ids:** The entries must be neighbors in the list, and the step must be exactly plus one. A single entry is a run of length 1.
8. **Stream:** A batch may be empty, and a block may cross batch borders. A batch with a bad id raises `ValueError` and leaves the stream unchanged.
9. **Parts:** The parts are given in viewing order. A part may be empty, and a block may cross several parts.
10. **Input:** No function changes its input, and the code does not enforce the size limit.
