# j055: Design a payment fraud detection system

**Metadata:** kind: ml-system-design | topic: ML system design | roles: MLE | level: untagged, and the related report describes a Staff loop | round: onsite system design, length not stated | reported month: May 2026 (last asked 21 May 2026) | mentions: 1, which the source labels as a single report | difficulty: not stated

**Source:** a reported Stripe interview (May 2026). The Nov 2026 process guide also lists fraud detection among its design prompts.

**Evidence level:** The source gives the task, the topics on both halves, the style of the interviewer and advice for practice. It gives no traffic, latency or fraud numbers. The working brief and the numbers below are this bank's own, and they are marked as such.

## Problem

A payments platform processes card payments for many merchants. Some of those payments are fraudulent. Design the machine learning system that catches these payments.

The round joins two kinds of interview. You must cover the machine learning design, and you must also explain the servers and databases that run it at a large scale. The source says that the architecture carries most of the weight, and that standard preparation is enough for the machine learning half.

**Reported machine learning topics:**

1. **Data:** Where do the transactions come from, and how do you turn them into clean training rows?
2. **Model choice:** Which models suit fraud, and how do you handle the small number of fraud cases?
3. **Metrics:** How do you know that the model works well?
4. **Deployment:** How does the model go into production?
5. **After launch:** Which problems can appear, and how do you fix them?

**Reported infrastructure topics:**

1. **Scalability:** How does the system handle growth?
2. **Reliability:** How does the system stay online?
3. **Throughput:** How does it process a very large number of payments at the same time?
4. **Diagram:** Draw the whole architecture, with the databases, the servers and the calls between them.

**Working brief (standard form, not reported):**

1. Score each payment attempt before the platform asks the card issuer to authorize it.
2. Turn the score into an action, which is allow, challenge, review or block.
3. Collect the true outcome of each payment, which may arrive weeks later.
4. Train, test and release new models without risk to live payments.
5. Explain each decision to merchants and to internal auditors.
6. Keep payments moving when a part of the fraud system fails.

## Interviewer style

- The interviewer tends to guide the architecture part. Candidates who were weak in ordinary system design could still work through it with the prompts.
- Treat the diagram as shared work at a whiteboard. State your assumptions, sketch the parts, and let the interviewer choose where to go deeper.
- In the Staff loop, this round is paired with a machine learning coding round that is built on two regression tasks.

## Examples

The source shows no examples.

## Constraints

- The source gives no traffic, latency target, fraud rate or label delay.
- The reported weight is on end-to-end architecture and scaling, so a model-only answer misses the main signal.
- The guide says that Stripe design rounds are often written in a Google Doc. Text diagrams are therefore worth practicing.

## Practice

The source suggests the first three drills, and the wording is this bank's own.

1. Draw the request path, the streaming path and the training path from memory in 10 minutes. Label every data store.
2. Walk one payment through the diagram. Say what happens when the feature store does not answer in time, and then say the same for the model.
3. Explain in two minutes how you treat the rare fraud cases, and why a high accuracy proves nothing here.
4. Explain the whole design again in three minutes to somebody who stops you twice with a question (this bank's own).

## Variants

The source shows no variants for this question.

## Follow-ups

- **Reported for this question:** The source lists no separate follow-ups. The nine topics above are the questions to expect.
- **Reported for Stripe design rounds in general:** The guide says that interviewers often probe the six areas below. It does not tie them to this question.
  1. How do idempotency and retries work?
  2. Where do money flows need strong consistency?
  3. How is the history kept append-only and auditable?
  4. How does the public API handle errors, pagination and versions?
  5. How would you move the storage to a new system without downtime?
  6. Which regulatory concerns apply, such as PCI scope, identity checks on merchants (KYC) and settlement in several currencies?
- **Practice follow-ups (added for this bank, not reported):**
  1. How do you stop a card testing attack that sends thousands of small payments in one minute?
  2. How do you learn from payments that you blocked, since you never see their outcome?
  3. How do you serve a new merchant that has no history?
  4. How do you show that a new model is better when disputes take weeks to arrive?
  5. How would the design change for account takeover?

## Assumptions

1. **Decision point:** The system scores online card payments before authorization. In-person payments and bank transfers are out of scope.
2. **Target:** The model predicts that a payment is made without the cardholder's permission. Merchant fraud, customer abuse of refunds and account takeover need separate models.
3. **Traffic:** The platform sees 500 million attempts per day, and the peak is five times the average. This is a round interview number and not a Stripe figure.
4. **Latency:** The risk decision has a p99 budget of 100 ms on the server side.
5. **Availability:** The risk service targets 99.99%. A fallback policy answers when it cannot.
6. **Fraud rate:** 0.1% of attempts are fraudulent before any action.
7. **Label delay:** Most disputes arrive within 60 days, and some take about 120 days. The real curve must be measured.
8. **Actions:** The system can allow, challenge with extra cardholder authentication, send to review or block.
9. **Merchant control:** A merchant can set its own rules and its own risk tolerance within platform limits.
10. **Failure policy:** The system falls back to simpler scoring and tighter limits. It does not block every payment.
11. **Regions:** Each payment has one home region. The first design runs in one region across three zones, and more regions are an extension.
12. **Card data:** The risk system sees tokens and keyed fingerprints. It never sees full card numbers.
13. **Round length:** The source gives none, so the plan assumes 60 minutes, which matches other Stripe design rounds.
