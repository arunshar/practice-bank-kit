# e007: Clickstream data investigation in a notebook

**Metadata:** kind coding | topic arrays, hashing and prefix sums | role SWE | level not stated | round onsite coding, AI help allowed, length not stated | last asked Oct 2026 | 1 mention | difficulty medium

**Source:** a reported Perplexity interview (Oct 2026). The source describes the steps and gives one warm-up example. It gives no dataset, no column list and no function signatures.

## Problem

You work in your own Jupyter Notebook on your own laptop, and you may use an AI assistant. The round is a data investigation with a short warm-up.

**Warm-up:** You get topic names that look like `letters_number`. Sort them by the letters first. Names with the same letters are ordered by the number, and the number counts as an integer.

**Main task:**

1. Fetch a large `.tar` archive from an address that the interviewer gives you.
2. Unpack it next to the notebook. Inside is one JSONL file of about 2.5 GB, with one JSON object per line.
3. Load the file with pandas. One column holds damaged values, and a simple full read fails because of them. Skip that column or deal with it.
4. Look for bad data. The `event_type` column is 0 or 1, and 1 means a click. A day whose click-through rate (CTR) is unusually low is a day with bad data.
5. Work out the CTR of each day and draw it as a chart, so that the bad day is easy to see. A printed table does not satisfy the interviewer.
6. Do the same check for the other columns, with one chart for each.

The interviewer only says that the data may contain bad records and asks what you would do. You are expected to suggest a check of your own.

**Functions for practice:** The tests cover the steps with these standard-library functions. The names and signatures are ours.

- `sort_topics(names)` does the warm-up.
- `extract_jsonl(tar_path, dest)` unpacks the archive and returns the paths of its `.jsonl` files.
- `read_events(lines, drop_columns, recover_columns, report)` yields one dict per usable line and counts parsed, recovered and rejected lines.
- `recover_fields(line, columns)` reads named values out of a damaged line.
- `utc_day(timestamp)`, `daily_ctr(records)` and `missing_days(days)` give the per-day view.
- `flag_days(values, ...)` and `low_ctr_days(days, ...)` name the unusual days.
- `line_chart_svg(values, title, flagged)` draws a chart without a plotting library.
- `profile_columns(records)` and `suspicious_columns(profile)` cover the other columns.
- `without_days(records, bad_days)` returns the data without the bad days.

## Examples

**Example 1 (from the source):**

- **Input:** `aaa_2, aaa_5, aaa_10, bbb_1`
- **Output:** `[aaa_2, aaa_5, aaa_10, bbb_1]`
- An ordinary string sort gives a wrong order, because it puts `aaa_10` before `aaa_2`.

**Example 2 (ours):** The `blob` column is the damaged one. The third line has a stray quote inside `blob`, and the last line is cut off.

```text
{"timestamp": "2026-10-01T08:00:00Z", "event_type": 1, "dwell": 10, "blob": "ok"}
{"timestamp": "2026-10-01T09:00:00Z", "event_type": 0, "dwell": 12, "blob": "ok"}
{"timestamp": "2026-10-02T08:00:00Z", "event_type": 1, "dwell": 11, "blob": "a"b"}
{"timestamp": "2026-10-02T09:00:00Z", "event_type": 0, "dwell": 13, "blob": "ok"}
{"timestamp": "2026-10-03T08:00:00Z", "event_type": 0, "dwell": 90, "blob": "ok"}
{"timestamp": "2026-10-03T09:00:00Z", "event_type": 0, "dwell": 92, "blob": "ok"}
{"timestamp": "2026-10-04T08:00:00Z", "event_type": 1, "dwell": 12, "blob": "ok"}
{"timestamp": "2026-10-04T09:00:00Z", "event_type": 0, "dwell": 10, "blob": "ok"}
{"timestamp": "2026-10-04T10:0
```

- **Read:** 7 lines parse, 1 line is recovered and 1 line is rejected.
- **Daily CTR:** it is 0.5 on 1 October, 0.5 on 2 October, 0.0 on 3 October and 0.5 on 4 October.
- **Low day:** `2026-10-03`.
- **Other columns:** the mean of `dwell` is also unusual on `2026-10-03`.

## Constraints

- The JSONL file is about 2.5 GB, so a full pandas read takes minutes.
- `event_type` holds 0 or 1.
- The source gives no limits for the warm-up and does not state the number of rows, days or columns.
- The code runs on a personal laptop, and the plotting library may not be installed.

## Variants

- **Two separate problems:** a listing on the same source shows the stages as two items. One sorts topic names by prefix and numeric suffix. The other analyzes daily CTR and data quality in a large JSONL file. Only their titles were available.
- **Hand-written start:** the interviewer may not know that AI is allowed and may ask for the warm-up by hand.
- **No plotting library (ours):** draw the chart without matplotlib.

## Follow-ups

1. How would you handle the bad data in this dataset?
2. How do you see from the output which day is wrong?
3. Do any other columns have problems?

The source gives these three questions without answers.

## Assumptions

1. **Name format:** a name is one or more letters, one underscore, and one or more ASCII digits. "Letters" means `str.isalpha`, so non-English letters are allowed. Any other name raises `ValueError`.
2. **Prefix order:** prefixes compare as Python strings, so uppercase comes before lowercase.
3. **Ties:** `a_2` and `a_02` have the same number, and they keep their input order. Duplicates are kept.
4. **Time column:** the source does not name it. We call it `timestamp`, and the name is a parameter. It holds ISO 8601 text or Unix seconds.
5. **Day:** a day is a UTC calendar day, and midnight belongs to the new day. Text without an offset is UTC. Millisecond values from recent years fall outside the calendar range and raise `ValueError` instead of giving a wrong day. Unix time stored as text also raises `ValueError`.
6. **CTR:** the CTR of a day is clicks divided by rows whose `event_type` is 0 or 1. The values 1.0 and 0.0 count. The values true, "1", null and 7 do not count, and they are reported as invalid. A day with no valid row has no CTR.
7. **Kind of corruption:** the source does not describe it. We handle damaged JSON text, bad UTF-8 bytes, cut-off lines and numbers of the wrong size. A damaged line is recovered only when the key of each requested column appears exactly once and has a complete value.
8. **Unusual day:** the source gives no threshold. Let $m$ be the median of the daily values and $s$ the median distance from $m$. A day is unusual when its distance from $m$ is above zero, is strictly greater than $3.5 \cdot 1.4826 \cdot s$, and is at least 20% of $|m|$. A value exactly on the first limit is not flagged, and a value exactly on the second limit is flagged. Float rounding does not count as a difference. Fewer than 3 days give no answer.
9. **Other columns:** for each day we compare the share of missing values, the mean of the numbers, the share of present values that are not finite numbers, and the count of distinct values up to 1000. A key that is absent counts as missing.
10. **Archive:** only regular `.jsonl` files are unpacked. A damaged or cut-off archive, an archive without such a file, and a path that leaves the target folder all raise `ValueError`.
11. **Chart:** the value axis includes zero, and days without data are not drawn as zero. The function `missing_days` reports them.
