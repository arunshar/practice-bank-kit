# b023: Smallest string after duplicate letters are removed

**Metadata:** kind coding | topic stacks, queues and monotonic structures | role SWE | level untagged | round 30 minute slot | reported month untagged | mentions 2 | difficulty untagged

**Source:** This is a reported ByteDance interview (month not shown). Only a short summary was available. It gave the goal and two examples, so the other details below follow the standard form of the problem.

## Problem

You receive a string `s` in which characters may repeat. Delete characters until every different character of `s` is left exactly once. You may only delete, so the characters that stay keep their original order.

Many results can be valid. Return the one that comes first in dictionary order.

The summary did not say in words that the order is fixed. The second example settles it, because sorting the different letters of `cbacdcbc` would give `abcd`, and the stated answer is `acdb`.

## Examples

The first two examples come from the source. The others were written for this bank.

| `s` | Answer | Origin | Reason |
|---|---|---|---|
| `"bcabc"` | `"abc"` | source | The last three characters are already in the best order. |
| `"cbacdcbc"` | `"acdb"` | source | The only `a` leads. The only `b` after it comes later than the only `d`, so `abcd` cannot be formed. |
| `"cba"` | `"cba"` | bank | Nothing repeats, so nothing may be deleted. |
| `"aaaa"` | `"a"` | bank | One copy stays. |
| `"abacb"` | `"abc"` | bank | The first `a` and the first `b` stay. |
| `"xzbxab"` | `"xzab"` | bank | The only `z` comes before both copies of `b`, and `x` can stand before `z`. |
| `""` | `""` | bank | The string is empty. |

## Constraints

The source gave no limits. For practice, use these limits, which were chosen for this bank:

- The length of `s` is from 0 to 100,000.
- `s` may hold any characters, and upper and lower case are different characters.

## Variants

The source listed no variant. These four were added for this bank.

1. **Largest result:** Return the valid result that comes last in dictionary order.
2. **Custom order:** A second string `order` lists the characters from smallest to largest. Return the smallest valid result under that order.
3. **Positions:** Return the indices of the kept characters. When several index lists spell the best string, return the list that is smallest when compared from left to right.
4. **Up to k copies:** Keep exactly $\min(k, \text{count}(c))$ copies of each character `c`, and return the smallest such result. The base problem is the case $k = 1$.

## Follow-ups

The source listed no follow-up. An interviewer could reasonably ask these questions, which were written for this bank.

1. The code has a loop inside a loop. Why is it still linear?
2. Why is it safe to ignore a character that has already been kept?
3. What changes when the input has only lowercase English letters?
4. What would you do when the text is too large for memory?
5. How is this different from deleting exactly `m` characters to get the smallest string?
6. How would you test the solution without knowing the right answers?

## Assumptions

- **Order of kept characters:** The result is a subsequence of `s`. The second source example supports this reading.
- **Alphabet:** The source did not name one. The code accepts any characters and compares them by Unicode code point, so `"B"` comes before `"a"`. A letter with a separate combining accent counts as two characters.
- **Empty string:** An empty `s` gives an empty string, and variant 3 gives an empty list.
- **Ties in the string:** All valid results have the same length, so one is never a proper prefix of another. The best string is unique.
- **Ties in the positions:** Different index lists can spell the same string. Variant 3 returns the smallest list, so `"aaaa"` gives `[0]`.
- **Custom order:** `order` may list characters that `s` does not use. The code raises `ValueError` when `order` repeats a character or misses a character of `s`.
- **Value of k:** `k = 0` gives an empty string, a large `k` returns `s` unchanged, and a negative `k` raises `ValueError`.
