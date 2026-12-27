# q031: Scheduled transfer of virtual currency

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** system design, 60 minutes | **Reported:** month not stated | **Mentions:** 4 (all in the six months before May 2026, and none from May to October 2026)

**Source:** a reported Roblox interview (month not stated). Only a short summary was visible. The report marks the topic as medium frequency and lists five related discussions.

## Problem

A Roblox user wants to send Robux to another account later, at a time that they pick now. Design the system that accepts this instruction, remembers it, and moves the currency by itself when the time arrives.

**What the system must do:**

- It accepts a sender, a receiver, an amount and a future time.
- It runs the transfer automatically at that time, with no further action from the user.
- It keeps every accepted schedule through crashes, restarts and failovers.
- It moves the currency exactly once, even when requests, messages or workers are retried.

**What to present:** Cover the API, the data model, the path from schedule to completed transfer, and a capacity estimate. Spend most of the time on two topics. The first is a schedule that survives failures. The second is a transfer that takes effect once despite retries.

## Examples

The report gives no example inputs or outputs.

## Constraints

- The round lasts 60 minutes.
- The currency is virtual and belongs to the platform.
- The transfer goes from one account to one other account at one future time.
- The report gives no traffic, storage or timing targets. You must propose them.

## Variants

The report describes one form only. A wallet with balances, ledger entries, reconciliation and fraud controls is a separate question in this bank (q039). It covers immediate transfers.

## Follow-ups

The report names two deep dives:

1. How does a schedule survive the failure of a scheduler, a worker or a database?
2. How does the transfer take effect exactly once when any step may be retried?

The visible summary is cut off just as it starts to name a third topic, so that topic is unknown. The questions below are practice questions written for this bank. They are not reported ones.

3. Do you reserve the currency when the user schedules, or check the balance when the transfer runs?
4. A cancel request arrives at the same moment as the execution. Who wins?
5. The sender is debited, and then the credit to the receiver fails. What happens?
6. Half a million transfers are due at the same minute. What breaks first?
7. One popular creator receives 100,000 transfers in one minute. What changes?
8. The system was down for five hours. What happens to the transfers that were missed?
9. How would you add a transfer that repeats every month?
10. Would you use a workflow engine such as Temporal?

## Assumptions

Each choice below settles a point that the report leaves open. Say it aloud and let the interviewer change it.

- **Funds:** The balance is checked when the transfer runs. An optional `RESERVE` mode sets the currency aside at scheduling time.
- **Not enough balance:** The transfer fails once, and the sender is told. The system does not try again later without the sender's consent.
- **Timing:** A transfer never runs early. The target is that 99% finish within 60 seconds of the chosen time, which the user picks to the minute.
- **Long delay after an outage:** A transfer that is more than 24 hours late expires, and the sender must confirm it again.
- **Volume:** Users schedule 10 million transfers per day, with a mean wait of 7 days and a maximum wait of one year.
- **Burst:** Five percent of one day's transfers may share one popular minute.
- **Edits:** The sender may cancel or change a transfer until the debit commits.
- **Amounts:** Amounts are whole units of Robux, stored as integers. There is no fee and no currency conversion.
- **Policy:** The platform allows this kind of transfer between the two accounts. A separate risk service makes that decision, and this design calls it.
- **Closed receiver account:** The sender gets the currency back.
- **Repeating transfers:** They are out of scope for the first version and appear as a follow-up.
