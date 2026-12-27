# a013: Word Search: trace one word in a letter grid

**Metadata:** kind coding | topic backtracking and recursion | roles SDE I and software intern | level untagged | round onsite coding (an intern coding exercise, and an SDE I round split between leadership principles and coding) | reported Sep 2026 and Nov 2026, last asked 6 Nov 2026 | mentions 3 | difficulty untagged | frequency low

**Source:** This is a reported Amazon interview (Sep 2026 and Nov 2026). The short problem statement was available. The approach and the follow-ups were not, so their text is missing.

## Problem

You are given a rectangular grid of characters and a target word that has at least one character. Decide whether the word can be spelled by walking through the grid.

A walk may start at any cell. Each step moves to the cell directly above, below, left or right. Diagonal steps are not allowed. A walk may not visit the same cell twice.

Write `word_exists(board, word) -> bool`.

## Examples

The source gives no worked examples. It only suggests four test cases. They are a match of one cell, a word with repeated letters, a word that would need to reuse a cell, and a word that matches only on a diagonal. It allows 20 minutes for the code and these tests. All the examples below are mine, and they cover those cases.

| # | board | word | output | why |
|---|---|---|---|---|
| 1 | `["Q"]` | `"Q"` | `True` | One cell spells the word. |
| 2 | `["NOTE","LAST","PINE"]` | `"NOASTE"` | `True` | The walk is `(0,0) (0,1) (1,1) (1,2) (0,2) (0,3)`. |
| 3 | `["NOTE","LAST","PINE"]` | `"NON"` | `False` | The only `N` next to that `O` is already used. |
| 4 | `["NOTE","LAST","PINE"]` | `"NA"` | `False` | An `N` and the `A` touch only at a corner. |
| 5 | `["AAB","ACB"]` | `"AACAB"` | `True` | The walk is `(0,0) (1,0) (1,1) (0,1) (0,2)`. |

## Constraints

- The board is rectangular and the word is nonempty.
- The source says that the size limits and any other company-specific details are not specified. Ask for them.

## Variants

1. **C++ version:** One reported loop in Canada was written in C++. The files `word_exists.hpp` and `test_word_exists.cpp` hold that version.
2. **Intern version:** The intern exercise continued with the many-word problem in the first follow-up below.
3. **Return the walk (mine):** Write `find_word_path(board, word)`, which returns the list of `(row, column)` cells, or `None` when no walk exists.

## Follow-ups

The first follow-up comes from the source, which shows only its title. The others are mine.

1. **Many words:** Search for many words at once. Write `find_words(board, words)`, which returns every word that the board can spell. Explain which repeated work you avoid, and show that the rule against reusing a cell stays the same. Entry a025 covers this problem in full.
2. **Diagonal steps:** What changes when diagonal steps are allowed?
3. **Cell reuse allowed:** What changes when a walk may visit a cell more than once?
4. **Bad input for your code:** Which boards and words make your solution slow, and what can you do about them?
5. **Very long words:** What happens in your language when the word has thousands of characters?

## Assumptions

1. **Characters:** A cell holds exactly one character of any kind. Matching is exact, so `a` and `A` differ.
2. **Board form:** Each row is a string or a list of one-character strings. The board has at least one row and one column.
3. **Bad input:** An empty board, a ragged board, a cell that is not a one-character string, or an empty word raises `ValueError`.
4. **One-character word:** The word matches when any cell holds that character, and no step is needed.
5. **Word longer than the board:** The answer is `False`, because a walk cannot have more cells than the board.
6. **Edges:** The grid does not wrap around at its borders.
7. **Ties for the returned walk:** When several walks work, return the smallest list of `(row, column)` pairs in Python list order. In Example 2, the walk through `(0, 2)` beats the walk through `(1, 3)`.
8. **Many-word output:** Each found word appears once, in the order of its first appearance in the input list. An empty list gives an empty result. Any iterable of words is accepted, but one bare string raises `ValueError`.
9. **Many-word reuse:** The reuse rule applies inside one word. Two different words may share cells.
10. **Caller's data:** The functions leave the board unchanged.
