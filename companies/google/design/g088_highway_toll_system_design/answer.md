# g088 answer: Highway toll system, 45-minute design

This answer follows the two layers the interviewer asked for. It writes the domain classes first, and then it turns that model into a distributed service. Budget about 12 minutes for the classes and about 30 minutes for scale, failures and follow-ups.

## Time plan

```text
 0-5   Clarify requirements and non-goals
 5-8   Scale numbers
 8-20  Domain model and class interfaces (the OOP half)
20-28  API, data model, architecture and request path
28-40  Deep dives: idempotent billing, out-of-order and missing events, partitioning
40-45  Failure modes, monitoring, follow-ups
```

## Clarify

**Clarify:** I would ask these questions and then state my choices out loud.

- **Functional requirements:** The system ingests gantry reads, pairs entry and exit reads into trips, prices each trip, posts the charge to an account and lets drivers see and dispute charges.
- **Tolling model:** I assume a closed system, where the price depends on the entry and exit pair. Open road tolling is a simpler special case, and I will show how the model covers it.
- **Identity:** A transponder tag is the main key. A license plate read is the fallback, and it needs OCR plus review.
- **Correctness:** Event delivery is at-least-once, but every trip must be charged exactly once in effect. Records must be auditable for 7 years.
- **Latency:** Charging is not real-time for the driver. A charge may post minutes to hours after the exit. Ingest must never block the gantry.
- **Non-goals:** I will not design the gantry hardware, the OCR model internals, the payment processor or the customer web app. I will treat each one as a dependency with an interface.

## Scale

**Scale:** These are back-of-envelope numbers with the arithmetic shown.

```text
Inputs (assumed): 10,000 gantries, 50M vehicles, 200M passage events/day, peak = 5x average

Event rate
  200,000,000 / 86,400 s        = ~2,315 events/s average
  2,315 x 5                     = ~11,600 events/s peak
  design target                 = 20,000 events/s (headroom for growth and replay)

Event bytes (protobuf with metadata ~500 B)
  200M x 500 B                  = 100 GB/day
  100 GB x 365                  = ~36.5 TB/year
  36.5 TB x 7 years             = ~256 TB raw events for the audit window

Images (assume 10% of reads need a stored plate image, ~200 KB each)
  20M x 200 KB                  = 4 TB/day, kept hot 90 days, then cold tier for billed reads only

Trips (assume ~3 reads per trip: entry, one mainline, exit)
  200M / 3                      = ~67M trips/day
  67M x 300 B                   = ~20 GB/day of trip and charge rows

Open trips held in state at peak (average trip 30 min)
  67M / 86,400 x 5              = ~3,900 trip starts/s at peak
  3,900 x 1,800 s               = ~7M open trips
  7M x 200 B                    = ~1.4 GB of keyed state, small enough to shard in memory

Partitions
  20,000 events/s / ~500 events/s per worker partition = 40, so use 64 partitions
```

The numbers say this is a modest-throughput problem with a hard correctness requirement. Storage for audit and images is the largest cost, and the event rate is easy for one well-partitioned log.

## Domain model and class interfaces

The OOP half should show clear entities, a pricing strategy that can change, and a trip state machine.

