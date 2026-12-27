# d037 answer: Wrong merchant prices block couriers at checkout

The short version has three parts. First, stop new orders for the faulty item and tell stuck Dashers to remove or replace it. Next, let the app approve small overruns by itself inside strict caps. Last, build a per-order spending limit that changes through idempotent, recorded adjustments. The design never raises every card limit at once.

All traffic and policy numbers below are assumptions for practice. They are not DoorDash figures.

## **Clarify:**

I would ask these questions and then state a default, because the report says that interviewers often returned the decision.

| Question | Default |
|---|---|
| Is the register wrong, or is our catalog out of date? | The register is wrong. The design checks both. |
| Which payment failed? | The company card failed. The customer's hold is a separate payment. |
| Is the limit set per order, and can we change it live? | Yes to both. |
| Could the company's funding account be empty? | Check it in the first minutes. That fault would hit all stores together. |
| May the customer be charged more? | Only after the customer agrees. |

**Goals, in order:** free the Dashers who are waiting, stop new orders from failing, protect support, and then prove the root cause.

**Service targets:** a swipe decision takes under 200 ms at p99. An automatic adjustment takes under 3 seconds from tap to "try the card again". An operations rule takes effect everywhere within 30 seconds.

## **Scale:**

**Normal load:**

- There are 200,000 shop-and-pay orders a day. The peak hour holds 10%, which is 20,000 orders an hour or about 5.6 a second.
- About 1% of orders normally hit a limit decline. That is 200 an hour at peak.
- If 60% of those Dashers contact support, support gets 120 contacts an hour. At 8 minutes each, that is 960 minutes, or 16 agents.

**Incident load:** one chain with 500 stores loads a wrong price.

- Each store has 4 orders an hour, so the chain has 2,000 orders an hour.
- The item is in 30% of carts, so 600 orders an hour are blocked. That is 10 a minute.
- At 60%, support gets 360 more contacts an hour. That needs 360 x 8 / 60 = 48 more agents, so the total is 64, or 4 times normal.
- If the app path cuts the contact share to 20%, the extra load is 120 contacts an hour, or 16 agents.
- Three swipes per blocked order make 1,800 declines an hour, or 0.5 a second.

**Storage:** six ledger events per order at 500 bytes give 200,000 x 6 x 500 = 600 MB a day, or about 219 GB a year.

**Conclusion:** Computer traffic is small. Human capacity and correct money handling are the hard parts. One replicated relational database can hold the money records. I would load test the decision path at 60 requests a second, which is about 10 times the peak order rate.

## **API:**

```
POST /v1/orders/{order_id}/adjustments
  Idempotency-Key: <uuid made by the app once per attempt>
  { register_total_cents, reason, receipt_image_id?, suspect_item_id? }
  -> 200 { adjustment_id, seq, decision, new_limit_cents?, expires_at?, options[] }
  decision: APPROVED | NEEDS_CUSTOMER | NEEDS_REVIEW | DENIED

GET  /v1/orders/{order_id}/checkout-status
POST /v1/orders/{order_id}/items/{item_id}/resolve   { action: REMOVE | SUBSTITUTE, substitute_id? }
POST /v1/orders/{order_id}/cancel                    { reason: PRICE_MISMATCH }
POST /v1/adjustments/{id}/customer-decision          { approve }

POST /v1/card-authorizations        called by the card provider for each swipe
  { provider_auth_id, card_id, merchant_id, amount_cents } -> APPROVE | DECLINE(reason)

POST /v1/ops/rules                  { scope, action, max_extra_cents?, expires_at, reason, dry_run }
DELETE /v1/ops/rules/{id}
```

The server takes the Dasher from the login token and checks that the order is assigned to that Dasher. The body never decides who is asking.

## **Data model:**

