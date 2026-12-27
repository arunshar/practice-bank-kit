# f058: Do two encoded strings share an original

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Difficulty:** hard | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported:** month untagged | **Mentions:** 1

**Source:** a reported Snowflake interview (month not shown). Only a title, a one-sentence summary and topic tags were available. The summary gives the encoding rule, the free splitting of digits and the yes or no question. The limits and the signature follow the well-known standard form of this problem (LeetCode 2060).

## Problem

You can encode a string in two steps. First, cut it into non-empty pieces. Then replace any of the pieces with its length, written as a decimal number, and keep the other pieces as they are. The encoded string is everything joined back together with no separators.

For example, `planet` can become `p4t`, `6`, `pl22` or `planet`. In `pl22`, the pieces `an` and `et` each became `2`.

Because there are no separators, a block of digits is ambiguous. The block `22` can mean one piece of 22 characters, or two pieces of 2 characters each. Every such split is allowed.

You receive two encoded strings, `s1` and `s2`. Write `share_original(s1, s2)`. It returns `True` when at least one original string can be encoded as `s1` and also as `s2`, and `False` otherwise.

## Examples

The source showed no examples. The first five are examples of the standard form, and the last five are ours.

| `s1` | `s2` | Result | Reason |
|---|---|---|---|
| `internationalization` | `i18n` | `True` | 18 characters sit between the first `i` and the last `n`. |
| `l123e` | `44` | `True` | Read `l`, 1, 2, 3, `e` for 8 characters, and read 4 and 4 for 8 characters. |
| `a5b` | `c5b` | `False` | The first characters differ. |
| `112s` | `g841` | `True` | Read 1, 12, `s` and read `g`, 8, 4, 1. Both cover 14 characters. |
| `ab` | `a2` | `False` | The lengths are 2 and 3. |
| `a1` | `1b` | `True` | The original is `ab`. |
| `12` | `abc` | `True` | Read 1 and then 2. |
| `12` | `abcd` | `False` | `12` covers 3 or 12 characters, and never 4. |
| `a1c` | `1b1` | `True` | The original is `abc`. |
| `a1c` | `2d` | `False` | The lengths agree, but the third characters differ. |

## Constraints

The source did not show any limits. These follow the standard form.

- $1 \le |s1|, |s2| \le 40$.
- The strings hold lowercase English letters and the digits `1` to `9`.
- At most 3 digits stand next to each other.

## Variants

The source showed no variants. These three are ours.

1. **Return an original:** Write `find_shared_original(s1, s2, filler="a")`. It returns one original string that fits both inputs, or `None`. Any correct answer is accepted. Positions that neither input fixes hold `filler`.
2. **Check one original:** Write `is_encoding_of(original, encoded)`. It returns `True` when `original` can be encoded as `encoded`, with the same free splitting of digits.
3. **No splitting:** Write `share_original_whole_numbers(s1, s2)`. It answers the base question when a block of digits is always one number, so `12` means twelve characters only.

## Follow-ups

The source showed no follow-ups. These are likely ones, and they are ours.

1. How would you change the code if the digit `0` were allowed, as in `10`?
2. What happens when a block of digits can be much longer than 3?
3. How would you handle $k$ encoded strings? Is it enough to check every pair?
4. How would you cut the memory use?
5. How would you test this code?

## Assumptions

- **Limits:** We enforce the limit of 3 neighboring digits, because the cost depends on it. We do not enforce the length limit of 40, and longer inputs work.
- **Digit zero:** `0` is not allowed anywhere, and it raises `ValueError`.
- **Digits:** Only the ASCII digits count as digits. Every other character stands for itself, so uppercase letters, symbols and digits of other scripts work as plain letters.
- **Neighboring pieces:** Two neighboring pieces may both be replaced. The free splitting of digits requires this.
- **Empty input:** The standard form excludes it. We let the empty string encode only the empty original, so two empty strings give `True`.
- **Exact lengths:** Both encoded strings must cover the whole original. A difference of one character gives `False`.
- **Original:** The original holds no digits. `is_encoding_of` raises `ValueError` when it does.
- **Filler:** It must be one character that is not an ASCII digit. Any other value raises `ValueError`.
- **Wrong types:** A value that is not a string raises `ValueError`.
