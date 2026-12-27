# o067: Restart strategy for a solver with random solving time

- **Kind:** ml-fundamentals
- **Topic:** probability and statistics
- **Roles:** Research Scientist and Research Engineer
- **Level:** untagged
- **Round:** untagged, 60 minutes (the listing files it under coding, so expect to be asked for a short function)
- **Reported month:** not shown
- **Mentions:** 4 linked discussions, with a medium frequency label
- **Tags shown:** ml knowledge, math reasoning, probability, algorithm design, plus one hidden tag
- **Source:** a reported OpenAI interview (month not shown)

**Detail level:** The source holds only a short summary of this question. The core task and the final part come from that summary. Everything marked "standard form" below was added for practice and was not reported.

## Problem

The listing files this as a stopping-time question about a Las Vegas algorithm, which is a method whose answer is always right but whose running time is random.

A language model acts as an oracle that solves math problems. One attempt takes a random amount of time $T$, and you know the distribution of $T$. You may stop an attempt at any moment and start a fresh one.

1. **Main part:** Design a restart strategy that makes the expected total solving time as small as possible.
2. **Final part:** Find a strategy whose worst-case performance is better than that of restarting at one fixed threshold.

The standard form splits the main part into these steps:

- Write the expected total time when every attempt is stopped at a cutoff $c$.
- Find the best cutoff, and say when restarting does not help at all.
- Prove that no other schedule of cutoffs has a lower expected time.

## Examples

The summary gives no examples. These practice cases are our own, and `answer.md` works through them.

| # | Distribution of $T$ | Expected time with no restart | Best cutoff | Expected time at the best cutoff |
|---|---|---|---|---|
| 1 | $T = 1$ with probability 0.1, otherwise $T = 1000$ | 900.1 | 1 | 10 |
| 2 | Exponential with rate $\lambda$ | $1/\lambda$ | any cutoff | $1/\lambda$ |
| 3 | Uniform on $[0, 1]$ | 0.5 | 1 (never restart) | 0.5 |
| 4 | Lognormal with median 10 and $\sigma = 2$ | 73.89 | 0.512 | 7.21 |

## Constraints

- The distribution function $F(t) = P(T \le t)$ is known in the main part.
- The round lasts 60 minutes.
- The summary gives no numeric limits and no function signature.

## Variants

No variants were reported. These standard-form variants are worth practice:

- **Restart overhead:** Each new attempt costs a fixed setup time $r$.
- **Samples only:** You have a list of past solving times and no formula for $F$.
- **Parallel attempts:** You may run $n$ attempts at once.
- **Bounded solving time:** $T$ never exceeds a known maximum $M$.

## Follow-ups

**Reported:**

1. Find a strategy that beats the single-threshold restart on worst-case performance. This is the final part above.

**Standard form, not reported:**

2. What changes when the distribution is unknown or wrong?
3. Why not double the cutoff after every failure?
4. What changes if an attempt can be paused and resumed?
5. What changes if you care about a deadline or the 99th percentile, and not the mean?
6. What changes if some problems are harder than others, so attempts on one problem are not independent?
7. What changes if the model can return a wrong answer?

## Assumptions

1. **Independence:** Attempts are independent and have the same distribution. Follow-up 6 removes this assumption.
2. **No carry-over:** A restart loses all progress. Follow-up 4 allows pausing.
3. **Restart cost:** A restart is free unless the variant sets a cost $r$.
4. **One attempt at a time:** Attempts run in sequence, and total time is the sum of the attempt times.
5. **Correctness:** The oracle's answer is right when it finishes, and you see at once that it has finished.
6. **Distribution:** The reported distribution was not available. The answer keeps $F$ general and uses the four examples to check the formulas.
7. **Meaning of "worst case":** The summary does not define it. The main reading here is the worst case over solving-time distributions, because a fixed threshold can then fail completely. The answer also covers a second reading, which is the longest possible total time under a known bounded distribution. Ask the interviewer which one is meant.
8. **Expected technique:** The summary does not name one. `answer.md` gives the standard result and says that the source does not confirm it.
