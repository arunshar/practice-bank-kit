# h060: Answer

**Short answer:** Keep an append-only event fact as the truth. Turn each event into signed changes, such as +1 created or -500 net value, and store them by guest and day with running totals. Add dense snapshots at month ends and for recent days, so a report on all guests reads little data. Use SCD Type 2 for descriptive attributes such as the guest segment, and keep the running totals in fact tables.

The SQL logic below was run in SQLite on the example in `question.md`, and it returned the expected totals before and after the late event. The production table layout was not run.

**Clarify:**

The reported interviewer was vague when the candidate asked for detail. Ask each question once, offer a default, and write the default down.

| Question | Default if there is no answer |
|---|---|
| Is the user a guest or a host? | Guest. The host table is a copy with another key. |
| Does a cancelled booking count as a booking? | It stays in the created count, and it leaves the net value. |
| Is "first booking" by creation time or by check-in? | Creation time, with cancelled bookings included. |
| Should a past date change when late data arrives? | Yes, and the older view can still be rebuilt. |
| Who reads this? | Dashboards over all guests, plus lookups of one guest. |
| How fresh must it be? | Daily, with today's events added by a small query. |
| Which time zone and currency? | UTC, and USD at a rate fixed on the creation day. |

**Metric contract:**

| Metric | Rule | Can it fall as the date moves forward? |
|---|---|---|
| `cum_created` | Counts creation events | No |
| `cum_cancelled` | Counts bookings now in the cancelled state | Yes, if a booking is reinstated |
| `cum_completed` | Counts bookings now in the completed state | Yes, if a completion is reversed |
| `cum_net_value` | Sums the latest amount of each booking | Yes |
| `first_booking_at` | Earliest creation time | No, it is fixed once set, unless late data restates it |
| `last_booking_at` | Latest creation time | No |

**Scale:**

These inputs are invented for practice, and sizes are before compression.

- **Events:** 1.5M bookings a day x 3 events = 4.5M events a day. That is 4.5M / 86,400 = about 52 per second on average, so ingestion is easy.
- **Event storage:** 4.5M x 200 bytes = 0.9 GB a day, or about 330 GB a year.
- **Active guest-days:** Assume that 4.5M events touch about 4M guest-days. At 100 bytes each this is 0.4 GB a day, or about 146 GB a year.
- **Dense daily snapshot:** 200M guests x 100 bytes = 20 GB a day. That is 7.3 TB a year, or 36.5 TB in five years.
- **Ratio:** The dense table writes 200M / 4M = 50 times more rows a day than the sparse table, and 98% of them repeat yesterday's row.
- **Chosen mix:** The sparse table for five years is about 0.73 TB. Keeping 35 daily snapshots is 0.7 TB, and 60 month-end snapshots are 1.2 TB. The total is about 2.6 TB.

The size of the dense table drives the design. The event rate does not.

**API:**

The interface of a data model is its table contracts and its supported queries. Readers use views, so the physical tables can change later.

1. **One guest as of a date:** The latest active day on or before the date holds the answer. A day without events needs no row.

```sql
SELECT cum_created, cum_cancelled, cum_completed, cum_net_value,
       first_booking_at, last_booking_at
FROM fact_guest_booking_day
WHERE guest_id = :guest_id AND activity_date <= :as_of
ORDER BY activity_date DESC
LIMIT 1;
```

   The sparse table is partitioned by month, so this query may search many old partitions for a guest who booked long ago. In production, read that guest's row from the last checkpoint and add the days after it, as query 2 does.

2. **All guests as of a date:** Start from the last checkpoint on or before the date, and add the days after it.

