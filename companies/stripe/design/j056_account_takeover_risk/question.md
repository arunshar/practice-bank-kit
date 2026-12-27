# j056: Design an account takeover prediction system

**Metadata:** kind ml-system-design | topic ML system design | roles MLE | level not stated | round ML system design, 50 minutes | reported month not stated | mentions 1 (a single report)

**Source:** a reported Stripe interview (month not stated). Only a short summary of this question was visible. The Assumptions section and the practice prompts below were added for study, and they are not part of the report.

## Problem

You work at a company that runs a payments platform. An account takeover (ATO) happens when someone other than the rightful owner gains control of an account. Design a machine learning system that predicts the risk of account takeover.

The interviewer keeps the prompt broad on purpose. You are expected to ask about the scenario, settle its rules and write down the requirements before you design anything. That early work is part of what the round tests.

## Examples

The report gives no example inputs or outputs.

## Constraints

- The round lasts 50 minutes.
- The setting is a payments platform, and the answer must be a machine learning system.
- The report gives no scale, latency target, label definition, action list or success metric. You must propose each one and confirm it.

## Variants

The report lists no variants. These practice variants were added for study:

1. The accounts belong to consumers with saved cards, and the risky action is a purchase at checkout.
2. The attacker uses a stolen API key, so there is no login and no human session.
3. The company wants a daily list of accounts that are likely to be taken over in the next 30 days, so that it can harden them early.

## Follow-ups

The report lists no follow-ups. These practice follow-ups were added for study:

1. How do you get labels when victims report a takeover weeks later?
2. Your system challenges risky sessions. How do you train the next model when those challenges changed the outcomes?
3. How do you score a new account that has no history?
4. A large credential stuffing attack starts now. What happens in the first ten minutes?
5. An attacker learns which signals you use. What still works?
6. How do you prove that the system reduced losses?
7. What happens when the feature store or the model is down?
8. How do you protect travelers, shared offices and people who use assistive technology from repeated challenges?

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
