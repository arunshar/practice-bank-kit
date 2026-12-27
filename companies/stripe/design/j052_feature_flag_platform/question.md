# j052: Design a feature flag system

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged, with one staff report | round onsite system design, 60 minutes | reported Oct 2026 (last asked 2 Oct 2026) | mentions 3 | difficulty medium | frequency low

**Source:** a reported Stripe interview (Oct 2026). The listing counts 3 related discussions, and the Q4 2026 trend report counts 1. The answer was written for this bank.

## Problem

Engineers at a company want to ship code first and switch it on later, for some users before others. Design the platform that stores these switches and answers "is this feature on for this user?" inside running servers.

The platform has two sides:

- **Managing flags:** Engineers create flags and change their rules through an API. A rule can turn a flag fully on or off, open it to a percentage of traffic, or select users by attributes such as country or plan.
- **Checking flags:** Application servers check flags while they handle a request. The check has to be so cheap that it never slows the request down.

Your design must cover these five needs:

1. An API creates flags and updates their rules.
2. Servers evaluate a flag in less than one millisecond, even at a high request rate.
3. A percentage rollout is stable, so one user gets the same answer on every request.
4. A rule change reaches running services quickly, and no service has to restart.
5. Every change leaves an audit record, and an emergency switch can turn a feature off.

## Examples

The source shows no examples. The data below was made for this bank so that you can test your rules by hand.

A flag named `new_checkout` has salt `s1`. It blocks `acct_9` and allows `acct_7`. Its one rule opens the flag to 10% of accounts whose country is US or CA and whose plan is `std`. Each account hashes to a bucket from 0 to 9999, so 10% means the buckets below 1000.

| Account | Country, plan | Bucket | Answer | Reason |
|---|---|---|---|---|
| acct_1 | US, std | 7661 | off | The bucket is outside the 10%. |
| acct_3 | US, std | 210 | on | The bucket is inside the 10%. |
| acct_7 | US, std | 2310 | on | The account is on the allow list. |
| acct_9 | US, std | 8804 | off | The account is on the block list. |

The buckets come from the first 8 bytes of SHA-256 over `s1:new_checkout:<account>`, read as a big-endian integer, modulo 10000.

## Constraints

- **Evaluation rate:** Each cluster runs tens of thousands of evaluations per second.
- **Latency:** One evaluation takes less than one millisecond.
- **Fan-out:** One update has to reach many services.
- **Freshness:** Services may disagree for a few seconds after a change.
- **Time:** The round lasts 60 minutes. The advice in the source is to be able to cover the whole path in 35 minutes.

## Variants

- **Experiment platform (staff report, Oct 2026):** A staff software engineer got this prompt as the first of two 60 minute rounds in a "mini onsite". The system had to serve both experiments and feature flags, much like WebLab at Amazon.

## Follow-ups

1. Should the server push new rules, should services poll for them, or should you combine the two?
2. Should evaluation happen in a central service or in a library inside each process that holds cached rules?
3. How do you choose the hash and the salt so that a percentage rollout stays stable?
4. What happens to each user when the rollout percentage goes up?
5. How do you limit the damage from a bad rule? Cover staging, canary and the kill switch.
6. How do cached rules get invalidated?
7. When should a flag default to on, and when should it default to off?
8. How do you delete a flag safely?
9. The interviewer keeps asking about the hot path. Where does the time go, and what can block a request?
10. The interviewer objects to a separate evaluation service with local and Redis caches. What do you remove, and why is the result better?

## Assumptions

The source leaves these points open. Each one has a stated choice here.

- **Bucket count:** The source mentions both 100 and 10,000 buckets. This bank uses 10,000, because one bucket is then 0.01% and rollouts below 1% work.
- **Kill switch speed:** Ordinary changes may take seconds, but the source says an ops kill switch needs less than one second. This bank sets a target of 1 second for kills and 10 seconds for ordinary changes.
- **Fleet size:** The source gives a rate per cluster and no total. This bank assumes 50 clusters, 50,000 evaluations per second in each, and 10,000 application processes.
- **Flag count:** This bank assumes 10,000 live flags of about 1 KB each, 300 flags per service, and 500 edits per day.
- **Who is a user:** The caller chooses the unit for each flag. The default is the merchant account, because all staff and servers of one merchant should see the same behavior.
- **Where checks run:** Only trusted backend servers check flags. Browsers and phones are outside the first version.
- **Rule order:** Kill comes first, then the block list, the allow list, the targeting rules in order, and the fallback value.
- **Matched but outside the percentage:** The user gets the off value, and later rules are not tried.
- **Platform outage:** Checks keep using the last good rules. A process with no rules uses the default that the caller passes.
- **Experiment analysis:** The core design assigns variants and logs exposures. Metrics and statistics belong to the variant and stay brief.