```sql
WITH parts AS (
  SELECT guest_id, cum_created AS created, cum_cancelled AS cancelled,
         cum_completed AS completed, cum_net_value AS net_value,
         first_booking_at AS first_at, last_booking_at AS last_at
  FROM snapshot_guest_booking
  WHERE snapshot_date = :checkpoint
  UNION ALL
  SELECT guest_id, d_created, d_cancelled, d_completed, d_net_value,
         day_first, day_last
  FROM fact_guest_booking_day
  WHERE activity_date > :checkpoint AND activity_date <= :as_of
)
SELECT guest_id, SUM(created) AS created, SUM(cancelled) AS cancelled,
       SUM(completed) AS completed, SUM(net_value) AS net_value,
       MIN(first_at) AS first_booking_at, MAX(last_at) AS last_booking_at
FROM parts
GROUP BY guest_id;
```

3. **Current totals:** Read the newest daily snapshot, and add the changes from events that landed since then.
4. **Company trend:** Read `agg_booking_daily`, which holds daily changes by date, market and segment. A running sum over its small number of rows gives the cumulative line.

**Data model:**

| Table | Grain | Primary key | Kind |
|---|---|---|---|
| `fact_booking_event` | One change to one booking | `(booking_id, source_version)` | Transaction fact, append-only |
| `booking_delta` | The signed effect of one change | `(booking_id, source_version)` | Derived, can be rebuilt |
| `fact_booking_current` | One booking | `booking_id` | Accumulating snapshot |
| `fact_guest_booking_day` | One guest on one day with activity | `(guest_id, activity_date)` | Sparse daily fact with running totals |
| `snapshot_guest_booking` | One guest on one stored date | `(snapshot_date, guest_id)` | Dense periodic snapshot |
| `agg_booking_daily` | One date, market and segment | `(date, market, segment)` | Additive summary |
| `dim_guest`, `dim_host`, `dim_listing` | One version of one entity | surrogate key, such as `guest_sk` | SCD Type 2 with some Type 1 columns |
| `dim_date` | One calendar day | `date` | Fixed |

**Main columns:**

- **`fact_booking_event`:** `booking_id`, `source_version`, `guest_id`, `host_id`, `listing_id`, `guest_sk`, `host_sk`, `listing_sk`, `event_type`, `status`, `booking_created_at`, `event_time`, `event_date`, `check_in_date`, `check_out_date`, `amount_local`, `currency`, `fx_rate`, `amount_usd`, `ingested_at`.
- **`fact_booking_current`:** `booking_id`, the ids above, `status`, `amount_usd`, `created_at`, `confirmed_at`, `cancelled_at`, `completed_at`, `last_source_version`.
- **`fact_guest_booking_day`:** `guest_id`, `activity_date`, the four daily changes (`d_created`, `d_cancelled`, `d_completed`, `d_net_value`), `day_first`, `day_last`, the four running totals, `first_booking_at`, `last_booking_at`.
- **`dim_guest`:** `guest_sk`, `guest_id`, `segment`, `home_country`, `valid_from`, `valid_to`, `is_current`.
- **`dim_host`:** `host_sk`, `host_id`, `host_status`, `valid_from`, `valid_to`, `is_current`.
- **`dim_listing`:** `listing_sk`, `listing_id`, `host_id`, `market`, `valid_from`, `valid_to`, `is_current`.
- **`dim_date`:** `date`, `week`, `month`, `quarter`, `year`.
- **`booking_delta`:** `booking_id`, `source_version`, `guest_id`, `event_date`, `d_created`, `d_cancelled`, `d_completed`, `d_net_value`, `created_at`. A join to `fact_booking_event` on the same key supplies the host and the listing.
- **`snapshot_guest_booking`:** `snapshot_date`, `guest_id`, the four running totals, `first_booking_at`, `last_booking_at`.
- **`agg_booking_daily`:** `date`, `market`, `segment`, `d_created`, `d_cancelled`, `d_completed`, `d_net_value`.

**How each change is recorded:**

