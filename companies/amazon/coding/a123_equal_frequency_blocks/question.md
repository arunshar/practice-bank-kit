# a123: Most equal-frequency blocks for every prefix

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given | **Round:** 40 minutes, stage not given | **Reported month:** not given | **Difficulty:** hard | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Amazon interview (month not given). Only a one-sentence summary was available. The examples, limits, variants, follow-ups and function names below are mine.

## Problem

You are given a string `text`. Look at each of its prefixes in turn, from the first character alone up to the whole string.

Cut a prefix into consecutive blocks that all have the same length. The cut is valid when every character occurs equally often in every block. The order of the characters inside a block does not matter. For example, `abba` can be cut into `ab` and `ba`, because each block has one `a` and one `b`.

For each prefix, find the largest number of blocks in a valid cut. Return these numbers as a list, where entry `i` belongs to the prefix that ends at index `i`. The bank's name is `max_blocks_per_prefix(text)`.

## Examples

The source shows no examples. All of these are mine.

| `text` | Output | Reason |
|---|---|---|
| `"aaaa"` | `[1, 2, 3, 4]` | Each single character is a block. |
| `"abba"` | `[1, 1, 1, 2]` | The full string cuts into `ab` and `ba`. |
| `"aabb"` | `[1, 2, 1, 1]` | The blocks `aa` and `bb` do not match, so the full string stays whole. |
| `"abbaab"` | `[1, 1, 1, 2, 1, 3]` | The full string cuts into `ab`, `ba` and `ab`. |
| `"ababaabb"` | `[1, 1, 1, 2, 1, 2, 1, 2]` | The full string cuts into `abab` and `aabb`. Blocks of length 2 fail, because the third one is `aa`. The prefix `ababaa` cuts into `aba` and `baa`. |

## Constraints

The source gives no limits. These are my choices.

- The length `n` satisfies $0 \le n \le 2 \cdot 10^5$.
- `text` may hold any characters. The base problem has at most about 100 different ones.

## Variants

The source shows no variants. Both of these are mine.

1. **Blocks of any length:** The blocks are still consecutive, but their lengths may differ. A cut is valid when each character makes up the same share of every block. Return the largest number of blocks for each prefix. The bank's name is `max_ratio_blocks_per_prefix(text)`.
2. **Reordering allowed:** You may rearrange the characters of a prefix before you cut it into blocks of equal length. Return the largest number of blocks for each prefix, using the original rule for a valid cut. The bank's name is `max_blocks_after_reordering(text)`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. **Many different symbols:** The input is now a sequence of tokens, and almost every token may be different. How do you keep the program fast? The bank's name is `max_blocks_large_alphabet(symbols)`.
2. **Characters arrive one at a time:** Report the answer right after each character, without knowing the final length. The bank's name is `PrefixBlockCounter`, with a method `add(char)`.
3. **Show the cut:** How do you also return the blocks for a chosen prefix?
4. **Only the whole string matters:** What becomes simpler when you need only the last answer?

## Assumptions

- **Blocks:** They are consecutive, they do not overlap, and together they cover the whole prefix.
- **One block:** The whole prefix is a valid cut on its own, so each answer is at least 1.
- **Same frequency:** Counts must match for each character between blocks. Different characters inside one block may have different counts, so `aab` and `aba` match.
- **Missing characters:** A character that is absent from one block must be absent from every block.
- **Characters:** One character is one Python code point. Upper and lower case differ, and spaces and digits count as ordinary characters.
- **Empty string:** The result is an empty list.
- **Bad input:** `PrefixBlockCounter.add` raises `ValueError` unless it gets a string of exactly one character. The other functions accept every string.
- **Tokens:** In the first follow-up, tokens are hashable values, and two tokens are the same when Python says that they are equal.
