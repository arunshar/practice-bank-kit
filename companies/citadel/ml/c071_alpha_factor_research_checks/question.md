# c071: Checks on an alpha factor and on the model that uses it

**Metadata:** kind ml-fundamentals | topic evaluation and experiment design | roles MLE, RS (EQR quant research) | level new grad | round phone screen, mostly spoken, planned 45 min and ran 75 min | reported month Dec 2025 | mentions 1 | difficulty hard | frequency single report | tags deep dive, ML knowledge, math reasoning, probability, LLM

**Source:** a reported Citadel interview (Dec 2025).

## Problem

The interviewer drills into how you research alpha factors. An alpha factor is a number computed for each stock that is meant to predict its later return. The questions are spoken, and they come one after another.

1. **Look-ahead:** A factor looks good in a backtest. How would you find out whether it uses data that was not yet available at the signal time?
2. **Selection thresholds:** You select factors by their Information Coefficient (IC) and its information ratio (ICIR). How do you choose the cutoff for each?
3. **Training:** How do you train the model that uses the factors, and what objective does it optimize?
4. **Overfitting:** How do you keep that model, and the factor search, from overfitting?

## Examples

The source shows no example input or output for these questions.

## Constraints

- The answers are spoken. No code is required.
- The round also holds a resume walkthrough, a case study and a coding closer, so time is tight. A practical budget is 3 to 4 minutes for each of the four questions.
- The reported round graded how deep the derivations went. Say your model assumptions aloud.
- The source advises keeping 15 minutes for the coding closer, even if the spoken questions run long.

## Variants

The source shows no variants. A coach wrote these for practice, and answer.md covers them.

- **Longer horizon:** The factor predicts 5-day returns and you compute it every day. Say what changes in the ICIR, its significance and the data split.
- **Many candidates:** You tried 1,000 factors and kept the best one. Say what changes in your threshold.
- **Restated data:** A vendor overwrites old values when it corrects them. Say how your look-ahead check changes.
- **Loss choice:** Compare a mean squared error loss with a correlation loss for the same model.

## Follow-ups

- The reported round asked the candidate to walk through earlier strategies and the alpha research workflow on the resume.
- The source does not tag any follow-up to a single question. The follow-ups under each concept in answer.md were written by a coach.
- The same round continued with the label stability case (c072) and closed with a wildcard matching problem (c046).

## Assumptions

- **Number of questions:** The source lists look-ahead, thresholds, training with its objective, and overfitting as four numbered prompts. This entry keeps all four.
- **Setting:** The task is a cross-sectional equity factor model with daily signals and forward returns. The source states daily horizons only for its IC figure.
- **IC definition:** IC is the rank correlation, across stocks on one date, between the factor and the forward return. The source gives this definition.
- **ICIR definition:** ICIR is the mean of IC divided by its standard deviation, then annualized. The source gives this definition.
- **Threshold numbers:** The source gives rule-of-thumb cutoffs. They are in `answer.md`, so give your own method and numbers first.
- **Firm and group:** The source page calls the round a Citadel Securities EQR round. Other reports place EQR at the Citadel hedge fund. The conflict is not resolved here.
- **Outcome:** The candidate was rejected after answering most questions. The reason is not confirmed.
