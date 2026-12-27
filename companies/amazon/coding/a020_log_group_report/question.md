# a020: Log aggregation and group-by report

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer (SWE) | **Level:** not given | **Round:** onsite coding, 45 minutes | **Reported month:** Mar 2026 | **Difficulty:** medium | **Mentions:** 3

**Source:** a reported Amazon interview (Mar 2026). The full question page was available. It reports a low frequency and a last asking date of 25 March 2026. It leaves the line format and the key fields vague on purpose, so you are expected to ask about them. The five-field format, the function names, the limits and most examples below are mine.

## Problem

The interviewer's version is short and vague. You get a list of log entries, as text or as parsed records. Parse them, combine them into groups and return a sorted report. Removing repeated event ids, grouping by user and keeping the top `k` in each category are named as examples. The rest of this section is the concrete version that this folder tests.

A service writes one text line for each event. Read the raw lines, combine them into groups, and return a sorted report.

Each valid line has exactly five fields separated by whitespace:

```
timestamp event_id user category amount
```

- `timestamp` and `amount` are whole numbers of zero or more.
- `event_id`, `user` and `category` are any text without whitespace.

The service sometimes writes the same event twice, so an `event_id` can appear on many lines. Each event must count once. Some lines are damaged, and the report must ignore them.

Write `build_report(lines, k)`. For every category, find each user's number of events and total amount. Keep the `k` users with the largest totals in that category. Return a list of `ReportRow(category, user, events, total)` in this order:

1. The category goes from smallest to largest in text order.
2. Within a category, the total goes from largest to smallest.
3. When totals tie, the smaller user name comes first.

Also write `parse_line(line)`, which returns a `LogEntry(timestamp, event_id, user, category, amount)`, or `None` for a line that is not valid.

## Examples

### From the source

The source gives two small examples. They use simpler records than the five-field lines.

Keep only the most recent record of each event id. Each pair is `(event_id, timestamp)`.

```
input:  [("e1", 10), ("e2", 12), ("e1", 15)]
output: [("e1", 15), ("e2", 12)]
```

Count each user's actions. Each line is `user action`.

```
input:  ["u1 click", "u1 view", "u2 click"]
output: {"u1": {"click": 1, "view": 1}, "u2": {"click": 1}}
```

### Mine

All the examples below are mine.

The first log has six valid lines, one repeated event and one damaged line:

```
100 e1 ana search 5
101 e2 bob search 7
102 e1 ana search 5
103 e3 ana search 4
104 e4 cal search 7
105 e5 bob checkout 2
disk error, line lost
```

`build_report(lines, 2)` returns these rows:

| category | user | events | total |
|---|---|---|---|
| checkout | bob | 1 | 2 |
| search | ana | 2 | 9 |
| search | bob | 1 | 7 |

Event `e1` counts once, so the total for `ana` is 9. The users `bob` and `cal` tie at 7, and `bob` comes first by name.

| Input | k | Output |
|---|---|---|
| no lines | 3 | `[]` |
| `7 e1 ana search 0` | 1 | one row: search, ana, 1 event, total 0 |
| `1 e1 ana search -5` | 1 | `[]`, because the amount is not valid |

## Constraints

The source gives no limits. These are mine.

- There are $0 \le n \le 10^6$ lines, and they arrive in stream order.
- `k` is an integer of at least 1. It can be larger than the number of users in a category.
- A valid timestamp or amount has 1 to 18 digits.

## Variants

### Named by the source

1. **Aggregate and sort:** Group the entries by a key such as the user or the event type. Sort the groups by count or by how recent they are. Write `summarize_groups(lines, group_by, sort_by)`, where `group_by` is `"user"` or `"category"` and `sort_by` is `"count"` or `"recent"`. It returns `GroupRow(name, events, last_seen)` rows. Write `count_by_user(logs)` for the two-field example.
2. **Keep the most recent entry:** `keep_latest(events)` takes `(event_id, timestamp)` pairs and returns one pair for each id, the one with the largest timestamp.
3. **Rollback and audit:** The caller may also want to see old versions of an event and undo the latest write. Write `EventHistory()` with `add(event_id, timestamp, value)`, `current(event_id)`, `rollback(event_id)` and `history(event_id)`.

### Mine

4. **Report per user:** `summarize_by_user(lines)` returns one `UserRow(user, events, total)` for each user over all categories. The largest total comes first, and ties go by user name.
5. **Rank by activity:** `build_report_by_events(lines, k)` ranks the users in a category by their number of events. Ties go by user name, and the total does not break a tie.
6. **Corrections:** A repeated `event_id` is now a correction, and the line with the largest timestamp is the true one. A correction may change any field. Write `build_report_latest(lines, k)`.
7. **Time range:** `build_report_between(lines, k, start, end)` reports only events with `start <= timestamp < end`.

## Follow-ups

### Raised by the source