```python
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Protocol

class VehicleClass(Enum):
    CAR = "CAR"
    TRUCK_2AXLE = "TRUCK_2AXLE"
    TRUCK_5AXLE = "TRUCK_5AXLE"

class GantryRole(Enum):
    ENTRY = "ENTRY"
    EXIT = "EXIT"
    MAINLINE = "MAINLINE"

@dataclass(frozen=True)
class Gantry:
    gantry_id: str
    highway_id: str
    km_marker: float
    role: GantryRole
    direction: str          # "N" or "S"

@dataclass(frozen=True)
class Vehicle:
    vehicle_id: str         # stable internal id
    tag_id: Optional[str]
    plate: str
    vehicle_class: VehicleClass
    account_id: str

@dataclass(frozen=True)
class PassageEvent:
    event_id: str           # f"{gantry_id}:{seq}", globally unique and deterministic
    gantry_id: str
    seq: int                # per-gantry monotonic counter
    event_time: datetime    # gantry clock, used for pairing and pricing
    tag_id: Optional[str]
    plate: Optional[str]
    plate_confidence: float
    measured_class: Optional[VehicleClass]
    image_uri: Optional[str]

class TripState(Enum):
    OPEN = "OPEN"                   # entry seen, exit not yet seen
    PENDING_ENTRY = "PENDING_ENTRY" # exit seen first, waiting for a late entry
    CLOSED = "CLOSED"               # entry and exit paired, ready to price
    TIMED_OUT = "TIMED_OUT"         # closed by policy after a missing read
    CHARGED = "CHARGED"
    ADJUSTED = "ADJUSTED"           # a later correction posted a reversal and recharge

@dataclass
class Trip:
    trip_id: str
    vehicle_id: str
    entry: Optional[PassageEvent]
    exit: Optional[PassageEvent]
    mainline: list[PassageEvent] = field(default_factory=list)
    state: TripState = TripState.OPEN
    version: int = 0        # optimistic concurrency
    revision: int = 0       # bumped by each correction, so a recharge gets a new charge_id

@dataclass(frozen=True)
class RateTable:
    version: str            # immutable, e.g. "H1-2026-07-01"
    effective_from: datetime
    per_km: dict[VehicleClass, float]
    peak_multiplier: float

@dataclass(frozen=True)
class Charge:
    charge_id: str          # hash(trip_id, revision, kind), deterministic
    trip_id: str
    account_id: str
    amount_cents: int
    rate_version: str
    kind: str               # "TOLL", "REVERSAL", "ADJUSTMENT"
    reason: str

class PricingStrategy(Protocol):
    def price(self, trip: Trip, vehicle_class: VehicleClass, rates: RateTable) -> int: ...

class DistancePricing:
    """Closed system: charge = km between entry and exit x class rate x peak factor."""
    def __init__(self, gantries: dict[str, Gantry]):
        self.gantries = gantries

    def price(self, trip: Trip, vehicle_class: VehicleClass, rates: RateTable) -> int:
        a = self.gantries[trip.entry.gantry_id]
        b = self.gantries[trip.exit.gantry_id]
        km = abs(b.km_marker - a.km_marker)
        factor = rates.peak_multiplier if is_peak(trip.entry.event_time) else 1.0
        return round(km * rates.per_km[vehicle_class] * factor * 100)

class FlatPerGantryPricing:
    """Open road tolling: each passage is its own one-event trip with a fixed price."""
    def price(self, trip: Trip, vehicle_class: VehicleClass, rates: RateTable) -> int: ...

class TripRepository(Protocol):
    def get_open_trip(self, vehicle_id: str) -> Optional[Trip]: ...
    def save(self, trip: Trip, expected_version: int) -> None: ...
    def save_with_seen(self, trip: Trip, event_id: str, expected_version: int) -> None: ...

class Ledger(Protocol):
    def post(self, charge: Charge) -> bool: ...   # returns False if charge_id already exists

class TollService:
    def __init__(self, trips: TripRepository, ledger: Ledger,
                 pricing: PricingStrategy, rates_at, vehicles, seen_events):
        self.trips, self.ledger, self.pricing = trips, ledger, pricing
        self.rates_at, self.vehicles, self.seen = rates_at, vehicles, seen_events

    def on_event(self, ev: PassageEvent) -> None:
        if self.seen.contains(ev.event_id):            # dedupe by deterministic id
            return
        vehicle = self.vehicles.resolve(ev)            # tag first, then confirmed plate
        trip = self.trips.get_open_trip(vehicle.vehicle_id)  # OPEN or PENDING_ENTRY
        trip = apply_event(trip, ev)                   # pure state-machine step
        # Mark the event seen in the SAME transaction as the trip write. If the
        # worker marked it seen first and then crashed, the replay would skip it
        # and the read would be lost.
        self.trips.save_with_seen(trip, ev.event_id,
                                  expected_version=trip.version - 1)
        # When the trip is CLOSED, save_with_seen also writes a TripClosed outbox
        # row in the same transaction. A charging worker reads that row and calls
        # charge(). An inline call here would be lost if the worker crashed,
        # because the replayed event is already marked seen.

    def on_timeout(self, trip: Trip, vehicle: Vehicle) -> None:
        # Fired by the 24 h timer or the watermark. The policy fills the missing
        # side with an inferred gantry (flagged as inferred), so pricing never
        # sees a None entry or exit.
        trip = close_by_policy(trip)                   # state becomes TIMED_OUT
        # save() writes a TripClosed outbox row for a TIMED_OUT trip in the same
        # transaction, and the charging worker calls charge() from that row.
        self.trips.save(trip, expected_version=trip.version - 1)

    def charge(self, trip: Trip, vehicle: Vehicle) -> None:
        rates = self.rates_at(trip.entry.event_time)   # price fixed by entry time
        cls = effective_class(vehicle, trip)           # account class vs axle counter
        amount = self.pricing.price(trip, cls, rates)
        # Money: production code keeps rates as integer cents or Decimal, not float.
        charge = Charge(charge_id=stable_hash(trip.trip_id, trip.revision, "TOLL"),
                        trip_id=trip.trip_id, account_id=vehicle.account_id,
                        amount_cents=amount, rate_version=rates.version,
                        kind="TOLL", reason="paired trip")
        self.ledger.post(charge)                       # unique key makes retries a no-op
```

