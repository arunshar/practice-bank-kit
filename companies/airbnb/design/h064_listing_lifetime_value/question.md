# h064: Estimate the lifetime value of a listing

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE | **Level:** untagged | **Round:** ML design, 60 minutes, stage not shown | **Reported month:** not shown | **Mentions:** 1 (single report) | **Difficulty:** untagged

**Tags:** ML system design, classification, feature engineering, evaluation. The card hides one more tag.

**Source:** a reported Airbnb interview (month not shown). Only a short summary of the prompt was visible, so this entry labels everything that was added for practice.

**Recency:** The trend guide says that recent MLE design rounds moved from this prompt toward home search ranking (h061) and a support policy RAG system (h062). Practice those two first.

## Problem

Airbnb wants one number for each listing: the revenue it is expected to bring in over the next 12 months. The company calls this number the lifetime value of the listing.

Three groups will use the estimate:

1. **Ranking:** The search team may use it when it orders listings.
2. **Host outreach:** An operations team decides which hosts to contact and help.
3. **Inventory acquisition:** A growth team decides which new supply to pursue, and how much to spend on it.

Design the machine learning system that produces this estimate and delivers it to these users. The prompt is left open on purpose, and the interviewer gives credit for good scoping. You choose the exact target, the population, the model and the way you prove that it works.

## Examples

The source shows no examples. These cases were written for this bank, and all amounts are invented.

| Case | Listing | What the design must handle |
|---|---|---|
| A | An apartment with three years of steady bookings | It has a long history, and next year may still differ from last year. |
| B | A cabin that went live two weeks ago with one booking | It has almost no history of its own. |
| C | A home that is not on the platform yet | The growth team wants a value before any platform data exists. |
| D | A listing whose host blocked the whole calendar | Its revenue may be exactly zero. |
| E | A ski chalet scored in April | Its last three months do not represent its next twelve. |

A small scoring exercise uses four listings:

| Listing | Predicted value | Actual value |
|---|---|---|
| 1 | 1,000 | 0 |
| 2 | 5,000 | 4,000 |
| 3 | 9,000 | 10,000 |
| 4 | 22,000 | 26,000 |

The total absolute error is 7,000 on 40,000 of actual value, so the weighted absolute percentage error is 17.5%. The predictions add up to 37,000, so the total is 7.5% too low.

## Constraints

- The horizon is the next 12 months.
- The estimate must serve ranking, host outreach and inventory acquisition.
- The round lasts 60 minutes.
- The source gives no traffic, catalog size, latency target or metric. State your own.

## Variants

The source shows no variants. These practice variants were added for this bank:

- **Classification version:** The page carries a classification tag, although the target reads as a regression. Predict which value band a listing will fall into, or whether it will earn anything at all.
- **Prospect version:** Value only homes that have not joined yet.
- **Host version:** Estimate the value of a host who owns several listings.

## Follow-ups

The source shows no follow-ups. These are likely ones, added for this bank:

1. Does revenue mean the full booking value or the company's fees?
2. A label takes 12 months to complete. How do you train on recent behavior?
3. How do you score a listing that has no history?
4. Why not train one regression on the logarithm of revenue?
5. A new listing earns 1,800 in fees. Did the company gain 1,800?
6. Should search multiply its score by the lifetime value?
7. Should outreach go to the listings with the highest value?
8. How do you detect a bad model before 12 months pass?
9. A sudden shock cuts travel in one region. What does the system do?
10. How would you use photos and text?

## Assumptions

1. **Meaning of revenue:** The model predicts completed booking value, which is what guests pay for finished stays, net of cancellations and refunds and excluding taxes. A fee rate then converts it to company revenue. Both numbers are published.
2. **When revenue counts:** A stay counts on its checkout date, and the window is the 12 months after the scoring date.
3. **Type of problem:** The main output is an expected amount, so this is a regression. A classifier for "earns anything" sits inside it, which also covers the classification tag.
4. **Meaning of lifetime:** The horizon is fixed at 12 months. The design does not discount or extend past that.
5. **Population:** Every listing that was active at the scoring date is included, even if it closes later. Prospects outside the platform get a separate model with fewer features.
6. **Existing against incremental value:** The base model predicts what a listing will earn. The value that it adds to the company is a separate causal estimate.
7. **Scale:** The design assumes 8 million active listings and about four years of history. These are planning figures, not company facts.
8. **Freshness:** Scores refresh once a day. New listings are scored within minutes of publication.
9. **Fee rate:** Worked examples use 15%, which is an invented round number.
10. **Currency:** All amounts are converted to US dollars at the rate on the scoring date.
