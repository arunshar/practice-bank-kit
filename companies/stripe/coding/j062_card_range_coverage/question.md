# j062: Card range obfuscation: cover every card number of a BIN

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** Software Engineer. **Level:** untagged. **Round:** online assessment. **Reported month:** Dec 2026. **Mentions:** 1. **Source:** a reported Stripe interview (Dec 2026).

## Problem

A card number in this task has 16 digits. The first 6 digits are the BIN (the bank identification number). The last 10 digits are the offset, which runs from `0000000000` to `9999999999`.

You receive one BIN and `N` offset ranges. Each range has a start, an end and a card brand such as `VISA`. Both ends belong to the range. The ranges do not overlap, and they may arrive in any order. They may also leave offsets uncovered before the first range, between two ranges, or after the last range.

Return ranges that cover every card number of the BIN. Follow these rules.

1. The result is ordered by start, from low to high.
2. The result runs from the BIN plus `0000000000` to the BIN plus `9999999999`, with no uncovered number between neighbors.
3. You close a gap by stretching a range that already exists. Its brand stays the same.
4. For a gap before the first range, the first range starts earlier.
5. For a gap between two ranges, the lower range ends later.
6. For a gap after the last range, the last range ends later.
7. Each output number has all 16 digits, so zeros at the front of an offset are kept.

**Input:** the BIN on the first line, `N` on the second line, then `N` lines of the form `start,end,brand`.

**Output:** one line per range of the form `full_start,full_end,brand`.

**Signatures used by the tests:**

- `solve(text: str) -> str` takes the whole input and returns the output lines joined by newlines.
- `cover_bin(bin_code: str, records: list[str]) -> list[str]` takes the BIN and the `N` range lines.

## Examples

Examples 1 and 2 come from the source. Example 3 is mine.

**Example 1:**

```text
Input
777777
2
1000000000,3999999999,VISA
4000000000,5999999999,MASTERCARD

Output
7777770000000000,7777773999999999,VISA
7777774000000000,7777779999999999,MASTERCARD
```

**Example 2:**

```text
Input
123456
3
5000000000,6000000000,AMEX
1000000000,2000000000,VISA
3000000000,4000000000,MASTERCARD

Output
1234560000000000,1234562999999999,VISA
1234563000000000,1234564999999999,MASTERCARD
1234565000000000,1234569999999999,AMEX
```

**Example 3 (mine):**

```text
Input
000001
1
0000000007,0000000007,VISA

Output
0000010000000000,0000019999999999,VISA
```

## Constraints

- The source states $1 \le N \le 10^5$ and says that the ranges do not overlap.
- Offsets can be larger than a 32-bit integer holds.
- The source names these edge cases: a single range, ranges that already touch, a first range that starts after `0000000000`, and a last range that ends before `9999999999`.

## Variants

The source page shows no variant. The two below are my practice additions.

- **Join equal neighbors:** Write `join_same_brand(lines: list[str]) -> list[str]`. It takes output lines and returns them with each run of touching lines of one brand written as one line.
- **Brand lookup:** Write a class `CardTable(bin_code, records)` with a method `brand_of(card_number: str) -> str`. It returns the brand from the covered result, and it answers many queries about one BIN. A card number that is not exactly 16 ASCII digits, or that belongs to another BIN, raises `ValueError`.

## Follow-ups

The source page shows no follow-up. These are my practice additions.

1. What do you do if two input ranges overlap?
2. How does the work change if the input already arrives ordered by start?
3. The input has 100 million ranges and does not fit in memory. What do you do?
4. New ranges arrive one at a time, and lookups happen between arrivals. What do you store?
5. The BIN becomes 8 digits and the card number stays at 16 digits. What changes?

## Assumptions

- **Field width:** The BIN is exactly 6 ASCII digits. Each offset is exactly 10 ASCII digits. Anything else raises `ValueError`.
- **Range order inside a line:** A range with `start > end` raises `ValueError`. A range with `start == end` is valid and holds one number.
- **Overlap:** Two ranges overlap when they share at least one offset, so an end equal to the next start is an overlap. The code raises `ValueError`.
- **Touching:** Ranges with `next start = end + 1` touch. They need no change at that boundary.
- **Same brand neighbors:** The base task keeps one output line per input range, even when neighbors share a brand.
- **Empty input:** `N = 0` raises `ValueError`, because no brand exists to stretch.
- **Count line:** `N` must be written in ASCII digits and must equal the number of range lines.
- **Spaces:** Spaces around a field are ignored. Blank lines at the start or end of the whole input are ignored.
- **Brand:** A brand is any non-empty text without a comma. Its case is kept.
- **Upper limit:** The code does not reject `N` above $10^5$.