**Design points to say out loud:** `PricingStrategy` is the strategy pattern, so open road and closed system pricing share one service. `apply_event` is a pure function from (trip, event) to a new trip, so it is easy to unit test with the examples. `Charge` rows are append-only, and corrections are new rows. The worked example gives one trip G1 to G4 and a charge of 55 km x 0.10 x 1.5 = 8.25, and the duplicate `e1` is dropped by the `seen.contains` check.

## API

**API:** The external and internal interfaces are small.

```text
Gantry -> Ingest (gRPC, mTLS, batched)
  UploadPassages(gantry_id, batch: [PassageEvent]) -> Ack{highest_contiguous_seq}
  Heartbeat(gantry_id, uploaded_through_seq, clock_offset_ms, buffer_depth)

Internal
  ResolveVehicle(tag_id | plate, image_uri) -> vehicle_id | PENDING_REVIEW
  PriceTrip(trip_id, entry, exit, vehicle_class, rate_version) -> amount_cents
  PostCharge(charge_id, account_id, amount_cents, ...) -> {CREATED | ALREADY_EXISTS}

Customer and operator (REST)
  GET  /accounts/{id}/trips?from=&to=
  GET  /trips/{trip_id}            -> events, rate version, charge history
  POST /trips/{trip_id}/disputes   {reason, evidence}
  POST /rate-tables                (admin, creates a new immutable version)
```

The ack returns the highest contiguous sequence number. The gantry can then delete its buffer up to that point, and it resends anything after a gap.

## Data model

**Data model:** I split storage by access pattern.

```text
raw_events      (append-only log, then columnar archive)
  key: event_id = gantry_id:seq     fields: all PassageEvent fields, ingest_time
  retention: 7 years in cold storage, queried by BigQuery-style analytics

event_dedupe    (table in the same database as trips, rows expire after 14 days)
  key: event_id

trips           (strongly consistent store, e.g. Spanner, sharded by vehicle_id)
  key: (vehicle_id, trip_id)        fields: entry_event_id, exit_event_id,
       mainline_event_ids, state, version, opened_at, closed_at

ledger          (Spanner, append-only, double entry)
  key: charge_id (unique)           fields: account_id, trip_id, amount_cents,
       kind, rate_version, reason, created_at, causation_event_ids
  index: (account_id, created_at)

accounts        (Spanner)
  key: account_id                   fields: balance_cents, status, payment_method_ref

rate_tables     (versioned, immutable rows)
  key: (highway_id, version)        fields: effective_from, per_km by class, peak rules

gantries        (config, cached everywhere)
  key: gantry_id                    fields: highway_id, km_marker, role, direction

images          (object storage)    key: image_uri, lifecycle by billing status
```

