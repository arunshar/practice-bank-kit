# m100: Product metrics for a gaming monetization product

**Metadata:** kind system-design | topic evaluation and experiment design | role Data Engineer | level IC6 (the recruiter named this target only after the interviews) | round full-stack, 60 minutes, in a phone-screen stage | reported Sep 2026 | mentions 1 | difficulty medium

**Source:** a reported Meta interview (Sep 2026).

## Problem

A gaming company has a product that earns money from its players, and you own that product's data. Design the set of metrics and the dashboards for it. Two groups will use them: company leaders and the product teams.

Your answer must cover four parts:

1. **Metric roles:** Pick the north-star metric, the metrics that show results, and the guardrail metrics that must not get worse.
2. **Quality of growth:** Suppose revenue goes up. Explain how you would tell growth that comes from real player value apart from three other causes. Those causes are players spending too much, a worse experience, and a change in how the metric is defined.
3. **Slices:** Explain how you would break the metrics down by cohort, region, platform, lifecycle stage and spending behavior.
4. **Surprises:** Explain how you would investigate when a core metric moves and nobody expected it.

## Examples

The source gives no example data. The two small cases below were made for this bank, and their numbers are invented.

**Case 1, a revenue rise:** Compare two days for the same game.

| Measure | Day A | Day B |
|---|---|---|
| Daily active players | 10,000,000 | 10,000,000 |
| Players who paid | 200,000 | 190,000 |
| Gross bookings | $2,400,000 | $2,640,000 |
| Share of bookings from the top 1% of payers | 30% | 38% |

A leader says that the product is 10% healthier. Decide whether you agree.

**Case 2, a sudden drop:** The dashboard shows that Android purchases fell 40% since 09:00. The payment provider reports that settled Android purchases fell 1%. Decide what is broken.

## Constraints

- The source states no traffic, latency or storage numbers, so you must state your own.
- This topic was one part of a 60-minute session. The same session also held a Python task, a SQL task and a data pipeline discussion.
- Plan for about 15 minutes on this part, because the time split was not reported.

## Variants

- **Report ideas:** The interviewer asked which reports you would propose for a monetization product at a gaming company.
- **Real or false breakage:** The interviewer asked how you would test whether something that looks broken is truly broken.

## Follow-ups

The source lists no follow-ups beyond the parts above. The same session moved on to the path of data from collection to use, and to query and table tuning. Entry m099 covers that topic.

These extra probes were made for this bank:

1. Leaders want one number each morning, but your north star takes weeks to mature. What do you show them?
2. An experiment raises revenue by 3% and lowers D30 retention by 0.5 points. Do you ship it?
3. Finance and the product dashboard disagree by 4%. Which one is right?
4. How do you detect harmful spending without treating every large spender as a problem?
5. How do you change a metric definition without breaking trust in the history?

## Assumptions

| Open point | Choice for this entry |
|---|---|
| Type of product | It is an in-game store in a free-to-play mobile game. It sells items, bundles and a season pass. |
| Ads and subscriptions | They are out of scope. Ad revenue would be a separate revenue stream with its own guardrails. |
| Scale | The game has 10 million daily and 40 million monthly active players. |
| Freshness | Leaders use daily data. The on-call team needs health signals within 5 minutes. |
| Source of truth for money | The server-side payment ledger is the source of truth. Client events explain behavior only. |
| Currency | Amounts are stored in local currency and in US dollars at the rate of the purchase day. |
| Meaning of net revenue | It is gross bookings minus platform fees, refunds and chargebacks. Accounting recognition of revenue stays with finance. |
| Meaning of overspending | It is a pattern that suggests harm to the player. A large amount alone does not prove harm. |
| Users of the system | About 500 internal people use the dashboards. |
