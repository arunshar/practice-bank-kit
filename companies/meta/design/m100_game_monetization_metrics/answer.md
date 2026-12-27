# m100 answer: Product metrics for a gaming monetization product

All traffic and money figures below are assumptions for practice. The source states none.

**Plan for 15 minutes:** Spend 2 minutes on scope, 4 on the metric tree, 3 on quality of growth, 2 on slices and 4 on the investigation. Offer the data model and pipeline only if the interviewer wants more depth.

**Opening line:** "I will steer on net revenue from players who stay, I will explain it with a short metric tree, and I will block launches on player harm and trust."

## **Clarify:**

Ask these questions first, and state a default if the interviewer leaves them open.

1. **What do we sell?** The default is items, bundles and a season pass in a free-to-play mobile game.
2. **Which decisions will the dashboards support?** Leaders decide on investment. Product teams decide on launches, prices and fixes.
3. **What does revenue mean here?** The default is net revenue after platform fees, refunds and chargebacks.
4. **Is the game new or mature?** A new game should put more weight on retention, and a mature game can put more weight on revenue per player.
5. **Can we run experiments on price?** Some regions or stores may limit this, so the default is to test offers and layout first.
6. **How fresh must the data be?** Daily data is enough for decisions. Health alerts need about 5 minutes.

### Metric tree

| Role | Metric | Exact definition |
|---|---|---|
| North star | Retained net revenue, 28 days (RNR28) | It is the net revenue of purchases whose buyer also played on at least one of days 22 to 28 after the purchase. |
| Daily steering | Net revenue per daily active player | It is net revenue for the day divided by distinct active players that day. |
| Outcome | Gross bookings and net revenue | Gross bookings are all purchases before deductions. Net revenue removes platform fees, refunds and chargebacks. |
| Outcome | ARPU, 28 days | It is net revenue divided by distinct active players in the same 28 days. The daily steering metric is the one-day form. |
| Outcome | Payer conversion | It is distinct payers divided by distinct active players in the same window. |
| Outcome | ARPPU | It is net revenue divided by distinct payers. |
| Outcome | First-purchase conversion | It is the share of new players who buy within 7 days of install. |
| Outcome | Repeat purchase rate | It is the share of first-time buyers who buy again within 30 days. |
| Outcome | Cohort lifetime value | It is cumulative net revenue per installed player at days 7, 30, 90 and 180. |
| Outcome | D1, D7 and D30 retention | It is the share of an install cohort that plays on exactly that day. |
| Outcome | Engagement | It is sessions, minutes played and progress per active player. |
| Outcome | Churn after a purchase or a price change | It is the share of affected players who do not play in the next 28 days, compared with similar players who were not affected. |
| Guardrail, trust | Refund rate and chargeback rate | Each one is a share of purchases, grouped by purchase date. |
| Guardrail, harm | Spend concentration | It is the share of net revenue from the top 1% of payers. |
| Guardrail, harm | Harm-signal rate | It is the share of payers who match a reviewed risk pattern. |
| Guardrail, fairness | Non-payer retention and match win rate | These show whether the store hurts people who do not pay. |
| Guardrail, fairness | Complaint rate | It is support contacts and reports of unfair or pay-to-win play per 1,000 active players. |
| Guardrail, quality | Checkout success, crash-free sessions and store latency | These show whether the product works. |

**Why RNR28 is the north star:** Raw revenue rewards a hard sell today even if the player leaves next week. RNR28 counts money only when the buyer comes back, so it joins the business result to continued player value. I show it as a total and per active player, because audience growth can hide a weaker store.

**Where RNR28 is weak:** It matures late, and a player who is being harmed may still return every day. It therefore needs a fast steering metric beside it. It also needs the harm guardrails and a capped version, where each player counts only up to a fixed dollar limit.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Events per day | 10M players x 50 events | 500M |
| Average event rate | 500M / 86,400 s | about 5,800 per second |
| Peak event rate | 5 x average | about 29,000 per second |
| Raw event volume | 500M x 1 KB | 500 GB per day |
| Compressed columnar volume | 500 GB / 5 | 100 GB per day |
| Events kept for 400 days | 100 GB x 400 | 40 TB |
| Payers per day | 10M x 2% | 200,000 |
| Purchases per day | 200,000 x 1.5 | 300,000, or about 3.5 per second |
| Gross bookings per day | 300,000 x $8 | $2.4M |
| Net revenue per day | $2.4M x 0.965 x 0.70 | about $1.62M |
| Net revenue per active player | $1.62M / 10M | about $0.16 |

