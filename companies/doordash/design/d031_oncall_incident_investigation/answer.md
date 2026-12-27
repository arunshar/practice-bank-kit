# d031 answer: On-call incident investigation

This round grades how you run an incident. The answer below has two parts that support each other. The first part is the spoken response, and the second part is the small set of tools that lets the response work on thousands of orders. All traffic figures are practice assumptions.

**Opening line to say aloud:** "I will first find out who is being hurt and whether it is growing. Then I will stop the harm, and only after that will I prove the cause. I will tell you when I move from one stage to the next."

**Plan for the 60 minutes:**

| Minutes | Stage | What you produce |
|---|---|---|
| 0 to 5 | Clarify and size | affected share, start time, trend, severity |
| 5 to 10 | Communicate | incident channel, roles, first update |
| 10 to 25 | Investigate | cause tree with two or three live branches |
| 25 to 35 | Mitigate and verify | one action, one metric, one time limit |
| 35 to 45 | Root cause and repair | proof, data repair, removal of temporary fixes |
| 45 to 55 | Post-mortem and prevention | timeline, factors, actions with owners |
| 55 to 60 | Your questions | two or three questions about their on-call practice |

## **Clarify:**

Ask the few questions whose answers change your next action. If the interviewer does not know, say where you would look.

1. **What is wrong:** Is it a wrong bag, missing items, a wrong address, or a false delivered mark? Each one points to a different system.
2. **How many:** What is the count now, and what is it at this hour in a normal week?
3. **Since when:** Did the rate jump at one minute, or did it climb slowly? A jump suggests a change, and a climb suggests load or a filling resource.
4. **Where:** Is it concentrated in one city, merchant, app version, dasher type or order type?
5. **Still happening:** Are new orders being harmed right now?
6. **Safety or money:** Could anyone receive food with an allergen, or be charged twice? Either one raises the severity.

In the manager version, nobody is left to answer. I would take ownership in writing with a short message to the manager: "I have this, and I will update you in 15 minutes." I would then get ten complaint examples from the support lead and open the complaint dashboard.

## **Scale:**

**Order rate:** 3,000,000 orders per day / 86,400 seconds is about 35 orders per second. The peak is 3 x 35, or about 105 per second. One peak hour holds about 105 x 3,600 = 378,000 orders.

**Size of the harm:** Suppose the normal complaint rate for wrong deliveries is 0.1%, and it is now 1.1%.

- The normal count at peak is 378,000 x 0.001 = 378 per hour.
- The current count is 378,000 x 0.011 = 4,158 per hour.
- The excess is 3,780 per hour, or 63 more harmed orders each minute.

**Cost of delay:** A 20 minute search for the root cause before any mitigation harms 63 x 20 = 1,260 more orders. This number is the argument for stopping the harm first.

**Why manual checks fail:** Reading 4,158 orders at 3 minutes each takes 12,474 minutes, or about 208 hours. New cases arrive faster than people can read them.

**What a sample can do:** A random sample of 100 bad orders estimates the share of each symptom to within about 10 percentage points at 95% confidence. A sample of 60 has a 95% chance of including at least one case of any cause that makes up 5% of the orders, because 1 - 0.95^60 is about 0.95. Reading 60 orders takes 3 hours for one person and 30 minutes for six people.

**Complaint lag:** Customers complain after delivery, so the complaint graph runs behind the fault. If the median delivery takes 35 minutes, the graph can keep rising for more than half an hour after a correct fix. I therefore need an earlier signal to verify a fix.

## **API:**

These are the calls that a responder needs. A person may run them by hand on day one, and the operations stay the same.

```text
POST /incidents                         {title, severity, commander}
POST /incidents/{id}/updates            {audience, text, next_update_at}
POST /incidents/{id}/cohorts            {filter, window}  -> cohort_id, count
GET  /cohorts/{id}/compare?by=merchant,city,app_version,deploy,...
                                        -> bad_rate, normal_rate, lift per value
GET  /changes?from=...&to=...           deploys, flags, config, schema, vendor notices
POST /incidents/{id}/actions            {type, scope, reason, expires_at, approver}
POST /cohorts/{id}/remedies             {policy, dry_run, max_total}
```

