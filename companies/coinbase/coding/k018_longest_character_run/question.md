# k018: Longest run of one character

**Metadata:** kind coding, topic two pointers and sliding window, roles MLE, level untagged, round ML coding list (exact round untagged), reported May 2026, difficulty untagged, mentions 1.

**Source:** a reported Coinbase interview (May 2026). Only one line of a trend guide was available. It gives a short title, a count of 1, and two notes: the input is a string, and the rightmost run wins a tie. The report behind this entry is also listed for a bagging classifier (k010), k-means (k011), a decision tree (k016), a neural network forward pass (k026) and multiple-choice questions on machine learning (k027). The source does not say whether all of them came in one round. The line gives no signature, example, limit, variant or follow-up. The rest follows the standard form of the problem. Every example, variant and follow-up below was written for this bank.

## Problem

You receive a string `s`. A run is a group of neighboring characters that are all the same character, and it extends as far as it can in both directions. Write `longest_run_character(s)`, which returns the character that forms the longest run in `s`.

Two or more runs can share the greatest length. In that case, return the character of the run that is furthest to the right. Return the empty string `""` when `s` is empty.

Equal characters that are separated by a different character belong to different runs.

## Examples

The source shows no examples. All of these were written for this bank:

```text
s = "aabbbcc"    -> "b"   (the run "bbb" is the longest)
s = "aabbcc"     -> "c"   (three runs have length 2, and "cc" is the rightmost)
s = "bbabaa"     -> "a"   ("bb" and the last "aa" tie, and "aa" is further right)
s = "aabaa"      -> "a"   (both runs of length 2 hold the same character)
s = "ababbba"    -> "b"
s = "abcd"       -> "d"   (every run has length 1)
s = "q"          -> "q"
s = "aaAAb"      -> "A"   (upper case and lower case differ)
s = ""           -> ""    (my own rule)
```

## Constraints

The source shows no limits. I chose these:

- The string holds between 0 and $10^6$ characters.
- It may contain any character, including spaces, digits and non-English letters.

## Variants

The source reports no variants. These four were written for this bank.

1. **Report the position:** Implement `longest_run_span(s)`. It returns `(start, end)` for the longest run `s[start:end]`, so `end` is not included. The rightmost run wins a tie. For `"aabaa"` the answer is `(3, 5)`, and for `""` it is `(0, 0)`.
2. **Best run of each character:** Implement `longest_run_per_character(s)`. It returns a dictionary from each character in `s` to the length of its own longest run. For `"aabaaa"` the answer is `{"a": 3, "b": 1}`.
3. **Circular string:** Implement `longest_circular_run(s)`. The last character is now a neighbor of the first one. The function returns only the length. For `"aabcaaa"` the answer is 5. One position may not be counted twice, so `"aaa"` gives 3.
4. **Text in pieces:** Implement `longest_run_in_pieces(pieces)`. The text arrives as a sequence of strings, and a run may continue from one piece to the next. It returns `(character, length)`, and the rightmost run wins a tie. For `["ab", "bb", "", "bc"]` the answer is `("b", 4)`. For no text it is `("", 0)`.

## Follow-ups

The source reports no follow-ups. All of these were written for this bank.

1. The interviewer now wants the leftmost run on a tie. What changes?
2. Can any method avoid reading most of the string?
3. The text is too large for one machine. How do you split the work and keep the tie rule?
4. You may replace up to `k` characters. What changes?
5. How would you write this in one or two lines of Python, and would you submit that version?
6. The input is a NumPy array of labels, and a Python loop is too slow. What do you do?
7. Which tests would you run first?

## Assumptions

- **Return value:** The source does not say whether to return the character, the run or its position. I return the character, because the reported title asks about a character. Variant 1 returns the position, and variant 4 also returns the length.
- **Empty string:** It has no run, so the answer is `""`. The span is `(0, 0)`, the dictionary is empty, and the circular answer is 0.
- **Shortest run:** A single character is a run of length 1.
- **Ties:** The rightmost run is the one with the largest start. Two different runs never overlap, so it also has the largest end. The rule compares runs by position and never by the characters themselves.
- **Equality:** Two characters match only when Python says that they are equal. Case matters, and spaces, digits and newlines count like any other character. One accented letter can be stored as two code points, and I do not normalize it.
- **Touching runs:** Two runs of different characters that touch stay separate. In the circular variant, the end run and the start run join only when their characters match.
- **Pieces:** An empty piece adds nothing, and it does not break a run. The sequence of pieces may be a generator that can be read only once. A plain string is also accepted, because it is a sequence of one-character strings.
- **Invalid input:** An `s` or a piece that is not a `str` raises `ValueError`. This covers `None`, `bytes` and a list. A `pieces` argument that cannot be iterated also raises `ValueError`.
- **Names:** The source gives no signature, so every function name was written for this bank.