| Event | Created | Cancelled | Completed | Net value |
|---|---|---|---|---|
| Created | +1 | 0 | 0 | + amount |
| Confirmed | 0 | 0 | 0 | 0 |
| Modified | 0 | 0 | 0 | new amount - old amount |
| Cancelled | 0 | +1 | 0 | kept amount - old amount |
| Completed | 0 | 0 | +1 | 0 |
| Reinstated | 0 | -1 | 0 | new amount - old amount |

An old event is never updated. A cancellation on 5 March lowers the net value from 5 March on, and the totals for 4 March stay correct.

The change comes from comparing each version of a booking with the version before it:

```sql
WITH s AS (
  SELECT e.*,
         LAG(status)     OVER (PARTITION BY booking_id ORDER BY source_version) AS prev_status,
         LAG(amount_usd) OVER (PARTITION BY booking_id ORDER BY source_version) AS prev_amount
  FROM fact_booking_event e
)
SELECT booking_id, source_version, guest_id, event_date,
       CASE WHEN prev_status IS NULL THEN 1 ELSE 0 END AS d_created,
       (CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END)
         - (CASE WHEN COALESCE(prev_status, '') = 'cancelled' THEN 1 ELSE 0 END) AS d_cancelled,
       (CASE WHEN status = 'completed' THEN 1 ELSE 0 END)
         - (CASE WHEN COALESCE(prev_status, '') = 'completed' THEN 1 ELSE 0 END) AS d_completed,
       amount_usd - COALESCE(prev_amount, 0) AS d_net_value,
       CASE WHEN prev_status IS NULL THEN booking_created_at END AS created_at
FROM s;
```

The query treats a missing previous version as creation. If version 2 lands before version 1, it would count a creation on the wrong day. The load therefore holds a booking back until version 1 is present, and it raises an alert if the gap lasts.

The running totals are window sums over the daily changes, with `PARTITION BY guest_id ORDER BY activity_date`. First and last booking times are a running MIN and a running MAX.

**Architecture:**

```text
booking service DB
      |  change feed: full state + source_version
      v
raw landing (partitioned by ingestion date)
      |  MERGE on (booking_id, source_version), so repeats have no effect
      v
fact_booking_event ----------------> fact_booking_current
      |  LAG by booking                (MERGE only if version is newer)
      v
booking_delta
      |  group by guest and day, then running totals
      v
fact_guest_booking_day -----> snapshot_guest_booking (35 days + month ends)
      |                              |
      v                              v
agg_booking_daily            views for dashboards and guest lookups
      ^
      |  segment and market from dim_guest, dim_listing (SCD Type 2)
```

**One daily run:**

1. Read raw rows whose ingestion time is after the last watermark. The watermark uses ingestion time, so a very late event is still picked up.
2. Merge them into `fact_booking_event`. A repeated row has the same key and changes nothing.
3. Collect the affected bookings, and recalculate all of their changes.
4. For each affected guest, find the earliest date that changed. Replace that guest's rows in `fact_guest_booking_day` from that date on.
5. Correct the same guests in every stored snapshot on or after that date.
6. Build today's snapshot from yesterday's snapshot plus today's changes. This is a full outer join, because new guests appear and most old guests have no change.
7. Run the checks on a staging copy, and publish all tables together only if they pass.

**Deep dives:**

**1. Sparse days, dense snapshots or raw events**

| Choice | One guest | All guests on an old date | Storage | Late event |
|---|---|---|---|---|
| Raw events only | Fast enough | Reads all history up to the date | Smallest | Nothing to fix |
| Sparse days with totals | Reads a few rows | Reads all guest-days up to the date | Small | Fix that guest's later rows |
| Dense row for every guest and day | One row | One partition | 50 times more rows a day | Fix one row in every later partition |
| Sparse days + month-end checkpoints | Two small reads | One checkpoint and up to 30 days | Medium | Fix a few rows and a few checkpoints |

I choose the last row. With the practice numbers, an old date costs at most 20 GB for the checkpoint and 30 x 0.4 = 12 GB for the days. Recent dates read one dense partition. If the company were small, I would keep the dense table for every day, because it is simpler to explain and query.

