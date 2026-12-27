# i045: ML design: ranking model for ads launched in the last 7 days

**Metadata:** kind ml-system-design | topic ML system design | roles Ads MLE | level E4 | round onsite, second ML design round | reported Jul 2026 | mentions 1 | difficulty not tagged

**Source:** a reported Pinterest interview (Jul 2026). A trend summary from the same source lists the topic with the keywords ML system design, ads and cold start.

## Problem

An ads platform already has a main ranker, which works well for ads that have run for a while. Ads that launched in the last 7 days are different. They have few or no impressions, clicks or conversions, so any statistic about the ad itself is missing or unreliable. This is the cold start problem.

Design a ranking model that serves only these new ads. The design must cover eight points:

1. **Objective:** Say what the model optimizes. Candidates include click rate (CTR), conversion rate (CVR), sales value (GMV), ad revenue and the long-term experience of users.
2. **Challenges:** Explain what makes a new ad hard to rank.
3. **Features:** List the inputs, and say which ones can be trusted when an ad is new.
4. **Training data:** Explain how the examples are built. Decide whether older ads belong in the training set, and handle the mismatch between old and new ads.
5. **Model:** Choose an architecture. Decide whether it needs several tasks, a calibration step and exploration.
6. **Exploration and exploitation:** Balance learning about new ads against showing ads that are already known to work.
7. **Evaluation and protection:** Measure the model offline and online. Show how the design avoids harm to users, to fairness among advertisers and to platform revenue.
8. **Integration:** Explain how this model works together with the main ads ranker.

## Examples

The source gives no example input or output. The cases below were made for this bank. "Expected clicks" is the sum of the predicted click probabilities over the impressions that the ad has received.

| Ad | Age | Impressions | Expected clicks | Actual clicks | What the design should do |
|---|---|---|---|---|---|
| N1 | 0 hours | 0 | 0 | 0 | It still produces a usable click probability for this ad. |
| N2 | 1 hour | 50 | 0.5 | 2 | It does not believe the raw click rate of 4%. |
| N3 | 3 days | 3,000 | 30 | 60 | It raises the prediction clearly, because the evidence is now meaningful. |
| N4 | 2 days | 2,000 | 18 | 9 | It lowers the prediction and mostly stops exploring this ad. |
| N5 | 8 days | 40,000 | 400 | 410 | It leaves the ad to the main ranker. |

One auction also shows the exploration question. Both ads bid $2.00 per click.

| Ad | Predicted click rate | How sure the system is |
|---|---|---|
| M, a mature ad | 1.0% | Very sure |
| N, a new ad | 0.9% | Not sure, because N has no impressions yet |

A greedy ranker always shows M, so it never learns whether N is better. The design must say how often N is shown and who pays for that choice.

## Constraints

- The model covers ads with a launch age of 0 to 7 days.
- These ads have little or no trustworthy impression, click or conversion history.
- The main ads ranker already exists, and the new model must work with it.
- The source gives no traffic, latency or catalog numbers. The numbers in the Assumptions section were chosen for this bank.

## Variants

1. **Short version:** The trend summary words the task more loosely, as ranking for new ads that have little or no history. It names no 7-day limit, so the candidate must propose the boundary.

The source reports no other variant.

## Follow-ups

The source lists the eight points above as the discussion topics. It reports no separate follow-ups. These practice follow-ups were added for this bank:

1. Why not give the main ranker an ad-age feature and skip the second model?
2. How do you handle a first-time advertiser, who has no account history either?
3. How do you learn about conversions when most new ads get none in 7 days?
4. An advertiser relaunches the same creative every week to get the new-ad treatment. What do you do?
5. How do you run an A/B test when both arms learn from the same new ads?
6. Who pays when exploration shows an ad that was not the best choice?
7. What happens at day 7 if an ad has still had almost no traffic?

## Assumptions

- **Objective:** The source leaves it open. I maximize expected value per impression in dollars, which is advertiser value minus a cost for bad user experience. Retention is a guardrail that limits the system.
- **Value formula:** The commonly quoted formula multiplies the bid, CTR, CVR and a quality factor. It fits only a bid per conversion. I use the bid times CTR for a click bid, and I subtract the user cost in dollars.
- **Launch time:** Age starts when the ad is first able to serve. It does not start when the advertiser creates a draft.
- **Same creative:** A copy of an existing creative by the same advertiser is not treated as fully new. It inherits the earlier evidence with a discount.
- **Main ranker:** It returns separate calibrated probabilities for clicks, conversions and hides. This lets me blend probabilities before the bid is applied.
- **Blend weight:** The source suggests a weight that falls as the ad gathers data. I make it depend on evidence, and I force it to zero at day 7 so that the 7-day scope holds.
- **Scale:** I assume 100M daily users, 20 ad requests per user per day, 4 ads shown per request, 10M active ads and 200K launches per day.
- **Shares:** I assume that new ads receive 10% of impressions and make up 20% of the candidates that reach the ranker.
- **Rates:** I assume a click rate of 1% and a conversion rate of 2% per click, only for sizing.
- **Latency:** I assume 100 ms at p99 for the whole ad request.
- **Attribution:** I count a conversion within 7 days of a click.
- **Out of scope:** Ad creation, billing screens and the internals of budget pacing are out of scope. Policy review happens before launch.
- **Level:** The report is for E4. The answer also describes E5 and E6.
