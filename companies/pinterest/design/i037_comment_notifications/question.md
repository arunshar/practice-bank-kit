# i037: Design a comment notification service for Pin owners

**Metadata:** kind system-design | topic ML system design | roles SWE | level not tagged | round onsite system design, rehearse for 45 minutes | reported Jul and Aug 2026 | mentions 2 | difficulty medium | frequency low

**Source:** a reported Pinterest interview (Aug 2026). A trend listing also counts a July 2026 report, but it gives only the title and the keywords notification and fan-out.

## Problem

People leave comments on Pins. Build the service that tells the owner of a Pin, by push notification, that someone else has commented.

On a normal Pin, every comment may trigger its own push. A Pin that goes viral breaks that rule, because its owner would receive far too many pushes. For such a Pin, the service must combine many comments into one notice. It must also limit how many notifications any one person receives.

The product rules are yours to define. Your design should settle these points:

1. Define what makes a Pin count as viral.
2. Define where one combined notice ends and the next one begins.
3. Set the limit for each recipient, and say whether it covers one Pin or all of that person's Pins together.
4. Explain what happens when a viral Pin calms down and single-comment pushes can start again.

## Examples

The source gives no sample data. The cases below were made for this bank, and they describe behavior without fixing any thresholds.

| Case | Input | Expected result |
|---|---|---|
| Quiet Pin | Pin `p1` gets 3 comments, spread over one hour | The owner gets 3 separate pushes. |
| Viral Pin | Pin `p2` gets 30,000 comments in 10 minutes | The owner gets a few pushes, and combined notices cover the rest. |
| Repeated event | The queue delivers comment event `e7` twice | The comment is counted once and causes at most one notice. |
| Own comment | The owner comments on their own Pin | The owner gets no push. |
| Many quiet Pins | An owner has 20 Pins, and each one gets a comment in the same 10 minutes | The recipient limit still has a defined effect. |

## Constraints

- The recipient is the Pin owner, and the trigger is a comment from another user.
- The delivery channel is push.
- One push per comment is acceptable only under ordinary activity.
- The total number of notifications that a recipient gets must be limited.
- The source gives no traffic, latency, retention or threshold numbers.

## Variants

- **Viral Pin version (Aug 2026):** This is the full problem above.
- **General in-app version:** The prompt asks for an in-app notification service and leaves out the viral Pin details. The source advises you to keep the basic path of creating and delivering a notification separate from the combining policy, so that you can explain either version.
- **Rate limiter in the same loop:** A separate question about rate limiting can appear in the same onsite. Keep the limit that protects a person's attention apart from the throttling that protects servers.

## Follow-ups

The source raises these points:

1. The mode switches while comments are already waiting in a combined notice. What happens to them?
2. Single pushes are waiting to be sent when the Pin becomes viral. Do they join the first combined notice?
3. Walk through the switch in both directions. How do you stop the mode from flipping back and forth?
4. Follow four cases through your design: a repeated event, a delivery that is retried, a Pin that turns viral, and a Pin that calms down. How many notifications does the user see in each case?

These follow-ups were written for this bank as practice:

5. One Pin receives 1,000 comments per second. Which part of the system becomes hot?
6. A commenter deletes a comment before the combined notice goes out. What does the owner see?
7. The push provider is down for 30 minutes. What does the owner get afterward?
8. An owner has eight viral Pins at the same time. What do they receive?
9. A Pin stays viral for a whole day. Does your policy still behave well?
10. How would you choose better thresholds after launch?

## Assumptions

Each open point has one stated choice. The numbers are assumptions for practice, so say them aloud and confirm them.

- **Volume:** There are 50 million comments per day, the peak is 5 times the average, and one Pin can reach 1,000 comments per second.
- **Eligible comments:** Owners write 10% of the comments on their own Pins, and those cause no notice. At most 70% of the other comments belong to owners who allow push.
- **Viral rule:** A Pin enters aggregate mode at the 6th eligible comment within the last 10 minutes. The threshold is low because the rule protects the owner's attention.
- **Return rule:** A Pin returns to individual mode when a combined notice closes and the last 10 minutes hold 2 comments or fewer. If no notice is open, the next comment makes the same check on arrival and counts itself.
- **Aggregate boundary:** A combined notice closes 30 minutes after its first comment, or after 10 minutes with no new comment, whichever comes first.
- **Cap scope:** The cap covers all of a recipient's Pins. It allows 12 pushes in any 60 minutes and 40 in any 24 hours.
- **Shared budget:** Single and combined notices use the same budget. Single notices may use only the first 10 hourly and 30 daily slots, so the rest stay free for combined notices.
- **Over the cap:** Comments that find no free slot join one digest for the recipient. They are not dropped.
- **Pending single pushes:** A single push that no worker has claimed joins the combined notice when the mode switches.
- **Devices:** One notice uses one slot, even when the owner has several devices.
- **In-app list:** Every eligible comment appears in the in-app list at once. The cap applies only to push.
- **Latency:** A single push reaches the push provider within 10 seconds at p99.
- **Out of scope:** Replies, mentions, spam detection and the comment service itself are outside this design.