**2. Where SCDs belong**

SCD Type 2 stores a new row each time an attribute changes, with a start and an end time. It suits attributes that change slowly and that a report groups by, such as guest segment, host status and listing market. Type 1 overwrites the value, and it suits spelling fixes or a contact field.

Running totals are measures. They change with every booking, so they would add a new `dim_guest` version for each event. That mixes two grains and makes every join to the dimension larger. The sparse fact already keeps their full history.

Three questions about segment look alike and need different joins:

- **Segment at booking time:** Use the `guest_sk` stored on the event. It is found with `event_time >= valid_from AND event_time < valid_to`.
- **Segment on the report date:** Join `guest_id` to the version that was valid at the end of that date.
- **Segment today:** Join `guest_id` to the row with `is_current = true`.

The interval is closed at the start and open at the end, so each moment matches exactly one version. If the event arrives before its guest row, insert a placeholder guest row and correct it later.

**3. Late, repeated and out-of-order events**

- **Repeated:** The key `(booking_id, source_version)` removes the copy.
- **Out of order:** The order comes from `source_version`, not from arrival. The current table accepts a row only when its version is higher than the stored one.
- **Late:** The affected guest is recalculated from the earliest changed date. In the example, B5 arrives on 13 March for 2 March. The total for 3 March moves from 860 to 940, and the total for 12 March moves from 560 to 640.
- **Cost:** If 1% of 4.5M events are late, at most 45,000 guests need a correction each day. A full rebuild of 200M guests is not needed.

**4. Two meanings of "as of"**

A restated view asks what was true on 12 March, given all that we know now. An as-reported view asks what the report showed that night. The first filters on `event_date`. The second also filters on `ingested_at`, and it applies that filter before the `LAG` step. Finance often needs the second view, so I would keep a frozen copy at each month close.

**5. First booking that was not cancelled**

This variant is harder because a cancellation can move the first date forward. A running MIN cannot undo a value. For each booking, take the latest version on or before the date, drop the cancelled ones, and then take the MIN and MAX. Recalculate this only for guests with a cancellation, and store it in a separate column with its own name.

**Trade-offs:**

- **Stored totals or calculated totals:** Stored totals make reads fast, but a late event forces a rewrite. Daily changes stay the base, so stored totals can always be rebuilt.
- **Month-end or weekly checkpoints:** Weekly checkpoints cut the days to scan from 30 to 6. They raise checkpoint storage from 240 GB to about 1 TB a year.
- **Restate or freeze:** Restating gives one correct history. Freezing keeps old reports stable. I restate by default and freeze month closes.
- **Fixed currency rate:** A cancellation reverses exactly the value that was added. The cost is that totals do not follow today's rate, so I keep the local amount too.
- **Surrogate key on the event:** It makes the join at booking time cheap. A correction to dimension history then needs an update of the affected events.
- **Daily or streaming load:** Daily is cheaper and easier to check. If minutes matter, stream only today's changes and add them to last night's snapshot.

**Failure modes and monitoring:**

| Failure | Effect | Detection and response |
|---|---|---|
| The feed drops events | Totals are too low | Compare booking counts and value with the source by creation date. Look for gaps in `source_version`. |
| The job runs twice | Counts could double | Merge keys and replace-by-guest writes make a second run harmless. |
| Yesterday's snapshot is wrong | The error carries into every later day | Compare snapshots with totals from the events for a daily sample and in a weekly full check. |
| SCD intervals overlap | A join returns two rows, and value doubles | Test that each `guest_id` has no overlaps and one current row. Compare row counts before and after the join. |
| A rerun publishes only some tables | Dashboards disagree | Publish one version for all tables, and roll back to the previous version. |
| One guest id has far more rows than others | One task runs for hours | Track the largest task against the median. Handle that id apart, and check for null or test ids. |

