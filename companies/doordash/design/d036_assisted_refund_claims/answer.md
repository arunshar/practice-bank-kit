# d036: AI-assisted refund claims (answer)

**Main idea:** The model reads messy text and photos, and it returns structured findings. Fixed code decides whether to pay and how much. One refund executor moves the money, and it first reserves the amount in a balance row for the order. A model mistake can therefore cause a wrong recommendation, but it cannot break a money rule.

**Suggested pacing:** The report gives no length, so this plan assumes 75 minutes. Spend 7 minutes on questions, 5 on scale and 13 on the API and data model. Spend 10 on the architecture and 25 on payments, the model boundary and evaluation. Use the last 15 for failures, monitoring and trade-offs.

**Clarify:**

- **Format:** "Is this a design discussion, or should I build a running version?" The report is unclear on this point, so ask it first.
- **Who can file:** Is it only the customer, or can support agents file too? I assume both, and both use the same refund path.
- **Who rejects:** May the system reject without a person? I allow it only when a fixed rule fails, such as a closed refund window.
- **What counts as refundable:** Do tax, fees and tips count, and how are discounts split over items? I assume that the order system gives a refundable amount per line and per order.
- **Speed:** Must the customer get an answer while the app is open? I aim for under 60 seconds at p95 for automatic decisions.
- **Which error is worse:** A wrong approval costs money, while a wrong denial costs trust. I need a limit for each one from the business.

**Out of scope:** I leave out chat with the customer, charging the store or the Dasher, and accounting reports.

**Scale:**

All inputs below are assumptions, except for the sample volume from the source.

- **Claims:** 1,000,000 / 86,400 seconds is about 11.6 per second. I round it to 12, and the peak is 120.
- **Database writes:** Each claim causes about 15 row writes. That is about 174 per second on average and 1,740 at peak. A few shards handle this load easily.
- **Database size:** Rows, evidence snapshots and audit events take about 14 KB per claim. That is 14 GB a day and about 5.1 TB a year.
- **Photos:** Half of the claims carry two photos of 500 KB. That is 1,000,000 x 0.5 x 2 x 0.5 MB = 500 GB a day. A retention of 180 days needs about 90 TB of object storage.
- **Model calls:** A call takes about 3 seconds. The average load needs 12 x 3 = 36 calls in flight, and the peak needs 120 x 3 = 360. I provision 400, which finishes about 133 claims per second.
- **What a smaller model quota does:** With 200 calls in flight, the system finishes only 67 per second. A 10-minute peak then builds a backlog of (120 - 66.7) x 600 = 32,000 claims. That backlog takes almost 10 more minutes to clear, so the 60-second target fails.
- **Refund payments:** About 750,000 claims a day end in payment. That is 8.7 per second on average and 87 at peak.
- **Reviewers:** If 10% of claims need a person for 4 minutes each, the work is 100,000 x 4 / 60 = 6,667 hours a day. At 6.5 productive hours per person, that needs about 1,026 reviewers.

The reviewer number matters most. Each percentage point of review rate costs about 103 people, while the request rate is modest. The design should therefore spend its effort on safe automation and correct payments.

**API:**

```
POST /refund-claims
  Idempotency-Key: <uuid>
  { order_id, description, items?: [{line_id, quantity}], evidence_ids?: [...] }
  -> 202 { claim_id, status: "RECEIVED" }

POST /refund-evidence  { order_id, kind } -> { evidence_id, upload_url }
GET  /refund-claims/{id}                  -> { status, approved_amount, currency, explanation }
POST /refund-claims/{id}/appeals          -> 202 { appeal_id }

Internal, for reviewers:
POST /review-tasks/{id}/decision
  { action, lines: [{line_id, quantity, amount_minor}], reason_code, expected_version }

From the payment provider:
POST /payment-callbacks                   (signed)
```

- The API checks that the caller owns the order before it accepts a claim or reads any evidence. It also checks that each evidence id was uploaded by this caller for this order.
- The key is unique per user and order, and the server stores a hash of the request with it. The same key and body return the same claim. The same key and order with a different body return 409.
- The request does not contain a trusted amount. The server always computes the amount.
- An appeal creates a linked review task. It never starts a payment by itself.
- The service returns 202 only after the claim and its first task are saved.

**Data model:**

