# f060: Word Search II: find all dictionary words in a letter grid

**Metadata:** kind coding | topic backtracking and recursion | roles SWE | level untagged | round untagged | reported month not shown | mentions 1 | difficulty untagged | frequency single report

**Source:** a reported Snowflake interview (month not shown). Only a title and a one-sentence summary were available. The summary gives a character grid and a list of words, and it asks for all the words that are present in the grid. The step rules and the usual limits below come from the well-known standard form of this problem (LC 212). The examples, variants and follow-ups are mine.

## Problem

You are given a rectangular grid of characters and a list of words. Return every listed word that can be spelled by walking through the grid.

A walk may start at any cell. Each step moves to the cell directly above, below, left or right. The walk for one word may not visit the same cell twice.

Write `find_words(board, words) -> list[str]`.

## Examples

The source shows no examples. All the examples below are mine.

| # | board | words | output | why |
|---|---|---|---|---|
| 1 | `["TEAR","SRUN","POTE"]` | `["TEAR","REST","RUN","TREE","ROT","NET","TEAR"]` | `["TEAR","RUN","ROT","NET"]` | `RUN` is `(1,1) (1,2) (1,3)`, `ROT` is `(1,1) (2,1) (2,2)`, and `NET` is `(1,3) (2,3) (2,2)`. No walk spells `REST` or `TREE`. |
| 2 | `["AB"]` | `["ABA","BA","AB"]` | `["BA","AB"]` | `ABA` would need the single `A` twice. |
| 3 | `["AB","CD"]` | `["AD","ABDC","BC"]` | `["ABDC"]` | The cells of `AD` touch only at a corner, and so do the cells of `BC`. |
| 4 | `["AA","AA"]` | `["AAAA","AA","AAAAA"]` | `["AAAA","AA"]` | Many walks spell `AA`, but it appears once. `AAAAA` needs five cells and the board has four. |

## Constraints

- The board is rectangular, and every word is nonempty.
- Adjacency is horizontal or vertical only.
- One word may not reuse a cell.
- The source shows no limits. The usual limits for this problem are at most 12 rows, at most 12 columns, and up to $3 \cdot 10^4$ words of at most 10 characters each. Ask for the real ones.

## Variants

The source shows no variants. Both of these are mine.

1. **One word only:** Write `word_exists(board, word) -> bool`, which decides whether one word is on the board. Entry f044 covers that task in full, and an interviewer may ask it first.
2. **Show the walk:** Write `find_word_paths(board, words)`, which maps each found word to one valid list of `(row, column)` cells.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. **Diagonal steps:** What changes when a step may also go to a diagonal neighbor?
2. **Cell reuse allowed:** What changes when a walk may visit a cell more than once?
3. **Bad input for your code:** Which boards and words make your solution slow?
4. **One dictionary, many boards:** How would you serve many boards with the same large dictionary?
5. **Proof of your tests:** Which few cases would you write first or trace by hand, and why?

## Assumptions

1. **Output order:** The source does not give an order, so confirm it. Here, found words come back in the order of their first appearance in the input list.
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
