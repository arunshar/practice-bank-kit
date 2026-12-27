# s104: URL shortener with a write spike

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite system design, 60 minutes, also seen in Hiring Events and virtual onsites | **Reported month:** Jun 2026 | **Mentions:** 3 | **Frequency:** low | **Difficulty:** medium

**Source:** a reported Microsoft interview (Jun 2026). The trend guide counts one report between May and November 2026.

## Problem

Design a service that turns long web addresses into short ones and sends visitors from the short address to the long one. The service is used worldwide. It must also survive a sudden burst of new links without losing any of them.

The service has two required operations:

- `create(long_url, optional_expiry, optional_custom_alias)` returns a short URL.
- `redirect(short_url)` answers with a 302 that points to the long URL.

Two more features are optional:

- Analytics report the number of clicks and where the clicks came from.
- An admin dashboard lets staff view and manage links.

## Examples

The source shows no examples. The case below was made up for practice, and the clock reads 12:00.

```text
create("https://example.com/docs/a?x=1")                        -> https://short.example/k3Rt9Qa
create("https://example.com/sale", expiry=12:05, alias="sale-2026") -> https://short.example/sale-2026
create("https://example.com/other", alias="sale-2026")            -> error: the alias is taken

open https://short.example/k3Rt9Qa            -> 302 to https://example.com/docs/a?x=1
open https://short.example/sale-2026 at 12:04   -> 302 to https://example.com/sale
open https://short.example/sale-2026 at 12:06   -> error: the link has expired
open a code that was never issued             -> error: the link is unknown
```

## Constraints

One Hiring Event round stated these numbers:

| Item | Value |
|---|---|
| Creates | 1 million per day |
| Redirects | 1 billion per day, or about 1,000 redirects for each create |
| Redirect latency | p99 under 100 ms |
| Availability | at least 99.99%, across several regions worldwide |
| Write burst | up to 1,000 creates per second, with none dropped |

## Variants

1. **Plain high-level design:** The interviewer asks for the classic design with no special load.
2. **Higher scale with a write spike:** This version uses the numbers above. It is the main subject of `answer.md`.
3. **High-level design, low-level design and code in one phone screen:** The candidate designs the service at both levels and then writes working code for the core component in HackerRank. The interviewer next shows code that an AI tool generated for the same design, and the candidate looks for its bugs. The source suggests checking for code collisions, missing validation, a cache that disagrees with the store, expiry mistakes, and creates that are not idempotent.

## Follow-ups

The source reports the first three questions or expects them. The rest were written for practice.

1. How do you guarantee that every create is processed and none is dropped?
2. What happens when creates jump from 300 to 1,000 per second?
3. Why do you return 302, and when would you return 301?
4. What does a visitor see if they open a link before the worker has saved it?
5. What happens to creates and redirects when a whole region fails?
6. How do custom aliases stay unique across regions?
7. How do you count clicks and countries without slowing the redirect?
8. What does the admin dashboard need?
9. Should two creates for the same long URL return the same code?
10. How would you simplify the design if the write burst did not exist?

## Assumptions

These choices settle the points that the source leaves open. State them aloud, because the interviewer may change them.

1. **Meaning of "none dropped":** Every create that received a success reply survives the loss of one machine or one zone. Every other create receives a clear error that is safe to retry. No request disappears silently.
2. **Normal peak:** Redirects peak at five times the average. The burst of 1,000 creates per second can last ten minutes, and it can all land in one region.
3. **The 300 per second figure:** One million creates per day is only about 12 per second on average. I treat 300 per second as a busy period that comes before the burst.
4. **Retention:** A link lives for five years unless the caller sets an earlier expiry.
5. **Record size:** One stored link takes about 500 bytes, which is the source's figure. The longest accepted URL is 2,048 characters.
6. **Mutability:** The destination never changes after creation. Staff or the owner can only disable a link.
7. **Read after create:** A new link works in its own region as soon as the create call returns. Another region may need one extra network trip.
8. **Regions:** Three regions serve traffic, and each one has three availability zones.
9. **Create latency:** The source gives no target. I choose a p99 of 300 ms for a generated code.
10. **Same long URL:** Two separate creates give two codes. A retry with the same idempotency key gives the first code again.
11. **Aliases:** An alias has 4 to 32 characters and may never have exactly 7, because generated codes have exactly 7.
12. **Analytics:** Counts may be slightly low. Analytics must never slow or block a redirect.