| Table | Main fields | Purpose |
|---|---|---|
| `order_spend` | `order_id` PK, `state`, `expected_cents`, `base_limit_cents`, `limit_cents`, `limit_expires_at`, `approved_cents`, `auto_extra_cents`, `auto_count`, `last_seq`, `version` | One row that every money decision locks |
| `adjustment` | `id`, `order_id`, `seq`, `client_key`, `requested_cents`, `decision`, `actor`, `reason`, `evidence_id` | Unique on `(order_id, client_key)` and on `(order_id, seq)` |
| `card_auth` | `provider_auth_id` PK, `order_id`, `amount_cents`, `result`, `decline_reason` | Removes repeated provider messages |
| `ledger_event` | `event_id`, `order_id`, `type`, `amount_cents`, `actor`, `risk_decision`, `provider_ref`, `created_at` | Append only. A correction is a new event |
| `outbox` | `event_id`, `payload`, `published_at` | Written in the same transaction as the state change |
| `ops_rule` | `scope`, `action`, `max_extra_cents`, `expires_at`, `created_by`, `approved_by`, `version` | Narrow, temporary incident controls |
| `price_observation` | `store_id`, `item_id`, `catalog_cents`, `register_cents`, `source`, `observed_at` | Shows price gaps from receipts and scans |

**Order states:**

```
CREATED -> AUTHORIZED(limit) -> SHOPPING -> CHECKOUT_PENDING -> CAPTURED -> RECONCILED
                                   ^               |  ^
                         item      |     declined  |  | approved
                         changed   |               v  |
                                   +------- ADJUSTMENT_PENDING
                                              |            |
                                              v            v
                             CUSTOMER_APPROVAL_PENDING   MANUAL_REVIEW

Any state before CAPTURED -> CANCELED -> AUTHORIZATION_REVERSED (only if a hold exists)
```

- `CUSTOMER_APPROVAL_PENDING` and `MANUAL_REVIEW` return to `CHECKOUT_PENDING` after a yes. After a no, the Dasher can change the item or cancel.
- The customer has 3 minutes to answer, and a reviewer has 5 minutes. After that, the app offers removal, substitution or cancellation. No order waits without an end.
- Each change checks the current state and `version`, so an old message cannot move an order backward.

## **Architecture:**

```
 Dasher app        Customer app        Support and ops console
     |                  |                        |
     +---------+--------+                        |
               v                                 v
        Order service <------------------ Incident ops service
               |                          (rules, bulk actions)
               v                                 |
      Spend control service <---- rules ---------+
        |      ^      |   \
        |      |      |    +--> Risk service
        |      |      +-------> Payment service (customer hold)
        |      |
        |    swipe decision
        |      |
        |   Card provider <--- register swipe
        v
  Money database (state, ledger, outbox)
        |
        v
   Event bus --> Receipt and reconciliation --> price observations
        |                                             |
        +--> Metrics and alerts <---------------------+
                                                      |
   Catalog and pricing service <--- suspect prices ---+
```

- **Catalog and pricing:** It serves expected prices with a version and an age.
- **Order service:** It owns the cart, substitutions and what the customer agreed to.
- **Spend control:** It owns `order_spend`. It is the only service that may change a card limit.
- **Payment service:** It holds and captures the customer's money.
- **Risk service:** It scores unusual gaps and unusual Dasher or store patterns.
- **Receipt and reconciliation:** It compares the receipt, the card record and the ledger.
- **Incident ops:** It holds temporary rules for one item, one store or one chain.

## **Deep dives:**

### 1. The first hour

| Time | Action |
|---|---|
| 0 to 5 min | Declare the incident, set the severity and name a lead. Count blocked orders by chain, store, item, city and hour. Check the funding account, the card provider status and recent deploys. |
| 5 to 15 min | Pause the faulty item for new orders in the affected scope. Turn on the app banner with clear steps. Add a recorded message and a callback option to the support line. |
| 15 to 30 min | Send stuck Dashers a direct choice to remove, replace or cancel. Handle Dashers at a register before all other cases. Ask the merchant to fix the price. |
| 30 to 60 min | Confirm that declines are falling. Fix orders that have not reached the register yet. Post updates on a fixed schedule. |

