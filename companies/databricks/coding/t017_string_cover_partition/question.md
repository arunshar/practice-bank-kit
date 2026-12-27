# t017: Cover one string with the fewest substrings of another

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding (60 minutes) | **Reported month:** May 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Databricks interview (May 2026). The page gives a short list of requirements, one example and one follow-up. It gives no function signature and no size limits, so the signatures and limits below are mine.

## Problem

You get two strings, `source` and `target`. Spell `target` by joining substrings of `source`, and use as few substrings as you can.

A substring is an unbroken run of characters. Each piece is taken from the full `source` again, so pieces may repeat, overlap and appear in any order.

Return the pieces as index ranges into `source`, in the order that spells `target`. A range `(start, end)` is 0-based and includes both ends. Return `None` when `target` cannot be spelled.

```python
def fewest_ranges(source: str, target: str) -> Optional[List[Tuple[int, int]]]: ...
```

## Examples

The first row uses the two strings and the output from the source. The other rows are mine.

| `source` | `target` | Shortest answer | Reason |
|---|---|---|---|
| `"sabcd"` | `"abcdbcd"` | `[(1, 4), (2, 4)]` | The pieces are `abcd` and `bcd`. |
| `"abc"` | `"cba"` | `[(2, 2), (1, 1), (0, 0)]` | No two neighbors of `target` are neighbors in `source`. |
| `"aa"` | `"aaaaa"` | `[(0, 1), (0, 1), (0, 0)]` | The same range may be used again. |
| `"abc"` | `"abcx"` | `None` | `x` does not occur in `source`. |
| `"abc"` | `""` | `[]` | Nothing has to be spelled. |

**A warning about the reported example:** The page has two problems, and you should raise both in the interview.

- The page calls `"abcdbcd"` the source and `"sabcd"` the target. That order has no answer, because `s` does not occur in `"abcdbcd"`. A reader of the page pointed out that the roles are swapped, and the table above uses the corrected order.
- The page shows the output `[[1, 3], [4, 4], [2, 4]]`. In the corrected order it spells `abc`, `d` and `bcd`, so it is a valid cover. It has 3 pieces, and 2 are enough, so it is not a shortest answer.

## Constraints

- The source states no limits. I require `fewest_ranges` to handle 100,000 characters in each string.
- The strings may hold any characters, and case matters.

## Variants

1. **Short inputs (based on the source):** Write `fewest_ranges_small(source, target)` for lengths up to 200. It returns the same value as `fewest_ranges`. The page advises you to write a clean simple version first.
2. **Unmatched characters are allowed (based on the source):** The page tells you to ask whether a character that is missing from `source` means failure. Write `fewest_ranges_with_literals(source, target)` for the other choice. Each missing character is written as itself, as a one-character string in the list. For `source = "abcdbcd"` and `target = "sabcd"` it returns `["s", (0, 3)]`.
3. **One source and many targets (mine):** Write a class `SourceIndex(source)` with the methods `ranges(target)` and `contains(text)`. `ranges` returns the same value as `fewest_ranges`, and `contains` says whether `text` is a substring of `source`.

## Follow-ups

The first one comes from the source, which does not say which string loses the character. The others are mine.

1. One character is deleted. What is the new shortest answer? Write both readings:
   - `ranges_after_target_deletion(source, target, position)` deletes it from `target`.
   - `ranges_after_source_deletion(source, target, position)` deletes it from `source`. The ranges refer to the shortened source.
2. Now try every single deletion from `target`. Write `counts_after_each_target_deletion(source, target)`, which returns a list with the new smallest count for each position, or `None` where no answer exists. Can you avoid solving the whole problem again for each position?
3. How do you know that your count is the smallest one?
4. `target` arrives one character at a time. What can you output, and when?
5. Each piece has a cost that depends on its length, and you want the lowest total cost. What changes?
6. Each piece may hold at most `L` characters. What changes?
7. Each character of `source` may be used at most once. What changes?

## Assumptions

1. **Roles:** `source` is the string that the ranges point into, and `target` is the string to spell.
2. **Indexing:** Ranges are 0-based and include both ends. The reported output fits this choice.
3. **Impossible target:** The base function returns `None`. Variant 2 covers the other choice.
4. **Empty strings:** An empty `target` returns `[]`, even when `source` is empty. An empty `source` with a non-empty `target` returns `None`. A piece is never empty.
5. **Ties between splits:** When several shortest splits exist, return the one with the longest first piece, then the longest second piece, and so on.
6. **Ties between places:** When a piece occurs several times in `source`, return its leftmost occurrence.
7. **Literals:** In variant 2, only a character that is missing from `source` is written as itself, and each one is a separate entry.
8. **Deletion position:** The position is a 0-based index into the string that loses the character. A position outside that string raises `ValueError`, and this includes negative positions.
9. **Deletion size:** `counts_after_each_target_deletion` needs to handle about 2,000 characters in each string.
10. **Characters:** One Python `str` element is one character. No Unicode normalization is done.