The net line removes 3% refunds and 0.5% chargebacks, and then a 30% platform fee on the rest.

**Aggregate table size:** The table has 100 countries x 3 platforms x 4 lifecycle stages x 5 payer tiers x 5 releases. That gives at most 30,000 rows per day and 12 million rows for 400 days, so dashboard reads are cheap.

**Conclusion:** The money data is tiny and must be exact. The behavior data is large and can tolerate a small loss. These two facts justify two separate paths.

## **API:**

```text
POST /v1/metrics/query
  {metric: "net_rev_per_dau", version: 3, from, to,
   group_by: ["platform"], filters: {country: ["BR"]}}
  -> {rows: [{date, platform, numerator, denominator, value}],
      status: "final" | "provisional", data_through, definition_id}

GET  /v1/metrics/{name}             -> owner, formula, versions, change log
POST /v1/metrics/{name}/versions    -> opens a review and starts a dual run
POST /v1/investigations             {metric, window, baseline}
  -> ranked slices by contribution, data checks, nearby changes
```

- Every response returns the numerator and denominator, so a reader can see which one moved.
- Every response states whether the data is final, because refunds and retention arrive late.
- Queries that would show a very small group of players are refused, which protects privacy.

## **Data model:**

| Table | Grain | Key fields |
|---|---|---|
| `fact_ledger` | one money movement | entry_id, purchase_id, player_id, entry_type, amount_local, currency, amount_usd (signed), event_ts, posted_ts |
| `fact_purchase` | one purchase | purchase_id, player_id, item_id, purchase_date, platform, country, release, offer_id |
| `fact_player_day` | one player on one active day | player_id, activity_date, sessions, minutes, stage, platform, country, release |
| `fact_store_funnel` | one store event | event_id, player_id, step, event_ts, release |
| `dim_player` (with history) | one player over a valid period | install_date, channel, payer_tier, valid_from, valid_to |
| `fact_exposure` | one player in one experiment | experiment_id, arm, first_exposed_ts |
| `metric_definition` | one version of one metric | name, version, formula, owner, valid_from |

**The ledger is append-only:** The entry types are purchase, platform fee, refund, chargeback and fee reversal. A refund is a new negative row that points at the original purchase. Net revenue is then a plain sum, and history is never edited.

**Two dates matter:** Finance reports group a refund by its posting date. Product cohorts group it by the original purchase date, so a bad offer carries its own refunds.

**Payer tier uses the past only:** A player's tier comes from spending before the measured period. A tier built from the same period would move with the result and would bias the comparison.

This query computes the three money figures. It uses PostgreSQL date arithmetic.

```sql
WITH net AS (
  SELECT purchase_id,
         SUM(CASE WHEN entry_type = 'purchase' THEN amount_usd ELSE 0 END) AS gross_usd,
         SUM(amount_usd) AS net_usd
  FROM fact_ledger
  GROUP BY purchase_id
)
SELECT p.purchase_date,
       SUM(n.gross_usd) AS gross_bookings,
       SUM(n.net_usd)   AS net_revenue,
       SUM(CASE WHEN EXISTS (
             SELECT 1 FROM fact_player_day d
             WHERE d.player_id = p.player_id
               AND d.activity_date BETWEEN p.purchase_date + 22
                                       AND p.purchase_date + 28)
           THEN n.net_usd ELSE 0 END) AS rnr28
FROM fact_purchase p
JOIN net n ON n.purchase_id = p.purchase_id
WHERE p.purchase_date <= CURRENT_DATE - 29   -- only mature days
GROUP BY p.purchase_date;
```

**Check by hand:** Three players buy on the same day, and the platform fee is 30%.

| Player | Purchase | Later events | Net | Counts in RNR28 |
|---|---|---|---|---|
| p1 | $10 | The player returns on day 24. | $7 | $7 |
| p2 | $100 | The player never returns. | $70 | $0 |
| p3 | $20 | The player gets a full refund, and the fee is reversed. | $0 | $0 |

