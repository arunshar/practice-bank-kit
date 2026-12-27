# Answer: evaluate a rare-event detector with few labels

## Assumptions

- The month has N = 1,000,000 windows, and about 1 in 2,000 is positive. That gives about 500 positive windows.
- A label from an engineer is correct for now. Follow-up 2 removes this assumption.
- The model saw no data from this month during training.
- All counts in the worked plan are invented to show the method.

## Accuracy and the ROC curve can mislead

A model that never raises an alert is right on 999,500 of 1,000,000 windows. Its accuracy is 99.95%, and it finds no leaks.

The ROC curve plots the true positive rate against the false positive rate. Suppose that a detector finds 80% of the positives with a false positive rate of 1%. This point looks strong on the curve.

- True alerts: 0.80 * 500 = 400.
- False alerts: 0.01 * 999,500 = 9,995.
- Precision: 400 / 10,395 = about 3.8%.

About 96 of every 100 alerts are false. The ROC curve is still a valid measure of ranking. It does not show this cost, because the false positive rate is divided by a very large number of negatives. I would report precision, recall and alerts per day at the threshold in use. A precision-recall curve can support them, together with the positive rate, because precision depends on that rate.

## A random sample of 1,000 labels

The expected number of positives in the sample is 1,000 / 2,000 = 0.5. The chance of finding none is `(1 - 1/2000)^1000`, which is about 61%. In most cases the sample gives no information about recall. The sample does confirm that the positive rate is low, and we already believed that.

## A better plan: groups with known sampling rates

Split the windows into groups by score. Label a random sample inside each group. Each labeled window then stands for `group size / sample size` windows.

| Group | Rule | Windows | Labels | Positives found | Weight | Estimated positives |
|---|---|---|---|---|---|---|
| A | flagged by the threshold | 1,000 | 300 | 90 | 3.33 | 300 |
| B | next highest scores | 9,000 | 300 | 3 | 30 | 90 |
| C | all other windows | 990,000 | 400 | 0 | 2,475 | 0 |

**Why this works:** The probability of labeling each window is known and is never zero. The weighted sum is therefore an unbiased estimate of the number of positives in each group. This holds for any score, including a poor one. A poor score only makes the estimate less certain.

**Precision:** The flagged group is group A, so the estimate is 90 / 300 = 30%. The standard error is `sqrt(0.3 * 0.7 / 300)`, which is about 2.6 percentage points. The sample covers 30% of the group, and a correction for this gives about 2.2 points. A 95% interval is therefore about 26% to 34%. Precision needs few labels, because the flagged group is small.

**Recall, the simple estimate:** 300 / (300 + 90 + 0) = about 77%.

**Recall, the honest range:** Group C had no positives in 400 labels. This does not mean that it has none. The largest positive rate that still gives zero positives with a chance of 5% solves `(1 - p)^400 = 0.05`, so p is about 0.75%. The short form is the "rule of three", which gives 3 / 400 = 0.75%.

For 990,000 windows this limit allows about 7,400 positives. If the true number were that large, recall would be about 300 / (300 + 90 + 7,400), which is below 4%.

The data therefore support any recall from about 4% to 77%, before we even count the uncertainty in groups A and B. A report that shows only 77% hides the main finding. The plan measures precision well, and it does not measure recall.

## Close the recall gap

**More random labels cannot do it alone:** To limit group C to 100 hidden positives, the rate limit must be 100 / 990,000. The rule of three then needs 3 * 990,000 / 100 = 29,700 labels without a single positive. This is about 30 times the full budget.

These options can help, and each one answers a slightly different question.

