# c058: Range of a correlation, and turning uniform samples into another distribution

**Kind:** ml-fundamentals | **Topic:** probability and statistics | **Roles:** MLE, RS (GQS quant researcher) | **Level:** not stated | **Round:** phone screen, 45 min (45 to 60), after a deep resume talk | **Reported month:** Apr 2026 | **Mentions:** 2

**Source:** a reported Citadel interview (Apr 2026). A first version of the source showed only a cut-off summary. A later version showed the full page with the numbers and the target distribution. The report rates the round hard and its frequency low.

## Problem

The call opens with your prior research and your motivation, followed by a deep resume talk. You then solve short probability questions by talking. The call reportedly closes with one or two behavioral questions. Two probability questions were reported.

**Part A:** Three random variables $X$, $Y$ and $Z$ each have finite, nonzero variance. You know $\operatorname{corr}(X,Y)=0.8$ and $\operatorname{corr}(X,Z)=0.9$. Find every value that $\operatorname{corr}(Y,Z)$ can take. Explain why no value outside your range is possible and why every value inside it can occur. Then solve the general case with $\operatorname{corr}(X,Y)=a$ and $\operatorname{corr}(X,Z)=b$.

**Part B:** You have a generator that returns independent draws from Uniform(0, 1). Produce a draw from the standard normal, Normal(0, 1). Prove that the output has the right distribution.

## Examples

The reported inputs for Part A are below. Work out both ends yourself.

| $a$ | $b$ | Lowest $\operatorname{corr}(Y,Z)$ | Highest $\operatorname{corr}(Y,Z)$ |
|---|---|---|---|
| 0.8 | 0.9 | you find it | you find it |

The report showed no other examples. The numbers below are practice data made for this bank.

Part A:

| $a$ | $b$ | Lowest $\operatorname{corr}(Y,Z)$ | Highest $\operatorname{corr}(Y,Z)$ |
|---|---|---|---|
| 0.8 | 0.6 | 0.00 | 0.96 |
| 0.9 | 0.9 | 0.62 | 1.00 |
| 0.5 | 0.5 | -0.50 | 1.00 |
| 0.6 | 0.0 | -0.80 | 0.80 |
| 0.8 | -0.6 | -0.96 | 0.00 |
| 1.0 | 0.3 | 0.30 | 0.30 |

Part B:

| Input | Target | Output |
|---|---|---|
| $u=0.5$ | Exponential with rate 1 | 0.6931 |
| $u_1=0.5,\ u_2=0.125$ | Two independent standard normals | 0.8326, 0.8326 |

The second row is one worked check, and a different correct method can give other numbers.

## Constraints

- The reported round is a spoken phone screen of 45 to 60 minutes, and the resume talk uses part of it.
- The inputs of Part A satisfy $-1\le a\le 1$ and $-1\le b\le 1$.
- Part A assumes nothing about the distributions beyond finite, nonzero variance.
- Part B may use only independent Uniform(0, 1) draws and elementary functions such as log, square root, sine and cosine.

## Variants

The report's notes state the general form with $a$ and $b$ and use it to solve the numbers. The other variants were written for practice:

1. Give the range when both known correlations equal the same value $\rho$.
2. State when $\operatorname{corr}(Y,Z)$ must be positive.
3. Find the lowest common correlation that $n$ variables can share.
4. Sample from an exponential, a discrete distribution, or a uniform point in a disc.
5. Sample from a density whose CDF has no closed-form inverse.
6. Produce two normals with a chosen correlation $\rho$.
7. Give the lowest common correlation of three variables (the equal case behind the reported follow-up).
8. Give a second, different method for the normal draw and say when you would use it (the report names two methods).

## Follow-ups

The first follow-up was reported. The next two come from the report's sanity check and preparation advice. The rest are likely follow-ups written for practice. `answer.md` answers each one.

1. **Reported:** Can you construct $X$, $Y$ and $Z$ so that all three pairwise correlations equal $-1/2$?
2. What happens to your bound when $a=b=1$?
3. Derive your method for the normal by a change of variables and sketch the Jacobian in about 60 seconds.
4. Can you show the range with geometry and also with a matrix argument?
5. Does the range change if the marginal distributions are fixed?
6. What do you do when an estimated correlation matrix breaks the constraint?
7. Why does plain inverse-CDF sampling need extra work for the normal?
8. Can you avoid the sine and cosine calls?
9. What goes wrong in floating point, especially at $u=0$ and in the tails?
10. How do the two parts connect when you sample three correlated normals?
11. How would you test that your sampler is correct?

## Assumptions

- **Known correlations:** The full page gives $\operatorname{corr}(X,Y)=0.8$ and $\operatorname{corr}(X,Z)=0.9$. The entry solves these and then the general case.
- **Target distribution:** The full page gives Normal(0, 1). The entry also covers the general inverse-CDF method.
- **Type of correlation:** Correlation means Pearson correlation of the population.
- **Marginals:** The marginal distributions in Part A are free. The answer covers fixed marginals as a follow-up.
- **Uniform draws:** The draws are independent. Code treats them as lying in $[0,1)$, so 0 can appear and 1 cannot.
- **Coding:** No code was reported for this round. The short sketch in `answer.md` is only for checking the math.
- **Difficulty, level and month:** The full page says hard and Apr 2026. It does not state a level, and this entry does not guess.
- **Round length:** The page header says 45 minutes and the body says 45 to 60. This entry plans for 45 minutes.
- **Behavioral weight:** The report says that the closing questions counted for more than the math. This is one unconfirmed account.
