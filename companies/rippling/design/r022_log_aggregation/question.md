# r022: Logging and log aggregation system

**Metadata:** kind: system-design | topic: ML system design | roles: not shown | level: not shown | round: not shown | difficulty: untagged | reported: Aug 2026 (two reports) | mentions: 2, counted from 7 May to 3 Nov 2026

**Source:** a reported Rippling interview (Aug 2026). The source gives only the title, the count and three keywords, which are ingestion, aggregation and storage. The task list below is our standard form of the problem, and the answer is original work.

## Problem

**What was reported:** The candidate had to design a logging and log aggregation system. The keywords say that the discussion covered how logs enter the system, how they are aggregated and how they are stored. Nothing else about the prompt is shown.

**Practice form (our reconstruction):** A software company runs many services on many hosts, and every service writes logs. Engineers can no longer log in to each host to read files. Design one platform that collects all the logs and makes them useful.

1. **Ingestion:** Every host sends its log events to the platform. A slow or broken platform must never slow down the services themselves.
2. **Aggregation:** The word has two meanings, and the design covers both. The platform gathers logs from all hosts into one place. It also turns raw logs into counts, such as errors per service per minute.
3. **Storage:** The platform keeps raw logs for a set time and then deletes them. The cost must stay reasonable.
4. **Search:** An engineer filters logs by time range, service, level and field values, and searches for words in the message. Results come newest first, one page at a time.
5. **Live tail:** An engineer can watch the new logs of one service as they arrive.
6. **Alerts:** A user can set a rule on the counts, and the platform sends a notification when the rule holds.

Draw one complete path for a write and one for a read. Then go down to the table schemas and the query path.

## Examples

The source shows no examples. We made up the data below for practice.

**Input events:**

| # | time (UTC) | service | host | level | message | trace_id |
|---|---|---|---|---|---|---|
| 1 | 12:05:01.100 | payroll-api | p-1 | INFO | run started | t1 |
| 2 | 12:05:02.300 | payroll-api | p-2 | ERROR | bank gateway timeout | t2 |
| 3 | 12:05:02.900 | auth | a-1 | ERROR | token expired | t3 |
| 4 | 12:05:40.000 | payroll-api | p-1 | ERROR | bank gateway timeout | t4 |
| 5 | 12:06:10.500 | payroll-api | p-2 | ERROR | database timeout | t5 |

**Search:** service = `payroll-api`, level = `ERROR`, word = `gateway`, time from 12:05:00 to 12:07:00.

```text
events 4 and 2, in that order (newest first)
```

**Counts:** errors per service per minute.

| service | minute | errors |
|---|---|---|
| payroll-api | 12:05 | 2 |
| payroll-api | 12:06 | 1 |
| auth | 12:05 | 1 |

**Retry:** Host p-2 sends event 5 again because the first reply was lost. The search results and the counts must not change.

**Alert rule:** more than 1 error from `payroll-api` in one minute. The rule holds for 12:05 and does not hold for 12:06.

## Constraints

- The source gives no traffic, retention or latency figures. Ask for them, or state your own numbers as the assumptions below do.
- Writes far outnumber reads.
- The platform must keep accepting logs when search, alerts or storage are down.
- Logs may contain personal data by mistake, so access control and redaction belong in the design.
- Most Rippling rounds last 60 minutes, and design is drawn on the HackerRank whiteboard.

## Variants

The source shows no variants. Prepare a short adjustment for each of these, which are ours.

1. **Counts first:** The interviewer cares about live error counts and alerts, and text search is out of scope.
2. **Customer-facing logs:** Each customer company can search its own logs, so tenants need hard isolation.
3. **Audit log:** Every record matters, nothing may be lost or changed, and retention lasts for years.
4. **Small scale:** The company has 50 hosts and one engineer to run the platform.

**Related questions in this bank:** r005 asks for a logger class in code. r020 asks for a user behavior and metrics platform. Each is a separate question.

## Follow-ups

The source shows no follow-ups. These are likely ones, and we wrote them.

1. What happens to the logs when your message queue is down?
2. How do you avoid duplicate logs and wrong counts after a retry?
3. Why not put everything into Elasticsearch?
4. One service suddenly logs 100 times more than usual. What happens?
5. How do you search 30 days of logs?
6. How do you handle logs that arrive late or carry a wrong clock?
7. How do you delete the data of one person or one customer?
8. How do you find all logs of one request across services?
9. How do you cut the cost in half?
10. What changes at ten times the traffic?

## Assumptions

Every choice below is ours, and `answer.md` uses it.

1. **Users:** The platform is internal. About 1,000 engineers use it, and their teams own the services.
2. **Fleet:** There are 20,000 hosts and 2,000 services in one region with three zones. A host runs three services on average.
3. **Traffic:** The average is 400,000 events per second, and the peak is 1.2 million. An event has 500 bytes on average.
4. **Shape:** Events are structured, with a time, service, host, level, message, optional trace id and extra fields. Plain text lines are accepted and get the level UNKNOWN.
5. **Freshness:** An event can be found by search within 10 seconds at the 99th percentile. Live tail takes about 2 seconds.
6. **Search speed:** A search over one hour of one typical service takes under 2 seconds at the 99th percentile. A search over many days may run as a background job.
7. **Alert delay:** A rule fires within 30 seconds of the event that makes it true.
8. **Loss:** An acknowledged event survives the loss of one zone. An event on a host that dies before sending can be lost. The platform reports every deliberate drop.
9. **Duplicates:** Delivery is at least once, and the platform removes repeats that come from retries.
10. **Order:** Events of one service on one host keep their order. Search sorts by event time, and there is no order guarantee across hosts.
11. **Retention:** Normal logs stay 30 days, and the newest 7 days are on fast disks. A small audit class, 1% of the volume, stays one year.
12. **Out of scope:** Metrics from hosts, full trace storage and automatic repair are separate systems.
13. **Regions:** We design one region first. A follow-up covers more.
