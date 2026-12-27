# g088: Highway toll system class design and scalable toll collection

**Metadata:** kind system-design (object-oriented design plus distributed design), topic ML system design, roles SWE, level full-time with no level stated, round onsite (it came right after the toll calculation coding problem g040 in the same loop), reported month Sep 2026 (events from Jul to Sep 2026), mentions 1.

**Source:** a reported Google interview (Sep 2026). The same loop also had an ML fundamentals round with resume mining (g092), a BigQuery round and a recommendation system design (g089). The candidate passed.

## Problem

You are asked to design an electronic toll collection system for a high-speed highway network. Vehicles never stop at a booth. Roadside gantries read a transponder tag or photograph the license plate as each vehicle passes at speed.

The interview has two layers. First, you write class interfaces for the core domain model in code. Second, you discuss how the same model runs as a distributed service at national scale.

The system must do five things.

1. It must define the core entities and how they relate. The expected entities include vehicles, gantries or toll plazas, road segments, trips and toll charge records.
2. It must open a trip when a vehicle passes an entry point. When the vehicle passes an exit point, it must compute the charge from the entry, the exit, the vehicle class and the pricing rules.
3. It must cope with messy input. Events can arrive twice, arrive out of order, or never arrive at all (for example, a missing exit read). Payments can fail.
4. It must scale to many toll stations, millions of vehicles and a high rate of incoming events. You should cover partitioning, storage and fault tolerance.
5. It must bill correctly, process each event exactly once in effect (idempotency), and keep toll records that an auditor can verify later.

You should state your assumptions wherever the prompt is silent.

## Examples (data)

The prompt gives no numeric examples. The following worked data is consistent with the prompt and is used in the answer.

```text
Highway H1 gantries in order: G1 (km 0), G2 (km 12), G3 (km 30), G4 (km 55)
Rate table (closed system, per km):  CAR 0.10, TRUCK_2AXLE 0.25, TRUCK_5AXLE 0.40
Peak multiplier 1.5 on weekdays 07:00-09:00 and 16:00-19:00, keyed by entry time

Event stream for tag T-77 (CAR):
  e1  ENTRY  G1  08:05:10  seq=1001
  e1  ENTRY  G1  08:05:10  seq=1001   (duplicate from gantry retry)
  e2  EXIT   G4  08:41:55  seq=1002

Expected result: one trip G1 -> G4, 55 km x 0.10 x 1.5 = 8.25, one charge record.

Out-of-order case for tag T-88 (TRUCK_2AXLE):
  EXIT G3 arrives at the server before ENTRY G2 (both reads valid)
  Expected result: one trip G2 -> G3, 18 km x 0.25 = 4.50 off-peak.

Missing-exit case for tag T-99 (CAR):
  ENTRY G2 at 10:00, no further reads for 24 hours
  Expected result: trip closed by timeout and charged by the stated policy.
```

## Variants

1. **Open road tolling:** each gantry charges a fixed amount on its own. No trip pairing is needed, and the design reduces to idempotent per-passage charging.
2. **Closed system:** the charge depends on the entry and exit pair. This is the main version in the report, and trip pairing is the hard part.
3. **Plate-only vehicles:** a vehicle has no transponder, so a camera reads the plate. The system needs an OCR step, a confidence threshold, manual review and a bill mailed to the registered owner.
4. **Dynamic pricing:** the rate changes with time of day or live congestion. The design must decide which timestamp sets the price.
5. **Interoperability:** a tag issued by another toll agency passes your gantry. You must settle the charge with that agency.
6. **Pure OOP version:** the trends report lists the question in the coding table as an object-oriented design task. Some interviewers may stop after the classes and a single-process implementation.

## Follow-ups

1. How do you handle a duplicate event from a gantry that retried its upload?
2. How do you handle an exit event that reaches the server before its entry event?
3. What happens when the exit read is missing, or the entry read is missing?
4. What happens when a payment fails or a prepaid balance is too low?
5. How do you partition events and trips so that one vehicle's events are processed in order?
6. How do you store records so that a disputed charge can be audited and corrected years later?
7. How do you survive a gantry losing its network link for several hours?
8. How do you change prices without breaking trips that are already open?
9. How do you avoid charging a vehicle twice when a worker crashes after charging but before it records the commit?

## Assumptions

**Assumptions:**

- The network is a closed tolling system with distinct entry and exit gantries on each ramp. Mainline gantries also exist and give extra reads along the route.
- Each gantry has local storage, a monotonically increasing per-gantry sequence number and a GPS-disciplined clock. It buffers events for at least 72 hours when the uplink is down.
- The primary vehicle key is the transponder tag ID. A plate read is the fallback key, and a plate becomes usable only after OCR confidence passes a threshold or a human confirms it.
- The vehicle class comes from the tag account. An axle counter at the gantry can override it when the two disagree, and the higher measured class wins pending review.
- The price is set by the rate table that was active at the entry time. Rate tables are versioned and never edited in place.
- A trip with no exit after 24 hours closes as a "max-distance" charge from the entry to the farthest exit in the direction of travel. The driver can dispute it, and a later mainline read can shorten it.
- A trip with an exit but no entry is charged as the longest possible trip that ends at that exit, unless mainline reads prove a shorter one.
- Charges post to a prepaid account balance. A failed card top-up does not block passage. The account goes into arrears, and collection runs later.
- Scale targets are 10,000 gantries, 50 million registered vehicles, 200 million passage events per day and a peak of 5 times the average rate.
- Billing must be exactly-once in effect, while event delivery is at-least-once. Records must be retained for 7 years.
- The interview is about one country and one operator. Multi-agency settlement is a follow-up only.
