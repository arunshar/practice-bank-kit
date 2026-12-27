# p058: Log processing with real-time error and keyword counts

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** senior in the Jun 2026 report, untagged elsewhere | **Round:** phone screen and onsite system design | **Reported month:** Oct 2026 (also Jun 2026) | **Mentions:** 2

**Source:** a reported Apple interview (Oct 2026).

## Problem

A large fleet of services writes application logs all day. Design the system that collects those logs and keeps live error counts. A dashboard and an alerting system read the counts, so the counts must be correct and must arrive quickly.

The system has five jobs.

1. It accepts structured log events from the hosts. Each event carries a timestamp, a level, a service, a host and a message, and it may carry a `trace_id`.
2. It counts errors per service and per host over the last minute, the last 5 minutes and the last hour.
3. It answers dashboard queries over those counts in less than a second.
4. It raises an alert when the error rate of a service passes a threshold that a user has set.
5. It keeps raw logs for a configurable time, such as 7 days, so engineers can debug. It keeps the rolled-up counts for longer.

Full-text search, log parsing languages, security audit and tenant isolation are out of scope unless the interviewer brings them in. Plan for a 60-minute discussion.

## Examples

The examples below are data for private study.

**Log event fields:**

| Field | Meaning |
|---|---|
| `event_id` | UUID or Snowflake ID |
| `timestamp` | Event time, ISO8601 with milliseconds |
| `ingest_timestamp` | Time when the ingest service received the event |
| `service` | For example `checkout-api` |
| `host` | For example `checkout-api-7f3b` |
| `level` | DEBUG, INFO, WARN, ERROR or FATAL |
| `message` | Free text |
| `trace_id` | Optional |
| `attributes` | Key-value map |

**Ingest call:**

```text
POST /v1/logs
X-Agent-ID: <host_id>
Content-Encoding: gzip

{"events": [{
  "timestamp": "2026-03-23T12:05:11.382Z",
  "service": "checkout-api",
  "host": "checkout-api-7f3b",
  "level": "ERROR",
  "message": "payment gateway timeout",
  "trace_id": "abc123",
  "attributes": {"customer_id": "...", "latency_ms": 5000}
}]}

202 Accepted
{"accepted": 128, "rejected": 0}
```

**Count query:** `service` and `host` are optional. `granularity` is `minute`, `five_minute` or `hour`.

```text
GET /v1/metrics/errors?service=&host=&start_time=&end_time=&granularity=

200 OK
{"series": [{
  "service": "checkout-api",
  "host": "checkout-api-7f3b",
  "buckets": [
    {"window_start": "2026-03-23T12:05:00Z", "count": 42},
    {"window_start": "2026-03-23T12:06:00Z", "count": 51}
  ]
}]}
```

**Alert rule:** service `checkout-api`, a threshold of 100 errors, a 60-second window and a notification channel (Slack, PagerDuty or email). Users can create, list and delete rules.

**Keyword count (constructed for this bank, for the keyword variant):** The keywords are `timeout` and `error`. The record text is `error timeout error Error timeout,`. The counts are `error` = 2 and `timeout` = 1. `Error` has a different case, and `timeout,` is a different token because of the comma.

## Constraints

The reports give only a short prompt. The figures below are practice figures from the question page, so confirm them with the interviewer.

- **Scale:** The peak is 1 million or more events per second. The fleet has hundreds of thousands of hosts and tens of thousands of services.
- **Average load:** The average is about 300,000 events per second at about 500 bytes per event.
- **Freshness:** An error must appear in the counts and trigger alerts within 5 seconds.
- **Availability:** The ingest path is available 99.9% of the time. Dashboards may degrade, but they must not stop the pipeline.
- **Durability:** The ingest path never loses logs silently. Loss during an outage is acceptable only when it can be detected and has a known limit.
- **Query latency:** Dashboard queries return in under 500 ms at p95.
- **Query load:** Dashboards send about 100 to 1,000 queries per second. There are about 10,000 alert rules, each checked every 30 seconds.
- **Priority:** Ingest availability and low delay matter more than strong consistency. A small count error that lasts a few seconds is acceptable.

## Variants

1. **Keyword counting (phone round, Oct 2026):** The candidate first solves two easy to medium coding problems. The candidate then designs a distributed log system that counts keywords. The report states nothing more about the design. The practice version adds these requirements, which the report does not confirm.
   - Each record has a unique `event_id`, an event time, a service name and text.
   - The keywords are configured in advance, and there are at most 1,000 of them.
   - The system splits text on whitespace and compares whole tokens with case sensitivity. It counts every occurrence, so one record can add more than one.
   - A query returns the total for one keyword over the event-time range `[start, end)`. It can be limited to one service.
   - Records can arrive twice, out of order or late.
   - An answer covers the data processed so far and says how far processing has reached. Late records can change an earlier answer.
   - The peak is 1 million records per second at 1 KB each. Raw logs stay 7 days, and aggregates stay 30 days.
   - The candidate explains the architecture, partitioning, counting, queries, duplicates, late data, recovery and hot keys.
2. **General logging system (senior onsite, Jun 2026):** The prompt is to design a logging system. The discussion goes deep on the ingestion pipeline, storage design, reliability and scaling.

## Follow-ups

1. How do you scale the system? Name the bottleneck at each stage.
2. How do you reduce the delay from a log line to a count and to an alert?
3. Why put a durable log such as Kafka in front of the count store? Why not write to the store directly?
4. Why is an existing metrics product not enough by itself?
5. How do you handle old services that write unstructured text?
6. Can you promise exactly-once counting, and what does it cost?
7. What happens when one service or one host suddenly sends far more logs than the others?
8. How do you answer an exact keyword total when the range starts or ends inside a bucket?
9. What happens to a record that arrives hours late?

Items 1 and 2 are the two follow-ups that the question page names. Items 3 to 6 restate its deep-dive topics as questions. Items 7 to 9 come from the topics in the keyword variant and the scaling discussion.

## Assumptions

1. **Errors:** An error is an event with level ERROR or FATAL.
2. **Daily volume:** The question page gives two raw volumes, about 13 TB per day and 50 TB per day. This bank uses 13 TB, because 300,000 events per second at 500 bytes produces that number.
3. **Rolling windows:** The prompt asks for rolling windows. The design stores small fixed buckets and adds up the most recent ones. Dashboard windows move in steps of 10 seconds, and alert windows move in steps of 1 second.
4. **Error rate:** The sample rule holds a count per window. The design supports that count and also a ratio of errors to all events.
5. **Clock for counts:** Counts use event time. The ingest service corrects timestamps that lie in the future.
6. **Event identity:** The host agent assigns the identity before the first send. An ID added at ingest would change on a retry, so it could not reveal a duplicate.
7. **Late data:** The live job accepts data up to 1 hour late. A correction job uses the raw archive for older data, up to the 7-day retention limit.
8. **Hosts:** The fleet has 500,000 hosts and 50,000 services, which form about 1 million active (service, host) pairs.
9. **Error share:** About 1% of events are errors on a normal day, and the share can reach 20% in an incident. This is a planning guess.
10. **Region:** The design covers one region with three availability zones.
11. **Privacy:** Agents remove known secrets before sending, and access to raw logs is limited by service.
