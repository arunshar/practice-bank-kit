# l066: User activity collection with recent-activity queries

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, round 1 | **Reported:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). The trends report also names the question.

## Problem

Users of a product log in, open pages, click on things and like things. Design a service that records these actions as events. The service must also tell a caller what one chosen user did in a recent stretch of time, for example the past minute, hour or day.

The interviewer wants the whole path explained. Start at the API that receives events, then cover the message queue or other middleware, the storage layer and the service that answers queries.

Your answer should include:

1. The overall architecture.
2. The main data model.
3. The write path and the read path.
4. The main trade-offs in capacity planning, availability and consistency.

The candidate said that the talk centered on this end-to-end path and on how the data is stored and read back.

## Examples

An event has three required fields and one optional field:

| Field | Required | Example value (made up for practice) |
|---|---|---|
| `user_id` | yes | `U` |
| `event_type` | yes | `page_view` |
| `timestamp` | yes | `2026-09-01T10:15:30.120Z` |
| metadata | no | `{"page": "jobs"}` |

The reported query example asks for the recent activity of user `U` over the last hour.

The next example was made up for practice. User `U` has these events, and the query runs at 10:30:00.

| Time | Event |
|---|---|
| 09:20:00 | `login` |
| 09:45:00 | `page_view` |
| 10:29:20 | `click` |
| 10:29:50 | `like` |

| Window | Expected result, newest first |
|---|---|
| 1 minute | `like`, `click` |
| 1 hour | `like`, `click`, `page_view` |
| 1 day | `like`, `click`, `page_view`, `login` |

## Constraints

- Clients send events through an API.
- A query names one user and one recent time window. The reported windows are 1 minute, 1 hour and 1 day.
- Lookups by user and time range must be efficient.
- The system must handle a high rate of writes.
- The design must cover data retention and growth.
- The report gives no traffic numbers, latency targets or retention period. Ask for them or state your own.

## Variants

The sources report no variants.

## Follow-ups

The sources list no separate follow-ups. These are likely ones, written for practice:

1. How do you stop a retried event from appearing twice?
2. What happens when one account produces far more events than the others?
3. How can a user see an action immediately after taking it?
4. How do you handle events from a phone that was offline for hours?
5. How do you delete everything about one user?
6. How does the design change if callers want counts over all users?
7. How would you run it in several regions?
8. How would you add a filter on event type?

## Assumptions

- **Traffic:** The report gives none. Assume 200 million daily active users with 50 events each, and a peak of 4 times the average.
- **Event size:** Assume 300 bytes on average, and cap metadata at 1 KB.
- **Query load:** Assume 20,000 queries per second at peak.
- **Result type:** The query returns the events themselves, newest first and in pages. It does not return counts.
- **Window edges:** A window is relative to the time of the query, as in the last 60 minutes. It is not a calendar hour or day.
- **Which clock counts:** The window uses the time when the action happened. The service rejects times that are too far in the future.
- **Freshness:** An accepted event becomes visible within 5 seconds at p99. A caller can ask for read-your-writes when it needs it.
- **Retention:** The query store keeps 7 days. A cheap archive keeps 90 days for offline work.
- **Durability:** An event that the API accepted must survive the loss of one availability zone.
- **Latency:** Ingest takes at most 100 ms and a query takes at most 150 ms, both at p99 inside the service.
- **Ordering:** There is no global order. Results for one user are sorted by event time.
- **Access:** End users can read only their own activity. Internal services need an approved purpose.
