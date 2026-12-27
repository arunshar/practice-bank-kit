# m105: Ads ranking system

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist | level not stated | round onsite system design, 45 minutes | reported May 2026 | mentions 4 | difficulty hard | frequency medium

**Source:** a reported Meta interview (May 2026).

## Problem

Design the system that picks ads for Meta's apps. A user opens a surface such as the feed, and one or more ad slots become available. For each slot, the system must choose which ads to show and in what order.

The design has two goals that can conflict:

- It should create as much value as possible for advertisers. The value of an ad depends on its bid and on how likely the user is to act on it.
- It should protect the user's experience, so that ads do not drive people away over time.

You have 45 minutes. The reported rounds went deep in three areas, which are feature engineering, model architecture and calibration. At least one machine learning engineer loop spent the whole round on how the training data is collected.

## Examples

The source gives no example input or output.

The case below was made for this bank. One user has one open slot, and three ads are eligible. All predictions are assumed to be correct at first.

| Ad | Advertiser pays for | Bid | P(click) | P(conversion given click) | User-quality term, dollars per 1,000 impressions |
|---|---|---|---|---|---|
| A | a click | $2.00 | 0.010 | not needed | +1 |
| B | a conversion | $40.00 | 0.015 | 0.03 | 0 |
| C | 1,000 impressions | $12.00 | not needed | not needed | +1 |

| Situation | Expected result |
|---|---|
| All predictions are correct. | The order is A, B, C. |
| The model reports a value for ad B that is 1.5 times too high. | B wins the slot, although A is worth more. |
| The user has already reached the frequency cap for A. | A cannot be shown, so B wins. |

## Constraints

The source states only the 45-minute round length. It gives no traffic, latency or catalog numbers. The numbers in the Assumptions section are choices made for this bank.

## Variants

The source reports no separate variants. Two shifts in emphasis are reported, so practice both:

1. **Feature and calibration round:** The interviewer cares more about features and calibration than about a new model architecture.
2. **Data collection round:** The interviewer stays on how training data is sourced, logged and labeled for the full session.

## Follow-ups

Reported follow-ups:

1. Why does the auction need calibrated probabilities, when an ordinary recommender can work with a good order alone?
2. Where does the training data come from, and how is it logged and labeled?

Practice follow-ups added for this bank:

3. How do you measure calibration, and how do you repair it when the traffic mix changes?
4. How do you train on conversions that arrive days after the click?
5. How do you handle a new ad that has no history?
6. How do you run a fair A/B test when both arms spend the same advertiser budgets?
7. What changes when conversion data becomes incomplete because of privacy limits?

## Assumptions

- **Value formula:** The reported formula multiplies the bid, the click probability and the conversion probability. That form is correct only when the advertiser bids per conversion. I use the bid times P(click) for click bids, and I use the bid itself for impression bids.
- **Units:** I convert every bid to expected dollars per 1,000 impressions, which is called eCPM. This needs a factor of 1,000 for click and conversion bids.
- **User experience:** I add a quality term in the same dollar unit, and I also apply hard limits such as frequency caps.
- **Scale:** I assume 2B daily users, 20 ad requests per user per day, 3 ads shown per request and 10M active ads.
- **Latency:** I assume a budget of 150 ms at p99 for the whole ad request.
- **Action rates:** I assume a click rate of 1.5% and a conversion rate of 2% per click, only for sizing.
- **Attribution:** I count a conversion when it occurs within 7 days of a click. This is a stated product choice, and a real advertiser setting may differ.
- **Scope:** I cover selection, ranking, the auction and the data loop. I leave out ad creation, billing details and the campaign user interface.
- **Budget pacing:** I treat pacing as a separate service that gives the auction one multiplier per campaign.
- **Policy:** Ads that break policy are removed before this system sees them. The ranker still rechecks the ad status at serving time.
- **Level:** The source gives no level. The answer describes what E4, E5 and E6 answers should show.
- **Source gap:** One of the two source records holds only a short summary. The assumptions above fill the missing detail.
