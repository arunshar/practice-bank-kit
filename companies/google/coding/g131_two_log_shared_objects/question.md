# g131: Objects that appear in both of two logs with at least two clients, under a memory limit

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE and infrastructure engineer, level PhD intern, round coding round 1 (45 minutes), last asked Nov 2025, mentions 1, difficulty medium.

**Source:** a reported Google interview (Nov 2025). The page marks the frequency as a single report. It files the round under onsite coding, but the linked discussion calls it a phone screen for an internship.

## Problem

You have two log files, one for each of two days. Each entry is a triple `(timestamp, obj_id, client_id)`. It says that a client used an object at some time.

Find every `obj_id` that meets both conditions.

- The object appears in both files.
- At least two different clients used the object. Count the clients over both files together.

Write `shared_objects(log_a, log_b) -> list[str]`. Each log is an iterable of triples. The name is mine.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine.

| # | log A | log B | output | reason |
|---|---|---|---|---|
| 1 | `(t1, X, c1), (t2, X, c2), (t3, Y, c1)` | `(t4, X, c1), (t5, Z, c2)` | `[X]` | X is the one shared object, and it has the clients c1 and c2 |
| 2 | `(1, X, c1)` | `(2, X, c2)` | `[X]` | Each file shows one client, and together there are two |
| 3 | `(1, X, c1), (2, X, c1)` | `(3, X, c1)` | `[]` | X has three entries but only one client |
| 4 | `(1, X, c1), (2, X, c2)` | `(3, Y, c1)` | `[]` | X is missing from log B |

## Constraints

The source gives no sizes. It says only that in a later step neither file fits in memory. For practice, assume $10^9$ entries in each file.

## Variants

1. **Another number of clients (the source mentions a larger threshold):** An object needs at least `min_clients` different clients. Write `shared_objects_with_clients(log_a, log_b, min_clients)`.

## Follow-ups

The first three come from the source. The last one is mine.

1. What does it cost to intersect the sets of objects of the two files?
2. Neither file fits in memory. Design a solution that reads the files as streams. Write `shared_objects_from_files(path_a, path_b, max_rows, min_clients=2, work_dir=None)`. It yields the objects one by one and holds about `max_rows` rows in memory.
3. How do you run this on many machines? Write `shared_objects_by_parts(path_a, path_b, parts, work_dir=None)`, which does the same work on one machine in `parts` separate steps.
4. A third day arrives, and an object must now appear in all three files. What changes?

The interviewer has a preferred design for follow-up 2, so be ready to defend your choice against another one.

## Assumptions

- **Timestamp:** It plays no role in the result. It can have any form.
- **Order of the entries:** The files are not sorted, not even by time.
- **Repeated entries:** The same triple or the same pair of object and client can occur many times. Repeats add nothing.
- **Order of the output:** The source gives no order. The result is in ascending order of `obj_id`, compared by character code. Each object appears once.
- **Ids:** They are nonempty strings and are compared exactly, so `x` and `X` differ.
- **Empty log:** The result is empty.
- **File format:** Each line is `timestamp,obj_id,client_id` in UTF-8, with no comma inside a field. A line with another number of fields or with an empty id raises `ValueError`. This includes blank lines. The last line may lack its line break.
- **Limits:** `min_clients` and `parts` must be integers of at least 1, and `max_rows` must be at least 2. Other values raise `ValueError`.
- **Temporary files:** None remain after the work ends or stops with an error.
