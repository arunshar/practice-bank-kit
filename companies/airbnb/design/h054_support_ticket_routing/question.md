# h054: Design a support ticket routing and claiming system

**Metadata:** kind system-design | topic ML system design | roles SWE | level not stated | round onsite system design | reported Jun 2026 | mentions 1 | difficulty medium

**Source:** a reported Airbnb interview (Jun 2026). The answer was written from scratch, because no other bank held this question.

## Problem

A company runs its own customer support desk and needs an internal system for it. Customers can ask for help in three ways: they send an email, their software calls a public API, or they fill in a contact form on the website. Design the system from the arrival of a request to the reports that managers read.

The system must do four things:

1. **Intake:** It accepts requests from all three channels and turns each one into the same kind of ticket record.
2. **Routing:** Configurable rules look at attributes such as language and location. They decide which tickets each agent can see and take.
3. **Claiming:** An agent takes a ticket from the list of tickets open to them. A taken ticket belongs to one agent only, so two agents can never both hold it.
4. **Reporting:** A manager picks a time window and sees the average time to first response and the average time to close.

## Examples

The source shows no examples. The cases below were made for this bank, and they only fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| 1 | A Spanish email arrives from a guest in Mexico. A rule sends Spanish tickets from Latin America to one group. | Agents in that group see the ticket. An agent who works only in German does not. |
| 2 | Agents A and B press Claim on ticket 17 at the same moment. | One of them becomes the owner. The other is told that the ticket is taken. |
| 3 | Agent A's claim succeeds, but the reply is lost, and the client sends the claim again. | The second call also reports success, and A is still the only owner. |
| 4 | The mail provider delivers the same email twice. | One ticket exists. |
| 5 | An administrator adds a rule for Portuguese at 14:00. | The rule takes effect without a deployment, and waiting tickets are routed again. |

The next table shows a metric query for the window 09:00 to 11:00.

| Hour | First responses | Average wait in that hour |
|---|---|---|
| 09:00 to 10:00 | 1 | 60 minutes |
| 10:00 to 11:00 | 9 | 10 minutes |

The correct average over the window is (1 x 60 + 9 x 10) / 10 = 15 minutes.

## Constraints

The source gives no ticket volume, agent count or latency target. It states three quality requirements:

- Claims stay correct when several agents compete for one ticket.
- Rules can be changed while the system runs, without a new deployment.
- A metric query over any time range must not read the whole ticket history.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-up questions. It does name the parts that are graded: one ticket model for all channels, a claim path without double claims, and metrics that use precomputed totals. The preparation notes single out the claim and the metrics as the two decisions that count most. Candidates also said that weak scoping at the start left too little time for the design. The advice is to spend about ten minutes on scope and then fix it.

The next questions were written for this bank as extra practice. They were not reported.

1. Why do you use a conditional update for the claim? When would a distributed lock be better?
2. An agent claims a ticket and goes home. What happens to the ticket?
3. The owner's ticket is released, and then the owner's delayed reply arrives. What does the system do?
4. A rule change moves 30,000 waiting tickets. How do you apply it safely?
5. A manager asks for 09:17 to 16:42 in a time zone with a half-hour offset. How do you answer?
6. A closed ticket is opened again. What happens to the average close time?
7. The manager now wants the median and the 95th percentile. What changes?
8. How would you push tickets to agents automatically, in place of letting them choose?
9. Volume grows 100 times. What breaks first?

## Assumptions

- **Volume:** The source gives none. This bank assumes 200,000 new tickets per day, 5,000 agents working per day, and about 2,000 agents online at the busiest time.
- **Release and reassignment:** The source does not discuss them. This bank lets an agent release a ticket and lets a manager reassign it. A claim with no first response is released after 30 minutes.
- **Routing result:** Rules run in priority order and the first match puts the ticket in one queue. A default queue catches everything else. An agent can belong to many queues.
- **Pull model:** Agents choose from a list or ask for the next ticket. Automatic assignment is a follow-up.
- **First response:** It is the first message that a human agent sends to the customer. Automatic acknowledgments do not count. The clock starts when the channel received the request.
- **Close time:** It runs from receipt to the most recent close. Reopening a ticket removes the earlier close from the metric.
- **Window meaning:** A ticket counts in the window where the response or the close happened. The creation time does not decide it.
- **Average:** It is the total duration divided by the number of tickets, never an average of hourly averages.
- **Freshness:** Metrics may be one minute behind. Claims must always be current.
- **Regions:** One primary region holds the ticket database, with a standby in another zone.
- **Scope:** Chatbots, phone calls, staff scheduling and the reply editor are out of scope.
