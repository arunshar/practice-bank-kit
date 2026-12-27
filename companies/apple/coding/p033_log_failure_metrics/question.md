# p033: Parse access logs and report failure metrics

**Metadata:** kind coding | topic arrays, hashing and prefix sums | role Software Engineer | level senior (from the report title) | round untagged | reported Jul 2026 (the interview took place between Apr and Jun 2026, and the trend table lists Aug 2026) | mentions 1 | difficulty untagged

**Source:** a reported Apple interview (Jul 2026). The candidate gave only a short summary. It named the four fields and asked for a validity check and the four metrics. The source page then added the exact format rules below, so the interviewer may have left those rules open.

## Problem

You receive a list of HTTP access-log lines. Decide which lines are valid, and report request metrics over the valid lines only.

A valid line has exactly four fields in this order, with exactly one space between neighbors:

```
<ipv4> <timestamp> <url_or_api> <status_code>
```

- **ipv4:** It has four decimal numbers joined by dots, and each one is from 0 to 255. A number may not start with a zero unless it is the single digit `0`.
- **timestamp:** It is a real UTC date and time written as `YYYY-MM-DDTHH:MM:SSZ`.
- **url_or_api:** It starts with `/` and holds no whitespace, so it is never empty.
- **status_code:** It has exactly three decimal digits and lies from 100 to 599.

One bad field makes the whole line invalid. An invalid line adds nothing to any metric.

Report these four values:

- `total_requests` is the number of valid lines.
- `count_4xx` is the number of valid lines with a status from 400 to 499.
- `count_5xx` is the number of valid lines with a status from 500 to 599.
- `failure_percentage` is `(count_4xx + count_5xx) / total_requests * 100` with exactly two decimals. It is `0.00` when no line is valid.

The input text holds `n` and then `n` log lines. The output is one line with the four values in the order above, separated by spaces.

## Examples

The source showed no examples. All three examples here were written for this bank.

**Example 1:** Line 4 has an octet above 255, and line 5 names 30 February. The other four lines are valid.

```
6
192.168.1.10 2026-07-01T10:00:00Z /index.html 200
10.0.0.7 2026-07-01T10:00:01Z /api/users/42 404
10.0.0.7 2026-07-01T10:00:02Z /api/orders 503
256.0.0.1 2026-07-01T10:00:03Z /api/orders 500
10.0.0.8 2026-02-30T10:00:04Z /api/orders 500
10.0.0.9 2026-07-01T10:00:05Z /old 301

output: 4 1 1 50.00
```

**Example 2:** Line 1 has two spaces after the address, line 2 has an octet with a leading zero, and line 3 has a path without `/`.

```
3
10.0.0.1  2026-07-01T10:00:00Z /a 200
10.0.0.01 2026-07-01T10:00:00Z /a 404
10.0.0.1 2026-07-01T10:00:00Z a 500

output: 0 0 0 0.00
```

**Example 3:** All three lines are valid, and 2 of 3 requests failed.

```
3
0.0.0.0 2024-02-29T23:59:59Z / 599
255.255.255.255 2026-01-01T00:00:00Z /a?x=1&y=2 400
1.2.3.4 2026-12-31T00:00:00Z /b 399

output: 3 1 1 66.67
```

## Constraints

- `1 <= n <= 100,000`
- Each log line has at most 1,000 characters.
- This bank adds one rule that the source does not state. An exact half in the third decimal rounds up, so 1 failure in 800 requests (0.125 percent) prints `0.13`.
- This bank also asks for a `ValueError` when `n` is not a positive whole number or when fewer than `n` log lines follow it.

## Variants

- **Short version (from the candidate's report):** You get a list of strings with an IP address, a timestamp, a URL or API path and a status code. Decide whether each string is a valid log. Report the number of 4xx codes, the number of 5xx codes, the failure percentage and the total number of requests. The candidate must ask for the format rules. `summarize_logs` covers this version.

The same interview had a second, separate part that asked for the API design of a voting system. This entry does not cover it.

## Follow-ups

The source lists no follow-ups. These are likely ones, written for this bank:

1. The log file is far larger than memory. What changes?
2. The logs are spread over many machines. How do you combine the results? (`merge_metrics`)
3. Report the same metrics for each URL. (`metrics_by_target`)
4. An on-call engineer wants the failure percentage over the last five minutes, updated live.
5. Many lines turn out to be invalid. What would you report about them?
6. The format changes to allow IPv6 addresses or quoted fields with spaces.

## Assumptions

- **Range edges:** Status codes 100, 400, 499, 500 and 599 are inside their ranges. Codes 099 and 600 make the line invalid.
- **Metrics values:** `FailureMetrics` raises `ValueError` when a count is negative, or when the 4xx and 5xx counts together are larger than the total.
- **Total includes every class:** Valid 1xx, 2xx and 3xx lines count in `total_requests`. Repeated identical lines each count.
- **Digits:** Only the ASCII digits 0 to 9 count as digits, in every field.
- **Letters in the timestamp:** `T` and `Z` must be uppercase, and every part must be zero-padded.
- **Time range:** Years run from 0001 to 9999. Hour 24 and second 60 are invalid, so a leap second is rejected.
- **Whitespace in the path:** Any Unicode whitespace character is forbidden. Other characters are accepted, and no percent-encoding check is made.
- **Outer spaces:** A space before the first field or after the last one makes the line invalid.
- **Line endings:** A newline or the end of the text ends a line, and one carriage return just before that point is dropped. A string passed directly to `parse_log_line` or `summarize_logs` must carry no line ending.
- **Blank and extra lines:** A blank line among the `n` logs is an invalid log. Lines after the first `n` logs are ignored.
- **Rounding:** The percentage is exact before rounding, and an exact half rounds up.
- **No upper-limit check:** The code accepts more than 100,000 lines and lines longer than 1,000 characters.
- **Per-URL grouping:** Two URLs are the same only when their text is identical, so `/a` and `/a?x=1` are separate.