**Checks before publishing:**

- Primary keys are unique, and required columns are not null.
- `cum_created` never falls across dates for a guest.
- `first_booking_at` is not later than `last_booking_at`.
- The sum of `cum_net_value` over all guests equals the sum of `amount_usd` in `fact_booking_current`, for the same cutoff.
- Freshness, the share of late events and the number of restated guests stay within normal ranges.

**Follow-ups:**

1. **Query optimization:** Read the query plan first, and look at bytes scanned, shuffle size and the slowest task. Filter directly on the partition column, because a function around it can stop pruning. Select only the needed columns. Aggregate the fact before joining it. Broadcast small dimensions. Replace a full-history window with checkpoint plus days. If many dashboards ask the same question, serve it from `agg_booking_daily`.
2. **Table optimization:**
   - **Partitions:** Use `event_date` for events, month of `activity_date` for the sparse table, and `snapshot_date` for snapshots. Never partition by `guest_id`, because it would create millions of tiny files.
   - **Buckets:** Bucket and sort both guest tables by `guest_id`. A 20 GB snapshot in 128 buckets gives files of about 156 MB. A 12 GB month in 64 buckets gives about 188 MB. Since 128 is a multiple of 64, some engines can still avoid most of the shuffle in a join.
   - **One guest:** The lookup reads one bucket of the last checkpoint and one bucket of the current month.
   - **Upkeep:** Merge small files after late corrections, refresh column statistics, and expire old table versions after the rollback window.
   - **Other keys:** Sort events by `guest_id` within a date. If host or listing filters are common, build a host table and do not add every key to one sort order.
3. **Totals in an SCD dimension:** Deep dive 2 explains why they stay in a fact. One exception is `first_booking_date` as a Type 1 column on `dim_guest`, which is handy for cohort reports.
4. **Raw events on every query:** This is a fair first version. One year of events is only 330 GB before compression. It stops being fair when many dashboards repeat the same scan.
5. **Late, repeated or out-of-order events:** Deep dive 3 gives the rules and the worked numbers.
6. **Which segment to show:** I would ask what decision the report supports, and I would put the choice in the column name, such as `segment_at_booking`.
7. **Backfill after a definition change:** Build new tables next to the old ones from the event fact. Calculate days in parallel, because daily changes do not depend on each other. Then run one window by guest for the totals, and avoid 730 daily jobs in a row. Compare old and new, explain the differences, and switch the view.
8. **Proof that totals are right:** Reconcile to the source, compare snapshots with event totals, and keep a small set of guests with answers worked out by hand. The example in `question.md` is such a test.
9. **Several currencies:** Store the local amount, the currency, the rate and the USD amount. Use the creation-day rate for every version of a booking. Never add local amounts across currencies.
10. **The host side:** Group the same `booking_delta` rows by `host_id` into `fact_host_booking_day`. Do not add guest totals and host totals, because each booking appears in both.
11. **Counting guests:** New bookers per day can be added across dates, because each guest has one first booking date. Active guests cannot be added across dates, so count distinct ids or use a mergeable sketch.

**What a strong answer shows at each level:**

- **Mid level:** The candidate states the grain and key of each table before listing columns. The design has an event fact, a daily table and dimensions, and it returns the right totals for the simple case.
- **Senior (the reported level):** The candidate defines each metric in words, treats cancellations as new signed changes, and handles late data without a full rebuild. The candidate explains why totals do not belong in an SCD dimension, and supports the storage choice with arithmetic.
- **Staff:** The candidate separates restated from as-reported history, sets one metric contract for guest and host reports, and plans backfills, reconciliation and ownership. The candidate also says when the simpler dense table is the better choice.

**Handling a tough interviewer:** The report describes steady challenges with little guidance. Answer a challenge in three steps. Name the requirement behind it, state the cost of your choice, and say what fact would change your mind. If a tuning question comes without context, state a table and a query yourself, and then tune that.
