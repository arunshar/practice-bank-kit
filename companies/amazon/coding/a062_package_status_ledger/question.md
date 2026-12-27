# a062: Package tracking and delivery status ledger

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given | **Round:** online assessment, 60 minutes | **Reported month:** Aug 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Amazon interview (Aug 2026). The full question page was available, but it is a short list of requirements. It gives the two inputs, the three status values, the sort order and the choice of stack. The field names, the lateness rule, the function names, the examples and the limits below are mine.

## Problem

Carriers scan packages as they move. Build an engine that turns those scans into one ledger of where each package is and whether it was delivered on time.

There are two inputs.

**Master file:** This is one JSON document that lists the shipments with their delivery rules and deadlines.

```
{"shipments": [{"tracking_id": "PKG1", "deadline": 100, "rules": {"grace_seconds": 20}}]}
```

- `tracking_id` is a nonempty string, and no two shipments share one.
- `deadline` is a whole number of seconds, 0 or more.
- `rules` and `grace_seconds` are optional. The grace is a whole number of seconds, and it is 0 when it is missing.

**Scanner events:** This is a continuous JSONL stream, so each line holds one JSON object.

```
{"event_id": "e1", "tracking_id": "PKG1", "timestamp": 10, "location": "Reno", "type": "PICKED_UP"}
```

- `event_id`, `tracking_id` and `location` are nonempty strings.
- `timestamp` is the time of the scan in whole seconds, 0 or more.
- `type` is `PICKED_UP`, `ARRIVED`, `DEPARTED`, `OUT_FOR_DELIVERY` or `DELIVERED`.

The stream is not clean. Lines can be damaged, the same scan can arrive twice, and scans can arrive in the wrong time order. Some packages never get a scan.

For each shipment in the master file, find two things:

1. **Current location:** This is the location of the package's latest scan by `timestamp`. A delivered package stays at the location of its earliest delivery scan. A package with no scans has the location `None`.
2. **Final status:** This is exactly one of three strings. `ON_TIME` means that the earliest delivery happened at or before the deadline plus the grace. `LATE` means that it happened after that moment. `PENDING` means that there is no delivery scan.

Return the ledger sorted by tracking ID in text order.

The reported assessment let the candidate pick one stack from Node.js, Django, C++ and Spring Boot. This entry uses the Python core that a Django project would call. Write these parts:

- `parse_shipments(text)` returns a dict from tracking ID to `Shipment`. It raises `ValueError` for a bad master file.
- `parse_event(line)` returns a `ScanEvent`, or `None` for a bad line. A line is a `str`, or the raw UTF-8 `bytes` of the line.
- `classify(shipment, delivered_at)` returns the status.
- `PackageTracker(shipments)` takes in scans and can produce the ledger at any moment.
  - `ingest_line(line)` returns `ACCEPTED`, `MALFORMED`, `UNKNOWN_PACKAGE` or `BLANK`.
  - `apply_event(event)` takes a `ScanEvent` and returns `ACCEPTED` or `UNKNOWN_PACKAGE`.
  - `counts()` returns a dict with the keys `ACCEPTED`, `MALFORMED` and `UNKNOWN_PACKAGE`.
  - `ledger()` returns the sorted list of rows.
- `ledger_to_jsonl(rows)` returns one JSON object per row with the keys `tracking_id`, `location` and `status`, in that order. It uses the default `json.dumps` spacing, writes a missing location as `null`, and ends every line with a newline.
- `build_ledger(master_text, event_lines)` runs the whole job and returns a list of `LedgerRow(tracking_id, location, status)`.

## Examples

The source gives no examples. All of these are mine.

**Example 1:** The deadline is 100 for all four packages. `PKG10` has a grace of 20, and the others have none. The stream arrives in this order:

```
{"event_id": "e1", "tracking_id": "PKG1", "timestamp": 10, "location": "Reno", "type": "PICKED_UP"}
{"event_id": "e4", "tracking_id": "PKG1", "timestamp": 90, "location": "Fresno", "type": "DELIVERED"}
{"event_id": "e2", "tracking_id": "PKG1", "timestamp": 50, "location": "Sacramento", "type": "ARRIVED"}
{"event_id": "e5", "tracking_id": "PKG10", "timestamp": 120, "location": "Boise", "type": "DELIVERED"}
{"event_id": "e6", "tracking_id": "PKG2", "timestamp": 121, "location": "Provo", "type": "DELIVERED"}
{broken
{"event_id": "e4", "tracking_id": "PKG1", "timestamp": 90, "location": "Fresno", "type": "DELIVERED"}
{"event_id": "e7", "tracking_id": "PKG77", "timestamp": 30, "location": "Elko", "type": "ARRIVED"}
```