- **Independent records:** Compare with repair orders, customer calls and pressure tests. The share of these known leaks that the model flagged is a recall on known leaks. Small leaks are often missing from such records, so this number probably favors the model.
- **A second detector:** Build a simple detector that uses different information, such as the water balance at night. Label windows that it flags and the model does not. This finds misses quickly. Give each group of agreement or disagreement its own known sampling rate, so that the weights remain valid.
- **Two-source counting:** If two sources find leaks independently, their overlap gives an estimate of the total. Suppose that source 1 finds 60 leaks, source 2 finds 50, and 30 are in both. The estimate is 60 * 50 / 30 = 100 leaks. Sources often find the same easy leaks. That raises the overlap and makes the total too small, so I would treat it as a rough lower value.
- **Controlled tests:** Open a valve to create a safe test leak, or add a recorded leak signal to normal data. This gives recall for chosen leak sizes. It does not give the recall on natural leaks.

I would report precision with an interval, recall on known leaks, recall by size in controlled tests, and the upper limit on hidden positives.

## Compare two versions fairly

Use the same month and the same number of alerts for both versions. Fix this number from the capacity of the repair team.

Windows that both versions flag count equally for both, so they cannot change the difference. Spend the labels on the windows that only one version flags. Suppose that each version flags 1,000 windows and 800 are shared. Then 200 windows are unique to the old version, and 200 are unique to the new one. The labels can cover all 400 of them.

If 40 of the 200 old windows and 70 of the 200 new windows are positive, the new version finds 30 more positive windows at the same alert count. This statement is exact for this month, because every unique window was labeled. It says that the new version has higher precision and higher recall on this month, and the unknown total of positives is not needed. The size of the gain in recall remains unknown, because it depends on that total.

For a claim about future months, resample by pipe zone or by leak and compute an interval for the difference. Hide the version name from the engineers, and mix the windows in random order.

## Trade-offs

- **More labels at high scores:** They improve precision, and they leave recall uncertain.
- **More labels at low scores:** They limit the hidden positives, and most of them are negative.
- **Many small groups:** They can reduce the variance if the score is good, and each group then has few labels. A group with a few positives and a very large weight can dominate the result.
- **Active learning:** Choosing the most confusing windows helps training. It gives a biased test set unless the choice is random with known probabilities.

## Failure cases

- The threshold is tuned on the same labels that are used for the final report. Keep a separate set for the report.
- An engineer sees the model score before labeling. The label then moves toward the model.
- The groups are changed after the labels arrive. The weights are then no longer valid.
- The month is dry or cold in an unusual way. One month does not represent a year.

## Follow-up answers

**1. Long leaks:** The thing that matters is the leak and not the window. Join neighboring positive windows into one event. Count an event as found when an alert arrives soon enough to help, and report the delay. The 30 windows of one leak are not 30 independent facts, so window-level intervals are too narrow. Resample whole events or zones.

A window sample also favors long leaks, because a leak of 30 hours has 30 chances to be drawn. To count events, weight each event by one divided by its chance of entering the sample.

**2. Disagreement:** Let two engineers label the same random part of the sample, without contact. Report the agreement separately for positives and negatives, because overall agreement is high for any rare class. Let a third person decide the disputed windows, or keep an "unsure" class. Compute precision twice, with unsure windows counted as negative and then as positive. The two results show how much the doubt matters.

**3. The threshold:** Use costs. If an inspection costs 1 unit and a missed leak costs 50 units, an alert is worth it when `50 * p > 1`, so `p > 2%`. This rule needs calibrated probabilities. If the team can inspect only 30 places per day, take the 30 highest scores that also pass this limit. Choose the threshold on past data, and report results on later data.

**4. Monthly evaluation:** Label a small fixed sample from each group every month, and keep the group rules and the weights. Combine recent months to reduce the noise. Watch signals that need no labels, such as alerts per day, the score distribution and sensor failures. These signals show that something changed, and they do not show that quality fell. Order a larger label round when they move.

## Pitfalls

- Reporting recall among the labeled windows without weights. In the worked plan this gives 90 / 93 = 97%, which is wrong.
- Treating "zero found" as "zero exist".
- Balancing the test set and then reporting precision from it as if it were real.
- Comparing two versions by average precision on different label sets.