The account balance is a derived value. It equals the sum of ledger rows, and a nightly job checks that the cached balance matches that sum.

## Architecture

**Architecture:** The request path runs from the gantry to the ledger through a durable log.

```text
 [Gantry edge]  local buffer 72h, seq numbers, GPS clock
      | batched gRPC + mTLS
      v
 [Ingest gateway]  stateless, autoscaled, per-region
      |   write raw event to durable log FIRST, then ack gantry
      v
 [raw-events topic]  partitioned by gantry_id -------> [Archive to cold storage]
      |
      v
 [Identity resolver]  tag lookup (cache) | plate OCR -> confidence check
      |        \
      |         `--> [Review queue] (low-confidence plates, human confirm)
      v                    |
 [keyed-events topic] <----'  partitioned by hash(vehicle_id), 64 partitions
      |
      v
 [Trip processor]  stateful stream job, one owner per partition
      |   dedupe -> apply_event -> save trip (versioned) -> emit TripClosed
      |   timers for 24h missing-exit timeout, watermark-based finalization
      v
 [trip-closed topic]
      |
      v
 [Pricing + Charging]  rates by entry time -> deterministic charge_id
      |   PostCharge (unique key) + outbox row in same transaction
      v
 [Ledger / Accounts DB]  ------> [Payment worker] top-ups, retries, arrears
      |                   ------> [Notifications] statement, low balance
      v
 [Query API]  customer trips, disputes, operator console, auditors