- `actions` covers a pause, a flag change or a limit change. Each one has a narrow scope and an expiry, so nobody forgets a temporary fix.
- `remedies` covers a refund, a credit, a redelivery or a payout replay. Its key is `(incident_id, order_id, remedy_type)`, so a second run of the same remedy pays nobody twice. The job also checks the total already returned for the order, because a refund and a credit have different keys. A payout replay reuses the original payout key instead.
- `dry_run` returns the count and the total cost before any money moves.

## **Data model:**

```text
incident(id, severity, state, commander, started_at, detected_at,
         mitigated_at, resolved_at)
timeline_entry(incident_id, at, actor, kind, text)
      kind: observation | decision | action | update
hypothesis(incident_id, text, prediction, check, result, state)
cohort(id, incident_id, filter, window, created_at)
affected_order(incident_id, order_id, symptom, evidence, remedy_state)
action(id, incident_id, type, scope, approver, applied_at, expires_at, undone_at)
remedy(incident_id, order_id, type, amount, state)
      unique (incident_id, order_id, type)
```

The `order_events` history matters most, because it allows group analysis. Each event needs the order, merchant, dasher and city, plus the service version, the active flags and a trace id. Without the version and flags, a deploy cannot be linked to the harm.

`hypothesis.prediction` is required. A cause that predicts nothing cannot be checked.

## **Architecture:**

```text
 alert      dashboard      support tickets      manager message
    \           |                |                 /
     +----------+-------+--------+----------------+
                        v
                 on-call engineer  ----->  incident record and channel
                        |                    |        |         |
        +---------------+-----------+        v        v         v
        v               v           v     support   owners   status page
   change log     order events   metrics, logs,
 (deploy, flag,   (warehouse +   traces, queues
  config, vendor)  live store)
        |               |           |
        +-------+-------+-----------+
                v
      cohort comparison: bad orders against normal orders
                v
      two or three ranked causes
                v
      scoped action with an expiry  ----->  early signal recovers?
                v                              | no: undo, take next cause
      root cause proof                         | yes: keep watching
                v
      remedy job for affected orders ---> post-mortem ---> new alerts
```

**Roles:** On a SEV1, I ask for three roles. The commander decides, the operations lead changes the system, and the communications lead writes updates. One person may hold all three for the first ten minutes. The commander then stops debugging.

**The response, step by step:**

1. Acknowledge, measure the share, regions and services, and set the severity. When in doubt, I pick the higher one and lower it later.
2. Open the channel, name the roles, update the status page and page the owners of the suspected systems.
3. Read the change log, related alerts, latency, error rates and queue depth. Start at least an hour before the complaints rose, because complaints run behind the fault.
4. Narrow the list to two or three causes, and test the one that is quickest to check.
5. Mitigate with a rollback, a flag, a circuit breaker or extra capacity. Keep the scope as small as the evidence allows.
6. Watch the metric for a stated time. If it does not move, undo the action.
7. Prove the cause with logs, traces or a reproduction.
8. Remove temporary fixes, and repair the affected orders and payments.
9. Write the post-mortem with a timeline, contributing factors, actions and owners.

## **Deep dives:**

### 1. The manager version, worked from start to finish

**Minute 0 to 5:** I own the problem and measure it. Say that support shows 11 complaints per 1,000 orders against a normal value of 1, and that the rise began at 17:40. The harm is growing, so I declare SEV1.

**Minute 5 to 10:** I open the channel and post the first update. "Wrong delivery complaints are about eleven times normal since 17:40. We do not know the cause. We are comparing affected orders with normal ones. The next update is at 18:10." I give support one short reply that they can use with customers.

**Minute 10 to 20:** I draw the cause tree and look for the branch that explains the start time and the concentration.

| Branch | It predicts | Quickest check |
|---|---|---|
| Two orders are swapped at pickup | wrong bags come in pairs from one merchant at one time | match complaints by merchant and pickup minute |
| Batching or assignment change | batched orders are far worse than single orders | compare the complaint rate by batch size |
| Address or map fault | the drop location is far from the address | distance between the drop point and the address |
| Menu or point of sale mapping | wrong items cluster on one provider or menu version | group by provider and menu version |
| Late or repeated events | the app shows an old stop or order state | consumer lag and event age |
| Complaint tool change | tickets rise but other signals stay flat | compare with refunds and redeliveries |