Gross bookings are $130, net revenue is $77 and RNR28 is $7. One day tells three very different stories.

## **Architecture:**

```text
 Game client ----> Event collector ----> Event log ---+--> Stream job --> Health
 (store funnel)    (schema check)                     |   (5 min)         alerts
                                                      |
 Payment service -> Ledger DB --change capture--------+--> Raw tables
 (server receipts)      |                                  (immutable)
                        |                                      |
 Provider settlement ---+--> Daily reconciliation              v
 files                          |                         Clean tables
                                |                 (dedupe, currency, late data)
                                |                              |
                                +---- pass or fail ----> Quality gate
                                                               |
                                                               v
                               Metric registry ------> Aggregate tables
                               (one definition)                |
                             +----------------+----------------+
                             v                v                v
                      Leader dashboard  Product dashboards  Investigation tool
```

1. The batch path is the source for decisions. It closes each day after late data lands and the reconciliation passes.
2. The stream path serves health alerts only. Its numbers are marked as provisional.
3. Every dashboard reads its formula from the metric registry, so two teams cannot define ARPPU in two ways.

### Reports

| Report | Reader | Content |
|---|---|---|
| Weekly business review | Leaders | It shows RNR28, net revenue, payer conversion, D30 retention and one status for each of the four guardrail groups (trust, harm, fairness and quality), with a short written note. |
| Revenue driver tree | Leaders and product | It splits a change into players, conversion and revenue per payer. |
| Store funnel | Product team | It follows store view, item view, checkout start, payment and item delivery. |
| Offer and price report | Product team | It shows sales, refunds and later retention for each offer. |
| Cohort curves | Product and finance | It shows retention and lifetime value by install week, with predicted against actual value. |
| Player health | Trust team and leaders | It shows spend concentration, harm signals, complaints and refunds. |
| Data health | On-call engineer | It shows freshness, event volume, duplicates and the gap to the ledger. |

The leader page holds at most eight numbers. Each number links to the product view that explains it.

## **Deep dives:**

### 1. Is the growth healthy?

Start with the identity: gross bookings = active players x payer conversion x bookings per payer. Logs turn the product into a sum, so each part gets a clear share.

Apply it to Case 1 from the question.

| Part | Day A | Day B | Log change |
|---|---|---|---|
| Active players | 10.0M | 10.0M | 0.000 |
| Payer conversion | 2.0% | 1.9% | -0.051 |
| Bookings per payer | $12.00 | $13.89 | +0.147 |
| Gross bookings | $2.40M | $2.64M | +0.095 |

Now split the bookings by payer group.

| Group | Day A | Day B | Change |
|---|---|---|---|
| Top 1% of payers | $0.720M | $1.003M | +$0.283M |
| All other payers | $1.680M | $1.637M | -$0.043M |

**Reading:** The leader's claim is not supported. Fewer people paid, everyone outside the top 1% spent less in total, and the top 1% produced all of the growth. This pattern does not prove harm, since a new collector item could cause it. It does require the harm, refund and retention checks before anyone celebrates. Two single days are also weak evidence, so I would compare full weeks.

Use this table to separate the four causes.

| Cause | What you expect to see | Test that decides |
|---|---|---|
| Real player value | Conversion and repeat purchases rise across tiers. Retention holds and refunds stay flat. | A randomized test shows higher revenue with stable D30 retention. |
| Overspending | Growth sits in a few players. Purchase frequency, late refunds and support contacts rise. | Compare capped and uncapped revenue, and review harm signals in the test arm. |
| Worse experience | Revenue rises now, while non-payer retention, win rate or sentiment falls. | Keep a long-term holdout group and compare retention by cohort. |
| Definition change | The step starts at a deploy or a definition version. Physical counts such as purchases do not move. | Compute old and new definitions on the same days and compare them. |

**Capped revenue:** Limit each player to a fixed amount, such as the 99th percentile of spend in a past period. If total revenue rises and capped revenue does not, a small group caused the change.

### 2. Experiments