I start containment before I know the root cause. Pausing one item is cheap and easy to undo.

### 2. Finding the scope

I count distinct orders, because one Dasher may swipe three times.

| Pattern | Likely cause | Action |
|---|---|---|
| One order, with normal peers in the same store | A cart error, a wrong item or possible fraud | Use the normal app path |
| One store, many items | The store's register or local prices | Apply a rule to that store |
| One item across one chain | A bad price file from the merchant | Pause the item across the chain and call the merchant |
| Many chains after one catalog version | Our price ingestion | Roll back that version |
| All stores, with no price gap | The card provider, the funding account or our deploy | Treat it as a payment incident |

**Finding the item:** A decline usually carries only a total. I compare how often each item appears in declined carts and in paid carts of the same chain. If an item is in 95% of declined carts and 5% of paid carts, its lift is 19, so it is the first suspect. A receipt photo or a price scan then confirms it.

**Which side is wrong:** I compare the register price with recent receipts, nearby stores of the chain and the last few catalog versions. If receipts agree with the register, our catalog is out of date. If the register jumped alone, the store made the error.

### 3. The path for the Dasher

The app opens this path as soon as a limit decline arrives, so the Dasher does not need to call.

1. The Dasher enters the register total. The app asks for a receipt or price photo when the gap is large.
2. If a known faulty item is in the cart, the app names it. It offers a price check by the store, a removal or a substitute.
3. If the extra amount is inside the caps, the limit rises to the exact submitted total for 10 minutes at that merchant only.
4. If the amount is above the caps, the customer may accept it, refuse it or choose a substitute.
5. Unclear or very large cases go to a reviewer. A total above twice the expected total always goes there.
6. The Dasher may cancel without a penalty at any step.

**Worked case:** The limit is $71.30 and the register shows $106.91. The gap above the limit is $35.61, so the $20 cap blocks automatic approval. Without the wrong item, the cart costs $57.01, and the card works at once. Paying the wrong price would be the worst option here, because it spends money to accept an error.

### 4. Idempotency and races

**Two keys:** The app creates one `client_key` for each attempt and reuses it on every retry. The server then assigns `seq`. A server sequence alone is not enough, because a repeated request could receive a new number. The key for the card provider is `(order_id, seq)`.

**One transaction:**

```
BEGIN
  lock order_spend row
  if (order_id, client_key) exists: return the stored decision
     (reject the call if the same key has a different body)
  check state, caps, active rules and risk result
  raise last_seq by 1, and insert the adjustment with that seq and its decision
  if APPROVED: set limit_cents to an absolute value, and raise auto_extra_cents and auto_count
  raise version
  append ledger event and outbox event
COMMIT
```

- `last_seq` numbers every request, including a refused one. `auto_count` counts only automatic approvals, and the cap of 2 uses it.
- The risk call happens before the lock, so a slow service cannot hold the row. The caps are checked again inside the lock.
- The new limit is an absolute amount such as $78.00. An "add $6.70" message would be unsafe to repeat.
- Each limit message to the provider carries `version`. We send them in order per card, and we ignore an older one.
- When a provider call times out, the result is unknown. We read the card's current limit before we send again.
- A repeated swipe message has the same `provider_auth_id`, so it gets the stored answer.
- A second swipe with a new id is a different case. The decision compares the new amount plus `approved_cents` with the limit, so two swipes cannot spend the same limit twice. A reversed hold lowers `approved_cents`.

**Cancel against swipe:** Both actions lock the same row. If the cancel wins, the swipe is declined. If the swipe wins, the goods are paid for, so the cancel becomes a return or a refund case. If the provider approved a swipe from its fallback limit after a cancel, we reverse the hold.

**Reversal:** A declined swipe normally leaves no hold, so there is nothing to reverse. We reverse an approved but unused hold. The customer's hold is released or reduced separately.

### 5. Limits and fraud