The last branch matters. I always check that the alarm is real before I change production.

**Minute 20 to 30:** Suppose the interviewer says that batched orders are eight times worse and that a batching flag moved to 50% at 17:05. The 35 minute gap before the rise at 17:40 matches the median delivery time, so the timing fits. I turn the flag off for everyone, because separate deliveries are a safe older behavior. I tell the dispatch owner that delivery times may rise.

**Verification:** I use two signals. Within a few minutes, new assignments should contain no batches from the flagged code, which proves that the change took effect. The second signal is the rate of drop points that do not match the address, counted only for orders assigned after the change. Those orders need about 35 minutes to arrive, so I set a 45 minute limit for this check. Orders already on the road will still produce complaints.

**Proof:** I replay a few affected batches against the old and new code and look for swapped stops. A matching time alone is not proof.

### 2. Investigating thousands of orders

The unit of work changes from one order to one group.

1. **Define the bad group:** Use a rule that a query can apply, such as a wrong delivery ticket, a refund for that reason, or a drop point over 200 meters away. Complaints alone miss customers who stay silent.
2. **Build a normal group:** Take unaffected orders from the same hours and cities. This removes the effects of dinner time and city size.
3. **Compare each attribute:** For each value, compute its share of bad orders divided by its share of normal orders. This ratio is the lift.
4. **Read the pattern:** Suppose one app version has 80% of the bad orders and 10% of the normal ones. Its lift is 8, so I follow it.
5. **Split again:** Two attributes often move together. I check whether the version is still bad outside the leading city.
6. **Sample to explain:** I read a random set of 60 orders, spread across the main groups. The sample shows the mechanism, and the group query shows the extent.
7. **Turn the cause into a query:** The final rule finds every affected order, including those with no complaint. That list drives the repair.

If attributes show no lift, the fault is probably in a shared part. I then look at the shared database, the event pipeline and outside vendors.

### 3. The constrained version

The interviewer removes rollback, circuit breakers and spare capacity. I accept that at once and stop proposing infrastructure. People and process become the tools.

- **Reduce new harm:** Ask merchant operations to pause the worst stores or stop a promotion. Ask dispatch operations to assign the worst area by hand.
- **Rank the work:** Safety cases come first, then double charges, then orders still in progress, then finished orders.
- **Coordinate:** Give each responder one area, one owner and one report time. Keep one list so two people do not fix the same order.
- **Write a manual procedure:** State the check, the action, the stopping rule and the approver. Try it on five cases before the team uses it.
- **Handle support:** Provide one approved message, one tag and one path for urgent cases.
- **Plan the handover:** Set a shift length and write a handover note, because manual work lasts for hours.

The capacity check is still arithmetic. If 63 bad orders arrive each minute and one agent handles 20 per hour, then full coverage needs 3,780 / 20 = 189 agents. Manual repair alone cannot keep up, so reducing the inflow is the real mitigation.

### 4. Payment latency has doubled

**First check:** Compare p50 and p99. If only p99 rose, a few slow calls, locks or one shard are likely. If p50 rose too, a shared dependency or every request is slower.

**Why it spreads:** The number of requests in progress equals the arrival rate times the latency. At 105 requests per second and 0.4 seconds, 42 connections are busy. At 0.8 seconds, 84 are busy. A pool of 60 was healthy before and is now full, so requests queue and time out.

**Retries make it worse:** If three layers each try three times, one user action can become 3 x 3 x 3 = 27 calls to the processor.

**Causes to rank:** They are a recent deploy, a slow outside processor, a full connection pool, a slow query and retry traffic. A trace that splits the time by step separates them quickly.

**Mitigation:** Roll back if a deploy matches. If the processor is slow, move traffic to a second processor when one exists, cut retries to one layer and shed work that can wait. Do not add application servers when the database pool is the limit, because they add more connections.

**Money safety:** A timeout does not mean that the charge failed. Every retry carries the same idempotency key. A key held at one processor does not protect a second one, so an unclear charge must be looked up before it moves.