- **Unit:** Randomize by player. If players trade or compete with each other, randomize by server or social cluster, because one arm can affect the other.
- **Primary metrics:** Use net revenue per exposed player and payer conversion. Do not use ARPPU as the primary metric, because the treatment changes who becomes a payer.
- **Sample for conversion:** Detecting 2.00% to 2.06% needs about 16 x 0.02 x 0.98 / 0.0006^2, which is about 871,000 players per arm. The factor 16 stands for 80% power at a 5% significance level.
- **Sample for revenue:** Revenue per player has a heavy tail. If its standard deviation is 10 times its mean, a 2% lift needs 16 x 10^2 / 0.02^2, which is 4 million players per arm. Capped revenue and pre-period adjustment (CUPED) reduce this number.
- **Holdout:** Keep a small group, such as 1% to 2% of players, away from all new monetization features for several months. It measures slow damage that a two-week test misses.
- **Validity:** Check that the arm sizes match the plan before you read any result.

### 3. Slices

| Slice | Question it answers | Trap |
|---|---|---|
| Install cohort | Are newer players worth less than older ones? | Compare cohorts at the same age. |
| Region and currency | Did players change, or did the exchange rate change? | Show local currency and fixed-rate dollars. |
| Platform and release | Did one build break checkout? | A staged rollout mixes early updaters with everyone else. |
| Lifecycle stage | Does the store help new, active, returning or lapsing players? | Fix the stage before the measured period. |
| Payer tier | Is the growth broad or narrow? | Build the tier from past spending only. |
| Channel | Do paid installs return their cost? | Attribution is incomplete, so report an unknown group. |
| Progress in the game | Do players hit a wall that forces them to pay? | Progress also depends on skill and time played. |

**Mix effect:** Total conversion can fall while it rises in every country, because growth came from a country with a low rate. For each slice, report the change in its rate and the change in its weight as two separate numbers.

**Too many slices:** A search over hundreds of slices always finds something odd. Choose the main slices in advance, set a minimum size, and confirm any other finding on new data.

### 4. Surprise movement: is the breakage real?

Work in this order, and announce a cause only at the end.

1. **Is it unusual?** Compare with the same weekday over the past 8 weeks, using the median and a robust spread. Check holidays and past events.
2. **Is the data complete?** Check freshness, row counts, duplicate rate, null rate, schema versions, exchange rates and recent dashboard edits.
3. **Does an independent source agree?** Compare client events, server receipts, the ledger and provider settlement files.
4. **Where is it?** Rank slices by their contribution to the change. Look at release, platform, country, payment method and funnel step.
5. **What changed at that time?** Line up releases, experiments, prices, promotions, outages and outside events.
6. **Can we prove it?** Roll back, switch off the flag, compare the experiment arms, or make a test purchase on the suspect build.
7. **Close the loop:** Record the cause, repair or label the affected days, and add the check that would have caught it.

The third step answers the reported question about real breakage.

| Client events | Server receipts | Provider settlement | Likely reading |
|---|---|---|---|
| Down | Normal | Normal | Client logging is broken, and the business is fine. |
| Normal | Down | Normal | The receipt service or its pipeline is broken. |
| Payment steps down, store views normal | Down | Down | Checkout is truly broken. |
| All steps down | Down | Down | Fewer players arrive, so check logins and outages. |
| Up | Normal | Normal | Events are duplicated, or a new trigger fires too often. |

**Case 2 from the question:** Android events fell 40%, but settled purchases fell 1%. The purchases are fine and the measurement is broken. I would check which Android build started at 09:00, confirm with a test purchase, and mark the dashboard. Settlement files can lag, so I would first confirm that both sources cover the same hours.

**Urgency:** If the ledger also falls, treat it as an incident at once. Stop the rollout first and find the exact cause later.

### 5. Harm signals

- Use several patterns together. Examples are a sharp rise over the player's own past spending, many purchases in a short period, repeated failed payments, late refund requests and signs that a minor is using the account.
- A pattern opens a protective step or a human review. It must never become a target for sales offers.
- Possible steps are a spending reminder, a player-set limit, a cooling-off period and an easy refund.
- Measure the false positive rate by review, because a wealthy adult collector is not automatically at risk.

## **Trade-offs:**