- **Buffer:** The expected total gets 15%, up to $15. For $62.00 that is $9.30. Later, the buffer can depend on category, store accuracy, past price gaps and risk level.
- **Automatic cap:** The extra is at most $20 over 2 adjustments, and the total stays under 130% of expected. For $62.00 the ceiling is $80.60, so $78.00 passes.
- **Worst case:** A dishonest Dasher can gain at most $9.30 + $20.00 = $29.30 above the expected $62.00. The 130% rule cuts that to $18.60. This bound covers automatic approvals only, and it depends on the check that adds up all swipes. Reconciliation then finds the overspend.
- **Card lock:** The card works only at the assigned merchant, for one active order, and for a short time.
- **Patterns:** I flag Dashers with many adjustments, repeated receipt photos, and pairs of one Dasher and one store. In a confirmed incident area, extra declines alone do not count against a Dasher.
- **Staff:** Agents have their own caps. A large approval needs a second person, and every action goes into the ledger.

### 6. Preventing a repeat

- **Check prices on entry:** Hold a price change for review if it moves more than 3 times up or down, or if it differs sharply from other stores in the chain. Look for shifted decimal points.
- **Warn early:** Let the Dasher scan prices while shopping. The app can then flag a gap in the aisle, before the register.
- **Learn from receipts:** Feed real prices back to the catalog and shorten the refresh time for stores that drift often.
- **Tune the buffer:** Use each store's history of price gaps. Test a change on a small share of orders first.
- **Agree on duty:** Give merchants a correction channel and a contract term for the cost of wrong prices.

## **Trade-offs:**

| Decision | Chosen | Other option | Reason |
|---|---|---|---|
| Containment | Rules for one item or store | Raise all limits | Raising 20,000 peak orders an hour by $100 exposes $2,000,000 an hour. Raising only 600 blocked orders by $45 exposes $27,000. |
| Default for a wrong price | Remove or replace the item | Pay and recover later | The rest of the order still arrives, and we do not fund the error. |
| Buffer size | Small, with fast adjustments | Large from the start | A large buffer hides price faults and invites misuse. |
| Swipe decision | Live answer, with a pushed fallback limit | Pushed limit only | A live answer sees the newest state. The fallback covers an outage. |
| Consistency | One locked row per order | Eventual consistency | Each order has little contention, and money must be exact. |
| Reconciliation | Asynchronous | Before the Dasher leaves | The Dasher should not wait for our bookkeeping. |

The main balance is between completed orders and overspending or fraud. Narrow scope and short expiry let me lean toward completed orders safely.

## **Failure modes and monitoring:**

**Degraded modes:**

| Failure | Behavior |
|---|---|
| Risk service is down | Approve automatically only up to $10 extra. Send the rest to the customer or to a removal. |
| Spend control is down | The provider uses the last limit that we pushed. No limit rises. |
| Card provider is slow | Keep the state as pending, check the current limit, then retry with backoff. Offer cancellation. |
| Rule store is down | Use the cached rules until they expire. |
| Receipt reading is slow | Accept a typed total inside the caps, and check the photo later. |
| Event bus is down | The outbox keeps events, and checkout continues. |
| Too much traffic | Drop analytics first, then delay receipt reading and reconciliation. Keep swipe decisions, adjustments and cancellations. |

Clients retry with random delay, and the server limits retries per order. Support queues place Dashers at a register first and offer callbacks to others.

**Metrics:** Each one can be split by chain, store, item, city and catalog version.

- Limit declines per 100 checkouts, counted by distinct order
- Time from the first decline to a paid, changed or canceled order
- Share of blocked orders settled without an agent
- Adjustment rate, extra dollars approved and share denied
- Spread of the gap between register and catalog prices
- Support contacts per 100 orders and waiting time
- Affected orders and their order value
- Failed retries, outbox delay and reconciliation mismatches

**Alerts:**

