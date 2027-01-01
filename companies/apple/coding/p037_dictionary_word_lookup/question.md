# p037: Dictionary word lookup that must scale

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** Software Engineer, and Software Engineer on an ASE Data team (the source also files that report under Data Engineer) | **Level:** untagged | **Round:** phone screen (both reports) | **Difficulty:** medium | **Frequency:** single report for the prefix tree, and one separate report for the data team round | **Reported:** Mar and Jul 2026 | **Mentions:** 2

**Source:** two reported Apple interviews.

- **Mar 2026, software engineer phone screen:** The source gives the full statement of Problem 1, with the class, one example and the limits. It was asked on its own.
- **Jul 2026, ASE Data team phone screen:** Only a short summary was available. It says that the task was dictionary lookup, that the first input was very small, and that the interviewer then asked how to optimize. Two other candidates say that they had this round. That report gives no signatures, no limits and no examples.

**The data team hour:** One hour with two interviewers also held the design question p072. One candidate got about 35 minutes for the code, then 20 minutes of design and 5 minutes of questions. Another did the design first and had only 10 minutes left for the code.

## Problem

**Problem 1, prefix tree (full statement in the source):** A prefix tree, also called a trie, stores a set of strings so that whole words and word beginnings are fast to find. Autocomplete and spell checkers use it. Write a class `PrefixTree` with these members.

| Member | What it does |
|---|---|
| `PrefixTree()` | Creates an object that holds no words. |
| `insert(word)` | Stores `word` and returns nothing. |
| `search(word)` | Returns `True` if exactly this word was inserted before, and `False` otherwise. |
| `startsWith(prefix)` | Returns `True` if at least one inserted word begins with `prefix`, and `False` otherwise. |

**Problem 2, dictionary lookup that must scale (summary only):** You receive a small list of words, and you must look up words in it. Start with code that is correct on the small input. Then explain how you would change it for a large dictionary and many calls, and write that version. The report gives no interface, so practice with the class from Problem 1.

**Problem 3, dictionary words in a letter grid (probable, not confirmed):** You receive a grid with one character in each cell, and a list of words. Write `find_words_in_grid(grid, words)`, which returns every word that can be traced through the grid. A trace starts at any cell and moves up, down, left or right. It uses each cell at most once within one word.

A hint from another candidate points to problem number 212 on LeetCode, which is the grid task. The hint is indirect, so this reading is an inference.

## Examples

**Problem 1 (from the source):** The calls run in this order on one object.

| Call | Result |
|---|---|
| `PrefixTree()` | nothing |
| `insert("dog")` | nothing |
| `search("dog")` | `True` |
| `search("do")` | `False` |
| `startsWith("do")` | `True` |
| `insert("do")` | nothing |
| `search("do")` | `True` |

The source writes the calls as one flat list of names and arguments. It uses the name `Trie` for the constructor in that list and `PrefixTree` everywhere else.

**Problem 3 (written for this bank):** The grid has three rows.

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

**Variant 1 (written for this bank):** The words are `car`, `card`, `care`, `cat`, `dog` and `do`.

| Text | Exact word? | Start of some word? |
|---|---|---|
| `car` | `True` | `True` |
| `ca` | `False` | `True` |
| `cards` | `False` | `False` |
| `do` | `True` | `True` |
| `Dog` | `False` | `False` |
| (empty) | `False` | `True` |

## Constraints

**Problem 1 (from the source):**

- Each word and each prefix has 1 to 1000 characters.
- Words and prefixes hold only lowercase English letters.
- The source gives no limit on the number of calls.

**Problems 2 and 3 and the variants:** The source states only that the first input was very small. This bank uses the following limits.

- The dictionary holds up to 100,000 words, and most words have at most 20 characters.
- Some words may be much longer, so the code must not fail on a word of several thousand characters.
- The grid has up to 12 rows and 12 columns in the usual case, and the words for the grid have at most 10 characters.
- Words and cells may hold any Unicode characters.

The reference code for Problem 1 does not enforce the source limits. It also accepts longer words and other characters.

## Variants

The source describes no variant. All of these were written for this bank. The bank built the class in Variant 1 when it had only the short summary of the data team round.

1. **Larger dictionary class:** `WordDictionary(words)` starts with a collection of words. `add(word)` returns `True` if the word is new and `False` if it was already stored. `contains(word)` and `has_prefix(prefix)` answer the two questions of Problem 1, and `len()` gives the number of different words.
2. **Remove a word:** `remove(word)` deletes one word and leaves every other answer correct. It returns whether the word was stored.
3. **Complete a prefix:** `words_with_prefix(prefix, limit=None)` lists the words that start with a prefix in sorted order, and stops after `limit` of them.
4. **Wildcard:** `matches(pattern)` says whether a stored word fits the pattern. A `.` in the pattern stands for exactly one character of any kind.
5. **Longest match:** `longest_word_starting(text)` returns the longest stored word that the text starts with, or `None`.
6. **One word in the grid:** `word_in_grid(grid, word)` says whether a single word can be traced. This is a natural first step in Problem 3.
7. **Diagonal moves:** Both grid functions take `diagonal=True`, and a trace may then also move diagonally.

## Follow-ups

1. How would you optimize the first solution? This one comes from the data team report, and the rest were written for this bank.
2. A built-in hash set also answers `search`. When is it the better choice?
3. Each node must store links to its children. Which layouts can you use, and what does each one cost?
4. The dictionary takes too much memory. What do you change?
5. The dictionary has a billion words and does not fit on one machine. What do you do?
6. Many threads read the dictionary while a few updates arrive. How do you keep it correct?
7. The grid becomes very large. How do you use more cores?
8. How would you support search with one typing mistake?

## Assumptions

- **Case and characters:** Case matters. One character is one Unicode code point, and no text is normalized.
- **Empty word:** The source promises at least one character. In this bank, `insert` and `add` raise `ValueError` for an empty string, and a lookup of the empty string gives `False`.
- **Empty prefix:** Every word starts with the empty string. The answer is therefore `True` when at least one word is stored and `False` when none is.
- **A word and its own prefix:** A word counts as a start of itself.
- **Repeated words:** Storing a word twice has no effect the second time.
- **Not a string:** Every method that takes text raises `ValueError` for a value that is not a string.
- **Removal:** Removing an absent word changes nothing and returns `False`.
- **Sorted order:** Sorted order means Python string order, which compares code points.
- **Limit:** The limit is a whole number of at least 0. The value 0 gives an empty list, and a negative value raises `ValueError`.
- **Wildcard:** The `.` matches one character and never zero characters. The whole pattern must match the whole word. A real dot in a word can be matched only through the wildcard, which also accepts other characters.
- **Grid neighbors:** Two cells touch when they share a side. They touch at a corner only in the diagonal variant. The edges do not wrap around.
- **Grid reuse:** A cell can serve two different words, but it cannot appear twice in one trace.
- **One-letter word:** A word of one letter needs one cell and no move.
- **Grid result:** Each word appears once, in the order of its first appearance in the input list. The inputs do not change.
- **Bad input:** Rows of different lengths, a cell that is not exactly one character, an empty word, and a single string in place of the list all raise `ValueError`. A grid with no cells is valid and gives an empty list.
