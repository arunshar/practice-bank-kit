# j053: Metric counter library design

**Metadata:** kind: system-design | topic: ML system design | roles: SWE | level: untagged (a Q1 2026 report lists a similar prompt as senior only) | round: onsite system design | difficulty: untagged | reported: Aug 2026 (last asked 2026-08-18) | mentions: 2 | frequency: low

**Source:** a reported Stripe interview (Aug 2026).

## Problem

Design a library that application services link into their own code to count things and to read those counts back. Teams will use it for event tracking, for speed checks and for the graphs on their dashboards.

The library has three jobs:

1. **Counting:** A service records that something happened, such as an API call, an error or a click.
2. **Time windows:** A caller asks how many events happened in the last minute, the last hour or the last day.
3. **Tags:** A caller attaches labels to a count, such as the server region or the status code.

**Interface to support:**

```text
void increment(String metricName)
void increment(String metricName, Map<String, String> tags)
void increment(String metricName, Map<String, String> tags, long value)

long getCount(String metricName, TimeWindow window)
long getCount(String metricName, Map<String, String> tags, TimeWindow window)
```

## Examples

```text
counter.increment("api.requests", Map.of("endpoint", "/payments", "status", "200"))
long lastMinute = counter.getCount("api.requests", TimeWindow.LAST_MINUTE)
```

The write carries two tags and the read carries none. The source prints no result. Under our assumption 2 below, the read returns 1 when this is the only event.

## Constraints

- **Speed:** Services record a lot of data, and recording must not slow the host service.
- **Memory:** State for several window lengths takes space, so the design must keep it bounded.
- **Accuracy:** The candidate decides whether counts must be exact, whether an estimate is acceptable, and when a probabilistic structure is the right tool.
- **Shipping:** The candidate decides how and when metrics go to a central store.
- **Numbers:** The source gives no write rate, no number of metrics and no tag cardinality. Ask for them, or state your own.

## Variants

The question page shows no variant. The first item below comes from a trend report, and the other two are our own additions.

1. **Distributed metric counter:** A Q1 2026 report lists a senior design question under this name. The likely change is that the count must cover a whole fleet.
2. **Exact counts (ours):** The number feeds an invoice or a hard limit, so an estimate is not acceptable.
3. **Coding version (ours):** The interviewer asks for working code for one process with a fixed window.

## Follow-ups

**Reported:**

1. How do you implement a sliding window and a tumbling window, and what does each one cost you?
2. What happens when a metric has far too many distinct tag values, such as one per user ID?
3. How does the count stay correct when many threads write at the same time?
4. How often does the library send a batch, and what happens when the send fails?
5. How do the windows behave when the system clock is slightly wrong?
6. Do you add numbers up locally first, or send every raw event?
7. How do you stop the library from crashing the application when memory fills up?
8. How does the library work with tools such as Prometheus or StatsD?

**Ours:**

9. What does `getCount` for the last day return two hours after a deploy?
10. How would you test this library?

**Where the page says to focus:** Time windows separate strong answers from weak ones, and the window state must stay bounded as time moves. Bounded memory and reliable delivery come next. The page also expects you to map your design onto Micrometer, Prometheus or StatsD.

## Assumptions

1. **Scope:** `getCount` answers for the current process. A central service answers for the fleet, and the answer covers both.
2. **Tag matching:** A read sums every series whose tags include all of the requested tags. A read with no tags therefore returns the total of the metric.
3. **Window type:** "Last minute" means a sliding 60 seconds that ends now. It does not mean the current clock minute.
4. **Accuracy:** The running total is exact while the process lives. A window may be wrong by at most the events in one edge bucket.
5. **Money:** These counts are for operations. Billing and balances use a ledger.
6. **Process size:** One process has 16 cores, a normal load of 100,000 increments per second and a peak of 1,000,000.
7. **Cardinality:** One process holds at most 10,000 series, one metric at most 1,000, and one tag key at most 100 values per metric.
8. **Memory:** The library may use at most 64 MB.
9. **Fleet:** 5,000 processes run the library, and a typical process has 2,000 active series.
10. **Freshness:** Local reads see an increment at once. Central reads may be about 15 seconds behind.
11. **Values:** `value` is zero or more. A negative value is rejected and counted as a caller mistake.
12. **Crash loss:** Losing the last 10 seconds of counts in a hard crash is acceptable.
