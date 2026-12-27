# h028: Parcel tracking with event counts, couriers and undo

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** online assessment on CodeSignal, length not shown | **Reported:** Jul 2026 | **Mentions:** 1

**Source:** a reported Airbnb interview (Jul 2026). The source gives the full interface of level 1. It gives only one short line for each of levels 2 to 4, so the methods of those levels are ours.

## Problem

You write a small parcel tracker inside a class that is given to you. The work comes in four levels. The next level opens when the unit tests of the current level pass. Data from earlier levels stays in use, so later methods should build on earlier ones.

**Level 1 (from the source):** A parcel has a string id. It keeps a separate running total for each event type, which is also a string.
- `record_event(parcel_id, event_type, count)` adds `count` to the total and returns the new total. It creates the event type when it is new.
- `get_event_count(parcel_id, event_type)` returns the total. It returns `None` when the parcel or the event type does not exist.
- `remove_event(parcel_id, event_type)` removes the event type from the parcel. It returns `True` when something was removed and `False` otherwise. A parcel that has no event types left is deleted.

The source writes these as `int? RecordEvent`, `int? GetEventCount` and `bool RemoveEvent`, with a nullable integer in the first two.

**Level 2 (the source says only that parcels are ranked by their number of recorded events):**
- `top_parcels(limit, rank_by="count")` returns up to `limit` pairs `(parcel_id, score)`. The highest score comes first, and ties go to the smaller id. The score is the sum of all totals of the parcel. With `rank_by="types"` it is the number of event types.

**Level 3 (the source says only that couriers are assigned and that events are recorded for a courier):** A parcel has at most one courier, and a courier can have many parcels.
- `assign_courier(parcel_id, courier_id)` makes this courier the parcel's courier and replaces any other one. It returns `False` when the parcel does not exist or already has this courier, and `True` otherwise.
- `get_courier(parcel_id)` returns the courier or `None`.
- `get_courier_parcels(courier_id)` returns the ids of the courier's current parcels in ascending order.
- `record_courier_event(courier_id, parcel_id, event_type, count)` works like `record_event`, but only the parcel's current courier may do it. Otherwise it returns `None` and changes nothing.
- `get_courier_event_count(courier_id, parcel_id, event_type)` returns the part of the total that this courier recorded, or `None` when there is none.

**Level 4 (the source says only that courier changes can be undone and that couriers can sign out):**
- `undo_courier_change(parcel_id)` undoes the latest assignment of this parcel that is not yet undone. It returns `False` when there is nothing to undo. Repeated calls step further back.
- `sign_out(courier_id)` ends the courier's session. All parcels of the courier lose their courier, and the method returns their ids in ascending order. It returns `None` when the courier is not signed in. An assignment signs a courier in.
- Undo never gives a parcel to a courier who is signed out at that moment. The parcel gets no courier in that case.

In code, write levels 1 and 2 as `BasicParcelTracker`, level 3 as `CourierTracker` and level 4 as `ParcelTracker`. The real assessment keeps one class that grows.

## Examples

**Example 1:** Level 1. This is the only example from the source.

| Call | Result |
|---|---|
| `record_event("A", "B", 5)` | `5` |
| `record_event("A", "B", 6)` | `11` |
| `get_event_count("A", "B")` | `11` |
| `get_event_count("A", "C")` | `None` |
| `remove_event("A", "B")` | `True` |
| `remove_event("A", "B")` | `False` |

Examples 2 to 5 are ours, and they follow the Assumptions section.

**Example 2:** Level 2. The calls are `record_event("p2", "scan", 3)`, `record_event("p1", "scan", 2)`, `record_event("p1", "load", 1)` and `record_event("p3", "scan", 9)`.

| Call | Result |
|---|---|
| `top_parcels(2)` | `[("p3", 9), ("p1", 3)]` |
| `top_parcels(9)` | `[("p3", 9), ("p1", 3), ("p2", 3)]` |
| `top_parcels(9, "types")` | `[("p1", 2), ("p2", 1), ("p3", 1)]` |

**Example 3:** Level 3, on a new tracker.

| Call | Result | Reason |
|---|---|---|
| `assign_courier("A", "ann")` | `False` | The parcel does not exist yet. |
| `record_event("A", "scan", 5)` | `5` | |
| `assign_courier("A", "ann")` | `True` | |
| `record_courier_event("ann", "A", "scan", 2)` | `7` | |
| `get_courier_event_count("ann", "A", "scan")` | `2` | |
| `assign_courier("A", "bob")` | `True` | |
| `record_courier_event("ann", "A", "scan", 1)` | `None` | `ann` is no longer the courier. |
| `get_courier_event_count("ann", "A", "scan")` | `2` | Her share stays. |