I use a relational database that is sharded by `order_id`. The claim, the balance and the outbox for one order then share a shard, so one transaction can cover them. The claim, evidence, review task and operation ids embed the shard number, so a lookup by id does not search every shard. The provider's callback returns our `operation_id`, so the event id and the balance change also land on one shard.

```sql
refund_claim(claim_id PK, order_id, user_id, status, version,
             idempotency_key, request_hash, policy_version, created_at,
             UNIQUE(order_id, user_id, idempotency_key))

evidence(evidence_id PK, order_id, user_id, claim_id NULL, kind, object_key,
         sha256, delete_after)      -- claim_id is empty until the claim is filed

assessment(assessment_id PK, claim_id, attempt, model_version, prompt_version,
           output_json, valid, UNIQUE(claim_id, attempt))

decision(decision_id PK, claim_id, appeal_id NULL, outcome, amount_minor, currency,
         decided_by, reason_codes, rule_results_json, policy_version, created_at)

order_balance(order_id PK, currency, refundable_minor,
              reserved_minor, completed_minor, version,
              CHECK (reserved_minor >= 0 AND completed_minor >= 0),
              CHECK (reserved_minor + completed_minor <= refundable_minor))

line_balance(order_id, line_id, refundable_minor, reserved_minor, completed_minor,
             PRIMARY KEY(order_id, line_id), same two checks)

refund_operation(operation_id PK, decision_id UNIQUE, order_id, amount_minor, currency,
                 status, provider_ref, attempts, next_check_at)
refund_operation_line(operation_id, line_id, amount_minor)

review_task(task_id PK, claim_id, reason, priority, assignee, status, version)
appeal(appeal_id PK, claim_id UNIQUE, text, status)
callback_event(provider, event_id, PRIMARY KEY(provider, event_id))
audit_event(event_id PK, claim_id, actor, action, detail_json, created_at)
outbox(event_id PK, topic, payload, sent_at)
```

- Money is an integer in the smallest unit, together with its currency.
- The key is unique within one order, because a shard can enforce only its own rows. A key reused for a different order is a different request.
- `decision_id UNIQUE` on the operation means that one decision can create at most one payment.
- Audit rows are only added. The service account has no right to update or delete them.
- A delivery problem has no order line, so policy maps it to a fee line, such as the delivery fee.

**Architecture:**

```
 Customer app
     | 1. submit claim                photos go straight to object storage
     v
 +-----------+   claim + outbox   +------------------+
 | Claim API |------------------->| Claims database  |<-----------------+
 +-----------+                    | (shard by order) |                  |
                                  +--------+---------+                  |
                                           | outbox relay               |
                                           v                            |
                                  +------------------+   state changes  |
                                  | Workflow         |------------------+
                                  | orchestrator     |
                                  +--+----+----+--+--+
              2. facts               |    |    |  |     5. approved
        +----------------------------+    |    |  +----------------------+
        v                    3. findings  |    | 4. checks               v
 +--------------+        +----------------v+  +v---------------+  +--------------+
 | Evidence     |        | Recommendation  |  | Policy engine  |  | Refund       |
 | service      |        | service (model, |  | + risk service |  | executor     |
 | order, pay,  |        | no tools, no    |  | (fixed code)   |  | (only holder |
 | delivery,    |        | payment access) |  +-------+--------+  | of payment   |
 | past refunds |        +-----------------+          |           | credentials) |
 +--------------+                               unsure or risky   +------+-------+
                                                      v                  |  ^
                                              +---------------+          v  | callback
                                              | Review console|   +--------------+
                                              +---------------+   | Payment      |
                                                                  | provider     |
                                                                  +--------------+
```

A reviewer's approval goes back through the policy engine and the same refund executor.

**States of a claim:**

| From | To | Condition |
|---|---|---|
| RECEIVED | EVIDENCE_PENDING | The claim is saved |
| EVIDENCE_PENDING | ASSESSING | The facts are loaded |
| EVIDENCE_PENDING | HUMAN_REVIEW | A required source is still missing after 30 seconds |
| ASSESSING | APPROVED | All rules pass and the risk is low |
| ASSESSING | REJECTED | A fixed rule fails |
| ASSESSING | HUMAN_REVIEW | Every other case |
| HUMAN_REVIEW | APPROVED or REJECTED | A reviewer decides |
| APPROVED | PAYMENT_PENDING | The amount is reserved |
| APPROVED | HUMAN_REVIEW | The reservation does not fit the balance |
| PAYMENT_PENDING | REFUNDED | The provider confirms the refund |
| PAYMENT_PENDING | PAYMENT_UNKNOWN | The outcome is not known |
| PAYMENT_UNKNOWN | REFUNDED or PAYMENT_FAILED | Reconciliation finds the outcome |
| PAYMENT_PENDING | PAYMENT_FAILED | The provider reports a final failure |
| PAYMENT_FAILED | HUMAN_REVIEW | A person chooses another refund method |
| REJECTED | HUMAN_REVIEW | The customer appeals |

