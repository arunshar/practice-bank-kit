# g010: Russian doll envelopes (LC 354)

**Metadata:** kind coding, topic dynamic programming on sequences, roles SWE (also useful for Research Engineer loops), level L5, round phone screen and Coding 2 of an in-person L5 onsite (a close variant there, 40-minute slot), reported Jul to Sep 2026 (a reported Google interview, Oct 2026), mentions 2.

## Problem

You receive a list of envelopes, and each envelope is a pair `[w, h]` that gives its width and its height. One envelope can go inside another only when its width is strictly smaller and its height is also strictly smaller. You may not rotate an envelope, and you may use each envelope at most once. Return the length of the longest chain of envelopes in which each one fits inside the next.

The practice version reads one JSON object with an `"envelopes"` array and prints the integer answer.

**Constraints:**

- The list holds between 0 and 100000 envelopes.
- Each width and height is an integer between 1 and 10^9.

## Examples

| Input | Output | Why |
| --- | --- | --- |
| `{"envelopes": [[5,4],[6,4],[6,7],[2,3]]}` | 3 | The chain [2,3] then [5,4] then [6,7] works. |
| `{"envelopes": []}` | 0 | An empty list has no chain. |
| `{"envelopes": [[1,1],[1,1],[1,1]]}` | 1 | Equal envelopes cannot nest. |
| `{"envelopes": [[4,5],[4,6],[6,7],[2,3],[1,1]]}` | 4 | One chain is [1,1], [2,3], [4,5], [6,7]. |

## Variants

The source suggests drilling plain LIS and the mountain LIS variant (variants 5 and 6). Variants 1 to 4 are common extensions that this bank adds, because the report did not say how the onsite version changed the problem.

1. **Return the chain:** Return one longest chain itself, listed from the innermost envelope to the outermost.
2. **Rotation allowed:** An envelope may be turned so that its width and height swap.
3. **Non-strict nesting:** An envelope fits when its width and height are each less than or equal to the other's. Each envelope is still used once.
4. **Three dimensions:** Each item is a box `[l, w, h]` and must be strictly smaller in all three dimensions, with no rotation.
5. **Plain LIS:** Return the length of the longest strictly increasing subsequence of an integer array.
6. **Mountain LIS:** Return the length of the longest subsequence that strictly rises and then strictly falls. Both the rising part and the falling part must be nonempty.
7. **L5 close variant:** The onsite version changed the base problem in some unreported way, so the candidate should restate the nesting rule before coding.

## Follow-ups

- Why must heights be sorted in descending order when widths tie?
- Why is the `tails` array not itself a valid chain, and how do you recover a real chain?
- What is the complexity, and can you beat $O(n \log n)$?
- How does the method change if the input arrives as a stream?
- Why does the 2D trick not extend directly to three dimensions?

## Assumptions

- **Empty input:** The answer is 0.
- **Duplicates:** Two identical envelopes never nest under the strict rule, and they may both sit in a chain under the non-strict rule.
- **Values:** All values are positive integers that fit in Python ints, so overflow does not matter.
- **Chain output:** When several longest chains exist, any one of them is acceptable.
- **Rotation:** In the rotation variant, each envelope is turned independently and the chosen orientation may differ per envelope.
- **Mountain LIS:** A sequence with no valid peak, such as a strictly increasing array, returns 0.
- **Three dimensions:** The box variant has small n (up to a few thousand), so $O(n^2)$ is acceptable.
- **Unknown L5 change:** The bank treats variants 1 to 4 as the likely candidates for the onsite change.
