# b078: Reverse word order and keep the spacing

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 60 minutes, in C++ | **Reported month:** Mar 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported ByteDance interview (Mar 2026). This is a single report. It gives the task, the function shape `reverseWords(s: str) -> str`, the follow-ups and the main spacing choice. It gives no worked examples and no size limits. The exact rules under Assumptions are my choices where the report leaves a point open.

## Problem

You get a string that holds words and spaces. A word is an unbroken run of characters that are not spaces.

Write `reverse_words(text) -> str`. The report calls it `reverseWords(s)`. It returns the same words in the opposite order. The letters inside each word keep their order. The result has exactly one space between two neighboring words, and it has no space at either end.

## Examples

The source shows no example, so all of these are mine. Quotes mark the ends of each string.

| `text` | Output | What it checks |
|---|---|---|
| `"one two"` | `"two one"` | the simplest case |
| `"  hi   big world "` | `"world big hi"` | extra spaces everywhere |
| `"a  bb ccc"` | `"ccc bb a"` | words with different lengths |
| `"   solo "` | `"solo"` | one word |
| `"   "` | `""` | no word |
| `""` | `""` | an empty string |

## Constraints

- The source gives no limits. The goal of time linear in the length $n$ of the string is mine.
- A string may start or end with spaces, and it may hold several spaces in a row.
- The reported round asked for C++. You can practice in Python with `exercise.py`, and `solution.cpp` is the C++ reference.

## Variants

The report names three forms: the base rule, the form that keeps the spacing, and a form in place on a mutable array of characters. The mirrored form is mine. `solution.py` has code for every form.

1. **Base reversal:** This is the Problem above.
2. **Keep the space counts:** Each position between words keeps its original number of spaces. This is follow-up 2 below.
3. **In place:** The input is a list of single characters, and the function changes that list with $O(1)$ extra space. For the base rule, write `reverse_words_in_place(chars)`. The list becomes shorter when spaces are removed.
4. **Mirrored gaps (mine):** Write `reverse_words_mirror_gaps(text)`. The gaps between the words are reversed together with the words.

## Follow-ups

The first four come from the report. The last three are mine.

1. **Test your code:** Write several test cases for your first solution and run them.
2. **Keep the spacing:** Change the first version so that the number of spaces between word positions matches the input. This is `reverse_words_keep_gaps(text)`. The table shows this rule next to the mirrored rule, and these examples are mine.

   | `text` | Gaps keep their places | Gaps are mirrored |
   |---|---|---|
   | `"a  bb ccc"` | `"ccc  bb a"` | `"ccc bb  a"` |
   | `"  hi   big world "` | `"  world   big hi "` | `" world big   hi  "` |
   | `"   solo "` | `"   solo "` | `" solo   "` |

3. **Less memory:** First improve the time and space of your solution and bring the extra space below $O(n)$. Then say whether you can do the work in place with $O(1)$ extra space. The in-place versions are `keep_gaps_in_place(chars)`, `keep_gaps_in_place_linear(chars)` and `mirror_gaps_in_place(chars)`.
   `keep_gaps_in_place` keeps the spacing with $O(1)$ extra space, even if it runs slower. `keep_gaps_in_place_linear` keeps the spacing in $O(n)$ time, and its extra space may grow with the number of words. `mirror_gaps_in_place` gives the mirrored gaps with $O(1)$ extra space.
4. **Defend the answer:** Argue the time and space cost of each version, and explain why your in-place method is correct.
5. **Other separators:** What changes if tabs, newlines or punctuation can also separate words?
6. **C++ and UTF-8:** What changes in C++ when the text is UTF-8?
7. **A large file:** The text is a file that is larger than memory. How do you produce the output with the original spacing?

## Assumptions

The source leaves several points open. This entry makes the following choices.

- **Base rule:** Extra spaces are collapsed to one, and spaces at the ends are removed.
- **Keep the spacing:** The $i$-th gap from the left has the same length in the output as in the input. This includes the gap before the first word and the gap after the last word. This matches the report, which asks for the same number of spaces between word positions. The mirrored meaning is variant 4.
- **Zero-length gaps:** The first and the last gap can have length zero. A gap between two words has at least one space, because otherwise the two words would be one word.
- **Ties:** Two words with equal lengths or equal letters get no special rule. They change places like any other pair.
- **No words:** For a string of spaces only, the base form returns `""`. The two forms that keep spacing return the input.
- **Space character:** Only the ASCII space separates words. A tab, a newline, a no-break space or a punctuation mark is part of a word.
- **Extra space:** The returned string does not count as extra space, and neither does the list that an in-place function changes. Python strings cannot be changed, so in-place code needs a list of characters.
- **Invalid lists:** An in-place function raises `ValueError` when an element is not a single character, and it leaves the list unchanged.
- **Trim or keep:** The report says to agree on this first. Here the base form trims and collapses, and follow-up 2 keeps every space.
- **Edge spaces when keeping:** The report speaks only of spaces between word positions. Keeping the leading and trailing runs in place is my choice.
- **Unexplained tag:** The listing also carried an in-memory database tag. Nothing in the report explains it, so this entry ignores it.
