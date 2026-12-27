# x037: Audience targeting with bulk upload

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, Ads | **Level:** not stated | **Round:** not stated | **Reported:** Apr 2026 (trend guide) | **Mentions:** 1 (the guide counts 3 for one row that joins this topic with a limiter and click aggregation)

**Source:** a reported Netflix interview (Apr 2026). The guide confirms only the topic "audience targeting" and the keyword "bulk upload". The rest of the task below is the common form of this problem, and we filled it in for practice.

## Problem

Design the part of an ads platform that decides which viewers belong to an advertiser's audience.

An advertiser has its own customer list, and it uploads that list in bulk to create an audience. A campaign can then target the audience or exclude it. When a viewer reaches an ad slot, the ad server must learn which audiences that viewer belongs to before it picks an ad.

Your design should cover three paths:

1. **Bulk upload:** Take in a large file, validate it, match its rows to platform accounts, remove duplicates and show progress to the advertiser.
2. **Online lookup:** Return the audiences of one viewer with low latency on every ad request.
3. **Updates and removals:** Let the advertiser add members, remove members, replace the whole list or delete the audience.

## Examples

The source shows no examples. We made up the small case below to fix the meaning of the terms.

```text
Accounts:   A1 has email e1 and phone p1.   A2 has email e2.   A3 has email e3.

Upload to audience 77 (mode REPLACE):
  row 1: hash(e1)
  row 2: hash(p1)          the same account as row 1
  row 3: hash(e2)
  row 4: hash(unknown)     no account
  row 5: "not-a-hash"      bad format

Result: 5 rows read, 1 invalid, 4 valid, 3 rows matched, 2 distinct accounts {A1, A2}
Lookup(A1) -> [77]    Lookup(A3) -> []

Then REMOVE hash(p1): Lookup(A1) -> []
```

The final audience here is far below any sensible minimum size, so a real platform would refuse to target it.

## Constraints

- The source gives no traffic, list size or latency target. State your own numbers and get the interviewer to agree.
- The source gives no freshness rule for uploads or removals.
- The uploaded rows describe real people, so treat them as personal data even when they are hashed.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. The list below is our own set of likely questions, and answer.md answers each one.

1. An advertiser replaces a list of 50 million rows. How do you avoid serving a half-loaded audience?
2. A worker crashes in the middle of a file. What happens to the data and to the progress number?
3. An upload and a removal for the same person arrive close together. Which one wins?
4. A viewer opts out of targeted ads. How fast does that take effect?
5. How do you stop an advertiser from learning whether one person is a member of the service?
6. One huge file arrives beside a thousand small ones. How do you keep the small ones moving?
7. The membership store is down. What does the ad server do?
8. How would you add audiences defined by rules, such as "watched a comedy this month"?
9. A live event brings a very large number of ad requests at the same second. What changes?

## Assumptions

Each open point has a stated choice here.

1. **Scope:** We design upload, matching, the membership index and the lookup. Bidding, ranking, pacing and frequency caps are other systems that call ours.
2. **Identity level:** Membership is held per account, because an email or a phone number identifies an account. The ad server decides whether a profile may see ads at all, and children's profiles never receive audience targeting.
3. **File format:** The file has one SHA-256 hash of a normalized email or phone number per line. The browser tool hashes plain values before they are sent.
4. **Scale:** There are 100 million targetable accounts, 50,000 active audiences, 1 million rows in an average list and 50 million rows in the largest. The match rate is 40%. These are interview assumptions and they are not Netflix figures.
5. **Read load:** We design for 100,000 lookups per second in the busiest region.
6. **Latency:** The lookup has a p99 target of 5 ms inside a total ad decision budget of about 100 ms.
7. **Freshness:** An average list is live within 10 minutes, and the largest is live within 1 hour. A viewer opt-out takes effect within 1 minute.
8. **Consistency:** A replaced list switches as a whole in each region. Small adds and removes may appear gradually.
9. **Removal rule:** Removing any one identifier removes the account it maps to, even if another identifier also matched it. This is the cautious choice for privacy.
10. **Minimum size:** An audience needs at least 1,000 matched accounts before a campaign can use it.
11. **Technology hint:** The guide lists Redis and Kafka for the joint row. We use both, and answer.md gives the reason for each.