A retry stays in the same state and raises an attempt counter. Each change uses `UPDATE ... WHERE claim_id = ? AND version = ?`, so a stale or repeated worker changes nothing.

**Deep dives:**

**1. The line between the model and fixed code:** This split is the center of the design.

| The model may | Fixed code must |
|---|---|
| Name the type of problem | Check who owns the order |
| Match the text to order lines | Check the refund window and the policy version |
| Point to the evidence that supports or contradicts the claim | Compute the amount from order data |
| Say that the evidence is not enough | Apply the balance, risk and approval limits |
| Draft an explanation for the customer | Choose between paying, rejecting and reviewing |

The model returns only these fields.

```json
{
  "issue_type": "MISSING_ITEM",
  "affected_lines": [{"line_id": "L2", "quantity": 1}],
  "supporting_evidence_ids": ["ev_81"],
  "contradictions": [],
  "evidence_sufficient": true,
  "explanation": "The burrito was missing from the order."
}
```

The format has no amount field and no approve field. A validator checks the schema, and it checks that each line and evidence id belongs to this claim. One failed check allows one retry, and a second failure sends the claim to a person.

**2. Untrusted text and photos:** A description or a photo may contain instructions. The model has no tools and no credentials, so an attack can only change the findings. The rules then compare those findings with trusted facts, such as the store's stock report and the Dasher's delivery record. Prompt wording and an injection detector help, but the lack of authority is the real protection.

**3. The automatic approval rule:** All of these conditions must hold.

- Policy lists this issue type as eligible for automatic payment.
- The claim is inside the window, and the lines are still refundable.
- The amount is below the automatic limit.
- At least one trusted fact supports the claim, or policy allows small claims without such a fact.
- The risk score is below its threshold.
- The findings are valid and contain no contradiction.

The confidence that the model reports about itself is not on this list, because it is not a measured probability.

**4. Reserving the money:** The approval transaction runs on one shard.

```sql
BEGIN;
UPDATE order_balance
   SET reserved_minor = reserved_minor + :amt, version = version + 1
 WHERE order_id = :o AND currency = :c
   AND completed_minor + reserved_minor + :amt <= refundable_minor;
-- Repeat the same conditional update on line_balance for each line, in line_id order.
-- If any update changes zero rows, roll back and send the claim to review.
INSERT INTO refund_operation(operation_id, decision_id, ..., status) VALUES (..., 'READY');
UPDATE refund_claim SET status = 'PAYMENT_PENDING', version = version + 1
 WHERE claim_id = :id AND version = :v;   -- roll back if zero rows change
INSERT INTO outbox(...);
COMMIT;
```

The rule is `completed + reserved <= refundable`. Take an order with $42.50 refundable and two $25.00 refunds at the same time. The first update raises the reserved amount to $25.00. The second update sees $50.00 against $42.50, changes zero rows, and pays nothing.

The line balance covers a case that the order balance misses. Two claims may both name the same $9.00 burrito on a $42.50 order. The order still has room for $18.00, but the line does not, so the second refund fails.

**5. Calling the payment provider:** The executor reads the operation, commits its status as `SUBMITTED`, and then calls the provider. No database transaction stays open during the call. If the executor crashes in between, the reconciler treats an old `SUBMITTED` row as unknown. The provider key is the `operation_id`, and it never changes.

| Result | Action |
|---|---|
| Success | Move the amount from reserved to completed in one transaction |
| Final failure | Release the reservation and mark the operation FAILED |
| Timeout or unclear error | Keep the reservation, mark it UNKNOWN, and look it up later |

A provider may forget an idempotency key after some time. The reconciler therefore looks up the operation by our id before it sends anything again. After the key's lifetime ends, a missing record goes to a person and is not resent. The claim stays in `PAYMENT_UNKNOWN` and keeps its reservation until that person confirms the outcome.

