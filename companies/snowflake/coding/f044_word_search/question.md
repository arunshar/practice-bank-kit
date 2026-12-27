# f044: Word search in a letter grid

**Kind:** coding | **Topic:** backtracking and recursion | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** not shown | **Mentions:** 1

**Source:** a reported Snowflake interview (month not shown). Only a title and a one-sentence summary were available. The summary gives a character grid and a word, and it asks for true when the word is in the grid and false otherwise. The step rules and the usual limits below come from the well-known standard form of this problem. The examples, variants and follow-ups are mine.

## Problem

You are given a rectangular grid of characters and a target word that has at least one character. Decide whether the word can be spelled by walking through the grid.

A walk may start at any cell. Each step moves to the cell directly above, below, left or right. Diagonal steps are not allowed. A walk may not visit the same cell twice.

Write `word_exists(board, word) -> bool`.

## Examples

The source shows no examples. All of these are mine.

| # | board | word | output | why |
|---|---|---|---|---|
| 1 | `["Q"]` | `"Q"` | `True` | One cell spells the word. |
| 2 | `["NOTE","LAST","PINE"]` | `"NOASTE"` | `True` | The walk is `(0,0) (0,1) (1,1) (1,2) (0,2) (0,3)`. |
| 3 | `["NOTE","LAST","PINE"]` | `"NON"` | `False` | The only `N` next to that `O` is already used. |
| 4 | `["NOTE","LAST","PINE"]` | `"NA"` | `False` | An `N` and the `A` touch only at a corner. |
| 5 | `["AAB","ACB"]` | `"AACAB"` | `True` | The walk is `(0,0) (1,0) (1,1) (0,1) (0,2)`. |

## Constraints

- The board is rectangular and the word is nonempty.
- The source shows no limits. The usual limits for this problem are at most 6 rows, at most 6 columns, and a word of at most 15 characters.
- Confirm the limits with the interviewer. The code must also stay correct on larger input.

## Variants

The source shows no variants. I added these for practice, and the tests cover them.

1. **Diagonal steps:** `word_exists(board, word, diagonal=True)` also allows a step to the four corner neighbors. The flag is keyword-only and defaults to `False`. With it, Example 4 becomes `True`, and Example 3 stays `False`.
2. **Return the walk:** `find_word_path(board, word)` returns the list of `(row, column)` cells, or `None` when no walk exists. It accepts the same `diagonal` flag.
3. **Many words:** `find_words(board, words)` returns every listed word that the board can spell. On the board of Example 2, the list `PINE, NON, LAST, NOTE, LAST, NA` gives `PINE, LAST, NOTE`.

## Follow-ups

The source shows no follow-ups. I wrote these as likely next questions.

1. **Many words:** How do you search for many words at once? Explain which repeated work you avoid, and show that the rule against reusing a cell stays the same.
2. **Diagonal steps:** What changes in the code and in the running time when diagonal steps are allowed?
3. **Cell reuse allowed:** What changes when a walk may visit a cell more than once?
4. **Bad input for your code:** Which boards and words make your solution slow, and what can you do about them?
5. **Very long words:** What happens in your language when the word has thousands of characters?

## Assumptions

1. **Step rule:** The summary does not define how the word must lie in the grid. I use the standard rule, so steps go up, down, left and right, and the walk may turn. Confirm this first, because another reading is a straight line, as in a printed puzzle.
2. **No reuse:** The summary does not mention reuse. I use the standard rule that one walk uses each cell at most once.
3. **Touching rule:** Cells that share only a corner are not neighbors unless `diagonal=True`. The grid does not wrap around at its borders.
4. **Characters:** A cell holds exactly one character of any kind. Matching is exact, so `a` and `A` differ.
5. **Board form:** Each row is a string or a list of one-character strings. The board has at least one row and one column.
6. **Bad input:** An empty board, a ragged board, a cell that is not a one-character string, or an empty word raises `ValueError`.
7. **One-character word:** The word matches when any cell holds that character, and no step is needed.
8. **Word longer than the board:** The answer is `False`, because a walk cannot have more cells than the board.
9. **Ties for the returned walk:** When several walks work, return the smallest list of `(row, column)` pairs in Python list order. In Example 2, the walk through `(0, 2)` beats the walk through `(1, 3)`.
10. **Many-word output:** Each found word appears once, in the order of its first appearance in the input list. An empty list gives an empty result. Any iterable of words is accepted, but one bare string raises `ValueError`.
11. **Many-word reuse:** The reuse rule applies inside one word. Two different words may share cells. `find_words` uses side steps only.
12. **Caller's data:** The functions leave the board unchanged.
