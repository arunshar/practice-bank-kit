# g070: Tournament win probability by bracket round

**Metadata:** kind coding, topic dynamic programming on sequences, knapsack and intervals, roles SWE, level L4, round tech phone screen (round 2), reported Aug 2026 (interviews from Apr to Jun 2026), mentions 1.

**Source:** a reported Google interview (Aug 2026). The same phone screen also asked g075, and the candidate passed.

## Problem

A knockout tournament has $N$ teams, and $N = 2^n$ is a power of two. You are given an $N \times N$ matrix `P`. The entry `P[i][j]` is the chance that team `i` beats team `j` in a single match. Every match result is independent of every other match.

The bracket is fixed. Teams are numbered from 0 to $N-1$. In round 1, team 0 plays team 1, team 2 plays team 3, and so on. In each later round, the winner of one bracket block plays the winner of the neighboring block of the same size. A team that loses is out and plays no more matches.

Given a team index `t`, return the probability that team `t` wins the whole tournament.

**Input format:** The first line holds `N t` with $0 \le t < N$. Then $N$ lines follow, each with $N$ floating-point numbers that form `P`.

**Constraints:** `P[i][i] = 0`. For $i \ne j$, $0 \le P[i][j] \le 1$ and `P[i][j] + P[j][i] = 1`.

**Output:** One number, correct to an absolute error of $10^{-9}$.

## Examples

**Example 1:** N = 4 and t = 0, with these rows of `P`.

```
0    0.6  0.5  0.4
0.4  0    0.7  0.8
0.5  0.3  0    0.55
0.6  0.2  0.45 0
```

The answer is 0.2730000000. Team 0 beats team 1 with probability 0.6. Team 2 reaches the final with probability 0.55 and team 3 with probability 0.45. So the answer is $0.6 \times (0.55 \times 0.5 + 0.45 \times 0.4) = 0.6 \times 0.455 = 0.273$.

**Example 2 (derived):** N = 1 and t = 0. The single team wins without playing, so the answer is 1.0.

**Example 3 (derived):** N = 2 and t = 1 with `P[1][0] = 0.3`. The answer is 0.3.

## Variants

**Variant A, all teams:** Return the championship probability for every team at once. The values should sum to 1.

**Variant B, per round:** Return, for team `t`, the probability that it survives each round $r = 1, \dots, n$. This is the probability that it reaches each stage of the bracket.

**Variant C, non-power-of-two field:** Allow any $N \ge 1$. Pad the field up to the next power of two with byes, so a team drawn against a bye advances automatically.

**Variant D, simulation:** Estimate the answer by Monte Carlo simulation and compare it with the exact value. The report tagged the problem with "simulation", so an interviewer may ask for this as a sanity check.

## Follow-ups

1. What is the time and space complexity, and can you beat $O(N^2)$?
2. How do you answer queries for many different `t` without redoing the work?
3. If one entry of `P` changes, how much of the table must you recompute?
4. How would you handle a general bracket shape given as a binary tree?
5. Can you choose the seeding (the order of teams in the bracket) that maximizes team `t`'s chance? How hard is that?
6. Probabilities can get very small for large $N$. Is underflow a concern, and how would you guard against it?

## Assumptions

**Assumptions:**

- $N$ is a power of two for the base problem, with $1 \le N \le 2^{12}$ or so. Variant C relaxes this.
- `P` is valid as stated. The code does not renormalize it, but it uses `P[i][j]` only for the winner side, so it never needs `P[j][i]` to match.
- "Win the tournament" means surviving all $n = \log_2 N$ rounds. With $N = 1$ there are zero rounds and the answer is 1.
- A bye is a phantom team that loses every match with probability 1, and two byes never meet in a way that produces a real winner. Padding goes at the end of the numbering.
- The output is a plain float. The caller formats it to ten decimals if needed.