**Example 4:** Level 4, undo. Parcel `A` exists and has no courier.

| Call | Result | Courier of `A` after the call |
|---|---|---|
| `assign_courier("A", "ann")` | `True` | `ann` |
| `assign_courier("A", "bob")` | `True` | `bob` |
| `undo_courier_change("A")` | `True` | `ann` |
| `undo_courier_change("A")` | `True` | nobody |
| `undo_courier_change("A")` | `False` | nobody |

**Example 5:** Level 4, sign-out after a reassignment. Parcels `A` and `B` exist and have no courier.

| Call | Result | Reason |
|---|---|---|
| `assign_courier("A", "ann")` | `True` | |
| `assign_courier("B", "ann")` | `True` | |
| `assign_courier("A", "bob")` | `True` | |
| `sign_out("ann")` | `["B"]` | `A` belongs to `bob` now. |
| `sign_out("ann")` | `None` | She is already signed out. |
| `undo_courier_change("A")` | `True` | `A` has no courier now, because `ann` is signed out. |

## Constraints

- The source states no limits on parcels, event types, counts or calls.
- The source says that passing the tests matters more than speed. A supplied script, `run_single_test.sh`, runs one test from the terminal.
- A `count` is an integer of at least 1, and a `limit` is an integer of at least 0. Names are non-empty strings. These limits are ours.

## Variants

The source shows no variants. Both variants below are ours, because the short level descriptions allow more than one reading.

**Ranking by event types (coded as `rank_by="types"`):** "Number of recorded events" can also mean the number of different event types on a parcel.

**One undo order for the whole system (coded as `GlobalUndoTracker`):** `undo_last_change()` replaces the undo per parcel. It undoes the latest courier change anywhere, and a sign-out counts as one change. Undoing a sign-out signs the courier in again and gives back every parcel that the sign-out released. A change whose parcel was deleted in the meantime is skipped. The method returns `False` when nothing is left to undo.

## Follow-ups

In the source, levels 2 to 4 act as the follow-ups. The questions below are ours.
1. The ranking is asked for after almost every event, and there are millions of parcels. What would you change?
2. How would you add a redo?
3. What changes if undo must also take back the events that the courier recorded?
4. The undo history grows without end. How would you limit it?
5. A courier must hold at most a fixed number of parcels. Where does that rule go, and what does it do to undo?
6. How would you make the tracker safe for many threads?
7. The tracker must survive a restart. How would you store it?

## Assumptions

1. **Signatures of levels 2 to 4:** The source says that they are not shown. All names, arguments and return values there are ours.
2. **Counts:** A count below 1, a boolean or a non-integer raises `ValueError`. The source does not say when `RecordEvent` returns null, so ours never returns `None`.
3. **Names:** An empty or non-string name raises `ValueError`. Any other text is allowed, and names are case-sensitive. A rejected call changes nothing.
4. **Ranking:** The default score is the sum of the totals. Ties go to the smaller id in plain string order, so `"p10"` comes before `"p2"`. A limit of 0 gives an empty list.
5. **Assignment needs a parcel:** Only `record_event` creates parcels. Assigning a missing parcel returns `False`.
6. **Same courier again:** Assigning the present courier returns `False` and adds nothing to undo.
7. **Shares:** A courier event adds to the normal total too. The share stays after a reassignment, an undo or a sign-out. `remove_event` removes the shares of that event type.
8. **Deleted parcels:** Deletion also removes the courier, the shares and the undo history. A parcel that is created later with the same id starts empty.
9. **Scope of undo:** Undo works on one parcel, goes back any number of steps, and touches only the courier. It does not change recorded events, and there is no redo.
10. **Sign-out and undo:** A sign-out cannot be undone in `ParcelTracker`, and it does not count as a step. If `bob` replaced `ann` and then signed out, an undo gives the parcel to `ann`.
11. **Undo with no visible effect:** Undo returns `True` when it used up a step, even if the parcel had no courier before and after.
12. **Sign-in:** A successful assignment signs the courier in, also after an earlier sign-out. Losing a parcel through a reassignment or an undo does not sign anyone out. Undo checks only whether the courier is signed in now.
13. **Sign-out with no parcels:** A courier who is signed in but has no parcels gets an empty list. An unknown courier gets `None`.
