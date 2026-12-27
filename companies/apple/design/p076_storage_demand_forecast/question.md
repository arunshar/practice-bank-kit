# p076: Forecast data center storage demand

**Metadata:** kind ml-system-design | topic ML system design | role MLE | level senior | round second interview, 45 minutes, spoken | reported month Sep 2026 | mentions 1 | difficulty untagged

**Source:** a reported Apple interview (Sep 2026)

## Problem

You are interviewing with an iCloud team that works on time series and operations-research optimization. The round is a conversation, and nobody asks you to write code. The interviewer asks three questions in order.

1. A data center stores user data, and its storage demand changes every day. Describe how you would forecast that daily demand.
2. The fleet grows from 1 data center to 100. Explain what changes in your forecasting method.
3. A data center has just opened and has no history. Explain how you would forecast its demand.

The report also carries a longer version of the same task, and a full answer should cover it. In that version the forecasts feed capacity planning, and they are needed 1, 7 and 30 days ahead. The answer should explain these points:

- the target, its time step and the horizons
- the choice between one model per site and a global or hierarchical model
- the way 100 sites share patterns while each keeps its own behavior
- the method for a site with too little history
- the use of outside variables, namely capacity, region, customer mix, business growth, holidays and unusual events
- the way uncertainty intervals are produced and then used for cautious capacity planning
- the backtest, the metrics, the error monitoring and the response to concept drift

## Examples

The report gives no numeric example and no dataset. It gives only these values.

| Item | Value |
|---|---|
| Starting fleet | 1 data center |
| Later fleet | 100 data centers |
| Time step | 1 day |
| Horizons in the longer version | 1, 7 and 30 days |
| History of a new data center | little or none |

## Constraints

- The round lasts 45 minutes, and that time includes your own questions at the end.
- This was the second interview. The first one was a deep dive on the resume with the hiring manager.
- The candidate talked too long and had almost no time left to ask questions. The candidate felt the answers went well, but a rejection came the same day.
- The answer is spoken. The interviewer wants forecasting judgment and does not ask for an algorithm exercise.
- The prompt does not define "storage demand", so you must define it.
- The prompt does not name a dataset, a metric, a model or an accuracy goal.
- Some sites have little or no history.

## Variants

- **Short spoken version:** This is the reported interview. It has the three questions above and no stated horizons.
- **Longer written version:** This adds the 1, 7 and 30 day horizons, the outside variables, the intervals, and the evaluation and monitoring points. It appears beside the report as an expanded prompt, so treat the extra detail as preparation material.
- **Practice drill, five-minute answer:** Take 15 minutes to outline a short spoken answer. It should cover the target, the data known at forecast time, a baseline, the evaluation and the decision that uses the forecast.
- **Practice drill, baselines:** Take 25 minutes to build a small daily series. Compare the last-value and same-day-last-week forecasts with a rolling one-day origin. Score both with absolute error, and confirm that every feature is older than its target. Include days with zero demand and a site with too little history.
- **Practice drill, pooled against separate:** Take 20 minutes to sketch both designs for several sites. Use one shared time cutoff, and mark which features are calculated inside each site. Then say how you would compare site error with fleet error.
- **Practice drill, cold start:** Take 20 minutes to plan a backtest that hides one whole site from training. Allow only facts known before launch and data from similar sites. List the launch assumptions and the doubts that you would revisit once its data arrives. Do not claim that Apple uses any particular model.

## Follow-ups

**Reported:**

1. How does the method scale from 1 data center to 100?
2. How do you handle cold start for a new data center?

**Added by this bank as likely probes:**

3. Your occupancy error is 1%. Is that good?
4. Can you add the P99 forecasts of all sites to get the fleet P99?
5. A site was nearly full last month, and writes were sent elsewhere. What does that do to your training data?
6. How do you check a P99 forecast at 30 days when you have one year of data?
7. How does the forecast become a capacity decision?
8. When would you choose a deep forecasting model over boosted trees?
9. A product launch doubles uploads overnight. What does your system do on that day?

## Assumptions

- **Target:** Demand means physical bytes occupied at the end of each UTC day, before any capacity limit. The modeled quantity is the net change in occupied bytes from the forecast origin to the horizon.
- **Components:** Ingestion, deletion, retention expiry, replication and planned migration are logged separately. If they are missing, the design falls back to total net growth.
- **Horizons:** The system forecasts every day from 1 to 30 and reports days 1, 7 and 30. These horizons come from the longer version, so confirm them with the interviewer.
- **Decision:** The 30-day forecast drives data placement and the activation of racks that are already on site. Buying hardware takes longer than 30 days, so it needs a separate monthly forecast.
- **Cost of error:** Running out of space costs far more than idle disks. The planning quantile is P99 until the business gives real costs.
- **Data arrival:** Daily totals for day t are complete by 06:00 UTC on day t+1. Late corrections are stored as new versions.
- **History:** Mature sites have three years of daily data. New sites have between 0 and 60 days.
- **Hierarchy:** Sites roll up into 10 regions, and regions roll up into one fleet.
- **Planned events:** Migration schedules and launch dates are known in advance, but the actual dates can slip.
- **Privacy:** The system uses only aggregates per site. It never needs file contents or records about one user.
- **Numbers:** All sizes in the answer are illustrative. They are not Apple figures.
