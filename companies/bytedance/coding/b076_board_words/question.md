# b076: Find dictionary words on a letter board

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** senior-level loop | **Round:** onsite coding, 60 minutes | **Reported month:** May 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** hard

**Source:** a reported ByteDance interview (May 2026). This entry uses the full page. The page gives the function signature and the tracing rules. It gives no worked example, and it says only in general terms which follow-ups to expect. The page for b108 has the same date, and its one linked report has the same title. The two questions therefore probably come from one onsite, but no page says so.

**Shape of the round:** The candidate must run at least one test that they built themselves in the coding pad.

## Problem

You get a two-dimensional `board` of single characters and a list of words `words`. Find every listed word that can be traced on the board.

- A trace starts at any cell and moves one cell at a time in four directions, so the next cell shares a side with the current one.
- The characters of the visited cells, read in order, spell the word.
- One trace may use each cell at most once. Different words may share cells, because each word is traced on its own.

Return each traceable word once, even when it has several traces.

```python
def findWords(board: List[List[str]], words: List[str]) -> List[str]: ...
```

## Examples

The source shows no example. All of these were written for this bank. They are small enough to type into a coding pad as your own test.

**Main example:**

```text
t r e e
s a p o
l e n d
```

| words | answer |
|---|---|
| `tree, lend, ape, pond, para, rap, tree` | `tree, lend, ape, rap` |

- `tree` appears twice in the list and once in the answer.
- `pond` fails because `o` and `n` touch only at a corner.
- `para` fails because it needs the single `a` twice.

**Small examples:**

| board rows | words | answer | reason |
|---|---|---|---|
| `abc` | `abc, ab, cba, a` | `abc, ab, cba, a` | A word may be a prefix of another word, and a trace may run in any direction. |
| `abc` | `ca, ac` | none | The board does not wrap around at its edges. |
| `aa` | `aa, aaa` | `aa` | The third `a` would need a used cell. |

## Constraints

- The source gives no limits. Ask for the board size, the number of words and the longest word.
- The longest word matters most, because the search cost can grow exponentially with it.
- The source does not state the alphabet, so the code does not assume one.
- Write every data structure from scratch. The source asks you to use no special library for it.

## Variants

The source shows no variant. These three are practice variants added for this bank.

1. **Diagonal moves:** A move may also go to a cell that touches at a corner, so a cell has up to eight neighbors. Call `findWords(board, words, diagonal=True)`. In the main example, `pond` is then found as well.
2. **Return the traces:** `find_word_paths` returns a dictionary from each traceable word to the cells of one valid trace, as `(row, column)` pairs.
3. **Cells can be used again:** `find_words_with_reuse` allows a trace to come back to a cell. Each step must still move to a neighbor, so the trace cannot stay in place. In the main example, `para` is then found as well.

## Follow-ups

The source names no exact follow-up. It says that the question came in a senior-level loop, and that you should expect questions about advanced data structures and running-time trade-offs. All eight questions below were written for this bank. Numbers 1, 3, 4 and 8 fit that description best.

1. **One search for all words:** What does your method gain over one separate search for each word?
2. **Cheap filter:** How can you drop words before the search starts? (`words_worth_searching`)
3. **Many boards:** The dictionary is fixed and many boards arrive. What do you change?
4. **Huge dictionary:** The list has millions of words and the board is small. What do you change?
5. **Long words:** What breaks when a word has thousands of letters?
6. **Parallel search:** How would you split the work over several workers?
7. **Tiles with several letters:** One tile can hold `qu`. What changes?
8. **Node layout:** How do you store the children of a node, and what do the choices cost in time and memory?

## Assumptions

1. **Touching rule:** The source states the four directions. Corner contact counts only with `diagonal=True`. The source does not mention the edges, and this bank assumes that opposite edges of the board are not connected.
2. **Used cells:** The source says that one word path uses a cell at most once. Only the reuse variant drops this rule.
3. **Output order:** The source gives no order. Here the answer follows the first appearance of each word in `words`.
4. **Duplicate words:** A word that is repeated in the list is reported once.
5. **Several traces:** The source asks for no repeated word when several traces exist. `find_word_paths` may return any one of the valid traces.
6. **One-letter words:** A trace of one cell is valid, so `a` is found when any cell holds `a`.
7. **Empty word:** An empty word has no trace of at least one cell, so it raises `ValueError`.
8. **Empty input:** A board with no cells (`[]` or `[[]]`) gives an empty answer, and so does an empty word list.
9. **Invalid board:** The board must be rectangular. Rows of different lengths raise `ValueError`. A cell that is not a string of exactly one character also raises `ValueError`.
10. **Characters:** Matching is exact, so `A` and `a` differ. Any character is allowed, and one character means one Unicode code point.
11. **Invalid word:** A list entry that is not a string raises `ValueError`.
12. **Input safety:** The caller's board is not changed.
