# d031: On-call incident investigation

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, EM | **Level:** not stated | **Round:** onsite, 60 minutes, spoken only (listed under the coding, deep dive and behavioral stages) | **Reported:** Sep 2026 | **Mentions:** 6 | **Difficulty:** medium | **Frequency:** medium

**Source:** a reported DoorDash interview (Sep 2026).

## Problem

You are on call, and something in production has gone wrong. The interviewer opens with a short scenario. It may be an alert that fired, a strange shape on a dashboard, or a complaint from a customer.

You talk through the whole incident aloud, and you write no code. Your answer should cover these points:

1. Say what you check first and how you measure the impact.
2. Lay out the possible causes as a tree, and say which branch you test first.
3. Say how you limit the damage while the cause is still unknown.
4. Explain how you bring the system and the affected people back to a normal state.
5. Describe the post-mortem.

The interviewer changes the story as you speak, so each answer shapes the next fact you receive. Most reported scenarios involve the payment, dasher or order systems. The round tests whether you can reason through a live incident as someone who has done it before.

## Examples

The source gives three sample openings. The interviewer picks the scenario, so prepare a method that fits all of them.

| Opening | Signal type | Area |
|---|---|---|
| Orders reach the completed state, but customers say items are missing. | complaint | orders |
| Latency on the payment service is twice its usual value. | dashboard or alert | payments |
| A percentage of dasher payouts stay in `PENDING`. | dashboard or alert | dasher pay |

The expected output is a spoken walk through the investigation, the cause tree, the mitigation, the recovery and the post-mortem.

## Constraints

- The round lasts 60 minutes and has no coding.
- The interviewer gives no traffic numbers. Ask for them, or state your own.
- The interviewer may add, change or withhold facts at any time.
- The interviewer may reject a mitigation by saying that the system does not support it.

## Variants

1. **Manager or values version:** Your manager says that support is getting a surge of complaints about incorrect deliveries. The manager gives no other context and leaves. Explain what you do next.
2. **Constrained version:** You propose a rollback, a circuit breaker or more capacity, and the interviewer says that none of them exists here. The round then tests triage, communication, coordination of responders and manual mitigation.
3. **Marketplace operations version:** One merchant's listed prices are wrong. Dashers who shop in the store pay with company cards, and the cards are declined because their limit is too low. Calls to support jump. Say what you do, and in which order. The full design form is d037.

## Follow-ups

1. In the manager version, the incident grows to thousands of orders. The interviewer objects to a plan that inspects orders one at a time. How does the investigation work at that scale?
2. Which monitoring would catch this sooner next time? The source suggests that you raise this one yourself near the end, as one of two or three questions that you bring.

## Assumptions

The source leaves these points open. Each one has a stated choice, which `answer.md` uses.

1. **Scenario:** The main worked case is the manager version, because it has the least context and the hardest follow-up. The other scenarios get shorter cause trees.
2. **Your role:** You are the primary on-call engineer, and you act as incident commander until someone takes that role from you.
3. **Meaning of incorrect delivery:** It covers a wrong bag, missing items, a wrong address, and an order marked delivered that never arrived. The first task is to learn which of these is growing.
4. **Traffic:** The platform handles 3 million orders a day, and the peak rate is three times the average. These are practice numbers and not company figures.
5. **Existing tools:** Logs, metrics, traces, a deploy log, feature flags and a warehouse copy of orders exist. The constrained version removes rollback, circuit breakers and spare capacity.
6. **Severity scale:** SEV1 means wide harm to customers or money that is still growing. SEV2 means serious harm to a limited group. SEV3 means small harm with a workaround.
7. **Authority:** You may turn off a flag or pause one feature alone. Pausing a whole market or issuing mass refunds needs a named business owner.
8. **Kind label:** The source files this round under a general category. The bank calls it system design, so the answer describes both the spoken response and the tools that support it.
