# m108: Rank notifications from several sources

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist | level not stated | round onsite system design, 45 minutes (one of the two related reports is about a technical phone screen) | reported Mar 2026 and Apr 2026 | mentions 2 | difficulty hard | frequency low

**Source:** a reported Meta interview (Mar 2026 and Apr 2026). The full question page was available. It gives the task, the inputs, the metrics and the subjects that interviewers stress. Details that go beyond it are marked as bank additions.

## Problem

One app produces notifications for very different reasons. A friend comments on a photo, an advertiser wants to promote an offer, and the app itself has something to tell the user. All of these compete for the attention of the same person.

Every user has an inbox of notifications. Four kinds of sources fill it: social activity, ads, product messages and system events. Design a machine learning system that ranks these notifications against each other under one shared objective. It makes two decisions for each candidate:

- **Order:** Decide the position of the notification in the inbox.
- **Send or skip:** Decide whether the user is notified at all, and then choose the delivery channel.

For each candidate, the system knows the type of its source, its freshness, its predicted click rate, the value to the advertiser when it is an ad, and how tired the user is of notifications.

The source stresses these areas, so cover them in depth:

- **Several goals at once:** Say how the ranking combines goals that can conflict.
- **Comparable values:** Say how a friend comment, an ad and a system message get scores that can be compared fairly. The source calls this the core of the question.
- **Frequency caps:** Say how you limit the number of notifications that a user receives. The source says that this part often decides the result.
- **Bias and feedback loops:** Say what happens over time when notifications with high click rates keep winning.
- **New users:** Say what a user without history receives.

The source measures success with the click rate of each source, the number of daily active notifications, and the rate of unsubscribes and complaints.

## Examples

The source shows no example. The cases below were made for this bank, and they only fix the expected behavior.

A user has room for one more push today. These candidates are waiting:

| Candidate | Source | What it says |
|---|---|---|
| A | social | A close friend commented on the user's photo. |
| B | ad | A shop that the user follows has a sale. |
| C | product | The app suggests that the user complete their profile. |
| D | system | The user just asked for a login code. |

| Case | Situation | Expected result |
|---|---|---|
| 1 | All four candidates are waiting. | D is sent at once and does not compete. A, B and C compete for the one remaining place. |
| 2 | D is absent, and none of the others is worth an interruption. | Nothing is pushed, and the place stays unused. |
| 3 | The ad team changes its score from a 0 to 1 range to a 0 to 100 range. | The final order does not change. |
| 4 | The user never agreed to promotional push messages. | B is never pushed, whatever its value is. |
| 5 | Two candidates are approved at the same moment on two servers. | At most one takes the last place. |
| 6 | The user opens the inbox while A, B and C are waiting. | All three can appear in the inbox, in ranked order. B is marked as an ad. |
| 7 | The user opened the app for the first time today. | The user gets default product notifications and items that match the topics chosen at signup. |

## Constraints

- The sources named in the report are social activity, ads, product messages and system events.
- One objective must cover all sources.
- A new user gets the default product notifications plus a fallback that is based on content.
- The source gives no traffic, latency target or cap value. Agree on them with the interviewer.
- The round lasts 45 minutes.

## Variants

The source reports no variants. This bank adds one: rank only the inbox, with no push at all. The interruption cost and the slot price then disappear, and the order, the variety and the position bias matter most.

## Follow-ups

The first four come from the source.

1. An ad has a bid in dollars, and a friend event has a click rate. How do you compare the two?
2. How do you design the frequency cap? Compare one cap per user, one cap per source, and a cap that adapts to the user.
3. Notifications with high click rates push out the others. What happens after some months, and how do you prevent it?
4. What does a new user receive?

The next questions were written for this bank as extra practice. They were not reported.

5. How do you rank with several objectives?
6. How do you know that a notification caused a visit that would not have happened anyway?
7. A good candidate arrives at 9 a.m. and one place is left for the day. Do you send it or wait?
8. How do you add a new source that has no history?
9. The ads team asks for a higher weight to meet a revenue goal. How do you decide?
10. Opens rise by 3% in an experiment, and more users turn push off. Do you launch?

## Assumptions

- **Scale:** The bank assumes 500 million reachable users per day and 40 candidates per user per day.
- **Surfaces:** One set of predictions serves both decisions. The inbox order uses them without the interruption cost, and the send decision subtracts that cost. A candidate that is not sent can still appear in the inbox.
- **Channels:** The channels are push, the in-app inbox, email and SMS. Push and SMS count as interruptions.
- **Inbox opens:** Each reachable user opens the inbox 5 times per day on average.
- **Daily active notifications:** The source does not define this metric. The bank counts the notifications per day that led to a click, a reply or another useful action.
- **Objective:** The bank maximizes long-term user value plus revenue, minus the cost of interruption. Limits on opt-outs and complaints apply at all times.
- **Critical messages:** Login codes, security alerts and legally required notices skip the ranker and the cap. A small allowlist defines them.
- **Consent:** Promotional push needs an explicit opt-in. Quiet hours and per-type settings are hard rules.
- **Cap:** The default hard cap is 5 pushes in any 24 hours, and at most 1 of them is an ad. The learned policy usually sends fewer, and the average is assumed to be 4.
- **Latency:** Critical messages reach the push provider within 5 seconds at p99. Other candidates may wait up to 15 minutes, or until they expire.
- **Scope:** Delivery, retries and provider integration belong to the platform in m096. The ad auction supplies eligible ads with bids. This design decides which candidates deserve the user's attention.