### 5. Dasher payouts stay in PENDING

**Size:** Suppose 2% of 100,000 daily payouts are stuck. That is 2,000 dashers, and at $60 each it is $120,000. Dashers depend on this money, so I treat it as SEV2 or higher.

**Where the payout stopped:** I count stuck payouts by age and by the last completed step.

| Pattern | Likely cause | Action |
|---|---|---|
| The provider never received them | the worker or queue stopped | restart the consumer and drain the queue |
| The provider paid, but our state is old | a lost or failed callback | reconcile from the provider, and do not pay again |
| One bank or provider dominates | an outside fault | hold, contact the provider, tell dashers |
| All began after one deploy | a bad state change | roll back, then repair the state |
| One message fails repeatedly | a bad record blocks a partition | move it aside and continue |

**The trap:** Replaying every `PENDING` payout looks helpful and may pay people twice. I first ask the provider about each payout key. I replay only the payouts that the provider has no record of, with the original key, and I start with a small batch.

**Queue arithmetic:** Suppose events arrive at 500 per second and the consumer stops for 40 minutes. The backlog is 500 x 2,400 = 1,200,000 events. If the consumer handles 800 per second, it gains 300 per second and needs 4,000 seconds, or about 67 minutes. I share that time with support. Extra consumers help only up to the number of partitions.

### 6. Orders complete, but items are missing

The word "completed" describes the state in our system and says nothing about the bag. I would test four branches:

- **The merchant never received the item:** Compare the items ordered with the items that the point of sale accepted. A failed or partial link to the point of sale would appear here.
- **The item was out of stock:** Look for a substitution or removal event that never reached the customer.
- **The bag was incomplete:** Look for a concentration in single merchants with no system change.
- **The dasher missed a second bag:** Compare orders with several bags or with drinks.

If one point of sale provider leads, I would pause new orders for its affected stores or send them by tablet or phone. I would then refund the missing items through the remedy job.

### 7. Wrong prices and declined cards

I follow the same order here. I measure the declines by merchant, item and city. I free dashers who are standing at the checkout with a small, capped limit increase for those stores only, or with a cancellation that does not count against them. Support gets one message and one tag. I hide the wrong items, and only then do I trace the price feed. I would not raise every card limit, because that creates a fraud risk. The full design is in d037.

### 8. The post-mortem

A useful post-mortem is short and blames no person. It holds these parts:

- **Impact:** It states the number of orders and people, the money and the duration.
- **Timeline:** It gives the times of start, detection, mitigation and recovery. The gaps between them show what to improve.
- **Causes:** It names the trigger and the conditions that let it spread. An example is a flag that moved to 50% with no guard metric.
- **What helped and what slowed us:** It covers luck as well as skill.
- **Actions:** Each one has an owner, a date and a check. At least one should prevent the fault, one should detect it sooner, and one should reduce its reach.

"Be more careful" is not an action. "Block a batching rollout when drop mismatch exceeds twice its normal value" is one.

## **Trade-offs:**

| Decision | Choice | Reason and cost |
|---|---|---|
| Mitigate or diagnose first | Mitigate first | Each minute harms 63 more orders. The cost is lost evidence, so I save logs and one example first when that takes under two minutes. |
| Rollback or forward fix | Rollback | It returns to a known state. A forward fix wins when a schema change makes the old code unsafe. |
| Wide pause or narrow pause | The narrowest group that holds most of the harm | A wide pause costs merchants and dashers income. I widen it if the harm continues. |
| One change or several | One at a time | Two changes hide which one worked. For a safety risk, I would apply several together. |
| Early or confirmed updates | Early, with the unknowns stated | Silence makes other teams start their own investigations. |
| Refund now or later | Refund clear cases now and review the rest | Fast refunds calm customers. A cost cap and a dry run limit mistakes. |
| High or low severity | Higher at first | Extra people for 20 minutes cost less than a late start. |

## **Failure modes and monitoring:**

**Ways the response itself can fail:**

