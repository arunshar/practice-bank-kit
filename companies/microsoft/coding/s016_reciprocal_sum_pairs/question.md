# s016: Count ordered pairs with 1/x + 1/y = 1/N

**Kind:** coding | **Topic:** probability and statistics | **Roles:** SWE | **Level:** untagged | **Round:** HackerRank online assessment (45 min) | **Reported month:** untagged | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported Microsoft interview. Only a short listing summary was available. It gave the task and the limit on $N$. It gave no function signature and no examples. The assessment calls the problem "Equations".

## Problem

You are given a positive integer $N$. Count the ordered pairs $(x, y)$ of positive integers that satisfy

$$\frac{1}{x} + \frac{1}{y} = \frac{1}{N}.$$

The pairs $(x, y)$ and $(y, x)$ are different when $x \ne y$, so both of them count.

Write `count_ordered_pairs(n)`, which returns the count as an integer.

## Examples

The source shows no example. All of these were written for this bank and checked by brute force.

| N | Result | Pairs |
|---|---|---|
| 1 | 1 | (2, 2) |
| 2 | 3 | (3, 6), (4, 4), (6, 3) |
| 6 | 9 | (7, 42), (8, 24), (9, 18), (10, 15), (12, 12) and the mirror images of the first four |
| 12 | 15 | not listed |

## Constraints

- $1 \le N \le 10^6$. The upper limit comes from the source.
- The source says that a naive scan is too slow for the time limit.

## Variants

The source lists no variants. These four were written for this bank.

1. **Unordered pairs:** `count_unordered_pairs(n)` counts $(x, y)$ and $(y, x)$ once. For $N = 6$ the result is 5.
2. **List the pairs:** `list_ordered_pairs(n)` returns every ordered pair, sorted by increasing $x$.
3. **Many values:** `count_ordered_pairs_many(values)` returns the count for each value of a list, in input order. Every value is at most $10^6$, and the list may hold up to $10^6$ values.
4. **Factorial right side:** `count_ordered_pairs_factorial(n, modulus)` counts the ordered pairs with $1/x + 1/y = 1/(n!)$ and returns the count modulo `modulus`. Here $n$ is at most $10^6$. For $n = 4$ the count is 21. The writer of this entry recalls a public practice problem with this form and the same name, but no source confirms it. Read the assessment text closely for a factorial sign.

## Follow-ups

The source lists no follow-ups. These are likely ones, written for this bank.

1. Why is the number of solutions finite, and how large can $x$ be?
2. For which $N$ is the count exactly 3?
3. What changes when $N$ can be as large as $10^{12}$ or $10^{18}$?
4. What can go wrong with integer sizes in C++ or Java?
5. How does the answer change for $1/x - 1/y = 1/N$?

## Assumptions

- **Signature:** The source gives none, so the function takes one integer and returns one integer.
- **Order:** $(x, y)$ and $(y, x)$ count separately when $x \ne y$. The pair with $x = y$ counts once.
- **Sign:** Both $x$ and $y$ are positive. Zero and negative values are not allowed.
- **Right side:** The right side is $1/N$, as the summary shows it. The factorial form is a separate variant.
- **Invalid input:** Zero, negative numbers, booleans, floats and strings raise `ValueError`.
- **Limit:** The single-value functions accept $N$ above $10^6$, but they are tuned for the stated limit. `count_ordered_pairs_many` raises `ValueError` for a value above $10^6$.
- **Empty list:** `count_ordered_pairs_many([])` returns `[]`.
- **Modulus:** The default modulus is 1,000,007, which is a choice of this bank. Any positive integer is allowed, and a modulus of 1 gives 0.
