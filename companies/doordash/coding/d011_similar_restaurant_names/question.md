# d011: Similar restaurant names

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round phone screen, Code Craft, 60 minutes, tagged easy | reported month Mar 2026 | mentions 2, reported frequency low

**Source:** a reported DoorDash interview (Mar 2026). The source gives a short requirements list and some notes. It states the inputs `s1`, `s2` and `k`, the limit of at most `k` swaps, the value `k = 2`, an older general form and a request for your own tests. It shows no examples. The function names, examples, size limits and most follow-ups below are mine.

## Problem

A delivery catalog holds restaurant names that may differ only because two characters traded places. Write a check that decides whether two names are similar.

The source calls two names similar when at most `k` character swaps turn the first into the second. It says that several recent rounds use `k = 2`, and it explains that value as one allowed swap between two positions. That wording is inconsistent, because two swaps and two positions are different limits. Ask which one the interviewer means. The base problem here reads it as one swap.

Write `are_similar(first, second)`. A swap picks two positions in one name and exchanges their characters. The positions do not need to be next to each other. Return `True` when zero swaps or one swap turns `first` into `second`, and return `False` otherwise.

## Examples

The source shows no examples. All of these are mine.

| `first` | `second` | Result | Reason |
|---|---|---|---|
| `"taco"` | `"taco"` | `True` | No swap is needed. |
| `"taco"` | `"toca"` | `True` | The characters at positions 1 and 3 trade places. |
| `"pasta"` | `"pasat"` | `True` | The last two characters trade places. |
| `"abc"` | `"bca"` | `False` | The letters match, but this needs two swaps. |
| `"abcd"` | `"badc"` | `False` | Two separate pairs are swapped. |
| `"taco"` | `"tacos"` | `False` | The lengths differ. |
| `"cafe"` | `"cave"` | `False` | One character was replaced, and a swap cannot do that. |
| `""` | `""` | `True` | Two empty names are equal. |

## Constraints

The source assumes that both names have the same length. It tells you to confirm this and to return false when the lengths differ. It gives no size limits, so these are my working limits.

- Each name has 0 to 100,000 characters, and any Unicode character may appear.
- Characters are compared exactly, so case, spaces and punctuation count.
- In the variants, `k` is an integer that is zero or more.

## Variants

1. **General k-anagram form (some older rounds):** Write `are_k_anagrams(first, second, k)`. The source only names this form, so I use its standard definition. Two names of equal length are k-anagrams when changing at most `k` characters of one name makes it an anagram of the other. Order does not matter.
   - My example: `"grill"` and `"grins"` give `True` for `k = 2` and `False` for `k = 1`.
   - My example: `"abc"` and `"bca"` give `True` for `k = 0`.
2. **At most `k` swaps, read literally:** Write `are_similar_within_swaps(first, second, k)`. Each swap may use any two positions, and up to `k` swaps are allowed. This matches the source's requirements list, which passes `k` as an input.
   - My example: `"abc"` and `"bca"` give `True` for `k = 2` and `False` for `k = 1`.
   - My example: `"abcbde"` and `"bcadeb"` give `True` for `k = 4` and `False` for `k = 3`.
   - My example: `"abcd"` and `"bcda"` give `True` for `k = 3` and `False` for `k = 2`.
3. **At most `k` changed positions:** Write `are_similar_by_positions(first, second, k)`. This is my extension of the source's reading of `k = 2`. The names must be anagrams, and they may differ in at most `k` positions.
   - My example: `"abc"` and `"bca"` give `True` for `k = 3` and `False` for `k = 2`.

## Follow-ups

The source gives the first follow-up. It says that about 15 to 20 minutes of the round usually go to edge cases. I added the others.

1. Write your own tests. Cover identical names, a near miss with one wrong character, and an anagram that needs too many swaps.
2. What changes if exactly one swap is required?
3. How would you treat case, spaces, punctuation and accents in real restaurant names?
4. How would you find every similar name in a catalog of one million names?
5. How would you return the swap itself, so that a reviewer can see it?
6. What changes if only neighboring characters may be swapped?
7. What would you do about missing or extra letters?

## Assumptions

1. **Meaning of `k = 2`:** It means that two positions take part, which is one swap. The literal reading of two swaps is variant 2 with `k = 2`. In variant 2, `k` counts swaps. In variant 3, `k` counts differing positions.
2. **At most:** Equal names are similar, because zero swaps are allowed. This includes two empty names.
3. **Touching positions:** The two swapped positions may be neighbors or far apart.
4. **Boundary value:** A distance of exactly `k` counts as similar in every variant.
5. **Different lengths:** Such names are not similar in any version, whatever `k` is.
6. **Exact comparison:** One character is one Unicode code point. Case, spaces and punctuation count, so `"Taco"` and `"taco"` are different names.
7. **Bad `k`:** A negative `k`, a boolean or a value that is not an integer raises `ValueError`. This check comes before any other check.
8. **Large `k`:** `k` may be larger than the name length. The k-anagram form then accepts every pair of equal length, and the other two variants still need anagrams.