The ledger is:

```
PKG1   Fresno  ON_TIME
PKG10  Boise   ON_TIME
PKG2   Provo   LATE
PKG9   None    PENDING
```

`PKG10` is delivered exactly at the end of its grace, so it is on time. It comes before `PKG2` because the sort compares text. The tracker counts 6 accepted lines, 1 damaged line and 1 line for an unknown package.

**Example 2:** Package `P` has the deadline 100. It has a `DELIVERED` scan at time 60 at `Porch` and an `ARRIVED` scan at time 70 at `Depot`. The row is `P, Porch, ON_TIME` for either arrival order.

**Example 3:** Package `P` has the deadline 100 and one `ARRIVED` scan at time 60 at `Depot`. The row is `P, Depot, PENDING`.

## Constraints

The source gives no limits. Mine are:

- There are up to 100,000 shipments and up to 10,000,000 scans.
- The stream has no known end, so the engine cannot wait for all of it.
- One bad line must not stop the stream.

## Variants

The source gives no variants. Both of these are mine.

1. **Report time:** `ledger(as_of)` and `classify(shipment, delivered_at, as_of)` take the time of the report. An undelivered package is `LATE` when `as_of` is after the deadline plus the grace. At exactly that moment it is still `PENDING`. In Example 3, `as_of=100` gives `PENDING` and `as_of=101` gives `LATE`.
2. **Several readers:** The stream is split across several trackers with no rule about which line goes where. `merge(other)` adds the other tracker's scans to this one, and the ledger must equal the ledger of a single tracker. The counts add up.

## Follow-ups

The source lists no follow-up questions. It advises the candidate to settle the ordering and duplicate rules first, to keep the parts separate, and to practice finding a failure with the built-in assistant while making the final code change personally. These likely questions are mine.

1. How do you test this, and how do you use the built-in AI assistant when a test fails?
2. What happens when the process restarts in the middle of the stream?
3. How do you scale to many machines?
4. A carrier sends a correction that cancels an earlier delivery scan. What changes?
5. What if a scanner's clock is wrong?
6. How would you serve the ledger from a web backend?

## Assumptions

- **Event time:** The `timestamp` decides the order of scans. The arrival order does not matter.
- **Equal timestamps:** The scan with the larger `event_id` in text order is the later one, so `e9` beats `e10`. If the ids are equal too, the larger `location` in text order is the later one.
- **Several deliveries:** The earliest `DELIVERED` scan by the same order counts. At equal timestamps the smaller `event_id` wins, and then the smaller `location`.
- **Delivery ends the trip:** Other scans at the same time as the delivery or later do not move the package.
- **Repeated scans:** An exact repeat does not change the ledger. It still counts as an accepted line. Two scans that share an `event_id` but differ in another field are two separate scans.
- **Touching the limit:** A delivery at exactly the deadline plus the grace is `ON_TIME`. One second later is `LATE`. A grace of 0 and a deadline of 0 are both valid.
- **Undelivered packages:** Without a report time they are `PENDING`, however old the deadline is.
- **Report time and delivered packages:** `as_of` changes only undelivered packages. It does not hide scans that happened after it. `ledger` raises `ValueError` when `as_of` is not a whole number of at least 0.
- **Bad lines:** A line is damaged when it is not a JSON object, or when a field is missing, has the wrong type or has an unknown `type`. `ingest_line` counts it and returns `MALFORMED`. `true` and `5.0` are not whole numbers here. Extra fields are ignored.
- **Blank lines:** They return `BLANK` and are not counted.
- **Unknown packages:** A scan for a tracking ID that is not in the master file is counted as `UNKNOWN_PACKAGE` and does not create a row.
- **Damaged bytes:** A `bytes` line that is not valid UTF-8 is a damaged line, and the stream goes on.
- **Merging:** `merge` raises `ValueError` when the two trackers have different shipments. It does not change `other`.
- **Bad master file:** The whole file is rejected with `ValueError`, because a missing deadline would give wrong statuses.
- **Direct events:** `apply_event` raises `ValueError` for an invalid field and changes nothing.
- **Text order:** Python compares strings by code point, so `B` comes before `a`, and `PKG10` comes before `PKG2`.