1. **Input too large for one machine:** How do you produce the counts when the log does not fit on one machine? Write `split_counts(logs, parts, hot_users)`, which returns one `count_by_user` table per machine, and `merge_counts(tables)`, which adds them up.
2. **One very busy key:** One user produces most of the lines. What goes wrong, and what do you change? A name in `hot_users` marks such a user.
3. **Damaged input:** What do you do with malformed lines and missing fields?
4. **Negative counts:** A line reports a negative number. What should happen?
5. **Time zones:** Timestamps now arrive as text such as `2026-03-25T10:00:00+05:30`. Write `to_epoch_seconds(text)`, which returns whole seconds since 1970-01-01 UTC.
6. **Ties and output shape:** How are ties ordered, and is the answer a flat list or a nested map?

### Mine

7. **Live stream:** Lines arrive without end, and a caller may ask for the report at any moment. Write `LiveReport(k)` with `add(line)` and `report()`.
8. **Limited memory for repeats:** You cannot remember every `event_id` forever. Repeats arrive close to the original, and timestamps never go down. Write `build_report_short_memory(lines, k, window)`, which only has to catch repeats that arrive within `window` time units.
9. **Data quality:** How would you know that the report silently lost data? Write `check_quality(lines)`, which returns `Quality(kept, repeated, damaged, blank)`.
10. **A file larger than memory:** The full report of the base problem must come out exact, repeats removed, from a file that does not fit in memory. How?
11. **Many machines:** The log is spread over many machines. Can each one send only its own top `k`?

## Assumptions

- **Repeated events:** The first valid line for an `event_id` wins, and later lines with that id are ignored even if their other fields differ. A damaged line does not use up its `event_id`.
- **Scope of an id:** An `event_id` is unique over the whole log, across all users and categories.
- **Damaged lines:** A line is damaged when it does not have exactly five fields, or when a number field is anything other than 1 to 18 of the ten ASCII digits. Signs, decimal points and digits from other scripts are damaged. The report skips such lines and does not fail.
- **Blank lines:** A line with only whitespace is skipped, and `check_quality` counts it apart from damaged lines.
- **Text:** Names are compared exactly, so `Ana` and `ana` are two users. Text order is Python's string order.
- **Zero amounts:** An event with amount 0 still counts, so its user can appear with total 0.
- **Ties at the cut:** Exactly `k` rows are kept. A user who ties with row `k` and has a larger name is left out.
- **Invalid `k`:** A `k` below 1 or of a type other than int raises `ValueError`. A bool is also rejected.
- **Input type:** `lines` is any iterable of strings. A single string raises `ValueError`, because Python would read it one character at a time.
- **Correction ties:** When two lines for one event have the same timestamp, the later line in the stream wins.
- **Time range rule:** `start` is included and `end` is excluded, so `start == end` gives an empty report. A `start` above `end` raises `ValueError`. Repeats are removed over the whole log first, and the range is applied afterwards.
- **Repeat window:** A repeat at time `t` is ignored when `t` minus the time of the last counted line for that id is at most `window`. At a larger gap it counts as a new event. An ignored repeat does not extend the window. A negative `window` raises `ValueError`, and so does a valid line whose timestamp is below the one before it.
- **Live stream:** `add` returns `True` when the line changed the report data, and `False` for a repeated, damaged or blank line. `report()` equals `build_report` on all lines so far.
- **Which duplicate wins:** The source's main statement does not say, and its example keeps the latest one. The base problem keeps the first line, which is my choice. Variants 2 and 6 keep the latest one. Ask the interviewer before coding.
- **`keep_latest` output:** Ids stay in the order of their first appearance. Two records with the same id and timestamp are identical pairs, so either one gives the same answer. Timestamps may be any integers.
- **Output shape:** The reports are flat lists of rows. `count_by_user` returns a nested map, because the source example does.
- **Two-field lines:** A line without exactly two whitespace-separated fields is skipped. No event id exists, so repeated lines all count.
- **Grouped summary:** "Event type" means the `category` field. Each event counts once, through its first valid line. `last_seen` is the largest timestamp of the counted events. Ties go by name for both sort keys.
- **Rollback:** `rollback` removes the version that was added last, even when it did not have the largest timestamp. `current` returns the largest timestamp among the versions left, and the later add wins a tie.
- **Time zones:** The only accepted form is `YYYY-MM-DDTHH:MM:SS` followed by `Z` or by `+HH:MM` or `-HH:MM`, with ASCII digits. Offset hours run from 00 to 23 and offset minutes from 00 to 59. A timestamp without a zone returns `None`, because its instant is unknown. Fractions of a second and leap seconds are not accepted.
- **Negative counts:** A negative amount makes the line damaged, so the report skips it. A source system that sends refunds would need another rule.
- **Splitting work:** Any fixed assignment of users to parts is acceptable if it is the same in every process. Each user who is not hot lands in one part. The lines of each hot user are spread so that two parts differ by at most one line. `parts` below 1 or not an int raises `ValueError`, and so does a single string as `hot_users`.
