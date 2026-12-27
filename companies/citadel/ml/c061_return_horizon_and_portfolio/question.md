# c061: Short and long return horizons, and a two-asset portfolio

**Metadata:** kind ml-fundamentals | topic probability and statistics | role Research Engineer | level not stated | round Citadel Securities initial screen, 60 min | reported month not stated | mentions 1 | difficulty medium | tags quant finance, statistics, ambiguous specification

**Source:** a reported Citadel interview (month not stated). Only a short summary was visible, so the wording below is a reconstruction.

## Problem

The hour opens with about 10 minutes on the team's scope and introductions. The interviewer then moves to spoken questions.

**Part 1, return horizons:** You are asked to build a model for the return of a stock over the next 1 minute. You are also asked to build one for its return over the next 5 days. Explain how the two modeling approaches should differ.

**Part 2, two assets:** The sales team brings you two assets, A and B. You receive one return figure and one standard deviation for each.

1. What would you ask the sales team about these assets?
2. What are the return and the standard deviation of a portfolio that is split 50/50 between them?

## Examples

The prompt gives these inputs and no worked output.

| Asset | Return | Standard deviation |
|---|---|---|
| A | 1% | 1% |
| B | 2% | 2% |

## Constraints

- The answer is spoken, with short formulas on a shared page. No code was reported for these two parts.
- The two parts share the hour with the introduction and a third item. A practical budget is 15 minutes for each part.
- The prompt is short on purpose. You may ask the interviewer for any input that you need.

## Variants

The report shows no variants. A coach wrote the variants below for practice, and answer.md covers them.

- **Different correlations:** Give the portfolio standard deviation for correlations of 1, 0.5, 0, -0.5 and -1.
- **Different weights:** Find the weights with the lowest variance, and find the weights with the best return per unit of risk.
- **Different horizons:** Replace 1 minute and 5 days with 1 second and 1 month, and say which parts of your answer change.
- **Volatility target:** Predict the standard deviation of the return over each horizon.

## Follow-ups

The report shows no follow-ups. A coach wrote the questions below, and answer.md answers them all.

1. Can you sum 1-minute forecasts to get a 5-day forecast?
2. How do you validate a 5-day model when the labels overlap?
3. A 1-minute model has a real signal. Why might it still lose money?
4. Which asset would you pick if you could hold only one, and does borrowing change the choice?
5. When does the 50/50 mix have a lower standard deviation than asset A alone?
6. The sales team cannot give you the correlation. What do you report?
7. The return figures come from a backtest. How much do you trust them?

**Third item in the same screen:** The title of the report names a square root task. The bank covers it as c035.

## Assumptions

Make your first attempt before you read this list. Items 1, 2 and 3 name inputs that you should ask about yourself.

1. **Correlation:** The visible summary gives none. The answer keeps it as a symbol $\rho$, reports the full range, and then uses $\rho=0$ as a worked example.
2. **Period:** The summary does not say whether the figures are daily, monthly or annual. The answer treats both assets as quoted over the same period, and uses annual figures when a period is needed.
3. **Meaning of return:** The answer treats 1% and 2% as expected simple returns before costs.
4. **Weights:** 50/50 means half of the capital in each asset at the start of the period, with no borrowing and no short position.
5. **Risk-free rate:** It is zero unless a question states otherwise.
6. **Distribution:** The mean and standard deviation of the mix need no normal assumption. Any loss probability in the answer assumes joint normal returns.
7. **Horizon target:** Part 1 predicts the return itself. The model for volatility is treated as a supporting piece.
8. **Trading day:** A US stock trades for 390 minutes a day and about 252 days a year, so 5 days hold 1,950 trading minutes.
9. **Sales:** The answer reads "sales" as the people who present the assets to you, inside the firm or at a counterparty.
10. **Square root task:** It is out of scope here because c035 covers it.
