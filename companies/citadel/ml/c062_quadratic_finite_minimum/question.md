# c062: When a quadratic function has a finite minimum

**Kind:** ml-fundamentals | **Topic:** linear algebra and optimization | **Roles:** MLE, RS, quant researcher (GQS) | **Level:** not stated | **Round:** first round phone screen, one technical question after about 30 minutes of resume talk | **Reported month:** Apr 2026 | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Citadel interview (Apr 2026). It is a single report. A full page read on 26 Dec 2026 confirms the statement.

## Problem

You are given a real symmetric $n \times n$ matrix $Q$ and a real vector $c$ of length $n$. Consider the unconstrained problem

$$\min_{x \in \mathbb{R}^n} \; x^\top Q x + c^\top x .$$

Write $f(x)$ for the objective. State exactly which pairs $(Q, c)$ give this problem a finite minimum. Prove that your conditions are both necessary and sufficient. You answer by voice or on a whiteboard, and no code is expected.

## Examples

The source gives one check, which is the case $Q = 0$ (rows F and G). The bank added the other instances, and a script checked them. Matrices are written row by row.

| Case | $Q$ | $c$ | Result |
|---|---|---|---|
| A | `[[2, 0], [0, 1]]` | `(-4, 2)` | The minimum is $-3$. |
| B | `[[1, 1], [1, 1]]` | `(2, 2)` | The minimum is $-1$. |
| C | `[[1, 1], [1, 1]]` | `(2, 0)` | There is no finite minimum. |
| D | `[[1, 0], [0, -1]]` | `(0, 0)` | There is no finite minimum. |
| E | `[[1, 4], [0, 1]]` | `(0, 0)` | There is no finite minimum. |
| F | `[[0, 0], [0, 0]]` | `(0, 0)` | The minimum is $0$. |
| G | `[[0, 0], [0, 0]]` | `(1, 0)` | There is no finite minimum. |

Case E uses a matrix that is not symmetric. It goes beyond the reported statement and belongs to follow-up 4.

## Constraints

- The variable $x$ ranges over all of $\mathbb{R}^n$, and every entry is real.
- The matrix $Q$ is symmetric. Nothing else is assumed about it.
- The dimension $n$ is any positive integer, so a picture in one or two dimensions is not a proof.
- The conditions must cover every pair $(Q, c)$, including $Q = 0$.
- The question follows about 30 minutes of resume talk, so aim for a complete answer in about five minutes.

## Variants

1. **From the source:** Add linear equality constraints $Ax = b$. Write the optimality system and restate the conditions.
2. **Added by the bank:** Use the scaling $\tfrac12 x^\top Q x + c^\top x$ and restate the minimizer and the minimum value.
3. **Added by the bank:** Maximize $\mu^\top w - \tfrac{\gamma}{2} w^\top \Sigma w$ over portfolios $w$, and say when the best value is finite.
4. **Added by the bank:** Add linear inequality constraints $Ax \le b$ and say what changes.

## Follow-ups

Follow-ups 1 to 7 were added by the bank. Follow-ups 8 to 10 come from the preparation notes on the source page, and no report says that an interviewer asked them.

1. When is the minimizer unique, and what is the full set of minimizers otherwise?
2. What is the minimum value in closed form?
3. Can $f$ be bounded below without attaining its minimum?
4. What changes when $Q$ is not symmetric?
5. How would you test the conditions on a computer, and what goes wrong in floating point?
6. Why does ordinary least squares always have a minimizer, even with more features than rows?
7. What does gradient descent do when each condition fails?
8. With the constraint $Ax = b$, can the minimum be finite for a pair $(Q, c)$ that has no finite minimum without it?
9. Can you sketch the whole proof again in 90 seconds?
10. What does the graph of the objective look like in each case?

## Assumptions

- **Symmetry:** The full statement says that $Q$ is real symmetric, so this is the main problem. A matrix that is not symmetric is treated only in follow-up 4.
- **Scaling:** The source writes no factor of one half, so we use $x^\top Q x + c^\top x$ as given.
- **Finite minimum:** The source summary speaks of attaining a finite minimum, and the statement speaks of a finite minimum value. For an unconstrained quadratic the two mean the same, and follow-up 3 asks you to show it.
- **Both conditions:** The source says that the interviewer expects both parts of the characterization. An answer with only one part is incomplete.
- **Domain:** The reported problem is unconstrained over $\mathbb{R}^n$. Constraints appear only in the variants and follow-ups.
- **Proof depth:** The source does not say whether the interviewer required a proof. We assume that a short proof was expected.
- **Timing:** The page header shows 30 minutes, and the text also gives 30 minutes to the resume talk. We assume that the technical question has only a short slot after it.
