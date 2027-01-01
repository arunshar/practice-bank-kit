# g062: Rearrange houses in neighborhoods

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE (useful for Research Engineer coding rounds) | level L4 | round phone screen, 45 minutes | reported Oct 2026 | mentions 1 | source: a reported Google interview (Oct 2026)

## Problem

You get a 2D list `houses`. Each inner list is one neighborhood, and it holds some house numbers. The rows can have different lengths.

Move the house numbers between neighborhoods so that three rules hold at the end:

1. Every neighborhood keeps exactly the number of houses it started with.
2. No neighborhood contains the same house number twice.
3. Every neighborhood lists its numbers in strictly increasing order.

You must use every number from the input exactly as many times as it appears. Return the new 2D list. If no arrangement can satisfy the rules, return the input unchanged.

## Examples (as data)

Example 1, a simple feasible case.

```
houses = [[1, 2], [1, 3], [2, 3]]
one valid answer = [[1, 2], [1, 3], [2, 3]]
```

Example 2, duplicates sit in one row at the start.

```
houses = [[1, 1, 2], [2, 3, 3]]
one valid answer = [[1, 2, 3], [1, 2, 3]]
```

Example 3, a number appears more often than there are rows.

```
houses = [[5, 5], [5]]
answer = [[5, 5], [5]]   (impossible, so the input comes back unchanged)
```

Example 4, every count fits the row count but the answer is still impossible.

```
houses = [[1], [2], [1, 2, 3, 3]]
answer = [[1], [2], [1, 2, 3, 3]]   (impossible: the row of length 4 needs 4 distinct numbers, and only 3 exist)
```

Example 5, a number appears exactly as many times as there are rows.

```
houses = [[7, 1], [7], [7, 2]]
one valid answer = [[1, 7], [7], [2, 7]]
```

Many answers can be valid. Any arrangement that meets the three rules is accepted.

## Variants

- **Equal row lengths:** Every neighborhood has the same size. The interviewer may ask whether a simpler feasibility test works here.
- **Feasibility only:** Return `True` or `False` for whether a valid arrangement exists, without building it.
- **Non-strict order:** Duplicates inside a row are allowed, and each row only needs to be non-decreasing.
- **Fewest neighborhoods:** Row lengths are free. Find the smallest number of neighborhoods that can hold all the numbers with no duplicate inside any neighborhood.

## Follow-ups

1. Why is "no number appears more times than there are rows" not enough when rows have different lengths?
2. Prove that your method never reports failure when a valid answer exists.
3. Can you avoid sorting each row at the end?
4. Keep as many houses as possible in their original neighborhood. How does the approach change?
5. The input is huge and the number of rows is small. What is the cost, and what dominates it?

## Assumptions

- House numbers are integers. Negative numbers and very large numbers are allowed, and they only need to be comparable and hashable.
- An empty outer list returns an empty list. A row of length zero stays empty and is legal.
- "Return the original input unchanged" means returning a copy with the same rows in the same order. The function never mutates the caller's lists.
- Any valid arrangement is accepted. The reference code breaks ties by row index so its output is deterministic.
- The input fits in memory, and the total number of houses $N$ is at most about $10^6$.
