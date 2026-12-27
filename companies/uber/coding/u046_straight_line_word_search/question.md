# u046: Word search along straight lines in eight directions

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding, 60 min (one report places it in the second onsite coding round) | **Reported:** May 2026, last asked 12 May 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** medium

**Source:** a reported Uber interview (May 2026). Two full statements were available, and they agree on the base rules. One of them is titled "Word Search II", but it is not the well-known many-word problem of that name. The source gave no hint and no test cases.

## Problem

You are given a rectangular grid of characters and a target word. Decide whether the word can be read along one straight line of the grid.

To read a word, pick any start cell and one of eight directions: up, down, left, right, or one of the four diagonals. Then read one cell after another in that direction until you have as many characters as the word has. The direction never changes, no cell is skipped, and the line must stay inside the grid.

Write two functions, because the source accepts either form of output:

- `word_on_line(grid, word) -> bool` returns whether at least one such line exists.
- `find_starts(grid, word) -> list[tuple[int, int]]` returns the `(row, column)` start cells of all such lines.

## Examples

Examples 1 and 2 come from the source. The others are mine. Examples 1 to 5 use this grid:

```
A B C D
E F G H
I J K L
```

| # | grid | word | `word_on_line` | `find_starts` | why |
|---|---|---|---|---|---|
| 1 | above | `ABF` | `False` | `[]` | The path from `B` to `F` would need a turn. |
| 2 | above | `FGK` | `False` | `[]` | `F` to `G` goes right and `G` to `K` goes down. The source prints `true` here, which breaks its own rule. |
| 3 | above | `AFK` | `True` | `[(0, 0)]` | The line goes down and right. |
| 4 | above | `JGD` | `True` | `[(2, 1)]` | The line goes up and right. |
| 5 | above | `CDA` | `False` | `[]` | A line does not wrap around an edge. |
| 6 | `["ABA"]` | `ABA` | `True` | `[(0, 0), (0, 2)]` | The word reads from both ends. |
| 7 | `["AB","BB"]` | `AB` | `True` | `[(0, 0)]` | Three directions work, and the start is listed once. |

## Constraints

- The grid has $m$ rows and $n$ columns, with $1 \le m, n \le 200$.
- The word has between 1 and $\max(m, n)$ characters.

## Variants

Both variants come from the source.

1. **Turns allowed:** Write `word_on_path(grid, word) -> bool`. The path may turn after each step. It moves only up, down, left or right, and it uses each cell at most once. This is the classic problem LC 79, and entry u047 covers it in full. The same onsite report gives two examples for the board `["ABCE","SFCS","ADEE"]`: `ABCCED` gives `True` and `ABCB` gives `False`.
2. **Extra letters between the characters:** The line is straight again, but other characters may sit between the characters of the word, as long as the order is kept. The source example says that `uber` matches a line that reads `u_b_e_r`. Write `word_on_line_with_gaps(grid, word, max_gap=None) -> bool` and `find_starts_with_gaps(grid, word, max_gap=None)`, which returns the start cells. The `max_gap` argument is my addition. It limits how many cells may be skipped between two neighboring characters, and `None` means no limit.

| grid | word | `max_gap` | `word_on_line_with_gaps` | origin |
|---|---|---|---|---|
| `["u_b_e_r"]` | `uber` | `None` | `True` | source |
| `["ubre"]` | `uber` | `None` | `False` | mine |
| `["a..b"]` | `ab` | 2 | `True` | mine |
| `["a..b"]` | `ab` | 1 | `False` | mine |

## Follow-ups

The first two come from the source as the variants above. The others are mine.

1. **Turns:** What changes in your method and in its cost when turns are allowed?
2. **Extra letters:** How do you handle skipped cells, and what does it cost?
3. **Many words:** Write `find_words(grid, words)`, which returns every listed word that reads along a straight line. The source names LC 212 only as practice.
4. **Repeated letters:** Which inputs make a direct search slow, and can you avoid that cost?
5. **Large grid:** The rows arrive one at a time and the grid does not fit in memory. How do you answer the yes or no question?

## Assumptions

1. **Characters:** A cell holds one character of any kind. Matching is exact, so `a` and `A` differ.
2. **Grid form:** Each row is a string or a list of one-character strings.
3. **Bad input:** A grid that is not a list of rows, an empty grid, a ragged grid, a cell that is not a one-character string, or an empty word raises `ValueError`.
4. **Edges:** Lines do not wrap around.
5. **One-character word:** It matches every cell that holds the character, and the direction does not matter.
6. **Long word:** The source limits the word to $\max(m, n)$ characters. My functions accept a longer word. It has no straight line, so the straight-line functions return `False` or `[]`.
7. **Start list:** The list is sorted by row and then by column. A cell appears once, even when the word reads from it in several directions.
8. **Overlaps:** Two matches may share cells, and both starts are listed.
9. **Gap size:** A gap may have any size from zero up, because the source asks only that the order is kept. Different gaps in one match may have different sizes. An exact spelling therefore also counts.
10. **Gap start:** With gaps, a start cell must hold the first character of the word.
11. **Gap limit:** A `max_gap` that is negative, not an integer, or a boolean raises `ValueError`. The value 0 gives the base problem.
12. **Many-word output:** Each found word appears once, in the order of its first appearance in the input.
