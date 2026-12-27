# h052: Design a job scheduler, extended to payment jobs

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** mid level in one report | **Round:** virtual onsite, design round | **Reported:** May and Aug 2026 | **Mentions:** 2 | **Difficulty:** untagged

**Source:** a reported Airbnb interview (Aug 2026). The trend table also counts a May 2026 report.

## Problem

The question comes in two parts. The interviewer starts with a general scheduler and then changes the kind of job that it runs.

**Part 1, a general job scheduler:** Design a shared service that accepts jobs, stores them and starts each one at its chosen time. It must keep working as load grows and as machines fail.

**Part 2, payment jobs:** Now the jobs move money. Merchants and internal services create them, and each job runs once or on a repeating schedule. Typical jobs are a charge, a refund, a reconciliation run and a new try of a charge that failed.

Your design for part 2 should cover these points:

1. **Main path:** Show how a job is created, saved, scheduled and executed.
2. **No loss and no double charge:** Explain why an accepted job cannot disappear. Then explain why a job that is delivered twice still charges only once.
3. **Uncertain failures:** Handle a worker that dies, a network call that times out, and a provider whose answer never arrives.
4. **Recovery tools:** Cover idempotency, retries, backoff, a dead-letter queue and the actions that a person can take.
5. **Growth and fairness:** Cover high availability, horizontal scaling, priority between jobs and rate limits.
6. **Records and operations:** Give the main tables, the state machine, the metrics and the alerts.

You may rely on one property of the payment service. It can execute a payment under an idempotency key, and it can look up a payment by that same key.

## Examples

The report gives no example inputs or outputs.

## Constraints

- Jobs are one-time or recurring.
- Any job message may be delivered more than once.
- The trend table describes an internal scheduler at a scale of about 10 million. It does not say what is being counted.
- The report gives no latency, storage or availability targets, so you must propose them.
- Airbnb design rounds are usually reported as 60 minutes.

## Variants

1. **General scheduler only:** The first part stands alone as a design for an internal scheduler at the 10 million scale.
2. **Payment scheduler from the start:** The detailed list in the problem reads as one complete prompt. It comes from a summary on the page, and the candidate's own words mention only a scheduler and then payments.

## Follow-ups

1. How does the general design change when the jobs are payments?

The points below are part of the detailed prompt, and an interviewer can turn each one into a follow-up:

2. A worker crashes after it sends a charge and before it saves the answer. What happens next?
3. The payment provider times out. Do you retry, wait or ask?
4. When does a job go to the dead-letter queue, and what may an operator do with it?
5. How do you stop one large merchant or one slow provider from delaying everyone else?

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Meaning of 10 million | Jobs executed per day. The answer also shows the effect of 10 million per hour. |
| Mix of jobs | 6 million recurring charges, 3 million one-time charges, and 1 million refunds, retries and reconciliation tasks per day |
| Worst burst | 500,000 recurring charges are due in the same minute |
| Provider limit | 2,000 requests per second across all merchants |
| Provider call time | 1 second on average, with a 10 second timeout |
| Provider key behavior | The same key returns the first result. A repeat during processing returns "in progress". Keys are kept for at least 24 hours. |
| Timing target | 99 percent of jobs with a waiting customer start within 5 seconds. Scheduled charges start within 15 minutes of their due time. |
| Early starts | A payment never starts before its due time |
| Missed recurring charges | Each missed billing period still runs once. Periods are never merged. |
| Declined card | The job ends as `FAILED`. A later try is a new job with a new key. |
| Cancel | It works only when no request can still be open at the provider. After that, the caller needs a refund job. |
| Card data | The scheduler stores payment method tokens and never stores card numbers |
| Ledger | The payment service owns the ledger and refund limits, so they are outside this design |
| Regions | One active region across three zones |
