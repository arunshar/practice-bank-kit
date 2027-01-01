# u047: Word search through adjacent cells

**Metadata:** kind: coding | topic: backtracking and recursion | roles: SWE | level: untagged on the question page, and the May 2026 report is tagged Master, full time | round: phone screen | reported month: May 2026 and Jul 2026 (last asked 1 Jul 2026) | mentions: 1 in the trend guide, plus the May 2026 report | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (May 2026 and Jul 2026). A full question page, one interview report and a trend listing were available. The report used this problem in the screen. The straight-line version, entry u046, came in the onsite rounds of the same loop.

Variant 4, many words at once, is a question of its own. It comes from a separate report (Feb 2026, phone screen, SWE, difficulty hard, labeled "single report"). It is not counted in the mentions above.

## Problem

You are given a rectangular grid of characters and a target word that has at least one character. Decide whether the word can be spelled by walking through the grid.

A walk may start at any cell. Each step moves to the cell directly above, below, left or right. Diagonal steps are not allowed. A walk may not visit the same cell twice.

Write `word_exists(board, word) -> bool`.

## Examples

Examples 1 to 4 come from the source. Their explanations and Examples 5 to 9 are mine. Coordinates are `(row, column)` and start at 0.

| # | board | word | output | why |
|---|---|---|---|---|
| 1 | `["ABCD","SAAT","ACAE"]` | `"CAT"` | `True` | The walk is `(0,2) (1,2) (1,3)`. |
| 2 | `["ABCD","SAAT","ACAE"]` | `"BAT"` | `False` | No `A` touches both the only `B` and the only `T`. |
| 3 | `["ABCE","SFCS","ADEE"]` | `"ABCCED"` | `True` | The walk is `(0,0) (0,1) (0,2) (1,2) (2,2) (2,1)`. |
| 4 | `["ABCE","SFCS","ADEE"]` | `"ABCB"` | `False` | The walk would need the only `B` twice. |
| 5 | `["Q"]` | `"Q"` | `True` | One cell spells the word. |
| 6 | `["NOTE","LAST","PINE"]` | `"NOASTE"` | `True` | The walk is `(0,0) (0,1) (1,1) (1,2) (0,2) (0,3)`. |
| 7 | `["NOTE","LAST","PINE"]` | `"NON"` | `False` | The only `N` next to that `O` is already used. |
| 8 | `["NOTE","LAST","PINE"]` | `"NA"` | `False` | An `N` and the `A` touch only at a corner. |
| 9 | `["AAB","ACB"]` | `"AACAB"` | `True` | The walk is `(0,0) (1,0) (1,1) (0,1) (0,2)`. |

The source writes each row as a list of one-character strings, such as `["A","B","C","D"]`. The function accepts that form too.

## Constraints

The two reported forms give different limits.

- **Question page:** The board has 1 to 5 rows and 1 to 5 columns. The word has 1 to 10 characters. The board and the word hold only upper and lower case English letters.
- **Interview report:** The board has 1 to 20 rows and 1 to 20 columns. The word has at least 1 character and at most as many characters as the board has cells.

## Variants

1. **Small limits:** The question page allows at most 25 cells and a word of 10 characters.
2. **Large limits:** The interview report allows 400 cells and a word that is as long as the whole board. Say what changes for your solution.
3. **Return the walk (mine):** Write `find_word_path(board, word)`, which returns the list of `(row, column)` cells, or `None` when no walk exists.
4. **Many words (reported on its own, Feb 2026):** You get the board and a list of words. Return every word that the board can spell under the same rules. Write `find_words(board, words) -> list[str]`.

   Both examples below come from the source.

   | board | words | output |
   |---|---|---|
   | `["abcd","saat","acke","acdn"]` | `["bat","cat","back","backend","stack"]` | `["cat","back","backend"]` |
   | `["xo","xo"]` | `["xoxo"]` | `[]` |

   - **Limits:** The board has 1 to 12 rows and 1 to 12 columns. The list has 1 to 30,000 different words with 1 to 10 characters each. The board and the words hold only lowercase English letters.
   - **Cases to test, from the source:** Use two words that share a prefix, and a word that is a prefix of another word.
   - **Goal:** One separate search for each of the 30,000 words repeats a lot of work. Explain which work you avoid.

## Follow-ups

The source shows no follow-up questions. All of these are mine.

1. **Diagonal steps:** What changes when diagonal steps are allowed?
2. **Cell reuse allowed:** What changes when a walk may visit a cell more than once?
3. **Bad input for your code:** Which boards and words make your solution slow, and what can you do about them?
4. **Very long words:** What happens in your language when the word has thousands of characters?
5. **Shared board:** What can go wrong when several threads search the same board at the same time?
6. **One word list, many boards (for variant 4):** How do you serve many boards with the same large list?

## Assumptions

1. **Limits:** The sets of limits differ between the reports, so the code enforces none of them. It accepts any board size and any word length.
2. **Characters:** A cell holds exactly one character of any kind, which includes the letters that the source allows. Matching is exact, so `a` and `A` differ.
3. **Board form:** Each row is a string or a list of one-character strings. The board has at least one row and one column.
4. **Bad input:** A board that is not a list of rows, an empty board, a ragged board, a cell that is not a one-character string, or an empty word raises `ValueError`.
5. **One-character word:** The word matches when any cell holds that character, and no step is needed.
6. **Word longer than the board:** The answer is `False`, because a walk cannot have more cells than the board.
7. **Touching:** Two cells touch only when they share a side. A shared corner does not count, and the grid does not wrap around at its borders.
8. **Ties for the returned walk:** When several walks work, return the smallest list of `(row, column)` pairs in Python list order. In Example 6, the walk through `(0, 2)` beats the walk through `(1, 3)`.
9. **Many-word output:** The source does not state an order, and its example keeps the order of the list. Each found word appears once, in the order of its first appearance in the input list. The source promises different words, and the code also accepts repeats. An empty list gives an empty result. Any iterable of words is accepted, but one bare string raises `ValueError`.
10. **Many-word reuse:** The reuse rule applies inside one word. Two different words may share cells.
11. **Caller's data:** The functions leave the board unchanged.
