# l010: Alert monitor with a rolling count, severity histogram and next higher volume

**Kind:** coding. **Topic:** stacks, queues and monotonic structures. **Roles:** SWE, Infra Eng. **Level:** not stated. **Round:** onsite coding, 60 minutes. **Difficulty:** medium, as the source labels it. **Reported month:** Feb 2026. **Mentions:** 3 related discussions, marked as low frequency.

**Source:** a reported LinkedIn interview (Feb 2026). A full page was available. It gives the four method names, the three severity levels, the boundary rules below and two examples. An earlier listing summary was the same report, so it adds no mention.

## Problem

Alerts reach one object in time order, and they are never edited or removed. Each alert has a timestamp in whole seconds and a severity, which is `"LOW"`, `"MEDIUM"` or `"HIGH"`. Timestamps never decrease, and only one thread uses the object. Build a class `AlertMonitor` with these methods. The names are the Python spelling of the names in the source.

- `record_alert(timestamp, severity)` stores one alert.
- `report_alerts_last_15_min(now)` returns the number of alerts in the trailing 900 seconds. An alert at time `t` counts when `now - 900 <= t <= now`.
- `report_severity_distribution(now)` returns the number of `"LOW"`, `"MEDIUM"` and `"HIGH"` alerts in the current hour block. A block is 3600 seconds long and starts at a whole multiple of 3600. The current block is the one that holds the latest recorded alert.
- `detect_alert_volume_spike()` looks at the number of alerts in each minute over the last 15 minutes. It returns one entry per minute. The entry is the index of the next later minute whose number is strictly greater, or -1 when there is none.

Also write the function `next_higher_indices(volumes)`, which answers the third query for a plain list of volumes.

## Examples

**Example 1 (from the source, with one correction):** Minutes 0 to 5 have these numbers of alerts.

| minute | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| alerts | 1 | 2 | 5 | 2 | 2 | 1 |

`detect_alert_volume_spike()` returns `[1, 2, -1, -1, -1, -1]`. The source printed `[1, 2, -1, 4, -1, -1]`. Minute 3 has 2 alerts and no later minute has more than 2, so its entry is -1.

**Example 2 (from the source):** The latest recorded timestamp is 3720. The hour block is then `[3600, 7199]`. The source shows the result `{"LOW": 4, "MEDIUM": 6, "HIGH": 100}` for illustration, and it does not list the alerts behind it.

**Example 3 (ours):** These alerts are recorded in order.

| timestamp | severity |
|---|---|
| 0 | LOW |
| 30 | HIGH |
| 60 | LOW |
| 130 | HIGH |
| 140 | HIGH |
| 150 | LOW |
| 240 | LOW |

The calls then run in this order.

| call | result | reason |
|---|---|---|
| `detect_alert_volume_spike()` | `[2, 2, -1, 4, -1]` | The numbers per minute are 2, 1, 3, 0, 1. |
| `report_alerts_last_15_min(240)` | `7` | Every alert is recent. |
| `report_alerts_last_15_min(900)` | `7` | The alert at 0 is exactly 900 seconds old, so it still counts. |
| `report_alerts_last_15_min(901)` | `6` | The alert at 0 is now too old. |
| `report_severity_distribution(3600)` | `{"LOW": 4, "MEDIUM": 0, "HIGH": 3}` | The latest alert is still in the first block. |
| `record_alert(3600, "MEDIUM")` | nothing | This alert opens the second block. |
| `report_severity_distribution(3600)` | `{"LOW": 0, "MEDIUM": 1, "HIGH": 0}` | Only the new alert is in that block. |

**Example 4 (ours):** `next_higher_indices([3, 3, 1, 4])` returns `[3, 3, 3, -1]`. An equal number is not greater.

**Example 5 (ours):** On a new monitor, `report_alerts_last_15_min(50)` returns `0`, `report_severity_distribution(50)` returns all three severities with 0, and `detect_alert_volume_spike()` returns `[]`.

## Constraints

- Timestamps are integer seconds that never decrease (source).
- The severity is one of three levels, and the class is single-threaded (source).
- Up to 200,000 alerts arrive, and `record_alert` calls are mixed freely with queries (ours).
- Timestamps are at least 0. Several alerts may share one timestamp (ours).
- Volumes given to `next_higher_indices` are integers of at least 0 (ours).
- Neither `record_alert` nor the first two queries should scan the full history (ours).

## Variants

The source shows no variants. These three are ours, and all are in the tests.

1. **Questions about the past:** Build `AlertHistory` with `record_alert`, `report_alerts_last_15_min(now)` and `report_severity_distribution(now)`. Here `now` may be any time, including one before the latest alert. Alerts after `now` are ignored, also when choosing the hour block. Alerts still arrive in time order.
2. **Answers as the minutes close:** Build `VolumeStream`. The method `close_minute(volume)` takes the volume of the next minute. It returns the pairs `(earlier_minute, this_minute)` for every earlier minute whose answer has just become known, in increasing order of `earlier_minute`. The method `unanswered()` returns the minutes that still have no answer, in increasing order.
3. **No padding:** Write `next_higher_busy_minutes(timestamps)`. It takes non-decreasing timestamps and only looks at minutes that have an alert. A minute number is `timestamp // 60`. The result maps each such minute to the next such minute with strictly more alerts, or to -1. It covers every timestamp given, not only the last 15 minutes.

## Follow-ups

The first one comes from the source. The others are ours.

1. The source says each minute has at least one alert. Real data does not promise that. Should minutes without alerts be padded?
2. An alert can arrive up to two minutes late. What changes?
3. The rate rises to a million alerts per second on one host. What do you store?
4. Several threads record and query at once. How do you keep the answers correct?
5. The alerts are spread over many machines. How do you answer the three queries for the whole fleet?
6. The third query must now cover the whole history, and the stream was silent for a week. What does it cost?
7. How would you turn the third query into a useful spike detector?

## Assumptions

- **Window edge:** The window is `now - 900 <= t <= now`, which is the rule the source states. It therefore covers 901 whole seconds. Some versions of this problem exclude the old edge, so say which rule you use.
- **Hour block:** The source anchors the block on the latest recorded timestamp and calls the query time the wrong anchor. A query in a later, silent hour returns the counts of the latest block. With no alerts, all counts are 0.
- **Histogram:** All three severities are keys, with 0 when absent. The caller may change the returned dictionary without affecting the monitor.
- **Minutes:** Minute boundaries are multiples of 60 seconds. The last 15 minutes are the 15 clock minutes that end with the minute of the latest alert. The method takes no time, so it cannot use a later one.
- **Short history:** Minutes before the first alert have no entry, so the result can be shorter than 15. Index 0 is the oldest minute in the result.
- **Silent minutes:** A minute inside that range with no alerts has volume 0 and has its own entry.
- **Open minute:** The minute of the latest alert is included with its volume so far.
- **Ties:** Only a strictly greater volume counts, and the entry is -1 when there is none.
- **Clock:** All `AlertMonitor` methods that take a time share one clock, which never moves backward. An equal time is allowed, and an earlier time raises `ValueError`. The source gives the order rule for timestamps, and we apply it to query times too. `AlertHistory.record_alert` and `next_higher_busy_minutes` also raise `ValueError` for an alert that is earlier than the one before it.
- **Invalid values:** A negative or non-integer time or volume raises `ValueError`, and so does a boolean. A severity other than the three exact upper-case strings also raises `ValueError`.
- **Rejected calls:** A call that raises `ValueError` leaves the object unchanged.
