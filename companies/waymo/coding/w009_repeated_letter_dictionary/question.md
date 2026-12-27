# w009: Dictionary words behind a string with repeated letters

**Metadata:** kind coding, topic two pointers and sliding window, roles SWE, level not stated, round onsite coding, reported Sep 2026 (the interview was in Apr to Jun 2026), difficulty not stated, mentions 1.

**Source:** a reported Waymo interview (Sep 2026). The candidate's own report is one sentence with one example word. The source then adds a detailed version with a fixed rule, an input format and limits. Nobody confirmed that the interviewer used that rule. The base problem below is the detailed version, and variant 1 is the other rule that the source discusses. The function names are ours.

## Problem

Someone typed a word, and some of its letters came out more than once. You get the typed string and a dictionary. Return every dictionary word that the string stands for when the repeated letters are ignored.

The base problem uses this rule. Take each stretch of equal neighboring letters in the string and shrink it to one letter. A dictionary word matches when it is exactly equal to the shrunken string. The dictionary words themselves are not changed.

Write these functions:

| Function | Result |
|---|---|
| `collapse_runs(text)` | The string after each stretch of equal neighboring letters is shrunk to one letter. |
| `matching_words(text, dictionary)` | The list of dictionary words that match, in dictionary order. |
| `solve(data)` | The full printed output for a full input text in the format below. |

**Input format:** The first line is the string `s`. The second line is the number `n`. The next `n` lines hold one dictionary word each.

**Output format:** Print each match on its own line. Print one empty line when nothing matches.

## Examples

**Example 1 (source):** `s` is `heellp`, and the dictionary is `help, hello, heellp, heap, held`. The result is `help`. As full input text it looks like this, and the output is the single line `help`.

```
heellp
5
help
hello
heellp
heap
held
```

**Example 2 (source):** These strings shrink as shown.

| String | Shrunken string |
|---|---|
| `heellp` | `help` |
| `aaabcc` | `abc` |
| `book` | `bok` |

**Example 3 (ours):** `s` is `book`, and the dictionary is `book, bok, bk`. The result is `bok`. The word `book` does not match under the base rule.

**Example 4 (ours):** `s` is `abba`, and the dictionary is `aba, ab, aba`. The result is `aba, aba`. The two letters `a` are not neighbors, so both stay.

**Example 5 (ours):** `s` is `cat`, and the dictionary is `dog`. The result is an empty list, and the printed output is one empty line.

## Constraints

These limits come from the source.

- $1 \le |s| \le 10^5$, and `s` is lowercase.
- $1 \le n \le 10^5$.
- All dictionary words together hold at most $10^6$ characters.

## Variants

1. **Words keep their own double letters (source, marked there as not confirmed):** The typed string was made from a word by writing each letter one or more times in place. A word matches when it could have produced the string this way. Write `is_stretched(text, word)`, which returns a boolean, and `stretched_words(text, dictionary)`, which returns the list of matches in dictionary order. Your solution should stay fast at the full limits above.

   | String | Dictionary | Result | Origin |
   |---|---|---|---|
   | `heellp` | `help, hello, heellp, heap, held` | `help, heellp` | source input, our result |
   | `boook` | `bok, book, boook, booook` | `bok, book, boook` | ours |
   | `helo` | `hello, helo` | `helo` | ours |

2. **Many strings, one dictionary (ours):** The dictionary is fixed, and many typed strings arrive one after another. Write a class `StretchLookup(dictionary)` with a method `matches(text)`. It returns the same list as `stretched_words(text, dictionary)`.

## Follow-ups

The source raises the first two as points to clarify. The others are ours.

1. Must the repeated letters be next to each other? What changes if they can be anywhere in the string?
2. May matching only remove extra copies, or may it also add or change letters?
3. Which rule would you pick when the interviewer gives only the one-sentence version, and how would you show the difference?
4. The dictionary does not fit in memory, or the typed string arrives as a stream. What changes?
5. A letter only counts as stretched when its group in the string has three or more copies. How does your code for variant 1 change?
6. How would you test the matcher?

## Assumptions

- **Rule:** The base functions use the shrinking rule, and variants 1 and 2 use the rule that keeps double letters. The source does not say which one the interviewer wanted.
- **Neighbors only:** Only equal letters that are next to each other count as repeats.
- **Ties in variant 1:** A group in the string may be exactly as long as the group in the word, or longer. It may not be shorter.
- **Full use:** Both strings must be used up completely. Extra letters at the end of either one prevent a match.
- **Duplicates:** A word that appears twice in the dictionary appears twice in the result.
- **Order:** The result keeps the dictionary order.
- **Empty strings:** The functions accept them, although the limits exclude them. An empty string shrinks to an empty string, and it matches only an empty word.
- **Alphabet:** The source says lowercase. The functions compare characters exactly and accept any character, so `A` and `a` are different.
- **Bad arguments:** A `text`, a `word` or a dictionary entry that is not a string raises `ValueError`. A dictionary that is itself one string also raises `ValueError`.
- **Input text for `solve`:** Spaces around a line are removed. The count must use only the ASCII digits 0 to 9 and must be at least 1. An empty `s`, an empty word, a bad count, too few words, or extra non-blank lines raise `ValueError`. Blank lines at the end are allowed.
- **Output text from `solve`:** Every line ends with a newline, so the output with no match is exactly one newline character.
- **Lookup copy:** `StretchLookup` keeps its own copy. A later change to the caller's list has no effect.