The callback handler verifies the signature first. One transaction then inserts the event id and applies the change. A repeated event hits the primary key and stops. The handler also works when the callback arrives before the direct reply, because both use the same guarded status change.

This gives one financial effect for each decision. It does not claim exactly-once delivery over the network.

**6. The workflow engine:** The orchestrator can be a durable workflow product or a state table with an outbox and workers. I would start with the state table, because it has few steps and the claim row must exist anyway. A workflow engine is worth its cost when timers, long waits and many workflow versions grow. If I propose Temporal, I should explain event history, deterministic replay, activities that may run more than once, and task timeouts. One report says that naming it led to questions about how it works.

**7. Human review:** The console shows the trusted facts, the photos, the policy text, the refund history and the model's findings. Reviewers see the facts before the model's suggestion, which reduces blind agreement. A refund above $100 needs a second person. Roles limit who can approve, and reviewers cannot handle their own orders. The version check stops two reviewers from deciding the same task.

**8. ML framing and labels:** There are two models with different jobs.

- **The findings model:** It is a vision language model that extracts the issue type, the lines and the evidence.
- **The risk model:** It predicts the chance that paying the claim would be wrong. A gradient boosted tree fits this job, because the inputs are structured columns.

Labels come from reviewer decisions, appeals that succeed and confirmed fraud cases. Two reviewers label a shared sample, so we can measure how often people agree. An automatic approval has no reviewer label, which creates a selection bias. I send a random 1% of about 700,000 automatic approvals to a blind audit after payment. That is 7,000 a day, about 467 hours of work, or 72 reviewers.

**9. Features for the risk model:** Every feature uses only data that existed when the claim was filed.

- **Customer:** age of the account, orders and claims in the past 90 days, and share of claims refunded.
- **Order:** value, number of items and the ratio of claimed amount to order value.
- **Delivery:** lateness, handoff type and distance between the drop-off point and the address.
- **Store and Dasher:** recent missing-item rates, smoothed for small counts.
- **Evidence:** whether an image hash was seen before, and whether the findings contradict the records.

I leave out protected traits, and I check close substitutes such as the neighborhood.

**10. Baselines:** The first baseline is rules only, with a menu for the issue type and no model. The second is a logistic regression for risk. The AI path must beat rules only on automation at the same rate of wrong approvals. Otherwise it does not justify its cost.

**11. Setting the threshold:** Suppose a review costs $2.00, from 4 minutes at $30 an hour. For a $15.00 claim, automatic payment is cheaper when `p x 15 < 2`, so p must be below 0.13. This simple rule assumes that the reviewer is always right. Reviewer errors would raise the limit a little. Fixed limits still apply, because people change their behavior when they learn the rule. The scores must be calibrated, which means that 10% of claims with a score of 0.10 are truly wrong. I check this on recent data and refit when it drifts.

**12. Offline and online metrics:**

| Stage | Metrics |
|---|---|
| Offline findings | Macro F1 for issue type, F1 for lines, and the rate of claims wrongly marked as supported |
| Offline risk | Precision-recall AUC, calibration error, and wrong approvals at a fixed automation rate |
| Online quality | Audited wrong approvals, wrong denials, appeal success rate, fraud loss and policy violations |
| Online operations | Automation rate, time to decision, time to refund, cost per claim and review queue age |

The splits follow time, and a customer appears in only one split. I also report every metric by language, region, store type and new or returning customer.

**13. Rollout:** The model first runs in shadow mode, where its output is saved and has no effect. It then helps reviewers, and later it pays small claims for 1%, 5%, 25% and 50% of traffic. An audit of 5,000 claims with a 2% error rate has a 95% margin of about 0.4 points. That is precise enough to stop a rollout when the limit is 3%. A replay suite of old claims and attack examples runs for every change of model, prompt or policy.

**14. Feedback loops and safety:** The model may learn from decisions that it influenced. Blind audits give labels that it did not influence, and training gives them their own weight. Fraud groups will also probe the limits, so limits per customer, device and payment card back up the score. A wrongly denied customer may leave and never appeal. For that reason I also audit a random sample of rejections.