```

Two partitionings matter. The raw topic is partitioned by gantry, so ingest stays stateless and in sequence order per gantry. The keyed topic is partitioned by vehicle, so one worker sees all events for one vehicle and can pair them without cross-partition coordination.

## Deep dives

### Deep dive 1: exactly-once billing on top of at-least-once delivery

**Problem:** Gantries retry uploads, the log redelivers after a consumer crash, and a charging worker can crash between posting a charge and committing its log offset.

**Options:**

1. Distributed transactions that span the log and the database. This is correct but couples systems and is slow.
2. Exactly-once features of the stream engine alone. These cover the engine's own state, but they do not cover an external ledger write.
3. Deterministic IDs plus idempotent writes at every hop. Each event has `event_id = gantry_id:seq`, each trip takes the ID of the event that opened it and stores it on the trip row, so a replay in log order gives the same ID, and each charge has `charge_id = hash(trip_id, revision, kind)`. The trip revision starts at 0 and goes up by one for each correction. A replay of the same step therefore hits the same key, while a genuine recharge after a correction gets a new key and is not swallowed as a duplicate.

**Choice:** I choose option 3. The ledger has a unique constraint on `charge_id`, so a replayed charge returns `ALREADY_EXISTS` and changes nothing. Downstream side effects such as payment requests go into an outbox table in the same database transaction as the charge. A relay then publishes the outbox rows, and consumers dedupe on the outbox row ID. This answers the crash case directly, because the retry after a crash hits the unique key and becomes a no-op.

### Deep dive 2: out-of-order, late and missing events

**Problem:** A gantry can be offline for hours and then upload a backlog. An exit can therefore reach the server before its entry. Some reads are simply lost because of a dirty tag or a bad camera angle.

**Options:**

1. Pair events in arrival order. This is simple but wrong whenever the uplink lags.
2. Wait a fixed grace period, such as 1 hour, before closing any trip. This is wrong when an outage lasts longer than the grace period.
3. Pair by event time and finalize with watermarks. Each gantry heartbeat reports `uploaded_through_seq` and its clock offset. The trip processor finalizes a trip only after every gantry that could have produced the missing read has a watermark past the exit time plus a small slack.

**Choice:** I choose option 3 with a fallback. The processor keeps each vehicle's recent events in a small timeline sorted by event time. An exit that arrives first creates a `PENDING_ENTRY` trip. A late entry that fits before it completes the trip. When a gantry is silent for longer than 24 hours, the system stops waiting for it. It closes the trip by policy (`TIMED_OUT`) and marks the charge as provisional.

If the missing read arrives after the charge has posted, the system never edits the old row. It bumps the trip revision, posts a `REVERSAL` and a new `TOLL` charge under the new revision that point at the same trip, and moves the trip to `ADJUSTED`. Mainline reads help in both directions. A mainline read can prove the direction of travel and give a lower bound on distance. The stated policy charges a timed-out trip to the farthest exit in that direction, and a later read or a dispute shortens it. Some operators prefer a gentler default, such as the last mainline gantry seen plus one segment, and I would name that as a product choice.

### Deep dive 3: partitioning, storage and fault tolerance

**Problem:** The system must keep per-vehicle ordering, survive worker and zone failures, and keep 7 years of auditable data.

**Choice:** The keyed topic uses 64 partitions by `hash(vehicle_id)`. A vehicle has at most a few events per hour, so there are no hot keys at the vehicle level. Hot gantries only affect the stateless ingest layer, which scales horizontally. The trip processor checkpoints its keyed state (about 1.4 GB in total at peak) every few seconds, so a failed worker's partitions move to another worker and replay from the last checkpoint. Replay is safe because every write downstream is idempotent.

The trips table and the ledger live in a strongly consistent, multi-zone database such as Spanner, so a zone loss does not lose a committed charge. Raw events go to cold columnar storage within minutes, and that archive is the source of truth for audits and full reprocessing. A pricing bug can then be fixed by replaying the archive through a new pricing version and posting the differences as adjustments.

## Trade-offs

**Trade-offs:** These are the main choices and what they cost.

- **Latency versus correctness:** Waiting on watermarks delays some charges by hours. That cost is acceptable because drivers see a statement later anyway, and a wrong charge costs far more in disputes.
- **Max-distance timeout versus fair charge:** Charging the farthest exit protects revenue but angers honest drivers. Using mainline reads plus an easy dispute path balances the two.
- **Price by entry time versus exit time:** Entry time is predictable for the driver and makes a rate change safe for open trips. Exit time would reward drivers who wait out the peak.
- **Append-only ledger versus mutable rows:** Append-only rows cost more storage, but they give a complete audit trail and make reprocessing safe.
- **Partition by vehicle versus by gantry:** Partitioning by vehicle needs an identity step before the keyed topic, and plate-only reads wait for OCR. Partitioning by gantry would need a cross-partition join for every trip.

## Failure modes and monitoring

**Failure modes and monitoring:** Each failure has a detection signal and a response.

| Failure | Detection | Response |
|---|---|---|
| Gantry uplink down | Missing heartbeat, growing `buffer_depth` | Gantry buffers 72 h, watermark holds trips open, alert field crew after 30 min |
| Gantry clock drift | `clock_offset_ms` in heartbeat above 2 s | Correct event time on ingest, flag affected trips for review |
| Duplicate floods after retry | Dedupe hit rate spike per gantry | No action needed for correctness, investigate the gantry firmware |
| Trip processor crash | Consumer lag per partition | Reassign partitions, replay from checkpoint, idempotent writes absorb repeats |
| OCR backlog | Review queue age | Add reviewers, raise auto-accept threshold only with audit sampling |
| Pricing bug | Revenue per km by class drifts from forecast | Freeze the rate version, replay archive, post adjustments |
| Payment processor outage | Top-up error rate | Accounts go into arrears, passage is never blocked, retry with backoff |
| Ledger and balance mismatch | Nightly reconciliation diff not zero | Page on-call, block statement generation until resolved |

Business metrics also matter. I would track the share of trips paired cleanly, the share timed out, the share of plate reads needing review, the dispute rate and the adjustment rate per week.

## ML component (because the topic is ML system design)

**Problem framing:** Two ML tasks sit inside this system. The first is plate identification, which is OCR with a confidence score that routes reads to auto-accept or human review. The second is fraud detection for cloned tags and swapped plates, framed as anomaly detection on each vehicle's sequence of gantry reads.

**Labels:** OCR labels come from human review decisions and from tag reads on the same vehicle that confirm a plate. Fraud labels come from confirmed disputes and enforcement outcomes, and they are rare and delayed.

**Features:** The fraud model uses the implied speed between consecutive reads, which is distance over time difference. It also uses whether the same tag appears on two highways at once, a mismatch between axle count and account class, and a mismatch between the plate read and the tag's registered plate.

**Model choice and baseline:** The baseline is a physics rule that flags any pair of reads whose implied speed exceeds 250 km/h. The next step is a gradient-boosted classifier on the features above, followed by a sequence model only if the classifier plateaus.

**Offline and online metrics:** Offline, I would report precision at a fixed review budget and recall on confirmed fraud. Online, I would track reviewer hours per confirmed case, the dispute rate on fraud-flagged charges and revenue recovered.

**Serving and latency:** Scoring runs as a side consumer of the trip-closed topic, so it never blocks billing. A latency of minutes is fine for this use.

**Feedback loops:** Reviewers only see flagged cases, so labels are biased toward what the model already flags. I would send a small random sample of unflagged trips to review to keep an unbiased estimate of recall.

**Fairness and safety:** OCR error rates can differ by plate design, by state of issue and by lighting. I would measure error by plate type and by gantry, and I would never auto-bill a plate read below the confidence threshold. A human confirms every fraud flag before it touches an account.

## Follow-ups

**Follow-ups:** These are strong answers to each follow-up in the record.

1. **Duplicate event from a gantry retry:** The event ID is `gantry_id:seq`, which is the same on every retry. The trip processor checks a dedupe store before it applies an event and records the event ID in the same transaction as the trip update. The ledger's unique `charge_id` is a second line of defense.
2. **Exit before entry:** Pairing uses event time, not arrival time. The exit creates a `PENDING_ENTRY` trip, and the trip completes when the entry arrives or closes by policy once watermarks pass.
3. **Missing exit or missing entry:** A missing exit closes the trip after 24 hours at the farthest exit consistent with the mainline reads seen. A missing entry charges the longest trip ending at that exit, shortened by any mainline reads. Both charges are provisional, and a late read posts an adjustment.
4. **Payment failure or low balance:** Billing and payment are separate. The charge always posts to the ledger, and the account balance can go negative. A payment worker retries top-ups with backoff, then moves the account to arrears and a mailed invoice. The road never blocks a vehicle for a payment problem.
5. **Per-vehicle ordering:** The keyed topic is partitioned by `hash(vehicle_id)`, so one worker owns all of a vehicle's events. Ordering within the worker follows event time, not log offset, because uploads arrive late.
6. **Auditing years later:** Raw events, immutable rate versions and an append-only ledger are kept for 7 years. Each charge stores its causing event IDs and rate version, so an auditor can recompute it exactly. Corrections are reversal and recharge rows with a reason.
7. **Gantry offline for hours:** The gantry buffers locally and resends from its last acked sequence. Its heartbeat watermark stops advancing, so trips that could involve that gantry stay open instead of timing out wrongly.
8. **Price changes with open trips:** Rate tables are versioned and immutable, and the price is chosen by entry time. A trip that started under the old table is charged under the old table, even when it ends after the change.
9. **Crash after charging but before commit:** The retry recomputes the same `charge_id`, because it is a hash of trip ID, trip revision and kind. The ledger insert returns `ALREADY_EXISTS`, and the outbox row was written in the same transaction, so no duplicate payment request goes out.

## What a strong L4/L5 answer shows

**What a strong L4/L5 answer shows:** These are the signals the interviewer is grading.

- The candidate writes clean classes with a pricing strategy, an explicit trip state machine and deterministic IDs, and the code runs the worked example correctly.
- The candidate separates event delivery (at-least-once) from billing effect (exactly-once) and shows how idempotent writes connect the two.
- The candidate pairs by event time and explains watermarks, instead of assuming events arrive in order.
- The candidate states a clear, fair policy for missing reads and corrects mistakes with append-only adjustments.
- The candidate backs the architecture with numbers, picks a partition key for a stated reason and names the metrics that would catch each failure.
- An L5 answer adds replay-based reprocessing, multi-agency settlement and the fairness risk in plate OCR without being prompted.
