# c072: How many days of noisy LLM labels to combine

**Kind:** ml-fundamentals | **Topic:** probability and statistics | **Roles:** MLE, RS (EQR quant research) | **Level:** new grad | **Round:** phone screen case study | **Reported month:** Dec 2025 | **Mentions:** 1

**Source:** a reported Citadel interview (Dec 2025). It is a single report, rated hard.

## Problem

You use a large language model to assign a sentiment label to every input in a batch. The model runs with temperature above 0, so two runs on the same inputs can give different labels.

You run the batch on day 1 and get the label vector $y_1$. You run it again on day 2 and get $y_2$. The measured correlation is $\operatorname{corr}(y_1, y_2) = 0.95$.

You want the correlation across days to reach at least 0.99. You do this by combining the outputs of several independent days of inference. How many days do you need to combine?

Answer aloud. State your model of the labels and every assumption, and derive the number.

**Round context:** The call was mostly spoken. It also asked about factor research and your resume, and it closed with a short coding task. It was planned for 45 minutes and ran 75. This entry covers the case study only.

## Examples

The report gives one input. Work out the output yourself.

| $\operatorname{corr}(y_1, y_2)$ | Target | Days to combine |
|---|---|---|
| 0.95 | at least 0.99 | you find it |

The numbers below are practice data made for this bank. They use the same question with a different starting correlation.

| $\operatorname{corr}(y_1, y_2)$ | Target | Days to combine |
|---|---|---|
| 0.90 | at least 0.99 | 11 |
| 0.96 | at least 0.99 | 5 |

## Constraints

- The answer is spoken, and this part needs no code.
- The only measured number in the report is the correlation of 0.95 between two days.
- The number of days is a whole number.
- The days are independent runs of inference.

## Variants

The report shows no variants. The ones below are practice variants made for this bank.

1. You compare one $N$-day average with the unobserved true signal, and you want that correlation to reach 0.99.
2. You compare one $N$-day average with a single fresh day, and you want 0.99.
3. You combine the days by majority vote on binary labels.
4. The two windows share days, for example days 1 to $N$ against days 2 to $N+1$.
5. Part of the error on each input repeats every day, because the model is consistently wrong on that input.
6. The starting correlation is $r$ and the target is $c$. Give the general formula.

## Follow-ups

The report shows no follow-ups. The ones below are practice follow-ups made for this bank.

1. Does a high correlation across days show that the labels are correct?
2. The 0.95 was measured on a finite batch. How sure are you of the number of days?
3. The labels are discrete. Does your model of the labels still hold?
4. How would you check your answer with real runs, and how many runs does the check cost?
5. Can you reach the target with fewer model calls?
6. What breaks if the errors on different days are related to each other?

## Assumptions

- **Which correlation:** The report says cross-day correlation, and it does not say which two quantities the interviewer compared. Choose a pair and say which one you chose.
- **Reported answer:** The report states a number that it says the interviewer confirmed. `answer.md` gives it and checks it, so derive your own number first.
- **Modeling choices:** The statement does not fix a model of the labels or a rule for combining days. State both before you compute.
- **Labels:** Sentiment is coded as a number, for example 0 and 1. Pearson correlation is used.
- **Drift:** The model version and the prompt stay the same on every day.
- **Group name:** The report names a Citadel Securities EQR group. Other reports place EQR at the hedge fund. The conflict is left open.
