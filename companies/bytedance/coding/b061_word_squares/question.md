# b061: Build every word square

**Kind:** coding. **Topic:** backtracking and recursion. **Roles:** SWE (TikTok USDS), full time. **Level:** experienced hire. **Round:** round 2 of a USDS loop. **Reported month:** Sep 2026. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported ByteDance interview (Sep 2026). Only a short summary was available. It says that the task was a changed version of LeetCode 425, and that the candidate did not remember what was changed. The problem below is the standard form in my own words. The real interview rules are not confirmed, so the variants matter more than usual here.

## Problem

You get a list of words that all have the same length `L`. Build every word square that the list allows.

A word square is a stack of `L` words from the list, one per row. Row `k` must spell the same word as column `k`, for every `k`. The same word may fill more than one row.

Return all the squares. Each square is a list of its rows from top to bottom.

## Examples

The source shows no example. I wrote all of these:

| Words | Output | Reason |
|---|---|---|
| `["ten", "cat", "ate", "are"]` | `[["cat","are","ten"], ["cat","ate","ten"]]` | In the first square, the columns also read `cat`, `are` and `ten`. |
| `["ab", "ba", "aa"]` | `[["aa","aa"], ["aa","ab"], ["ab","ba"], ["ba","aa"], ["ba","ab"]]` | The first square uses `aa` twice. |
| `["zzz"]` | `[["zzz","zzz","zzz"]]` | One word can fill every row. |
| `["abc", "def"]` | `[]` | Below `abc`, row 2 needs a word that starts with `b`. |
| `["b", "a"]` | `[["a"], ["b"]]` | A word of one letter is a square by itself. |
| `[]` | `[]` | There is no word to place. |

## Constraints

- The source gives no limits.
- In the standard form the words are distinct and short, so the squares are small.
- The source does not state the output order.

## Variants

The interview used an unknown variant. I wrote all of these as likely changes to practice.

1. **No reuse:** Each word can fill at most as many rows as it has copies in the list.
2. **Different words across and down:** You get one list for the rows and one list for the columns. The two lists may have different word lengths, so the grid may be a rectangle. Return every grid whose rows all come from the first list and whose columns all come from the second list. Passing the same list twice gives squares that may read differently across and down.
3. **Mixed lengths:** The words may have different lengths. Return the squares of every size, where each square uses words of one length.
4. **Fixed first row:** Return only the squares that start with a given word.
5. **First few squares:** Return the first `limit` squares in dictionary order without building the rest.
6. **Count only:** Return the number of squares, with reuse allowed.
7. **Check a square:** You get rows that may differ in length. Decide whether row `k` and column `k` match for every `k`.

## Follow-ups

The source shows no follow-up. I wrote all of these for practice.

1. How large can the output be, and what does that say about the running time?
2. You check the later columns as soon as you place a row. Is this needed for correctness, and when does it help?
3. How does a prefix tree compare with a hash map from each prefix to its words?
4. The output does not fit in memory. What do you change?
5. How would you use many cores?
6. The main diagonal must also spell a word from the list. How do you add that rule?

## Assumptions

1. **Repeated input words:** In the base problem and in variants 2 to 6, a repeated word counts once, so no square is listed twice. In variant 1, each copy can fill one more row. Equal copies still give one square in the output.
2. **Output order:** Squares come in dictionary order, compared row by row with Python's string order. Variant 3 lists shorter words first. The source does not state an order.
3. **Letters:** Any character is allowed, and characters match exactly. `A` and `a` are different. One letter means one Python character, so accented text should be normalized first.
4. **Empty list:** The answer is an empty list, or 0 for the count. In variant 2 the answer is empty when either list is empty.
5. **Zero-length words:** An empty word in a word list raises `ValueError`.
6. **Bad word lists:** Words of different lengths raise `ValueError`, except in variant 3 and between the two lists of variant 2. An item that is not a string raises `ValueError`. A single string in place of a list also raises it, because Python would read it as a list of letters.
7. **Variant 2:** Squares that read the same across and down are included. A grid and its mirror image across the diagonal are two results when they differ.
8. **Variant 4:** The given word must be in the list. If it is not, or if its length is different, the answer is empty. An empty string raises `ValueError`.
9. **Variant 5:** A limit of 0 returns an empty list. A negative number, a boolean or a value that is not an integer raises `ValueError`. A limit above the total returns every square.
10. **Variant 7:** A cell that is missing must mirror a cell that is also missing. An empty list of rows is valid, and an empty row is allowed. This function checks only the shape and the letters, so it does not use a word list.
