# b076: Find dictionary words on a letter board with a trie

**Metadata:** kind: coding | topic: backtracking and recursion | roles: SWE | level: untagged | round: 60 min slot | reported: month not shown | mentions: 1 | difficulty: untagged | source: a reported ByteDance interview (month not shown)

Only a short summary of this question was available. It gives the task (a word list, a 2D character board, find the words that can be traced) and the hint to use a trie with backtracking. The tracing rules below are the standard form of the problem, and the Assumptions section lists every point that the summary left open.

## Problem

You get a rectangular `board` of single characters and a list of words `words`. Find every listed word that can be traced on the board.

- A trace starts at any cell and moves one cell at a time to a cell that shares a side with the current one.
- The characters of the visited cells, read in order, spell the word.
- One trace may use each cell at most once. Different words may share cells, because each word is traced on its own.

Return each traceable word once.

```python
def find_words(board: Sequence[Sequence[str]], words: Iterable[str]) -> list[str]: ...
```

## Examples

The source shows no example. All of these were written for this bank.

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

## Variants

The source shows no variant. These three are practice variants added for this bank.

1. **Diagonal moves:** A move may also go to a cell that touches at a corner, so a cell has up to eight neighbours. Pass `diagonal=True`. In the main example, `pond` is then found as well.
2. **Return the traces:** `find_word_paths` returns a dictionary from each traceable word to the cells of one valid trace, as `(row, column)` pairs.
3. **Cells can be used again:** `find_words_with_reuse` allows a trace to come back to a cell. Each step must still move to a neighbour, so the trace cannot stay in place. In the main example, `para` is then found as well.

## Follow-ups

The source shows no follow-up. These are likely ones, added for this bank.

1. **Why a trie:** What do you gain over one separate search for each word?
2. **Cheap filter:** How can you drop words before the search starts? (`words_worth_searching`)
3. **Many boards:** The dictionary is fixed and many boards arrive. What do you change?
4. **Huge dictionary:** The list has millions of words and the board is small. What do you change?
5. **Long words:** What breaks when a word has thousands of letters?
6. **Parallel search:** How would you split the work over several workers?
7. **Tiles with several letters:** One tile can hold `qu`. What changes?

## Assumptions

1. **Touching rule:** Two cells are neighbours when they share a side. Corner contact counts only with `diagonal=True`. Opposite edges of the board are not connected.
2. **Used cells:** A trace visits each cell at most once, except in the reuse variant.
3. **Output order:** The answer follows the first appearance of each word in `words`.
4. **Duplicate words:** A repeated word is reported once.
5. **Several traces:** A word with several traces is reported once. `find_word_paths` may return any one of the valid traces.
6. **One-letter words:** A trace of one cell is valid, so `a` is found when any cell holds `a`.
7. **Empty word:** An empty word has no trace of at least one cell, so it raises `ValueError`.
8. **Empty input:** A board with no cells (`[]` or `[[]]`) gives an empty answer, and so does an empty word list.
9. **Invalid board:** Rows of different lengths raise `ValueError`. A cell that is not a string of exactly one character also raises `ValueError`.
10. **Characters:** Matching is exact, so `A` and `a` differ. Any character is allowed, and one character means one Unicode code point.
11. **Invalid word:** A list entry that is not a string raises `ValueError`.
12. **Input safety:** The caller's board is not changed.
