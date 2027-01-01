# u143: Restaurant recommendation and feed ranking for a delivery app

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE and Applied Scientist | **Level:** the source gives none, and its reports include a senior MLE loop and a Scientist II phone screen | **Round:** onsite system design, 60 minutes | **Reported month:** Mar 2026, with reports from Oct 2025 to Mar 2026 | **Mentions:** 1 as a floor (reported frequency: medium) | **Difficulty:** hard

**Source:** a reported Uber interview (Mar 2026). The source describes one round with several possible prompts. The source counts four reports of that round (Oct 2025 to Mar 2026), and it does not say which prompt each one used. The ETA prompt is u086, and matching is part of u071.

## Problem

Design a machine learning system that recommends restaurants in a food delivery app such as Uber Eats. The system decides which restaurants a user sees and in what order.

The interviewer often starts with a wide prompt, such as "design a recommendation system". In the middle of the round, the prompt then narrows to one product. The two common ones are restaurant recommendation and the ranking of a feed.

**Required parts:**

1. Define what the system predicts. The source lists clicks, orders, ETA error and matching success as examples.
2. Design the features, with daily batch data, real-time data and joins for each user and restaurant.
3. Choose the type of model, and defend it against other choices.
4. Serve the predictions inside the time limit.
5. Evaluate the system offline and online.

**Decisions that the interviewer probes:**

- How do you divide the work between finding candidates and ordering them?
- How do you serve new users and new restaurants?
- Which features must be fresh within seconds, and which can be a day old?
- How do you guarantee that training and serving use the same feature values?

## Examples

The source gives no examples. These cases were written for this bank.

| Case | Situation | Expected behavior |
|---|---|---|
| Discovery | A returning user opens the app at 19:00 without a search | The page mixes known restaurants with a few new ones that can deliver now |
| Edge of the area | A great restaurant is 40 m outside the delivery limit for this address | It is not shown, whatever its score |
| Closed | The favorite restaurant closed ten minutes ago | It is not offered as open |
| New restaurant | A restaurant joined yesterday and has no orders | It can still appear, with a limited share of views |
| Two goals | A has a smaller chance of an order, but it delivers in 25 minutes. B has a larger chance, and it needs 48 minutes | You state the rule that decides, and how the business can change it |
| Failure | The ranking service does not answer | The user sees popular open restaurants nearby |

## Constraints

These points come from the source:

- The app has more than 100 million users.
- The set of possible items has more than 1 million entries.
- The system gets more than 100,000 requests per second.
- Feed ranking usually has to answer in under 100 ms at p99. For ETA, the limit is usually 500 ms.

## Variants

1. **Feed ranking (reported):** The items are posts, offers or cards, and they do not depend on a delivery area.
2. **ETA prediction (reported):** The system predicts a time. This is u086.
3. **Matching drivers and riders (reported):** The system helps to choose a driver. See u071.

## Follow-ups

These topics are reported in the source:

1. How does the search for candidates use the location of the user?
2. Which offline and online metrics do you use, and when is a normal A/B test not enough?
3. How do you compute a 95% confidence interval for a ratio metric, such as orders per session?
4. How do you notice drift, and how often do you train again?
5. The system learns from lists that it made itself. What problems does this cause?

These are likely ones, added by this bank:

6. The offline score improves, but orders do not. What do you check?
7. How do you balance the chance of an order against a long delivery time?
8. How do you lower the cost of 100,000 requests per second?
9. How do you keep small restaurants visible?

## Assumptions

These choices are mine, because the source leaves them open.

- **Surface:** The answer designs the home page without a search text. Search is u084.
- **Goal:** The main goal is completed orders per user. Delivery time, cancellations and the health of the marketplace are limits.
- **Active users:** 20 million users open the app each day, and each one loads the page 5 times.
- **Page:** One page has 8 shelves, and the user really sees about 20 restaurants.
- **Peak:** The busiest time has ten times the average traffic.
- **Dense area:** At most about 3,000 restaurants can deliver to one address.
- **Orders:** The home page leads to 4 million orders per day.
- **ETA:** Another service supplies the delivery time.
- **Ads:** Paid places exist, and another team runs the auction.
