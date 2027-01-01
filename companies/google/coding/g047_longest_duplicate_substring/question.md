# g047: Longest Duplicate Substring (LC 1044)

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE (useful for Research Engineer prep) | level Summer 2027 intern | round onsite coding, second round, 45 minutes | reported Oct 2026 | mentions 1 | difficulty Hard

## Problem

You receive a string `s`. Find a substring that appears in `s` at least two times and is as long as possible. The two appearances are allowed to overlap, so they may share characters. If no substring appears twice, return the empty string. When several substrings tie for the longest length, any one of them is a correct answer.

The source is a reported Google interview (Oct 2026). The prompt was short, but the candidate found it hard to finish an optimal version in 45 minutes. A candidate who started coding at once only reached a quadratic method.

## Examples

| Input | Output | Why |
|---|---|---|
| `"banana"` | `"ana"` | `"ana"` starts at index 1 and at index 3, and the two copies overlap on one `a`. |
| `"abcd"` | `""` | Every character is different, so nothing repeats. |

## Variants

1. **Length only:** Return the length of the longest duplicate substring and not the substring itself.
2. **At least k times:** Return the longest substring that occurs at least `k` times, with overlap allowed.
3. **Non-overlapping:** Return the longest substring that has two occurrences that do not share any position.

## Follow-ups

1. Which property of the problem does your method rely on, and why does it hold?
2. What target complexity should you state before coding, and what plan reaches it?
3. Can your method ever report a false match? If it can, how likely is that, and how do you prevent it?
4. How would you test the main helper step on its own before you combine the parts?
5. Can you give a deterministic method with a worst-case time guarantee?
6. What is the cost of the quadratic baseline, and why is it too slow for large inputs?

## Assumptions

**Assumptions:**

- The string length `n` can reach about $3 \times 10^4$, as in the public version of this problem, so an $O(n^2)$ method is too slow.
- The input may contain any Unicode characters. The code uses `ord(c)` so it does not depend on a lowercase alphabet.
- Overlapping occurrences count, as the statement says.
- When several answers tie for the longest length, any one of them is accepted.
- An empty string or a one-character string has no duplicate, so the answer is `""`.
- For the k-times variant, `k <= 1` returns the whole string, because every string occurs at least once in itself.
- For the non-overlapping variant, two occurrences that start at `i` and `j` with `j - i >= L` count as disjoint.
