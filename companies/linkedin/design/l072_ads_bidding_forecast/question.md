# l072: Ads bidding and pacing with an ML forecasting pipeline

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE
- **Level:** The report gives no level.
- **Round:** Technical phone screen. This was the short design part, after behavioral questions and a logistic regression debugging task (l013).
- **Reported month:** Aug 2026
- **Difficulty:** untagged
- **Mentions:** 1 (one candidate report, which the trends report also counts once)
- **Source:** a reported LinkedIn interview (Aug 2026)

## Problem

You are designing the bidding side of an ads product. An ad request arrives when a member opens a page. For each eligible campaign, the system decides how much this one impression is worth and what to bid. It also spreads the campaign's budget over the delivery period, so that the money is neither gone by noon nor left unspent at midnight.

Design the machine learning pipeline that supplies the forecasts behind both decisions. Your design must cover these parts:

1. **Targets:** Decide what the models predict. The candidates are click rate (CTR), conversion rate (CVR), the value of a click or conversion, future traffic, and future spend. Explain which decision uses each prediction.
2. **Data and features:** Name the data sources, define the labels, group the features, and show how you keep future information out of training.
3. **Training pipeline:** Describe how examples are built, processed and weighted. Then cover training, offline evaluation, the model registry and deployment.
4. **Online path:** Describe the feature lookup, the fast inference, the calibration, and the step that turns predictions into a bid under a budget.
5. **Pacing loop:** Show how spend so far, budget left, time left and the traffic forecast change the bid multiplier, the share of traffic, or the right to enter the auction.
6. **Delay and bias:** Handle late conversions, attribution windows, selection bias, exploration and drift.
7. **Monitoring and experiments:** Give the offline and online metrics, the A/B test, the alerts, the rollback, and the behavior when a model or its data fails.
8. **Scale and reliability:** Explain how the important components stay available and tolerate faults.

Many architectures are acceptable. Make the data flow between the components clear, and state the main trade-offs.

## Examples

The source gives no worked example. These cases were written for this bank, and all their numbers are invented.

**Case 1, one campaign day:** The daily budget is $1,200. The day has four blocks of six hours.

| Block | Share of the day's eligible traffic |
|---|---|
| 00:00 to 06:00 | 10% |
| 06:00 to 12:00 | 30% |
| 12:00 to 18:00 | 40% |
| 18:00 to 24:00 | 20% |

At 12:00 the campaign has spent $600, and its bid multiplier is 0.8. The system must decide whether this campaign is on track.

**Case 2, one impression:** The predicted CTR is 0.8%, the predicted CVR after a click is 5%, and a conversion is worth $200 to the advertiser. The system must produce a bid for this impression.

**Case 3, a fresh click:** A click happened one day ago and has no conversion yet. The attribution window is seven days. The system must decide how training treats this example.

| Situation | Expected behavior |
|---|---|
| The pacing service stops answering. | Bidding continues with a safe multiplier, and no campaign passes its hard budget cap. |
| A campaign starts today with no history. | It still receives a traffic forecast and a reasonable bid. |

## Constraints

- The request rate is high, and each online decision must finish within milliseconds.
- Models are refreshed hourly or daily.
- The source gives no request rate, latency number, campaign count or budget size. The answer must state its own.
- The reported design part was quick. Other reports describe a similar MLE screen with about 20 minutes for ML design.

## Variants

- **Rule first, then ML:** This is what the candidate reported. The candidate proposed a rule-based pacer, and the interviewer accepted it. The interviewer later asked for an ML approach.
- **Title only:** The trends report lists the topic with three keywords, which are ads, forecasting and ML pipeline. It gives no further statement.

## Follow-ups

- Can you design an ML approach for this system? The candidate said that it was possible and described it only briefly because time was short. The feedback then said that the answer had no design for an ML forecasting pipeline. Treat this follow-up as the graded core of the question.

A reader of the report also asked two useful questions. They are not reported interview questions, but a prepared candidate should answer them.

- What exactly should ML forecast here? Is it the bid landscape, meaning the win chance and the price at each bid?
- Is the controller itself normally built without ML?

## Assumptions

The candidate's own report holds only the short exchange above. The eight-part brief in the Problem section is the source page's expanded write-up, so an interviewer may ask for much less. This entry settles the open points as follows.

1. **Forecast target:** ML forecasts three things for pacing. They are the eligible traffic, the bid landscape, and the expected spend that follows from both. ML also predicts CTR and CVR for the value of an impression.
2. **Controller:** The controller stays a small optimization step with explicit limits. Its inputs come from ML.
3. **Auction:** The platform runs its own auction, and the winner pays the lowest price that would still have won. The platform also bids on behalf of the advertiser.
4. **Billing:** Advertisers pay per click. Campaigns that want conversions let the platform choose the bid.
5. **Budget:** Each campaign has a daily budget with a hard cap. Pacing works within one day in the advertiser's time zone.
6. **Attribution:** A conversion counts when it happens within seven days after a click. The last click gets the credit.
7. **Scale:** There are 1 billion ad requests per day and 200,000 active campaigns. Peak traffic is three times the average.
8. **Latency:** The ads path has 50 ms at the 99th percentile, from the request to the auction result.
9. **Scope:** Candidate retrieval, creative review, fraud detection and invoicing exist already. The design uses their outputs.
