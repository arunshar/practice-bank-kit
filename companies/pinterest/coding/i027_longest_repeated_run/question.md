# i027: Longest run of one repeated character (LC 1446)

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** PhD MLE intern | **Level:** Intern | **Round:** online assessment on CodeSignal, 75 minutes in this sitting | **Reported month:** Jun and Oct 2026 | **Mentions:** 1

**Source:** a reported Pinterest interview (Oct 2026). Only a one-line summary and the LeetCode number were available. The page shows no signature, example, limit, variant or follow-up for this task. The details below follow the standard form of the problem, and every example, variant and follow-up is mine.

## Problem

You receive a string `s`. A run is a group of neighboring characters that are all the same character. Write `max_power(s)`, which returns the length of the longest run in `s`.

The function returns only the length. Equal characters that are separated by a different character belong to different runs.

This task is the one easy coding problem in the sitting. The same 75 minutes also hold six multiple choice questions, one fill-in-the-blank, a KNN implementation, and a decision tree with bagging. The time is tight, so aim to finish this task in a few minutes.

## Examples

The source shows no examples. All of these are mine:

```text
s = "pinnnterest"   -> 3    (the run "nnn")
s = "aabbbaa"       -> 3    (the four a's are not neighbors)
s = "xyyzzzz"       -> 4    (the run touches the end)
s = "abcd"          -> 1
s = "q"             -> 1
s = "aaAA"          -> 2    (upper case and lower case differ)
s = ""              -> 0    (my own rule, see Assumptions)
```

## Constraints

The source shows no limits. The standard form uses these:

- The string holds between 1 and 500 characters.
- It contains only lowercase English letters.

I ask for more than that. Your code should also handle an empty string, any character, and a string of $10^6$ characters.

## Variants

The source shows no variants for this task. These four are mine.

1. **Report the run:** Implement `longest_run_span(s)`. It returns `(start, end)` for the longest run `s[start:end]`, so `end` is not included. The earliest run wins a tie. For `"abbcc"` the answer is `(1, 3)`.
2. **Best run of each character:** Implement `longest_run_per_character(s)`. It returns a dictionary from each character in `s` to the length of its own longest run. For `"aabaaa"` the answer is `{"a": 3, "b": 1}`.
3. **Circular string:** Implement `longest_circular_run(s)`. The last character is now a neighbor of the first one. For `"aabcaaa"` the answer is 5. One position may not be counted twice, so `"aaa"` gives 3.
4. **Text in pieces:** Implement `longest_run_in_pieces(pieces)`. The text arrives as a sequence of strings, and a run may continue from one piece to the next. For `["ab", "bb", "", "bc"]` the answer is 4.

## Follow-ups

All of these are mine.

1. Can any method avoid reading the whole string?
2. The text is too large for one machine. How do you split the work?
3. You may replace up to `k` characters. What changes?
4. How would you write this in one or two lines of Python, and would you submit that version?
5. The input is a NumPy array of labels, and a Python loop is too slow. What do you do?
6. Which tests would you run before you submit?

## Assumptions

- **Empty string:** It has no run, so the length is 0. The span is `(0, 0)`, the dictionary is empty, and the circular answer is 0.
- **Shortest run:** A single character is a run of length 1, so every nonempty string gives at least 1.
- **Equality:** Two characters match only when Python says that they are equal. Case matters, and spaces, digits and newlines count like any other character. One accented letter can be stored as two code points, and I do not normalize it.
- **Ties:** `longest_run_span` returns the run with the smallest start. The other functions return lengths, so a tie does not affect them.
- **Touching runs:** Two runs of different characters that touch stay separate. In the circular variant, the end run and the start run join only when their characters match.
- **Pieces:** An empty piece adds nothing, and it does not break a run. The sequence of pieces may be a generator that can be read only once. A plain string is also accepted, because it is a sequence of one-character strings.
- **Invalid input:** An `s` or a piece that is not a `str` raises `ValueError`. This covers `None`, `bytes` and a list. A `pieces` argument that cannot be iterated also raises `ValueError`.
- **Name:** The page gives no signature, so I use `max_power`, which is close to the name in the standard form.
