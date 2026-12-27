# g109: Email checksum and verification string lookup

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE II early career, level early career, round online assessment on HackerRank (problem 1 of 2), reported month May 2026, mentions 1.

**Source:** a reported Google interview (May 2026). The report gives 90 minutes for both problems, and 30 minutes is listed for this one. It is tagged easy.

## Problem

A mail product runs an anti-spam check on each message. You get three inputs: the email body `email`, a second string `verification`, and an integer chunk size `k`.

Cut `email` into consecutive chunks of `k` characters that do not overlap. Handle the chunks from left to right.

1. Turn each character of the chunk into a number. The letters `a` to `z` become 0 to 25. The characters `:`, `/` and `.` become 26, 27 and 28.
2. Add the numbers. The total is the checksum of the chunk.
3. Pick the character of `verification` at index `checksum % len(verification)`, counting from 0.
4. Append that character to the output.

Return the output string.

The function to write is `build_verification(email: str, verification: str, k: int) -> str`.

## Examples

The source shows no examples. Both examples below were written for this bank.

**Example 1:**

```
email = "abc", verification = "xyz", k = 2
output = "yz"
```

The first chunk `ab` has checksum 1, which picks `y`. The last chunk `c` is short and has checksum 2, which picks `z`.

**Example 2:**

```
email = "http://a.b", verification = "abcdefg", k = 3
output = "dfgb"
```

The chunks are `htt`, `p:/`, `/a.` and `b`. Their checksums are 45, 68, 55 and 1. The indices are 3, 5, 6 and 1.

## Constraints

The source states no limits on any input. The assumptions below fix the open rules.

## Variants

These are choices that the source leaves open. Each one is a reasonable version to be asked.

- **Unknown characters:** Uppercase letters, digits and other punctuation may be ignored, counted as 0, or rejected.
- **Short final chunk:** The last chunk may be kept, with the missing characters adding nothing, or it may be left out.
- **Letter values:** The letters could start at 1. The source argues against this, because `z` and `:` would then both be 26.

## Follow-ups

The source shows no follow-ups. The ones below were added for practice.

1. The email arrives in pieces and is too large to hold in memory. Produce the output characters as soon as they are known.
2. A chunk now starts at every position, so neighboring chunks share `k - 1` characters. Only full chunks count.
3. The checksum is used to block spam. How hard is it for a sender to change the text and keep the same output?
4. How would you process a very large email on several machines?

## Assumptions

- **Letter values:** `a` is 0 and `z` is 25. Only the ASCII lowercase letters count as letters.
- **Unknown characters:** The base function raises `ValueError`. This applies to every position of `email`.
- **Short final chunk:** The base function keeps it. Missing characters add 0, so a short chunk still produces one output character.
- **Empty email:** The result is the empty string.
- **Empty verification string:** The function raises `ValueError`, even when `email` is empty.
- **Chunk size:** `k` must be an integer of at least 1. Zero, negative values and booleans raise `ValueError`. A `k` longer than the email gives one chunk.
- **Modulo:** It is applied to every checksum, so a checksum equal to the length picks index 0.
- **Ignored versus zero:** In the variant, an ignored character is removed before the email is cut, so it takes no place in a chunk. A character counted as 0 keeps its place.
- **Left-out final chunk:** Its characters are still checked, so an unknown character there is handled by the same rule.
