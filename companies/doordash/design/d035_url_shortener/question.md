# d035: URL shortener

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** virtual onsite system design | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported DoorDash interview (Oct 2026).

**What is confirmed:** The candidate reported only the topic, and found it a surprising choice. The candidate drew the design while explaining it, talked with the interviewer a great deal and received guidance. All detailed requirements and figures below are practice additions made by the source, so expect the real interviewer to set different ones.

## Problem

Design a service that turns a long web address into a short link. When somebody opens the short link, the service sends the browser to the long address.

The service must do the following:

1. It creates a short link and returns a code that no other link uses.
2. It looks up a code and answers with an HTTP redirect.
3. It lets a link have an expiry time, and it lets someone turn a link off on purpose.
4. It gives a clear error when a code is unknown, expired or turned off.
5. It allows several short links to point to the same long address.

Your design should explain the APIs, the data model, how codes are made, the storage, the cache, the expiry rules, the scaling plan and the behavior during failures. It should also explain how you stop harmful links and other abuse.

## Examples

**Sizing data from the source:**

| Quantity | Mean | Peak |
|---|---|---|
| Creations per second | about 116 | about 1,160 |
| Redirects per second | about 11,600 | about 116,000 |

Five years of creations give about 18.25 billion records before any cleanup. At an example size of 500 bytes each, the raw data is about 9.1 TB. That figure leaves out replicas and indexes.

**Behavior data written for this bank:** These cases are not from the report. The clock reads 12:00, and the codes are made up.

| Step | Request | Expected result |
|---|---|---|
| 1 | Create a link to long address A with no expiry | New code `aB3dE5gH7k` |
| 2 | Create a link to the same address again as a new request | A different code, `Zx8Yw6Vu4T` |
| 3 | Open `aB3dE5gH7k` | Redirect to long address A |
| 4 | Create a link that expires at 12:05, then open it at 12:06 | Clear "expired" error |
| 5 | Turn off `aB3dE5gH7k`, then open it | Clear "turned off" error |
| 6 | Open `Zx8Yw6Vu4T` after step 5 | Redirect still works |
| 7 | Open a code that was never issued | Clear "unknown" error |

## Constraints

- The service receives about 10 million new links per day.
- Redirects are about 100 times as frequent as creations.
- Peak traffic is about 10 times the mean.
- Link data is kept for five years by default. If a link has its own expiry time, that time decides when it stops working.
- Redirects need high availability and low latency. The source gives no numeric target for either one.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. The questions below were written for practice, and `answer.md` answers each one.

1. How would you support a custom code that the user chooses?
2. A link must stop working everywhere at the moment it is turned off. What changes?
3. One link suddenly receives half of all traffic. What happens?
4. The whole shared cache goes down at peak. What happens?
5. How would you run the service in two regions?
6. How would you count clicks for each link?
7. How would you let an owner edit the destination of a link?
8. Would you return the same code when the same long address is submitted twice?

## Assumptions

1. **Scale:** I use the source's figures, and I would confirm them with the interviewer first.
2. **Latency target:** I choose a p99 of 50 ms for a redirect, measured at the load balancer in the same region.
3. **Availability target:** I choose 99.99% for redirects and 99.9% for creation and management.
4. **Who may create:** Creation needs an account or API key. Opening a link needs no login.
5. **Who may turn a link off:** Only its owner or an internal safety operator may do so. Turning a link off is permanent in the first version.
6. **Default and longest expiry:** A link with no expiry stops working five years after creation. An owner may choose an earlier time but not a later one.
7. **Cleanup:** A record is deleted 30 days after the five-year mark. An expired or disabled link therefore reports its real state until that cleanup, and it reports "unknown" afterward.
8. **Turn-off delay:** The delay is normally under 10 seconds. I accept a worst case of about 67 seconds if a cache message is lost.
9. **Editing:** The destination of a link cannot change in the first version.
10. **Custom codes:** They are outside the first version and appear as a follow-up.
11. **Repeated requests:** A retry with the same idempotency key returns the same code for 24 hours. A new request for the same address creates a new code.
12. **Analytics:** Click counts are useful but may arrive late or lose a small share of events. They never slow a redirect.
13. **Regions:** The first version runs in one region across three availability zones. The follow-ups add a second region.
14. **Address length:** The limit is 2,048 characters, and 500 bytes is the mean record size.
