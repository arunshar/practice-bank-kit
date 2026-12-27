# w055: Queries on a run-length encoded string

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE | level not stated | round phone screen, 45 minutes | reported month Jan 2026 | mentions 1 | difficulty medium

**Source:** a reported Waymo interview (Jan 2026). A summary from Sep 2026 also mentions the question. It may cover the same report, so the mention count stays 1.

## Problem

A string is run-length encoded as a series of pairs. Each pair is one character followed by the number of times it repeats. For example, the text `BAAEEEC` is encoded as `B1A2E3C1`. A count may have several digits.

Answer questions about the decoded text without building the decoded text.

**Part 1:** Return the character at position `p` of the decoded text. Positions start at 0. The signature in this bank is `find(encoded, p)`. The same operation is also reported as `char Find(int p)` on a stored string, which is `RunLengthString(encoded).find(p)` here.

**Part 2:** Now assume that the decoded text is sorted. Implement `find_by_value(target, left, right)`, reported as `char FindByValue(char target, int left, int right)`. It looks at decoded positions `left` to `right`, both included. It returns the largest character there that is strictly greater than `target`. When no such character exists, it returns a marker for "none", which is `None` in this bank.

## Examples

These Part 1 examples come from the source.

| Call | Result |
|---|---|
| `find("B1A2E3C1", 0)` | `"B"` |
| `find("B1A2E3C1", 2)` | `"A"` |
| `find("B1A2E3C1", 4)` | `"E"` |
| `find("B1A2E3C1", 6)` | `"C"` |

One report also shows a console form. The input lines are `B1A2E3C1` and `0`, and the output is `B`.

The source gives no Part 2 example, and its Part 1 string is not sorted. These examples are additions for this bank. They use `s = RunLengthString("A2B3D1")`, which stands for `AABBBD`.

| Call | Result |
|---|---|
| `s.find_by_value("A", 0, 4)` | `"B"` |
| `s.find_by_value("B", 0, 4)` | `None` |
| `s.find_by_value("C", 2, 5)` | `"D"` |
| `s.find_by_value("A", 3, 1)` | `None` |

## Constraints

The source gives no numeric limits. This bank uses these choices for practice:

- The encoded string has up to 1,000,000 characters.
- One count is at most $10^{12}$, so the decoded text can be far too large to build.
- A stored string may receive up to 100,000 queries.

## Variants

1. **Any order:** This one comes from the source. Drop the sorted assumption in Part 2 and answer the same question on any decoded text. The signature in this bank is `find_by_value_any_order(target, left, right)`. For `RunLengthString("B1A2E3C1")`, the call `("A", 0, 2)` returns `"B"`, and the call `("C", 6, 6)` returns `None`. These two examples are additions.

## Follow-ups

The source states only the variant above. All of these are additions for this bank.

1. You will receive many queries on the same string. What do you prepare once, and what does each query cost?
2. What should happen for a position past the end, a reversed range, or a run of length zero?
3. The runs can now change, so that a run gets a new character or a new length. What changes in your design?
4. Write `encode` and `decode` for this format, and say which texts the format cannot hold.

## Assumptions

Every item is a choice made for this bank, because the source leaves the point open.

1. A character is one Python code point that is not an ASCII digit `0` to `9`. A digit as a character would make the format ambiguous.
2. Characters are ordered by code point, so every upper case Latin letter is smaller than every lower case one.
3. A count is one or more ASCII digits. Leading zeros are allowed.
4. A run of length 0 adds nothing. It does not count when the bank checks whether the text is sorted.
5. Neighboring runs may repeat a character.
6. A badly formed encoded string raises `ValueError`. The whole string is checked, even when the answer comes early.
7. A position outside `0` to `length - 1` raises `ValueError`. This includes negative positions and every position of an empty text.
8. In a range query, `left` and `right` must both be valid positions. If `left > right`, the range is empty and the result is `None`.
9. `target` is exactly one character, and it does not need to appear in the text. Any other string raises `ValueError`.
10. Sorted means that no character is smaller than the one before it. `find_by_value` raises `ValueError` on a text that is not sorted.
11. A range query returns `None` when no character qualifies.
