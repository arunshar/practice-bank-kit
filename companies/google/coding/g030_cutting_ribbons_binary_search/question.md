# g030: Cutting Ribbons, the Largest Equal Piece Length

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE | difficulty Medium | level not stated | round onsite coding, 45 minutes | reported Aug 2026 | mentions 1 | source: a reported Google interview (Aug 2026)

## Problem

You receive a list of board lengths and a target count K. You want to cut the boards into pieces that all share one length L. You need at least K such pieces in total, and you want L to be as large as possible.

Each piece must come from a single board. You may not glue leftover scraps from two boards into one piece, and you may throw scraps away.

For a candidate length L, a board of length w gives floor(w / L) pieces. The total count is the sum of that value over all boards.

Return the largest positive integer L whose total count is at least K. If even L = 1 gives fewer than K pieces, return 0.

## Examples

The source report gave no numeric examples. The examples below are constructed for this bank and checked by hand.

| boards | K | answer | reason |
|---|---|---|---|
| [9, 7, 5] | 3 | 5 | L = 5 gives 1 + 1 + 1 = 3 pieces, and L = 6 gives 1 + 1 + 0 = 2 pieces. |
| [9, 7, 5] | 4 | 4 | L = 4 gives 2 + 1 + 1 = 4 pieces, and L = 5 gives only 3 pieces. |
| [7, 5, 9] | 22 | 0 | Even L = 1 gives only 21 pieces. |
| [5, 7, 9] | 21 | 1 | L = 1 gives exactly 21 pieces. |
| [100] | 1 | 100 | One board can stay whole. |
| [1, 2, 3, 4, 9] | 5 | 3 | L = 3 gives 0 + 0 + 1 + 1 + 3 = 5 pieces, and L = 4 gives 3 pieces. |

## Variants

1. **Integer lengths:** The base problem. Search L over the integers from 1 to max(boards) and keep moving toward larger feasible values.
2. **Real-valued lengths:** L may be any positive real number. Search a real interval and stop either after a fixed number of iterations or when the interval is shorter than a tolerance epsilon.

## Follow-ups

1. Explain why the upper end of the search range is max(boards) and not sum(boards).
2. Support real-valued lengths, and explain how the search ends under a fixed-iteration rule and under an epsilon rule.
3. State the running time as O(n log M), where M is the numeric range of the lengths, and explain why O(n log n) is the wrong way to describe it.

## Interviewer behavior in the report

The interviewer let the candidate drop an early greedy or sorting idea. The hint that opened the problem asked the candidate what changes once a candidate length is given. The follow-ups took more of the round than the base code did.

## Assumptions

**Assumptions:**

1. Board lengths are positive integers. A zero-length board is allowed in the code and simply contributes no pieces.
2. K is a positive integer. The code raises ValueError when K is less than 1, because "at least zero pieces" makes every length feasible and the answer unbounded in the real variant.
3. An empty board list returns 0, because no positive length gives any pieces.
4. Lengths and K can be large (up to about $10^9$ and $10^{12}$). Python integers do not overflow, but in Java or C++ the piece count needs a 64-bit integer.
5. The integer variant returns an integer. The real variant returns a float within the requested tolerance below the exact answer. It returns 0.0 only when the total board length is 0, because any positive total gives K pieces once L is small enough.
6. In the real variant the exact answer is attained. The count drops only just after L passes a value of the form w / j, so the feasible lengths form an interval (0, L*] that includes its right end. That exact answer always equals some board length divided by some positive integer.
7. Scraps are free to discard. No cost is attached to waste.
