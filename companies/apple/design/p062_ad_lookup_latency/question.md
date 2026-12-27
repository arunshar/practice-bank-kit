# p062: Lower the read latency of an ad lookup service

- **Kind:** system-design
- **Topic:** ML system design
- **Roles:** software engineer, Ads
- **Level:** staff
- **Round:** technical screen of about 45 minutes. It was booked as coding, then renamed system design, and it ran like a hiring manager round.
- **Reported month:** Sep 2026
- **Mentions:** 1
- **Source:** a reported Apple interview (Sep 2026)

## Problem

You own the lookup endpoint of an online ads service, and it takes a lot of read traffic. A caller passes one `ad_id`. The response must hold four things: the ad's own details, facts about its advertiser, its targeting setup and its delivery status.

Today the data lives in a normalized relational database. Ads, advertisers and targeting settings each have their own table, so every request runs several joins. Reads get slower as traffic rises.

Propose a plan that brings read latency down. Your answer should cover these five points:

1. Say which data you would denormalize, and show the data model that results.
2. Explain how you would add caching. Cover the keys, the values, the layers and the rules for invalidation.
3. Explain how the cache catches up with the database after an ad or an advertiser is edited.
4. Explain what happens on a cache miss, on a stampede for one key, when many entries fail together (an avalanche), and when one key is very popular.
5. Name the metrics that would prove the gain, and state the main trade-offs.

## Examples

The starting tables look roughly like this. The dots mark columns that nobody specified.

```text
ads(ad_id, advertiser_id, status, title, ...)
advertisers(advertiser_id, name, tier, ...)
targeting(ad_id, targeting_json, ...)
```

A lookup for ad `123` should return its title, its status `ACTIVE`, its advertiser (`45`, `Example Inc.`, tier `premium`) and its targeting settings.

## Constraints

- The prompt gives no full schema, no traffic numbers, no latency target and no consistency rule. You are expected to state your own assumptions.
- The access pattern is a point read by `ad_id`. The prompt does not ask for search or listing.
- The technical part lasted only about 15 minutes, after about 30 minutes of behavioral questions. Plan a short version of the answer.

## Variants

- **As reported:** The interviewer and candidate discussed how to improve the database design of a real project so that reads get faster. The discussion came down to denormalization and caching. The report does not name the project or say whose it was.
- **As expanded:** The ad service framing above is a later reconstruction of that short report. Treat its details as practice material and not as confirmed interview wording.

## Follow-ups

The source shows no follow-up questions. The numbered ones below are practice follow-ups written for this bank.

1. A very large advertiser changes its name. How do a million ad records catch up?
2. A paused ad must stop within two seconds. What changes in your design?
3. A user edits an ad and reloads the page. How do you make sure that they see their own edit?
4. The whole distributed cache goes down at peak. What do callers see?
5. Should the cache key contain the version of the ad?
6. How do you move live traffic to the new read path without returning wrong data?
7. What would you do if you had one week and could not add any new system?

**Reference data (this part gives away the approach):** The source's sample solution used the record and key below.

```json
{
  "ad_id": "123",
  "version": 481,
  "status": "ACTIVE",
  "title": "...",
  "advertiser": {"id": "45", "name": "Example Inc.", "tier": "premium"},
  "targeting": {"...": "..."},
  "updated_at": "..."
}
```

```text
ad-view:{ad_id}:{version-or-schema-version}
```

## Assumptions

The first four choices follow the source's sample solution. The rest are this bank's choices, because the prompt leaves them open.

1. **Read and write mix:** Reads outnumber writes by about 100 to 1.
2. **Payload:** Most callers need the full record, so one assembled value is the right unit to cache.
3. **Staleness:** Descriptive fields may be a few seconds old. The target is 10 seconds for 99% of edits.
4. **Delivery status:** Status must spread faster than descriptive fields. The target is 2 seconds for 99% of changes.
5. **Traffic:** The endpoint serves 50,000 requests per second on average and 200,000 at peak.
6. **Data size:** There are 50 million ads, of which 10 million can currently be served. There are 1 million advertisers, and one assembled record is about 4 KB.
7. **Latency target:** Server-side p50 is under 2 ms and p99 is under 10 ms at peak.
8. **Fan-out:** An average advertiser has 50 ads, and the largest has about 1 million.
9. **Ownership:** An ad has one targeting row and never moves to another advertiser.
10. **Region:** The first design covers one region with several zones.
11. **Money safety:** This service informs callers about status. The billing and budget system keeps the final say on spend.