- **The mitigation does nothing:** I set a time limit before acting. When it passes, I undo the change and take the next cause.
- **Recovery causes a second incident:** A drained backlog or an empty cache can overload a database. I restore traffic in steps, such as 10%, 50% and 100%.
- **The dashboard misleads:** Missing data can look like zero errors. I check that the metric is still arriving.
- **Everyone follows the first idea:** I ask one person to look for evidence against the leading cause.
- **A temporary fix becomes permanent:** Every action has an expiry and an owner.
- **The repair job harms people:** I use an idempotency key, a dry run, a cost cap and a small first batch.

**Monitoring that would catch these sooner:**

| Signal | Alert idea | What it catches |
|---|---|---|
| Drop point against address | rate over twice the same hour last week | wrong deliveries, before complaints |
| Items ordered against items accepted | mismatch by point of sale provider | missing items |
| Age of the oldest `PENDING` payout | older than the promised time | stuck payouts, even at low volume |
| Payment p99, pool use, retry ratio | pool above 80% for 5 minutes | spreading latency |
| Consumer lag in seconds | lag above the freshness target | late events |
| Card declines by merchant | several declines at one store in 10 minutes | wrong prices |
| Complaints per 1,000 orders by type | change from normal, by city and type | anything the others miss |

**Alert speed:** Suppose the target is 99.9% correct orders over 30 days. An error rate of 1% uses the allowance ten times faster than planned, so it lasts only three days. A common fast page fires at 14.4 times over one hour, and it would miss this case. A second rule at 6 times over six hours would catch it, but only after hours. This is why I also alert on the change by group.

**Guard on rollouts:** A flag should stop by itself when a guard metric worsens in the exposed group. In the worked case, that would have ended the harm at a small exposure.

## **Follow-ups:**

1. **Thousands of orders are affected, and you cannot read them one by one. What now?** I compare the bad group with a normal group from the same hours and places. The lift of each attribute points to the cause. I read a sample of 60 to understand the mechanism, and I turn the cause into a query that finds everyone affected.
2. **Which monitoring would catch this earlier?** I would alert on correctness at delivery time, such as the distance between the drop point and the address. Complaints arrive too late to be the first signal. I would also attach guard metrics to every rollout.
3. **What if no deploy happened?** I widen the meaning of change to flags, configuration, menu imports, certificates, vendor changes, traffic mix and data growth. I also check for a resource that slowly filled up.
4. **What if the rollback does not help?** The deploy may be innocent, or it may have left bad data behind. I check whether new orders are clean. If they are, I repair the old data. If they are not, I move to the next cause.
5. **When do you wake up another team?** I page them when they own the likely cause or the only mitigation. I send the evidence and one clear request.
6. **When is the incident over?** The early signal must stay normal through one busy period, the backlog must be empty, and affected people must be repaired or listed. I then lower the severity and schedule the post-mortem.
7. **What do you tell an executive who joins the channel?** I give the impact, the current action, the next update time and any decision that I need. The communications lead handles further questions.

**Questions to ask the interviewer:**

- "Which signal would have caught this incident sooner for your team?"
- "Who can pause a market or approve mass refunds during an incident?"
- "How do you check that post-mortem actions are finished?"

## **What a strong answer shows at each level:**

These are coaching judgments. The source does not give a rubric by level.

- **Entry level:** The candidate asks about scope, checks recent changes and logs, and calls for help early. The candidate mitigates before searching for the root cause.
- **Mid level:** The candidate measures the impact, keeps two or three causes with a prediction for each, and names a metric and a time limit for every action. Retries and replays are safe from double payment.
- **Senior level:** The candidate runs the whole incident, works with groups of orders, and adapts at once when a tool is refused. The answer covers data repair, support and prevention.
- **Staff level:** The candidate sees the class of failure behind the incident. Proposals include rollout guards, correctness signals and clear authority for pauses. Business costs appear in each trade-off.
- **Manager:** The candidate assigns roles, protects the responders from interruptions, plans shifts and handles executives. The post-mortem stays free of blame, and its actions get finished.

**Common ways to lose points:**

- The candidate debugs for ten minutes while orders are still being harmed. The source names this as the common mistake.
- The candidate lists tools and terms without saying what result each check would give.
- The candidate keeps proposing rollbacks after hearing that none exists.
- The candidate never mentions the customers, dashers or support agents.
