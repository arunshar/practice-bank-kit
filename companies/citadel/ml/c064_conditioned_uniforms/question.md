# c064: Uniform variables seen through conditioning

- **Kind:** ml-fundamentals
- **Topic:** probability and statistics
- **Roles:** Quant researcher, quant finance (full time)
- **Level:** New grad, with a PhD tag
- **Round:** Researcher interview for a newly formed team
- **Reported month:** Jun 2026
- **Mentions:** 1 (one full report and one trend guide row describe the same interview)
- **Difficulty:** Not stated
- **Source:** a reported Citadel interview (Jun 2026)

## Problem

The candidate reported one idea from this question. A uniform variable on $(0,a)$ behaves like a uniform variable on $(0,1)$ that you have been told is below $a$. The three parts below are a reconstruction built on that idea, and the candidate did not confirm them.

Let $a$ and $b$ be fixed numbers in $(0,1]$.

1. **Truncation:** Take $X \sim U(0,1)$. Show that once you know $X < a$, the distribution of $X$ is $U(0,a)$.
2. **Comparison:** Take independent $X, Y \sim U(0,1)$. Find the probability that $X$ is smaller than $Y$, given that both $X < a$ and $Y < b$ hold.
3. **Random upper end:** First draw $A \sim U(0,1)$. Then, given $A = a$, draw $Z$ from $U(0,a)$. Find the CDF, the density and the mean of $Z$ after averaging over $A$.

## Examples

The source shows no worked examples. The inputs below were added for this bank so that you can test your formulas. The values are in `answer.md`.

| Part | Input | What to report |
|---|---|---|
| 1 | $a = 0.5$, $x = 0.2$ | $P(X \le x \mid X < a)$ |
| 2 | $a = 0.5$, $b = 1$ | $P(X < Y \mid X < a, Y < b)$ |
| 2 | $a = 1$, $b = 0.5$ | the same probability |
| 2 | $a = b = 0.6$ | the same probability |
| 3 | $z = 0.25$ | $P(Z \le z)$ and the density at $z$ |

## Constraints

- The parameters satisfy $0 < a \le 1$ and $0 < b \le 1$.
- $X$ and $Y$ are independent in part 2.
- Part 1 asks for a proof. Parts 2 and 3 ask for closed forms.
- The candidate said that the interview had no standard coding problems and that clear explanation mattered a great deal. Say each step aloud.

## Variants

The source reports no variants. These three were added for practice.

1. **Upper tail:** Find the distribution of $X$ given $X > a$, and then given $c < X < d$.
2. **One condition only:** Find $P(X < Y \mid X < a)$ when nothing is known about $Y$.
3. **Redraw both:** Draw independent $X, A \sim U(0,1)$ and keep the pair only when $X < A$. Decide whether the kept $X$ has the same distribution as $Z$ in part 3.

## Follow-ups

The source lists only the three parts above as follow-ups to the reported idea. The questions below were added for practice.

1. Why do $X$ and $Y$ stay independent after the conditioning in part 2? Give a condition that breaks independence.
2. Can you get part 2 without an integral?
3. What are the means of the smaller and the larger of the two truncated variables?
4. What is the variance of $Z$?
5. Given $Z = z$, what is the distribution of $A$?
6. What is the distribution of a product of $n$ independent uniforms?
7. How would you simulate $U(0,a)$ from $U(0,1)$, and what does each method cost?
8. What happens to the rejection cost when $a$ is itself uniform?

## Assumptions

- **Status of the parts:** The report confirms only the conditioning idea. This bank treats the three parts as the working question.
- **Firm:** The trend guide row names Citadel Securities, and the full report says only Citadel. This bank follows the trend guide row.
- **Trend guide row:** It gives only a title and keywords, so its conditional probability item is taken to be this question.
- **Endpoints:** A continuous variable hits any single point with probability 0. Strict and weak inequalities therefore give the same answers.
- **Range of the parameters:** $a = 0$ and $b = 0$ are excluded, because the conditioning event would have probability 0.
- **Part 3 procedure:** $A$ is drawn once and kept. Only then is $Z$ drawn from $U(0,A)$. This differs from the "Redraw both" variant.
- **Logarithm:** $\ln$ is the natural logarithm.
- **Format:** The answer is spoken or written by hand, and no code is required.
- **Related question:** The same interview also asked c032, the median with limited memory. It is a separate entry.
