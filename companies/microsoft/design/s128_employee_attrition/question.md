# s128: Predict employee attrition and explain its drivers

**Kind:** ml-system-design | **Topic:** classical ML and the bias-variance trade-off | **Roles:** MLE, and the trend guide says that Applied Scientist loops may use it | **Level:** untagged | **Round:** onsite system design, run on CodeSignal | **Difficulty:** medium | **Reported frequency:** single report | **Reported month:** October 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026).

## Problem

An HR team gives you a tab-separated file named `attritiondata.tsv`. Each row describes one employee. The columns include `Age`, `JobRole`, `MonthlyIncome` and `OverTime`, and there are others. One column records whether the employee left.

Work in the shared editor and do these five things:

1. Read the file and turn the numeric and categorical columns into model inputs.
2. Pick a model that predicts who leaves, and train it.
3. Deal with the target imbalance, because leavers are the smaller class.
4. Pick evaluation metrics and explain why they suit this problem.
5. Find the factors that drive attrition, and discuss how far the explanation can be trusted.

The round carries a system design label, but you write real data-processing code. The grading leans on your design choices and your reasons for them. It is not an algorithm puzzle.

## Examples

The source shows no rows and no expected output. This bank made up the rows below to show the shape of the file. They are not from the interview.

| Age | JobRole | MonthlyIncome | OverTime | Attrition |
|---|---|---|---|---|
| 31 | Engineer | 14726 | No | No |
| 47 | Support | 10908 | Yes | No |
| 26 | Sales | 4100 | Yes | Yes |

## Constraints

- **Input:** The file is a TSV with mixed numeric and categorical columns.
- **Target:** The target is binary and imbalanced. The source gives no exact rate.
- **Unknown sizes:** The source gives no row count, column list, latency target or metric threshold.
- **Tools:** The source tags the question with pandas. The reported candidate used XGBoost.

## Variants

The source lists no variants.

## Follow-ups

The source records two facts about follow-ups. The interviewer asked deeper questions about the ML ideas behind the chosen model, which was XGBoost. Class imbalance, evaluation design and data drift also came up across the whole loop. The source does not give the exact wording, so this bank wrote the practice questions below.

1. How does XGBoost choose a split and set a leaf value?
2. When would logistic regression be the better choice?
3. Why does accuracy mislead here, and when do you prefer PR-AUC or recall at a fixed precision?
4. What do class weights and resampling change, and what do they break?
5. How do you encode categories, and do trees need scaled or binned numbers?
6. How do you split the data, and where can leakage enter?
7. What does a SHAP value mean, and how does it differ from gain importance?
8. Does a high SHAP value for overtime prove that overtime causes people to leave?
9. How do you detect data drift when the true labels arrive months later?
10. How do you turn this notebook into a monthly production system?
11. How do you check fairness and limit misuse of the scores?

## Assumptions

Each item settles a point that the source leaves open.

1. **Data:** The real file was not shown. The code in `answer.md` ran on synthetic data from a short generator, so its numbers only illustrate the method.
2. **Target column:** The target is named `Attrition` and holds `Yes` or `No`.
3. **File shape:** The file has one row per employee, about 1,500 rows, and roughly 15% leavers.
4. **Time:** The file is one snapshot with no dates, so the exercise uses a stratified random split. The production design uses a split by time.
5. **Meaning of leaving:** Attrition means a voluntary exit. The production design predicts an exit in the next 6 months.
6. **Use:** HR uses the output to improve working conditions and offer support. It never feeds firing, pay or promotion decisions.
7. **Capacity in the exercise:** HR can review the top 10% of staff, so the headline operating metrics are precision and recall at 10%.
8. **Production size:** The company has 200,000 employees, monthly scoring and 5 years of history. This is an invented figure for sizing.
9. **Time budget:** The plan assumes 60 minutes, because the source gives no length for this question.
