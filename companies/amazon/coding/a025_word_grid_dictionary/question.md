# a025: Word Search II: find all dictionary words in a letter grid

**Metadata:** kind coding | topic backtracking and recursion | roles SWE, and one intern loop | level untagged | round onsite coding | reported Sep 2026, last asked 13 Sep 2026 | mentions 2 | difficulty untagged | frequency low, marked as new

**Source:** This is a reported Amazon interview (Sep 2026). The full page was available. It gives short requirements and notes, and it gives no worked examples and no size limits.

## Problem

You are given a rectangular grid of characters and a list of words. Return every listed word that can be spelled by walking through the grid.

A walk may start at any cell. Each step moves to the cell directly above, below, left or right. The walk for one word may not visit the same cell twice.

Write `find_words(board, words) -> list[str]`.

## Examples

The source gives no worked examples. All the examples below are mine.

| # | board | words | output | why |
|---|---|---|---|---|
| 1 | `["TEAR","SRUN","POTE"]` | `["TEAR","REST","RUN","TREE","ROT","NET","TEAR"]` | `["TEAR","RUN","ROT","NET"]` | `RUN` is `(1,1) (1,2) (1,3)`, `ROT` is `(1,1) (2,1) (2,2)`, and `NET` is `(1,3) (2,3) (2,2)`. No walk spells `REST` or `TREE`. |
| 2 | `["AB"]` | `["ABA","BA","AB"]` | `["BA","AB"]` | `ABA` would need the single `A` twice. |
| 3 | `["AB","CD"]` | `["AD","ABDC","BC"]` | `["ABDC"]` | The cells of `AD` touch only at a corner, and so do the cells of `BC`. |
| 4 | `["AA","AA"]` | `["AAAA","AA","AAAAA"]` | `["AAAA","AA"]` | Many walks spell `AA`, but it appears once. `AAAAA` needs five cells and the board has four. |

## Constraints

- Adjacency is horizontal or vertical only.
- One word may not reuse a cell.
- The source gives no limits on the board size, the number of words or the word length. Ask for them.
- The source tells you to test a word that would need one cell twice, and a word with several walks. It also tells you to compare with one search per word on tiny boards, and to check that the board ends up unchanged.

## Variants

The first three come from the source, and the last one is mine.

1. **Unchanged public problem:** The candidate confirmed that the task was the public problem LC 212 with no changes.
2. **Shared coding slot:** One coding slot of 30 minutes held this task and also Longest Substring Without Repeating Characters. Entry a051 covers that second task. Practice this one in about 15 minutes.
3. **Follow-up to one-word search:** In an intern loop, this task was the follow-up to Word Search (LC 79), inside a coding and behavioral interview. Write `word_exists(board, word) -> bool` first. Entry a013 covers it in full.
4. **Show the walk (mine):** Write `find_word_paths(board, words)`, which maps each found word to one valid list of `(row, column)` cells.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. **Diagonal steps:** What changes when a step may also go to a diagonal neighbor?
2. **Cell reuse allowed:** What changes when a walk may visit a cell more than once?
3. **Bad input for your code:** Which boards and words make your solution slow?
4. **One dictionary, many boards:** How would you serve many boards with the same large dictionary?
5. **Proof of your tests:** The editor may not run code. Which few cases would you trace by hand, and why?

## Assumptions

1. **Output order:** The source does not give an order. Found words come back in the order of their first appearance in the input list.
2. **Duplicates:** A word appears once in the output, even when the list repeats it or when many walks spell it.
3. **Different words:** The reuse rule applies inside one word. Two different words may share cells.
4. **Characters:** A cell holds exactly one character of any kind. Matching is exact, so `a` and `A` differ.
5. **Board form:** Each row is a string or a list of one-character strings.
6. **Bad input:** An empty board, a ragged board, a cell that is not a one-character string, or an empty word raises `ValueError`. A single string passed as the word list also raises `ValueError`.
7. **Word list form:** The list may be any iterable of strings, including a generator. An empty one gives an empty result.
8. **One-character word:** The word matches when any cell holds that character, and no step is needed.
9. **Long words:** A word with more characters than the board has cells is never found. A word that uses every cell is allowed.
10. **Edges:** The grid does not wrap around at its borders.
11. **Several walks for one word:** `find_word_paths` may return any valid walk.
12. **Caller's data:** The board and the word list are unchanged after every call.
