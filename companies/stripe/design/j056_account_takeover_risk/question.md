# j056: Design an account takeover prediction system

**Metadata:** kind ml-system-design | topic ML system design | roles MLE | level not stated | round onsite system design, 50 minutes | reported October 2025 | mentions 1 (the page calls it a single report)

**Source:** a reported Stripe interview (Oct 2025). The full page was available. The Problem, the time plan, the topic list and the first follow-up come from it. The practice prompts and the Assumptions section were added for study, and they are not part of the report.

## Problem

You work at a company that runs a payments platform. An account takeover (ATO) happens when an attacker uses stolen login details or a fake identity to get into the account of a real user. Design a machine learning system that predicts the risk of account takeover.

The interviewer keeps the prompt broad on purpose. You are expected to ask about the scenario, settle its rules and write down the requirements before you design anything. That early work is part of what the round tests.

**Reported time plan:** The round has three parts, and the times are approximate.

1. **Model, about 20 minutes:**
   - Features, both numeric and categorical. The report names account actions (login time, location, device type), transactions (amount and frequency) and data about the IP address.
   - Preparation of the data, which covers missing values, scaling of numbers and encoding of categories.
   - The choice of model and the way you measure it.
   - Risks, which include class imbalance, duplicate features and overfitting.
2. **System, about 15 minutes:**
   - The main parts: a module that collects data, a prediction service that works in real time or in batches, storage, and tools that watch the health of the system.
   - Fast responses under heavy load.
   - Data that arrives late.
   - An update of the model while it serves live traffic.
   - Monitoring of both prediction quality and system speed.
3. **Business value, about 15 minutes:**
   - Proof that the model helps, such as fewer hacked accounts and more user trust.
   - The damage done when the system blocks a real user.
   - Later improvements that would bring more value.

The serving part carries a lot of weight in this round.

**Reported practice advice:** Put your whole answer on one page. Go from features to the model, then to serving, and end with the value for the business. Say it aloud and check that each part fits its block of time.

## Examples

The report gives no example inputs or outputs.

## Constraints

- The round lasts 50 minutes.
- The setting is a payments platform, and the answer must be a machine learning system.
- The report gives no scale, latency target, label definition or cost figure. You must propose each one and confirm it.

## Variants

The report lists no variants. These practice variants were added for study:

1. The accounts belong to consumers with saved cards, and the risky action is a purchase at checkout.
2. The attacker uses a stolen API key, so there is no login and no human session.
3. The company wants a daily list of accounts that are likely to be taken over in the next 30 days, so that it can harden them early.

## Follow-ups

**Reported:**

1. Very few training examples are takeovers. How do you split the data and sample it for training? The interviewer expects you to discuss oversampling, SMOTE and stratified sampling.

**Practice follow-ups (added for study, not reported):**

2. Explain in two minutes why you resample after the split, and why you resample only the training data.
3. Compare the cost of a missed takeover with the cost of a blocked real user. How does the comparison set the threshold? (The page advises you to prepare this answer and the one before it.)
4. How do you get labels when victims report a takeover weeks later?
5. Your system challenges risky sessions. How do you train the next model when those challenges changed the outcomes?
6. How do you score a new account that has no history?
7. A large credential stuffing attack starts now. What happens in the first ten minutes?
8. An attacker learns which signals you use. What still works?
9. How do you prove that the system reduced losses?
10. What happens when the feature store or the model is down?
11. How do you protect travelers, shared offices and people who use assistive technology from repeated challenges?

## Assumptions

Each number below is a planning value for this exercise. None is a real figure from Stripe, so confirm or replace each one with the interviewer.

| Open point | Choice |
|---|---|
| Whose account is at risk? | Merchant dashboard accounts. A takeover lets the attacker redirect payouts, issue refunds or reveal API keys. |
| What counts as a takeover? | An unauthorized party used valid access to an account they do not own or no longer have rights to. Failed login attempts are attacks, but they are not takeovers. |
| What is out of scope? | Stolen cards used at a merchant, and merchants who commit fraud on their own account. Other systems own those cases. |
| What does the model predict? | The probability that an unauthorized party controls this session at the moment of a decision. |
| When does it decide? | At login, and again before each sensitive action, such as a change of payout bank account, an API key reveal, a large refund or a new admin invite. |
| What can the system do? | Allow, ask for step-up authentication, hold the action for review, or revoke the sessions. |
| Which labels are trusted? | Takeovers confirmed by the recovery team. An event counts as a mature negative after 90 days with no report. |
| What is the scale? | 5 million active accounts, 7.5 million users, 3 million logins and 0.5 million sensitive actions per day, and 500 confirmed takeovers per month. |
| What is the latency target? | p99 of 100 ms at login and 150 ms for a sensitive action. |
| What is the main goal? | Reduce money lost and accounts harmed, under a cap on good-user challenges and a review budget of 200 cases per day. |
| What happens in an outage? | Login falls back to rules. A change of payout bank account always needs step-up, and it waits for review if step-up is not available. |