**15. Privacy:** The model receives the order lines, the description and the needed photos. It does not receive the name, address, phone number or card data. Photos lose their location metadata, are encrypted, and are deleted after 180 days. The audit log stores ids, rule results and short reasons. It does not store the private reasoning of the model.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Asynchronous processing | A slow model never blocks submission | The app must show progress | A rules-only path could answer at once for tiny claims |
| Fixed code decides | The behavior can be audited and tested | Policy must be written as code | I would not change this for money |
| Reserve before the call | Overpayment is impossible inside our ledger | Unknown payments hold the balance | I would not change this |
| Shard by order | One transaction covers the claim and balance | Customer history needs a separate view | A single database is enough at lower volume |
| Model never rejects alone | Fewer wrong denials | More review work | Strong audit evidence for one narrow issue type |
| State table first | Few moving parts | We write timers and retries ourselves | Workflows become long or numerous |

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| The client sends the claim twice | The unique key returns the first claim |
| A worker crashes after a state change | The outbox still holds the next task, and the relay sends it again |
| The model is slow or down | A circuit breaker opens, rules handle clear cases, and the rest go to review |
| The model returns an invalid format | One retry runs, and then a person reviews the claim |
| The order service is down | The claim waits and retries, and no payment happens without facts |
| The payment outcome is unknown | The reservation stays, and the reconciler looks up the operation |
| A callback is repeated or late | The event id and the guarded status change make it harmless |
| A bank returns the refund after success | A new linked entry corrects the ledger, and a person contacts the customer |
| A task keeps failing | It moves to a dead-letter queue after a fixed number of attempts and alerts the team |
| Reviews pile up | The oldest and riskiest claims go first, and customers see an honest estimate |

The alerts below matter most.

- **Money:** The system pages someone at once if completed plus reserved ever exceeds refundable. A nightly job compares our ledger with the provider's report.
- **Unknown payments:** An alert fires when an unknown payment is older than 1 hour.
- **Stuck claims:** An alert fires when a claim stays in one automatic state for more than 10 minutes.
- **Repeats:** A sharp rise in blocked duplicate payments points to a retry bug.
- **Quality:** Alerts cover a sudden jump in approval rate, audited errors, appeal success and input drift.
- **Kill switch:** One setting per issue type and region sends all automatic approvals to review.

**Follow-ups:**

1. **Payment timeout:** I keep the reservation and look up the operation by its id. I resend only with the same key, and only while the provider still honors it.
2. **Two approvals at once:** The conditional update on the balance row lets only the amount that fits succeed. The other claim goes to review.
3. **Text inside a photo:** The model may be fooled about the findings. It still has no approval field, no tools and no payment access. Trusted facts, risk and amount limits decide, and the case joins the attack test set.
4. **Model outage:** Customers can still file claims and see their status. Rules pay the simple cases, such as an item that the store marked as unavailable. At average load, two hours bring about 83,000 claims, so the backlog drains slowly by priority after recovery.
5. **Unreviewed approvals:** A blind random audit measures the error rate, and ledger checks measure the money rules. The appeal rate cannot show wrong approvals, because nobody appeals a payment.
6. **More automation:** I raise it for one issue type at a time. Shadow results and audits must stay under the agreed limit before each step. I never drop a check to reach an automation target.
7. **Policy change:** The claim keeps the version from its filing time. New claims use the new version. A legal or safety change can force a new assessment, and the audit log records that.
8. **Appeals:** An approved appeal writes a new decision for the same claim. It then goes through the same line and order balances, so an item that was already refunded has no money left.
9. **Data deletion:** The service deletes the photos and the free text, and it removes the link from the customer id to the person. The amounts and reason codes stay for as long as the law requires. The legal team confirms those periods.
10. **A demo in 75 minutes:** I would build one service with SQLite, a fake order API and a fake payment API.
    - First, I agree on the finished demo and write the states and the money rule as tests.
    - Next, I ask the assistant for the claim endpoint, the policy function and the reservation, one piece at a time.
    - The model sits behind an interface with a fixed fake, so the demo runs without a network.
    - The tests cover a clear approval, a rejection, a review, a repeated request, two racing claims and a payment timeout.
    - I say aloud why I keep or reject each suggestion, because reports say that the interviewer grades this.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate draws the claim flow, keeps the model away from payments, and uses an idempotency key. The candidate handles partial refunds and explains the main states.
- **Senior:** The candidate also reserves the balance atomically, handles unknown payments, and uses an outbox. The candidate defines when a person must review, and shows how to measure wrong approvals.
- **Staff:** The candidate also sees that review staffing drives the cost, and ties thresholds to money. The candidate plans audits that remove selection bias, a staged rollout, a kill switch and ownership across the payment, policy and support teams.
