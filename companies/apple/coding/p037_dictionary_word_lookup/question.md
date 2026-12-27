# p037: Dictionary word lookup that must scale

**Metadata:** kind coding | topic trees, tries and linked lists | role Software Engineer, on an ASE Data team (the catalog also files it under Data Engineer) | level not tagged | round: technical phone screen, one hour with two interviewers | reported Jul 2026 | mentions 1

**Source:** A reported Apple interview (Jul 2026). Only a short summary was available. It says that the task was dictionary lookup, that the first input was very small, and that the interviewer then asked how to optimize. Two other candidates say in the replies that they had this round. The report gives no signatures, no limits and no examples, so those parts were written for this bank.

**The hour:** The same hour also held the design question p072. One candidate got about 35 minutes for the code, then 20 minutes of design and 5 minutes of questions. Another did the design first and had only 10 minutes left for the code.

## Problem

**Part 1, dictionary lookup:** You receive a list of words. Build a dictionary that supports three operations, and expect many calls to each one.

1. Add a word.
2. Say whether an exact word is in the dictionary.
3. Say whether any word in the dictionary starts with a given piece of text.

**Part 2, dictionary words in a letter grid (probable, not confirmed):** You receive a grid with one character in each cell, and a list of words. Return every word that can be traced through the grid. A trace starts at any cell and moves up, down, left or right. It uses each cell at most once within one word.

Start with code that is correct on a small input. Then explain how you would change it for a large dictionary, and write that version.

One reply hints at problem number 212 on LeetCode, which is the grid task in Part 2. The hint is a sound-alike code for the digits, so this reading is an inference. Practice both parts.

## Examples

The source gives no examples. All of the examples below were written for this bank.

**Part 1:** The words are `car`, `card`, `care`, `cat`, `dog` and `do`.

| Text | Exact word? | Start of some word? |
|---|---|---|
| `car` | `True` | `True` |
| `ca` | `False` | `True` |
| `cards` | `False` | `False` |
| `do` | `True` | `True` |
| `Dog` | `False` | `False` |
| (empty) | `False` | `True` |

**Part 2:** The grid has three rows.

```
c a t s
x r o e
d o g m
```

| Words | Result |
|---|---|
| `goes`, `cart`, `cats`, `dog`, `toot` | `goes`, `cats`, `dog` |

The letters of `cart` are all in the grid, but `r` and `t` do not touch along a side. The word `toot` needs a second `t`, and the grid has only one.

| Grid rows | Word | Result |
|---|---|---|
| `aa` | `aa` | found |
| `aa` | `aaa` | not found |
| `ab`, `cd` | `abdc` | found |
| `ab`, `cd` | `abcd` | not found |

## Constraints

The source states only that the first input was very small. This bank uses the following limits.

- The dictionary holds up to 100,000 words, and most words have at most 20 characters.
- Some words may be much longer, so the code must not fail on a word of several thousand characters.
- The grid has up to 12 rows and 12 columns in the usual case, and the words for the grid have at most 10 characters.
- Words and cells may hold any Unicode characters, so do not assume the letters a to z.

## Variants

The source describes no variant. Part 2 comes from the hint in the reply, and the rest were written for this bank.

1. **One word in the grid:** Say whether a single word can be traced. This is a natural first step in Part 2.
2. **Diagonal moves:** A trace in the grid may also move diagonally.
3. **Remove a word:** Delete one word and leave every other answer correct.
4. **Complete a prefix:** List the words that start with a prefix in sorted order, and stop after a given number of them.
5. **Wildcard:** A `.` in the search text stands for exactly one character of any kind.
6. **Longest match:** Return the longest dictionary word that a given text starts with.

## Follow-ups

1. How would you optimize the first solution? This one comes from the source, and the rest were written for this bank.
2. A built-in hash set also answers the exact lookup. When is it the better choice?
3. The dictionary takes too much memory. What do you change?
4. The dictionary has a billion words and does not fit on one machine. What do you do?
5. Many threads read the dictionary while a few updates arrive. How do you keep it correct?
6. The grid becomes very large. How do you use more cores?
7. How would you support search with one typing mistake?

## Assumptions

- **The structure the interviewer wanted:** The report names it. This file leaves it out so that you can practice, and `solution.md` states it.
- **Case and characters:** Case matters. One character is one Unicode code point, and no text is normalized.
- **Empty word:** An empty string cannot be added, and trying raises `ValueError`. A lookup of the empty string gives `False`.
- **Empty prefix:** Every word starts with the empty string. The answer is therefore `True` when the dictionary holds a word and `False` when it holds none.
- **A word and its own prefix:** A word counts as a start of itself.
- **Repeated words:** Adding a word twice has no effect the second time. The call returns `False`.
- **Removal:** Removing an absent word changes nothing and returns `False`.
- **Sorted order:** Sorted order means Python string order, which compares code points.
- **Limit:** The limit is a whole number of at least 0. The value 0 gives an empty list, and a negative value raises `ValueError`.
- **Wildcard:** The `.` matches one character and never zero characters. The whole pattern must match the whole word. A real dot in a word can be matched only through the wildcard, which also accepts other characters.
- **Grid neighbors:** Two cells touch when they share a side. They touch at a corner only in the diagonal variant. The edges do not wrap around.
- **Grid reuse:** A cell can serve two different words, but it cannot appear twice in one trace.
- **One-letter word:** A word of one letter needs one cell and no move.
- **Grid result:** Each word appears once, in the order of its first appearance in the input list. The inputs do not change.
- **Bad input:** Rows of different lengths, a cell that is not exactly one character, an empty word, and a single string in place of the list all raise `ValueError`. A grid with no cells is valid and gives an empty list.
