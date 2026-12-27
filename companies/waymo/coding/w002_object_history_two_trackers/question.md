# w002: Merge object histories across two tracking systems

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding (coding round 1 in one full report) | **Reported:** Jul 2026 and Sep 2026 (one report covers an Apr to Jun 2026 interview) | **Mentions:** 2 (the Q4 2026 trend guide counts 2 from May to Oct 2026, and the question page shows only a low frequency band) | **Difficulty:** medium

**Source:** This is a reported Waymo interview (Sep 2026). The source gives the three methods and a list of open questions. It gives no sample data.

## Problem

Two perception systems, A and B, watch the same scene. Each system tracks physical objects and gives each object a string ID of its own. The IDs are local, so one truck can be `a1` in system A and `b7` in system B. The ID `7` in A and the ID `7` in B have no relation unless someone states one.

Write a class `ObjectTracker` with three methods.

- `addLink(a_id, b_id)` states that this ID of system A and this ID of system B name the same physical object.
- `addObservation(observation)` stores one record that came from either system.
- `getHistory(system, object_id)` takes an ID from either system and returns the full history of that physical object. The history holds the records from both systems, earliest timestamp first.

Every returned record must still show the system it came from, the ID it was reported under, and its metadata.

The calls can come in any mix. The starter code gives this record type, which is a choice of this bank because the source does not define one:

```python
@dataclass(frozen=True)
class Observation:
    system: str                      # "A" or "B"
    object_id: str
    timestamp: int | float
    metadata: Mapping[str, object]   # defaults to an empty dict
```

In the real round the interviewer only spoke the problem. There was no written text and no starter code, so practice asking for the missing rules first.

## Examples

The source suggests the situations in examples 1, 2 and 3. All of the data is written for this bank, and example 4 is entirely this bank's own. Each record is shown as `(system, id, timestamp, tag)`.

**Example 1:** Records arrive before any link.

```text
addObservation (A, a1, 10, x)
addObservation (B, b7, 5, y)
getHistory(A, a1)  ->  x
getHistory(B, b7)  ->  y
addLink(a1, b7)
getHistory(A, a1)  ->  y, x
getHistory(B, b7)  ->  y, x
```

**Example 2:** A link arrives after both IDs have a history, and then an old record arrives.

```text
addObservation (A, a1, 1, p)
addObservation (A, a1, 4, q)
addObservation (B, b7, 2, r)
addObservation (B, b7, 3, s)
addLink(a1, b7)
addObservation (B, b7, 0, late)
getHistory(A, a1)  ->  late, p, r, s, q
getHistory(B, b7)  ->  late, p, r, s, q
```

**Example 3:** Two links join three IDs.

```text
addObservation (A, A1, 3, x)
addObservation (B, B1, 1, y)
addObservation (A, A2, 2, z)
addLink(A1, B1)
getHistory(A, A2)  ->  z
addLink(A2, B1)
getHistory of A1, B1 or A2  ->  y, z, x
```

**Example 4:** This case has an unknown ID and an ID with no link.

```text
addObservation (A, a1, 1, x)
getHistory(B, zzz)  ->  empty list
getHistory(A, a1)   ->  x
```

## Constraints

The source gives no limits. This bank uses the following ones.

- There are up to $10^5$ calls in total, in any mix.
- A chain of links can be tens of thousands of IDs long.
- Timestamps can arrive out of order, can repeat and can be negative.

## Variants

1. **Batch input:** All links and all records are given up front, as one full report describes the task. Write `build_histories(links, observations)`. It returns a dict from every `(system, id)` that appears in the input to the full history of its object, as a tuple.
2. **Mostly queries:** `getHistory` is called far more often than the other two methods. Write `FastQueryObjectTracker` with the same three methods and the same results. The source raises this case.
3. **Strict one-to-one links:** Each ID may have at most one partner in the other system. Write `OneToOneObjectTracker`, where `addLink` raises `ValueError` for a link that conflicts with an earlier one. The source asks which link rule holds, and the class is this bank's version of the strict rule.

## Follow-ups

The source lists the first four as rules to settle before coding.

1. Are links one-to-one, or can one ID link to several IDs on the other side?
2. Can a link arrive after records for its IDs already exist?
3. What does `getHistory` return for an unknown ID, and for an ID that has no link?
4. How are records with equal timestamps ordered?

This bank adds three more.

5. How would you support removing a wrong link?
6. The stream never ends. How do you keep memory bounded?
7. Several threads call the tracker at once. What do you protect?

## Assumptions

- **Link rule:** Links are many-to-many and carry through chains. If A1 links to B1 and B1 links to A2, then all three name one object. Variant 3 uses the strict rule.
- **Link timing:** A link can arrive before or after the records of its IDs. It applies to past and future records.
- **Repeated link:** Stating the same link again changes nothing.
- **Unknown ID:** `getHistory` returns an empty list. An ID that has links but no records on any linked ID also returns an empty list.
- **Unlinked ID:** `getHistory` returns that ID's own records.
- **Ties:** Records with equal timestamps come back in the order in which `addObservation` received them, across both systems. The batch variant uses the order of the input.
- **Repeated record:** The tracker keeps both copies, because the source states no rule for duplicates.
- **Valid input:** A system is exactly `"A"` or `"B"`. An ID is a non-empty string. A timestamp is an `int` or a finite `float`, and a `bool` is rejected. Any other value raises `ValueError`, and the failed call stores nothing.
- **Returned list:** Each call returns a new list, so the caller can change it safely. The records are the stored objects, and the caller must not change their metadata.
- **Clock:** Both systems use the same clock, so their timestamps can be compared directly.
