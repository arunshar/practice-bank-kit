# m111: Ads for a sensitive vertical, focused on data collection

**Kind:** ml-system-design | **Topic:** ML system design | **Difficulty:** hard | **Roles:** Machine Learning Engineer | **Level:** level 6 target | **Round:** onsite, second design round, 45 minutes | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). The candidate's own account gives one line, which says that the design was about weapon advertising and mostly about data collection. The detailed list below comes from a question card attached to that account, so the live prompt was probably much shorter.

## Problem

Design an advertising system for a sensitive category, with weapons as the example. The interviewer cares most about how you collect the data and how you keep it correct. Your design should cover these areas:

1. **Goals and limits:** State the business goals. State the policy and legal rules, including limits by place and by age.
2. **Events:** Define the events to log, which are impressions, clicks, conversions, refunds and user reports. Define the fields that every event must carry.
3. **Attribution:** Decide how a conversion gets credit. Cover time windows, duplicate removal, several ad touches, and one person on several devices when privacy rules limit matching.
4. **Invalid traffic:** Name the signals that show fraud, and say what the system does about them.
5. **Pipelines:** Describe the streaming path and the batch path. Cover latency, delivery guarantees and backfills.
6. **Training data:** Explain how you choose negative examples, how you handle labels that arrive late, and how you find and correct bias.
7. **Privacy and compliance:** Cover audits, access control and how long data is kept.
8. **Priorities:** Say what you would cover first in 45 minutes and which assumptions you would check with the interviewer.

## Examples

The source shows no input and output examples. It does list the fields that an event must have:

| Field | Meaning (my gloss) |
|---|---|
| `request_id` | The ad request that led to the event |
| `ad_id` | The ad that was shown |
| `user_id` | The person who saw the ad |
| `timestamp` | The time of the event |
| `placement` | The surface and slot, such as feed or stories |
| `device` | The device type and operating system |
| `geo` | The location used for policy checks |
| `consent` | The privacy choices in force at the time of the event |

## Constraints

- The round is 45 minutes. This candidate warned that a late start or introductions can leave about 30 minutes.
- The round was described as AI-enabled, but the interviewer did not turn the AI tool on.
- Ads must respect rules on age and location.
- Attribution must work within privacy limits.
- The source gives no traffic numbers, latency targets or data volumes. The Assumptions section sets them.

## Variants

The source reports no variants. The one-line account can also be read in another way, and you should be ready for it:

- **Weapon ad detection (my reading, not reported):** The interviewer may want a classifier that finds ads for banned weapons, with the focus on collecting and labeling its training data. Question m101 (harmful_content_detection) is the closest entry in this bank.

## Follow-ups

The source reports no follow-up questions. The items below are practice questions that I added:

1. How do you estimate how many violating ads people see when violations are very rare?
2. How do you collect training data without showing a banned ad to anyone?
3. What happens to old training data when the policy changes?
4. A user withdraws consent or deletes an account. Which data changes, and how fast?
5. A coordinated group files false reports against a lawful advertiser. What does the system do?
6. A logging bug loses 3% of clicks for two days. How do you find it and repair it?
7. How do you move the design to another sensitive category, such as alcohol or gambling?

## Assumptions

1. **Meaning of the prompt:** I ask which reading the interviewer wants. By default I design one data platform for the sensitive category. The policy classifier is its main model, and the conversion model for permitted ads is its second model.
2. **What is allowed:** Ads that sell firearms, ammunition or explosives are banned everywhere on the platform. A narrow permitted group, such as some accessories and safety training, can run for adults where local law allows it. This follows my general knowledge of platform rules, so confirm it with the interviewer.
3. **Age:** Permitted ads go only to people whose account shows an age of at least 18, or older where the law requires it. An unknown age counts as not eligible.
4. **Traffic:** The platform serves 40 billion ad impressions per day. The permitted sensitive group is 0.1% of them.
5. **Ad review volume:** The platform receives 20 million new or edited ads per day, and 0.1% of them break the weapons policy.
6. **Attribution window:** The default is 7 days after a click and 1 day after a view. Product and legal teams own the final values.
7. **Location:** The system uses region-level location for policy checks and does not store exact coordinates.
8. **Consent:** Missing consent means no tracking across sites or devices and no use in personalized training.
9. **Freshness:** Policy changes must reach serving within 5 minutes. Dashboards may lag by 5 minutes, and official reports by one day.
10. **Unsafe failure:** The system stops showing sensitive ads when it cannot check eligibility. Other ads continue to serve.