| Choice | Gain | Cost | Reason |
|---|---|---|---|
| RNR28 over raw revenue | It rewards money from players who stay. | It matures after 28 days. | Net revenue per active player covers the daily need. |
| Ledger over client events for money | The figures are exact and can be audited. | It has less detail on behavior. | Join both by purchase id. |
| Daily batch plus a small stream | It is cheap and correct, and alerts are still fast. | Two paths can disagree for some hours. | Label stream data as provisional. |
| Pre-built aggregates | Dashboards answer quickly. | New slices need a new build. | Keep `fact_player_day` for other questions. |
| Exact distinct counts over sketches | Payers and players are exact. | They cannot be summed across days or slices. | Use sketches for exploration only. |
| One shared registry | All teams use the same numbers. | A definition change needs review. | Trust in the numbers is worth the delay. |

**Predicted lifetime value:** A model can give an early view of long-term value. Start with a simple curve per cohort as the baseline, and report predicted against actual value each week. Treat it as a planning input, because a model error should not decide a launch alone.

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| Events are delivered twice | The duplicate rate on event_id rises. | Insert by unique id and replay the affected hours. |
| Events arrive late | The share of late rows and the age of the newest row rise. | Keep a 3-day correction window and mark days as provisional. |
| Refunds arrive after the day closes | Restated totals differ from the first report. | Restate by purchase date and publish the usual size of the change. |
| A schema change drops a field | The null rate jumps for one release. | Block the release in a contract test. |
| An exchange rate is wrong or missing | Dollar revenue moves, but local revenue does not. | Hold the day and reload the rate. |
| The ledger and the provider disagree | The daily gap passes 0.5%. | Fail the quality gate and keep the last good day on the page. |
| Alerts are too noisy | Fewer than half of the alerts lead to action. | Raise thresholds, group related alerts and remove unused ones. |
| Teams push the target too hard | The north star rises while guardrails fall. | Require the guardrail review before each launch. |

**Service targets:** Daily tables are ready by 08:00 on 99% of days. Health signals arrive within 5 minutes. The ledger gap stays below 0.5%. Each alert has an owner and a written runbook.

**Privacy:** Dashboards use grouped data. Player-level tables need approval, access is logged, and payment details never enter the warehouse.

## **Follow-ups:**

1. **Leaders want one number each morning:** Show net revenue per active player with its normal range, and show the latest mature RNR28 with its date. Never show a partial RNR28 next to full ones, because it always looks like a drop.
2. **Revenue rises 3% and D30 retention falls 0.5 points:** I would not ship it as it stands. First check that both changes are statistically solid. Then estimate the long-term value with the holdout or cohort curves, and find which group loses retention. If new or non-paying players leave, try the offer only for groups that show no harm.
3. **Finance and product differ by 4%:** Both can be right. Compare the purchase date with the posting date, gross with net, exchange rates, time zones and test accounts. Publish a bridge table that explains each difference in dollars, and treat the unexplained part as a bug.
4. **Harmful spending against large spending:** Compare a player with their own history, and require several signals. Check the rule by human review.
5. **Changing a definition:** Create a new version, run both for at least 28 days, backfill the history, and mark the date on every chart. Announce the size of the gap before the switch.
6. **From collection to use, and faster tables:** Partition by date, cluster by player, build increments, and compact small files. Entry m099 has the full answer.

## **What a strong answer shows at each level:**

| Level | What the interviewer should see |
|---|---|
| IC4 | The candidate defines revenue, conversion, ARPPU and retention with correct denominators. The candidate checks data quality before naming a cause. |
| IC5 | The candidate builds a metric tree with one clear north star and explains its weakness. The candidate handles late refunds and mix effects, and designs a valid experiment. |
| IC6 | The candidate ties each metric to a decision and an owner, and sets a launch rule for conflicts. The candidate also covers governance, player harm, long-term holdouts and the way several teams adopt one definition. |

The reported candidate learned of the IC6 target only after the interviews.

**Common mistakes:**

- The candidate lists twenty metrics and never picks one.
- The candidate uses revenue as the only success measure.
- The candidate names a cause before checking the data.
- The candidate compares payer groups that were built from the same period as the result.
