# f077: Audit log service with per-account queries

**Metadata:** kind system-design | topic ML system design | role SWE | level not stated | round onsite system design, 60 minutes | reported Jun 2026 | mentions 1 | difficulty medium | reported frequency one report | source: a reported Snowflake interview (Jun 2026)

## Problem

A cloud product records what happens inside each customer account. Design the service that stores these audit events and lets the users of an account search them.

1. **Record events:** Activity in an account creates audit events. The service must keep them as a transaction log that only grows by appending.
2. **Query events:** A user asks for the audit events of the account that the user belongs to. These account-level lookups must be fast.
3. **Protect events:** The read path must check authorization. A user must never be able to read the audit log of a different account.
4. **Design the storage:** Describe how you store the transaction log, and which indexes answer the queries.
5. **Scale it:** Explain what changes when the number of events grows and when the number of accounts grows.

The discussion centers on log storage, on scaling both the write path and the query path, and on low latency for queries within one account.

## Examples

The source gives no sample events or queries. The two cases below were written for this bank to make the task concrete.

| Case | Input | Expected result |
|---|---|---|
| Own account | A user of account A asks for events from the last 24 hours | The service returns the events of account A only, newest first, one page at a time |
| Other account | The same user changes the request to name account B | The service returns no data from account B, and it records the attempt |

## Constraints

- The log is append-only in style.
- Queries within one account need low latency.
- Authorization belongs to the read path.
- The design must handle growth in both log volume and account count.
- The source gives no traffic, retention, latency or freshness numbers. The candidate must propose them.

## Variants

The source reports no variants.

## Follow-ups

The source lists these as deep dives to prepare. It does not say that the interviewer asked each one.

1. How do you shard one very active account whose events would fill a shard?
2. How do you backfill or replay the query index from the append-only log?
3. What happens when the index falls behind the log, and what does the user see?
4. Must a query return an event that was written a moment ago?

The source also advises raising three topics even if nobody asks. They are immutable storage, a deletion policy, and metadata that makes tampering visible.

## Assumptions

Each item settles a point that the source leaves open.

- **Volume:** There are 100,000 accounts and 1 billion events a day. The peak is five times the average.
- **Skew:** The largest account produces 5% of all events.
- **Event size:** One event is about 1 KB before compression.
- **Retention:** The latest 90 days are in a fast index. Everything is kept for 7 years, unless a contract sets another period.
- **Latency:** A page of 100 events from the fast index takes under 200 ms at p99. Older data may take several seconds.
- **Freshness:** An accepted event becomes searchable within 10 seconds at p99. A caller can also wait for one specific event.
- **Delivery:** The log may receive duplicates, but it must not lose an accepted event. The query result shows each event once.
- **Ordering:** Results are sorted by event time and then by event ID. The service promises no order between events with the same timestamp.
- **Filters:** Users can filter by time, actor, action and resource. Free-text search inside the metadata is out of scope.
- **Who may read:** Only users with an audit reader role in the account may query. An ordinary user of the account may not.
- **Region:** Each account has one home region, and its events stay there.
