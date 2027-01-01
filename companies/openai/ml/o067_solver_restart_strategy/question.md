# o067: Restart strategy for a solver with random solving time

- **Kind:** ml-fundamentals
- **Topic:** probability and statistics
- **Roles:** Research Scientist and Research Engineer
- **Level:** not stated
- **Round:** technical screen, 60 minutes. The listing files it under coding, but the page calls it a reasoning question and not an implementation question.
- **Reported month:** May 2026 (last asked)
- **Mentions:** 4 linked discussions, with a medium frequency label
- **Difficulty:** hard
- **Tags shown:** ml knowledge, math reasoning, probability, algorithm design
- **Source:** a reported OpenAI interview (May 2026)

**Detail level:** The source gives the six questions of part A, the assumptions and the two standard results of part B. Everything marked "standard form" below was added for practice and was not reported.

## Problem

You serve a language model that answers math questions. One attempt takes a random time $T \ge 0$. You may stop an attempt at any moment and start a fresh one. This is a Las Vegas algorithm, which is a method whose answer is right whenever it finishes but whose running time is random.

**Part A, only the mean is known:** You are told that $E[T] = 1$ minute and nothing else about $T$.

1. How likely can it be that one attempt runs longer than 5 minutes? In other words, what does the mean tell you about $P(T > 5)$?
2. One restart is allowed if an attempt takes too long, and 10 minutes are available in total. Which chance of success can you promise?
3. Now $N$ restarts are allowed. How does the chance of success change?
4. Is there a timeout length that makes the success probability as large as possible?
5. Can you name a distribution of $T$ for which a restart makes no difference?
6. You may now choose different timeouts for different attempts. Is there a better strategy?

**Part B, expected time and worst case:** The summary of the same question states a second form, in which the distribution of $T$ is known.

1. Design a restart strategy that makes the expected total solving time as small as possible.
2. **Final part:** Find a strategy whose worst-case performance is better than that of restarting at one fixed threshold.

The standard form splits the first item of part B into these steps:

- Write the expected total time when every attempt is stopped at a cutoff $c$.
- Find the best cutoff, and say when restarting does not help at all.
- Prove that no other schedule of cutoffs has a lower expected time.

The interviewer wants you to keep three things apart. The first is an exact probability, which needs the distribution. The second is a bound that uses only the mean. The third is the effect of the shape of the distribution on a restart.

## Examples

The source gives no worked numbers in the question itself. These practice cases for part B are our own, and `answer.md` works through them. Row 2 leaves two cells open, because they would give away an answer in part A.

| # | Distribution of $T$ | Expected time with no restart | Best cutoff | Expected time at the best cutoff |
|---|---|---|---|---|
| 1 | $T = 1$ with probability 0.1, otherwise $T = 1000$ | 900.1 | 1 | 10 |
| 2 | Exponential with rate $\lambda$ | $1/\lambda$ | work it out | work it out |
| 3 | Uniform on $[0, 1]$ | 0.5 | 1 (never restart) | 0.5 |
| 4 | Lognormal with median 10 and $\sigma = 2$ | 73.89 | 0.512 | 7.21 |

## Constraints

- In part A, the mean is 1 minute and the total budget in questions 2 and 4 is 10 minutes.
- In part B, the distribution function $F(t) = P(T \le t)$ is known.
- The round lasts 60 minutes.

## Variants

The source says that related probability puzzles with other setups can fill the same slot. It names the coupon collector and the mixing time of a Markov chain for review. These standard-form variants of the restart problem are also worth practice:

- **Restart overhead:** Each new attempt costs a fixed setup time $r$.
- **Samples only:** You have a list of past solving times and no formula for $F$.
- **Parallel attempts:** You may run $n$ attempts at once.
- **Bounded solving time:** $T$ never exceeds a known maximum $M$.

## Follow-ups

**Reported:**

1. The round probes the optimal fixed cutoff for a known distribution.
2. The round also probes what to do when the distribution is unknown.
3. The detail can go deeper than question 6 of part A.

**Standard form, not reported:**

4. Why not double the cutoff after every failure?
5. What changes if an attempt can be paused and resumed?
6. What changes if you care about a deadline or the 99th percentile, and not the mean?
7. What changes if some problems are harder than others, so attempts on one problem are not independent?
8. What changes if the model can return a wrong answer?
9. What changes in part A if you also know the variance of $T$?

## Assumptions

1. **Independence:** No attempt depends on another one, and each attempt draws its time anew from the same distribution. The source states this. Follow-up 7 removes it.
2. **No carry-over:** A restart loses all progress. Follow-up 5 allows pausing.
3. **Restart cost:** A restart is free, as the source states, unless the variant sets a cost $r$.
4. **Success:** The request succeeds as soon as one attempt finishes before its timeout.
5. **One attempt at a time:** Attempts run in sequence, and total time is the sum of the attempt times.
6. **Correctness:** The answer is right when an attempt finishes, and you see at once that it has finished.
7. **Counting:** With $N$ restarts there are $N + 1$ attempts.
8. **Meaning of "worst case" in part B:** The source does not define it. The main reading here is the worst case over solving-time distributions. The answer also covers a second reading, which is the longest possible total time under a known bounded distribution. Ask the interviewer which one is meant.
