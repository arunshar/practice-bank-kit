# m135: Smallest total index movement when an array is sorted

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** Production Engineer
- **Level:** E5
- **Round:** phone screen
- **Reported month:** Dec 2026
- **Mentions:** 1
- **Difficulty:** not tagged by the source
- **Source:** a reported Meta interview (Dec 2026)

## Problem

You have an integer array `a` of length `n`, with positions numbered from 0. You sort it in ascending order. Each element then travels from its old position `i` to some new position `j`.

You decide which old element ends up as which new element. The pairing is one to one, and each pair must have the same value. Equal values may be paired in any way you like.

The cost of a pairing is the sum of `|i - j|` over all elements. Return the smallest cost that any pairing can reach.

**Text form:** The input is `n` on the first line and `n` integers on the second line. The output is one integer.

## Examples

Both examples come from the source.

| Input lines | Output |
|---|---|
| `5` and `3 1 2 5 4` | `6` |
| `4` and `2 2 1 1` | `8` |

These further examples are mine.

| `a` | Result | Note |
|---|---|---|
| `[7]` | `0` | one element |
| `[1, 2, 2, 3]` | `0` | already in order |
| `[5, 5, 5]` | `0` | all values are equal |
| `[4, 3, 2, 1]` | `8` | reversed order |

## Constraints

- $1 \le n \le 10^5$
- $-10^9 \le a_i \le 10^9$

## Variants

The source shows no variants. The variants below are mine, for practice.

1. **Where each element goes:** Return, for every old position, the new position it takes in one best pairing. If several best pairings exist, return the result list that is smallest in dictionary order.
2. **Neighbor swaps:** Return the smallest number of swaps of two neighboring elements that sorts the array.
3. **Known value range:** You are told that every value lies between `low` and `high`, and that this range is small. Return the same cost as the main problem.
4. **Text input and output:** Read the two input lines as one string and return the output line.

## Follow-ups

The source shows no follow-ups. The follow-ups below are mine.

1. How large can the answer be, and does it fit in 32 bits?
2. Why is your pairing of equal values the best one?
3. Can you beat your running time when the values come from a small range?
4. How does the cost relate to the number of neighbor swaps?
5. What changes if the array does not fit in memory?

## Assumptions

- **Positions:** Positions start at 0. Starting at 1 gives the same cost, because only differences count.
- **Tie rule:** Equal values may be paired in any way, as the source says. Where a pairing is returned and several are cheapest, the smallest result list in dictionary order wins.
- **Empty array:** The source requires `n >= 1`. The function on a list returns 0 for an empty list. The text form rejects `n = 0`.
- **Input safety:** The functions do not change the caller's list.
- **Value bounds:** The list functions accept any Python integers. The text form rejects values and lengths outside the constraints.
- **Text form:** Any whitespace separates tokens. A token is an optional `-` followed by ASCII digits. The count must match `n`, or the function raises `ValueError`.
- **Value range variant:** A value outside `low` to `high`, or `low > high`, raises `ValueError`.
