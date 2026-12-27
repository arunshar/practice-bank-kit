# e019: Number the events of each context, daily and after a backfill (SQL)

- **Kind:** coding (SQL, tested in Python with sqlite3)
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** not tagged in the source
- **Roles:** Analytics Engineering for Data Science
- **Level:** not stated
- **Round:** technical phone screen
- **Reported month:** Sep 2026
- **Mentions:** 1
- **Source:** a reported Perplexity interview (Sep 2026)

The full statement and two examples were available. The hint and the reference solution were not available. The Python signatures and the table `numbered_entries` are ours.

## Problem

A table `entries` holds one row per event.

| Column | Meaning |
|---|---|
| `entry_uuid` | The unique event id. It decides ties when two timestamps are equal. |
| `context_uuid` | The chat or context that the event belongs to. |
| `visitor_id` | The user. |
| `created_at` | The time the event was created. |
| `platform` | The platform. |

Every event needs an `entry_number`. It is the event's 1-based position inside its `context_uuid`, with events sorted by `(created_at, entry_uuid)` ascending.

**Part 1 (full history):** Write SQL that computes `entry_number` for every event. Wrap it in `number_all_entries(conn)`. It returns a list of `(context_uuid, entry_number, entry_uuid)` tuples, sorted by `context_uuid` and then by `entry_number`. It changes nothing.

**Part 2 (daily processing):** The data is now processed once a day. A state table `context_state(context_uuid, max_entry_number)` lets you number the new events without a scan of all history. Explain the daily steps and how the state is updated. Implement `process_day(conn, day_start, day_end)`. It numbers the events with `day_start <= created_at < day_end`, stores them in `numbered_entries`, updates `context_state` and returns how many events it numbered.

**Part 3 (a missing stretch of history):** One continuous stretch of history turns out to be missing. For example, the events from T-30 through T-25 were absent, while T-24 through T-1 were already processed. The missing events have now been loaded into `entries`. Explain how to do the following, and implement it as `backfill_gap(conn, gap_start, gap_end)`, which returns how many events it numbered.

1. Number the missing events, starting from the state as of the day before the gap (T-31).
2. Correct `entry_number` for the processed events after the gap, using the count of inserted events per `context_uuid`.
3. Update the state table.

The source states one promise: a normal daily load never holds an event that sorts before an already processed event of the same context.

### Tables

The tests create these tables before they call your functions.

```sql
CREATE TABLE entries (
    entry_uuid TEXT PRIMARY KEY, context_uuid TEXT NOT NULL, visitor_id TEXT,
    created_at INTEGER NOT NULL, platform TEXT);
CREATE INDEX entries_by_time ON entries (created_at);
CREATE TABLE numbered_entries (
    entry_uuid TEXT PRIMARY KEY, context_uuid TEXT NOT NULL,
    created_at INTEGER NOT NULL, entry_number INTEGER NOT NULL);
CREATE INDEX numbered_by_context ON numbered_entries (context_uuid, created_at, entry_uuid);
CREATE TABLE context_state (
    context_uuid TEXT PRIMARY KEY, max_entry_number INTEGER NOT NULL);
```

## Examples

In the data below, `T-28` is stored as the integer `-28`.

**Example 1 (from the source):** one context has events at T-28, T-27, T-24, T-10 and T-1. The events at T-28 and T-27 were missing at first.

```text
before the backfill:  T-24 -> 1, T-10 -> 2, T-1 -> 3
after the backfill:   T-28 -> 1, T-27 -> 2, T-24 -> 3, T-10 -> 4, T-1 -> 5
```

The source gives the numbers after the backfill. The numbers before it are ours, and they follow from the definition.

**Example 2 (from the source, translated):** one context has A at T-28, B at T-27 and C at T-24. No timestamps tie.

```text
A -> 1, B -> 2, C -> 3
```

**Example 3 (ours):** a tie in time. Context `c` has events `b` and `a`, both at time 5.

```text
a -> 1, b -> 2
```

## Constraints

- The source states no size limits, no SQL dialect and no column types. The types above are ours.
- Assume that the history is large and that one day's load is small compared with it.
- `created_at`, `day_start`, `day_end`, `gap_start` and `gap_end` are integers. They may be negative.

## Variants

**Variant 1, interleaved late data (from the source):** late events may fall between processed events, so they no longer form one stretch that lies wholly before them. Keep the numbers correct. Implement `repair_late_events(conn, entry_uuids)`. The ids name rows of `entries` that arrived late. It returns how many of them it newly numbered.

## Follow-ups

The first follow-up is from the source. The others are ours.

1. How do you keep the numbers correct when late data can interleave with processed events?
2. What happens if the job for one day runs twice, or dies halfway?
3. Where does the state "as of T-31" come from, if `context_state` keeps only the current maximum?
4. Downstream tables use `entry_number` as a key. What changes for them after a backfill?
5. How would you run this in a warehouse on billions of rows?

## Assumptions

1. **Windows:** every window is half open. An event at the start is inside, and an event at the end is outside. The gap "T-30 through T-25" is therefore `gap_start = -30` and `gap_end = -24`.
2. **Empty or reversed window:** `start >= end` raises `ValueError`. A bound that is not an integer also raises `ValueError`.
3. **Ties:** equal `created_at` values are ordered by `entry_uuid` as plain text.
4. **Reruns:** an event that is already in `numbered_entries` is skipped. Running the same call twice changes nothing the second time.
5. **New context:** a context without earlier numbered events starts from 0, so its first event gets 1.
6. **Daily promise:** `process_day` trusts the source's promise and does not check it. Days run in time order.
7. **Gap shape:** `backfill_gap` raises `ValueError` and changes nothing if a context with a new event in the window already has a numbered event inside that window. That case is interleaved data and belongs to Variant 1.
8. **Contexts without missing events:** their numbers and state stay as they are.
9. **Duplicates:** `entry_uuid` is unique in `entries`. Raw duplicates are removed before this job.
10. **Late ids:** an id that is not in `entries` raises `ValueError` and changes nothing. A repeated id counts once.
11. **Atomic calls:** each of the three writing functions applies all of its changes or none of them.
