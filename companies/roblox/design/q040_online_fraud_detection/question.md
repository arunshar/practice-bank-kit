# q040: Online fraud detection pipeline

**Metadata:** kind system-design | topic ML system design | roles SWE and Infra Eng | level not reported | round system design, stage and length not reported | reported month not given | mentions 1, a single report with no related discussions | difficulty not reported, estimated hard

**Source:** a reported Roblox interview (month not given). The source gives one summary sentence and the tags integrity, streaming, ranking and scaling. The first paragraph of the problem restates that sentence. The scope list below it is a practice reading of the four tags.

## Problem

Design a pipeline that watches what users do on an online platform and gives each action a fraud score within a short delay. When the activity looks suspicious, the pipeline must send it up for further handling.

For practice, cover these areas:

- **Streaming:** Collect user actions from many services, and keep fresh per-user signals such as recent counts.
- **Scoring:** Combine rules and a model into one score, and turn the score into a decision.
- **Ranking:** Order the suspicious cases so that limited reviewers see the most important ones first.
- **Escalation:** Choose between an automatic step, such as a challenge or a hold, and a human review.
- **Scaling:** Handle a very large user base, sudden bursts and uneven keys.
- **Integrity:** Limit harm to honest users, keep an audit record, and let people appeal.

## Examples

The source gives no examples. These cases were made up for practice, and the scores are illustrative.

| Case | Input | Reasonable output |
|---|---|---|
| Normal purchase | An account aged 3 years buys an item for 80 Robux on its usual device | score 0.001, `ALLOW`, no case |
| Possible takeover | A new device logs in, changes the email, and trades 12 rare items within 4 minutes | score 0.82, `HOLD` on the trades, and one case for the account |
| Card testing | One device tries 15 cards on 9 new accounts in 10 minutes | score 0.97, `BLOCK`, and one case that links the 9 accounts |
| Shared network | 300 students play from one school IP address | low scores, because a shared IP is weak evidence alone |
| Repeated event | The same `event_id` arrives twice | It counts once, and it creates no second case |

## Constraints

The source states only that scoring happens in near real time. It gives no traffic, latency, accuracy or staffing numbers. The Assumptions section supplies practice numbers, so ask the interviewer for the real ones first.

## Variants

- **Reported form:** The report describes a general pipeline that scores user actions and escalates suspicious activity. No second form was reported.
- **Practice variant, inline payment check:** Every payment waits for a verdict before money moves. This variant has a strict latency limit and no slow lane.
- **Practice variant, ML system design:** The interviewer spends most of the hour on labels, features, the model and its evaluation.
- **Related question:** The virtual currency wallet question in this bank (q039) also lists fraud controls, and it focuses on the ledger.

## Follow-ups

The source reports no follow-ups. These are likely ones to practice:

1. How do you stop fraud that finishes before the stream has updated its counters?
2. What happens when the scoring service is down?
3. How do you train when chargebacks arrive weeks later?
4. How do you handle one hot key, such as a popular item or a shared IP address?
5. How do you find a ring of accounts when each account looks normal alone?
6. How do you roll out a new rule or model safely?
7. The review queue is ten times too long. What do you do?
8. How do you replay last week's events after a bug?
9. How do you run this in several regions?
10. How do attackers adapt, and how do you notice?

## Assumptions

1. **Types of fraud:** The source does not list them. I choose account takeover, stolen payment methods, and laundering of virtual currency or items through trades and payouts. Chat safety and game cheating are out of scope.
2. **Traffic:** I assume 100 million daily active users and 50 scored actions per user per day. This is a practice number and not a Roblox figure.
3. **Peak:** I assume a peak of four times the average.
4. **Latency:** Risky actions get a verdict within 100 ms at p99. All other actions get a score within 5 seconds at p99.
5. **Risky actions:** I assume purchases, trades, payouts and credential changes are 1% of all actions.
6. **Escalation:** It means a step-up challenge, a temporary hold, or a human review case. A permanent penalty on an account needs a human or very strong evidence.
7. **Review capacity:** I assume 200 reviewers who each close 80 cases a day.
8. **Unit of review:** One case covers an account or a linked group of accounts. It does not cover a single event.
9. **Delivery:** Events arrive at least once and may be late or out of order. Late events within 10 minutes still update the counters.
10. **Privacy:** Many users may be minors. The design stores only the signals that it needs, limits access, and deletes raw data on a schedule.