- **Store alert:** Three distinct declined orders in 15 minutes. A normal store has 2 orders an hour here, so it expects 2 x 1% / 4 = 0.005 declines in a window. The Poisson chance of three or more is about 2 in 100 million. With 10,000 stores and 96 windows a day, that is about 0.02 false alerts a day, if declines are independent.
- **Chain and item alert:** Ten distinct declined orders in 5 minutes for one chain. This chain normally has 2,000 x 1% / 12 = 1.7 declines in that window, and the Poisson chance of ten or more is about 1 in 100,000. The incident brings about 50, so the alert fires within a few minutes. The item comparison from deep dive 2 then runs by itself.
- **Why both views exist:** An affected store has only 4 x 30% = 1.2 blocked orders an hour, so three declines take about 2.5 hours. The whole chain has 10 a minute. The store alert alone would therefore be far too slow for this fault.
- **Money alert:** Page the owner if extra dollars per hour pass a budget, or if any order passes its cap.
- **Control alert:** Warn the owner before a temporary rule expires, and report every rule still open after the incident.

**Tools:** The console shows the order timeline, the reason for the decline, the active incident and the allowed actions. A bulk action starts with a dry run that shows the number of orders and dollars affected. A wide rule needs two people. Every rule has an expiry and an undo button.

**After the incident:** Measure the time to detect, contain and recover. Count affected Dashers, customers and orders, extra spend, recovered spend and support hours. Confirm that all unused holds are gone and that affected Dashers were paid.

## **Follow-ups:**

1. **Would you raise every limit?** No. It exposes far more money than the fault needs, and it does not correct the price. I would pause the item and allow narrow, expiring increases.
2. **What if our catalog is out of date?** The register price is then real. I would roll back or correct the catalog, allow a store rule with a higher cap, and ask customers about large changes. New orders would show the right price.
3. **What about a double tap after a timeout?** The second call has the same `client_key`, so it returns the stored decision. The limit rises once.
4. **What if the customer cancels during the swipe?** The row lock picks one winner. A later approval on a canceled order is reversed, and a completed purchase becomes a return or refund case.
5. **How could a Dasher abuse this?** The Dasher could report a false total or add personal goods. The order cap, the 130% rule, the merchant lock and the receipt match limit the loss.
6. **What works during an outage?** Purchases under the last pushed limit still work, and so do removal and cancellation. Large increases stop, because the system must not guess about money.
7. **How do you find the bad item?** I compare item frequency in declined and paid carts, and then confirm with a receipt or scan.
8. **Who pays the difference?** The customer pays only what the customer accepted. The company covers small gaps, keeps the evidence and may claim the cost from the merchant. Finance and legal should own the final rule.
9. **When is it over?** Declines stay at the normal rate for an hour, the price is confirmed in several stores, stuck orders are settled and temporary rules are removed. The post-mortem holds the timeline, the impact, the contributing causes, and actions with owners and dates. It covers why the price passed our checks and why detection took as long as it did.

**When the interviewer says "you decide":** Give the choice, one reason, the risk and the signal that would change your mind. For example: "I will pause this item across the chain now. We lose some sales of one product. I will undo it if receipts show that the price is real."

## **What a strong answer shows at each level:**

The report states no level, so this scale is the bank's own guide.

- **Mid level:** The candidate frees Dashers before looking for the root cause. The answer has a clear state machine, a retry key and basic alerts.
- **Senior:** The candidate separates the customer's hold from the company card. The answer covers races, unknown results, fraud caps, narrow rules and degraded modes, with numbers for support load.
- **Staff:** The candidate also sees that paying the wrong price can be a mistake. The answer covers merchant duty, price checks on entry, safe bulk tools, ownership across teams and a staged plan. It also defines how to prove that the fix worked.

**Common ways to lose points:** starting with the root cause, raising all limits, treating a timeout as a failure, counting swipes as orders, and leaving support out of the design.

**Order for a 60-minute round:** Spend 5 minutes on questions, 10 on the first hour, 10 on scope, 20 on the Dasher path and money rules, 10 on prevention and monitoring, and 5 on the summary.
