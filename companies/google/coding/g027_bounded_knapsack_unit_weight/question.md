# g027: Bounded knapsack variant with unit weights

**Metadata:** kind coding, topic dynamic programming on sequences, knapsack and intervals, roles SWE intern, level Intern, round tech screen (a trends summary also places it in the intern loop), difficulty Medium, reported Oct 2026 (a reported Google interview, Oct 2026), mentions 1.

## Problem

You are given several item types. Each type has a value per copy and a limit on how many copies exist. Every single copy weighs exactly 1. You also get a capacity `W`. Pick any number of copies of each type, up to its limit, so that the total weight stays at or below `W`. Return the largest total value you can reach.

The problem looks like a bounded knapsack, so many candidates start writing a DP table. The interviewer expects you to notice that unit weights make every slot in the knapsack interchangeable, which allows a greedy answer and then a linear-time answer.

The report described three solution levels. A trends summary said the question looks like classic DP but hides a simpler structure. A DP or memoized search runs in $O(n \cdot W)$. A sort followed by a greedy pass runs in $O(n \log n)$. A quickselect that partitions types by value runs in expected $O(n)$.

## Examples (as data)

The source record did not keep an example, so these examples are constructed for this bank.

| items `(value, count)` | `W` | answer | why |
|---|---|---|---|
| `[(5, 2), (3, 4), (8, 1)]` | 4 | 21 | take 8, then 5 and 5, then one 3 |
| `[(5, 2), (3, 4), (8, 1)]` | 10 | 30 | all 7 copies fit, total 8 + 10 + 12 |
| `[(4, 3)]` | 0 | 0 | no room |
| `[]` | 5 | 0 | no items |
| `[(7, 3), (7, 2), (1, 10)]` | 4 | 28 | four copies of value 7, ties split freely |

## Variants

1. **Return the choice:** Return how many copies of each type to take, along with the total value.
2. **Equal non-unit weights:** Every copy weighs the same `k` instead of 1.
3. **Many capacity queries:** The item list is fixed and you must answer many queries `W_1, W_2, ...`.
4. **Exactly W copies:** You must fill the knapsack exactly, so you must take exactly `W` copies and the answer is undefined (or `None`) when fewer than `W` copies exist. Negative values then matter.
5. **General weights:** Copies of different types have different integer weights. This is the true bounded knapsack, and greedy no longer works.

## Follow-ups

1. Prove that the greedy choice is optimal.
2. Why does the DP work, and why is it wasteful here?
3. How do you get from $O(n \log n)$ to expected $O(n)$, and what is the worst case of quickselect?
4. What if counts and `W` are huge, for example up to $10^{18}$?
5. What changes if items arrive as a stream and memory is limited?
6. When does the problem become NP-hard, and how would you solve the general-weight version?

**Assumptions:**

- Values are integers and may be zero or negative. A type with value at most 0 never helps in the base problem, because taking fewer copies than `W` is allowed.
- Counts are non-negative integers. A negative count raises `ValueError`.
- `W` is a non-negative integer. A negative `W` raises `ValueError`.
- An empty item list returns 0.
- Python integers do not overflow, so large counts and values are safe. In C++ or Java you would use 64-bit or wider sums.
- In the "return the choice" variant, ties between equal values may be broken in any way, and tests check only feasibility and the total.
- In the "exactly W" variant, the function returns `None` when the total number of copies is below `W`.
- In the general-weight variant, weights are positive integers and `W` is small enough for an $O(n \cdot W)$ table.
