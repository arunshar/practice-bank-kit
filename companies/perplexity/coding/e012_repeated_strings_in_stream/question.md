# e012: Drop exact and near-duplicate strings from a stream

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** not stated | **Difficulty:** untagged in the source, medium (my estimate) | **Reported month:** not shown | **Mentions:** 1

**Source:** a reported Perplexity interview (month not shown). Only a short summary was available, and its last sentence was cut off. The two stages below come from that summary. The function names, the similarity measure, the examples and the limits are mine.

## Problem

Strings arrive one at a time. Write a filter that reads the stream and passes some of the strings on, in the order they came.

**Part 1, exact repeats:** Pass on each distinct string once, at its first appearance. Drop every later copy.

- `dedupe_exact(stream)` returns an iterator over the strings that pass.

**Part 2, near-duplicates:** Also drop a string when it is too similar to a string that you already passed on. The caller gives a similarity threshold. A string is dropped when its score against at least one kept string is greater than or equal to the threshold.

Use this similarity score. Take the set of all substrings of length `size` from each string, and call them grams. The score is the number of grams the two sets share, divided by the number of grams in their union. A string shorter than `size` has one gram, which is the whole string.

- `char_grams(text, size=3)` returns the set of grams as a frozenset.
- `gram_similarity(a, b, size=3)` returns the score as a float.
- `dedupe_near(stream, threshold, size=3)` returns an iterator over the strings that pass.
- `NearDeduper(threshold, size=3)` has `accept(text)`, which returns `True` when the string is kept and `False` when it is dropped.

Each decision must be made when the string arrives, before you read the next one. Scoring a new string against every kept string is a fair start for Part 2. Then make it do less work without changing any result.

## Examples

The source shows no examples. All of these are mine.

**Part 1:**

| Stream | Output |
|---|---|
| `"b", "a", "b", "c", "a"` | `"b", "a", "c"` |
| `"Hi", "hi", "hi "` | `"Hi", "hi", "hi "` |
| empty stream | nothing |

**Scores with `size = 3`:**

| a | b | Score |
|---|---|---|
| `"abcdef"` | `"bcdefg"` | 3 shared of 5, so 0.6 |
| `"abcdef"` | `"cdefgh"` | 2 shared of 6, so 1/3 |
| `"ab"` | `"abc"` | 0 |
| `"aaa"` | `"aaaa"` | 1.0 |

**Part 2 with `size = 3`:**

| Stream | Threshold | Output |
|---|---|---|
| `"breaking news today", "breaking news today!", "weather report", "breaking news today"` | 0.8 | `"breaking news today", "weather report"` |
| `"abcdef", "bcdefg", "cdefgh"` | 0.6 | `"abcdef", "cdefgh"` |
| `"bcdefg", "abcdef", "cdefgh"` | 0.6 | `"bcdefg"` |

In the second row, `"bcdefg"` is dropped, so it cannot block `"cdefgh"`. The third row has the same strings in another order, and the output changes.

## Constraints

The source gives no limits. This entry uses these:

- The stream can be endless, so output must appear as items arrive.
- `0 < threshold <= 1`, and `size` is an integer of at least 1.
- The kept strings and their grams fit in memory. Variant B removes this limit for Part 1.
- Strings can hold any Unicode characters.

## Variants

The source lists no variants. These are mine, and each one has code and tests:

**A. Edit-based score:** The threshold now applies to `(m - d) / m`. Here `m` is the longer length, and `d` is the smallest number of single-character insertions, deletions and substitutions that turn one string into the other. Two empty strings score 1.0. Write `edit_similarity(a, b)` and `dedupe_near_by_edits(stream, threshold)`. For `"color", "colour", "colon", "cat"` with threshold 0.8, the output is `"color", "cat"`.

**B. Fixed memory:** Part 1 may now remember at most `capacity` strings. Every item becomes the most recently seen one, even when it is dropped. When there are too many, forget the string that was seen longest ago. A forgotten string passes again if it returns. Write `dedupe_exact_bounded(stream, capacity)`. For `"a", "b", "a", "c", "a", "b"` with capacity 2, the output is `"a", "b", "c", "b"`.

## Follow-ups

The source names one trade-off, which is the first question here. The others are mine:

1. How does the cost of an exact check compare with the cost of a fuzzy check against everything kept so far?
2. Can Part 1 be exact with a fixed amount of memory on an endless stream? What would you give up?
3. The kept set grows to hundreds of millions of documents. How do you find near-duplicates now?
4. Common grams such as `"the"` appear in most strings. How do you stop them from dominating the cost, and still return the exact answer?
5. How would you treat case, spaces and Unicode forms?
6. How would you choose the similarity measure and the threshold?
7. How would you split the work over many machines?

## Assumptions

1. **Similarity measure:** The source does not name one. This entry uses gram sets of size 3 in Part 2, and Variant A uses edits.
2. **Tie rule:** A score equal to the threshold counts as a duplicate. The source mentions a similarity threshold and does not say how a tie is treated, so confirm this.
3. **Comparison set:** A new string is compared only with kept strings. A dropped string never blocks a later one.
4. **Order:** The output keeps the stream order, and the earliest string wins.
5. **Case and spaces:** Strings are compared exactly as they arrive. `"Hi"`, `"hi"` and `"hi "` are three different strings.
6. **Empty and short strings:** The empty string is a normal item. A string shorter than `size` has itself as its only gram, so two different short strings score 0.
7. **Threshold 1:** Part 2 with threshold 1 drops strings with equal gram sets, such as `"aaa"` and `"aaaa"`. It is therefore not the same as Part 1.
8. **Threshold 0:** This value is rejected, because every string after the first would be dropped.
9. **Characters:** A character is one Unicode code point, as in a Python string.
10. **Bad input:** A threshold, size or capacity outside its range raises `ValueError` at the call. A single string passed as the stream raises `TypeError` at the call. An item that is not a string raises `TypeError` when it is read.
