# b093: Word search with reusable cells

**Kind:** coding. **Topic:** dynamic programming on 1-D arrays and grids. **Roles:** untagged. **Level:** untagged. **Round:** untagged. **Difficulty:** untagged. **Reported month:** not shown. **Mentions:** 1.

**Source:** a reported ByteDance interview (month not shown). The source shows only a title, which says that this is a word search where cells can be reused. The full problem below is my reconstruction from the standard form of word search. The examples, limits, variants and follow-ups are also mine.

## Problem

You receive a board of letters with `m` rows and `n` columns, and you receive a word. Decide whether you can trace the word on the board.

A trace puts one finger on a cell that holds the first letter. For each later letter, the finger moves to a cell that touches the current cell on its left, right, upper or lower side. The new cell must hold the next letter of the word.

The usual word search forbids a second visit to a cell. This version allows it. A trace may come back to a cell as many times as it needs, but each letter after the first still needs a move to a neighbor.

Function name that the tests of this bank use:

- `word_exists(board, word)` returns `True` or `False`.

## Examples

The source shows no example, so all of these are mine. They use this board:

```
C O D
A T E
R S E
```

| `word` | Answer | Reason |
|---|---|---|
| `CATS` | `True` | The trace goes down, right and down, and it uses no cell twice. |
| `DODO` | `True` | The finger goes back and forth between `D` and `O`. |
| `COCOCOCOCOC` | `True` | The word has 11 letters and the board has only 9 cells, but cells can be used again. |
| `ODD` | `False` | The second `D` needs a move, and the only `D` has no `D` beside it. |
| `SEES` | `False` | The path `S`, `E`, `E` ends at the upper `E`, which touches `S` only at a corner. |
| `DEED` | `False` | The path `D`, `E`, `E` ends at the lower `E`, which does not touch `D`. |
| `CAB` | `False` | The board has no `B`. |

## Constraints

The source gives no limits. Ask for them, because they decide whether simple search is acceptable. I use these for practice:

- The board has up to about $200 \times 200$ cells, and the word has up to about $10^4$ letters. These sizes are not meant to reach their maximum together in Python.
- The word can be longer than the number of cells.
- Any single character can be in a cell, and upper case differs from lower case.

## Variants

The source shows no variant. I added these for practice, and the tests cover them:

1. **Move rules:** `word_exists(board, word, diagonal=True)` also allows moves to the four corner neighbors. `word_exists(board, word, allow_stay=True)` lets one cell serve two letters in a row. Both flags are keyword arguments that default to `False`, and they can be combined.
2. **Bit version:** `word_exists_bitset(board, word)` solves the same problem with integer shifts and masks.
3. **Return a trace:** `find_trace(board, word)` returns a list of `(row, column)` pairs, or `None` when no trace exists. When several traces exist, it returns the smallest list in normal Python list order.
4. **Count the traces:** `count_traces(board, word)` returns the number of different traces.
5. **Many words:** `find_words(board, words)` returns the words that can be traced, in input order, with each repeated word listed once.
6. **The usual rule:** `word_exists_no_reuse(board, word)` uses each cell at most once. It is here for contrast.

Variants 2 to 5 accept both flags. Variant 6 accepts only `diagonal`, because a stay would use a cell twice.

| Call | Board | Input | Answer |
|---|---|---|---|
| `word_exists` with `diagonal=True` | the board above | `SEES` | `True` |
| `word_exists` with `allow_stay=True` | the board above | `ODD` | `True` |
| `find_trace` | rows `AB`, `BA` | `ABA` | `[(0, 0), (0, 1), (0, 0)]` |
| `count_traces` | rows `AB`, `BA` | `ABA` | 8 |
| `find_words` | the board above | `DODO, ODD, CATS, CAR, DODO, CAB` | `DODO, CATS, CAR` |
| `word_exists_no_reuse` | the board above | `DODO` | `False` |

## Follow-ups

The source shows no follow-up. I wrote these as likely next questions:

1. Why does plain depth-first search become slow here, and what is the smallest fix?
2. How do you return the actual trace, and which one do you return on a tie?
3. How do you count all traces, and how large can the count be?
4. What do you do when there are thousands of words and one board?
5. Why does your method stop working when each cell can be used only once?
6. What if cells can be reused, but the finger cannot go straight back to the cell it just left?
7. What if the word arrives one letter at a time, or is a short pattern repeated a billion times?
8. How do you make it faster on a very large board?

## Assumptions

1. **Return value:** The base function returns `True` or `False`. The count and the trace are separate variants.
2. **Neighbors:** Two cells are neighbors when they share a side. A shared corner counts only with `diagonal=True`. Rows and columns do not wrap around.
3. **Staying:** The finger must move for each letter after the first. One cell cannot serve two letters in a row unless `allow_stay=True`.
4. **Coming back:** The finger may return at once to the cell it just left.
5. **Empty word:** The empty word can be traced on any valid board, even one with no cells. Its trace is `[]` and its count is 1.
6. **Board without cells:** No nonempty word can be traced on it.
7. **One-letter word:** It needs one matching cell and no move.
8. **Different traces:** Two traces differ when they use different cells in at least one position.
9. **Tie rule:** `find_trace` returns the smallest trace. It compares the first cells by row and then by column, then the second cells, and so on.
10. **Characters:** Letters must match exactly, including case. Each cell holds one Python character, which is one code point.
11. **Bad input:** A `ValueError` is raised for rows of different lengths, for a cell that does not hold exactly one character, for a board given as one string, and for a word that is not a string. `find_words` also rejects a single string in place of a collection.
12. **Changes to the input:** The functions do not change the board.
