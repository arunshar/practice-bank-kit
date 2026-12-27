# h059: Design an A/B testing platform

**Metadata:** kind system-design | topic evaluation and experiment design | roles SWE | level untagged | round onsite system design | reported Jul 2026 (interviews from Apr to Jun 2026) | mentions 1 | difficulty untagged

**Source:** a reported Airbnb interview. The report describes one software engineer onsite in Beijing. The answer was written for this bank.

## Problem

Many product and engineering teams want to test changes on a website and in mobile apps. Design the shared platform that runs these experiments from setup to result.

A team defines an experiment with two or more variants, such as control A and treatment B. The platform decides which eligible users take part and gives each one a variant by a repeatable rule. It records who saw which variant and what they did afterwards. It then computes metrics for each variant, so that the team can judge the change.

Your design must cover these six areas:

- **Experiment setup:** Show how a team states the experiment ID, the schedule, the targeting rules, the variants with their traffic shares, the groups that exclude each other, and the metrics to track.
- **Stable assignment:** You receive a `user_id` and the configuration. Explain how the user keeps one variant for the life of the experiment, and how the real split matches the requested split.
- **Overlap between experiments:** Explain what happens when one user qualifies for several experiments. Cover mutual exclusion, layers and priority.
- **Events and attribution:** Explain how exposures, clicks, purchases and other events are recorded, and how each one is credited to the right experiment and variant.
- **Metrics and statistics:** Compute the exposure count, the conversion rate and the average order value for each variant. Explain how you decide that a difference is statistically significant.
- **Engineering:** Cover the client and server interfaces, latency, configuration rollout, caching, consistency, privacy rules and monitoring. Explain what users see after an experiment is stopped or rolled back.

You may choose sensible assumptions. Explain the trade-offs behind your main choices.

## Examples

The source shows no examples. The cases below were made for this bank, and they only fix the expected behavior.

A layer has 10,000 slots. Experiment `new_card` owns slots 0 to 1999, and `map_redesign` owns slots 2000 to 3999. Both experiments split 50/50, so variant buckets 0 to 4999 mean A and 5000 to 9999 mean B. The bucket values are real outputs of the hash in `answer.md`, with the layer salt `layer-search-170` and the `new_card` salt `new-card-1`.

| User | Layer slot | Experiment | `new_card` variant bucket | Variant in `new_card` |
|---|---|---|---|---|
| u5 | 70 | `new_card` | 1544 | A |
| u6 | 1548 | `new_card` | 9372 | B |
| u1 | 3211 | `map_redesign` | not used | none |
| u4 | 6646 | none in this layer | not used | none |

| Case | Event | Expected result |
|---|---|---|
| 1 | u6 opens the page on three days, on two servers. | u6 gets B each time. |
| 2 | An owner edits the description, so the configuration moves from version 3 to version 4. | No user changes variant. |
| 3 | The app fetches a decision for u5, but u5 never scrolls to the card. | No exposure is counted. |
| 4 | The phone sends the same exposure twice after a timeout. | One exposure is counted. |
| 5 | u6 books before the first exposure and books again two days after it. | Only the second booking counts for B. |
| 6 | The owner uses the kill switch. | Everyone gets the default experience, and past records stay unchanged. |

## Constraints

- The source gives no traffic numbers, latency targets or retention periods. Agree on them with the interviewer.
- Clients include web pages, mobile apps and backend services.
- An assignment must be repeatable from the user ID and the configuration.
- The requested traffic shares must be respected.
- The source does not state the length of the round. Reports about the process say that a system design round usually takes 60 minutes.

## Variants

The source reports no variants.

## Follow-ups

The report lists no follow-ups apart from the six required areas. The next questions were written for this bank as extra practice. They were not reported.

1. A visitor browses while logged out and then logs in. Which variant do they get, and how do you count them?
2. An owner wants to raise the treatment from 5% to 50% in the middle of the test. What do you allow?
3. The dashboard shows 50,000 users in A and 48,800 in B for a 50/50 test. What do you do?
4. A team checks the result every day and stops when p falls below 0.05. What goes wrong?
5. The configuration service is down for an hour. What do users see?
6. A test changes prices or ranking on a marketplace, so treated guests compete with control guests for the same homes. Is a user-level split still valid?
7. How do you find an unknown interaction between two experiments in different layers?
8. How would you use the platform to test a new ranking model?

## Assumptions

- **Scale:** The source gives none. This bank assumes 100 million daily active users, 1,000 running experiments and 30 experiment checks per page request.
- **Unit of randomization:** The default is the logged-in user. Experiments on logged-out pages use a device ID, and one experiment never mixes the two.
- **Hash inputs:** The hash uses a fixed salt and the subject ID. It leaves out the configuration version, because an edit would otherwise move users between variants. The suggested solution on the page included the version, and this bank corrects that point.
- **Stickiness:** A user keeps the variant while the experiment runs. Changing the variant split during a run is not allowed.
- **Eligibility:** Targeting uses attributes that the treatment cannot change, such as country and app version.
- **Conflicts:** Exclusive experiments share a layer and own separate slot ranges. Priority helps owners get slots at review time, and it does not pick experiments for each request.
- **Exposure:** An exposure is logged when the user reaches the point where the variants differ. Control users log it at the same point.
- **Attribution:** The clock starts at the first exposure. The default window is seven days, and each metric can set a longer one.
- **Average order value:** It equals the total order value divided by the number of orders. An order here is a booking.
- **Freshness:** Health checks refresh within minutes. The official results refresh once per day.
- **Stopping:** Stop, rollback and ship are separate actions. None of them edits past data.
- **"Consistent hashing" tag:** The source uses this tag. The design needs a deterministic hash into fixed buckets, and it does not need a hash ring.
