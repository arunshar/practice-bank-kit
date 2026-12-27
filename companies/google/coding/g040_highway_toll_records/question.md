# g040: Highway toll record processing with a directed fare table

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (useful for Research Engineer coding rounds), level full-time with no level stated, round onsite coding (one loop used it as the third question before a toll-system design), reported Jul to Sep 2026, mentions 1 (two reports describe it).

**Sources:** a reported Google interview (Aug 2026) and a reported Google interview (Sep 2026).

## Problem

A highway has N toll checkpoints with IDs 0 through N-1. Every time a vehicle drives past a checkpoint, the system writes a record that holds the license plate and the checkpoint ID. The records for the whole day arrive in time order.

You also get an N by N fare table. The entry fare[a][b] is the charge for a vehicle whose previous sighting was checkpoint a and whose current sighting is checkpoint b. The table is directed, so fare[a][b] and fare[b][a] can differ.

A vehicle pays nothing for its first record of the day. Each later record for the same plate adds fare[previous checkpoint][current checkpoint] to the bill. Vehicles may reverse direction, and a vehicle may pass the same checkpoint more than once. You must process the records in the given order.

Return the total toll collected from all vehicles for the day.

## Input format in the practice version

The first line holds "N M". The next N lines each hold N integers, which form the fare table. The next M lines each hold "license checkpoint". The output is one integer.

## Constraints

1 <= N <= 200, 1 <= M <= 200,000, 0 <= fare[a][b] <= 10^6, and every checkpoint ID lies in [0, N-1].

## Examples

**Example 1 (constructed from the stated rules):**

```
N = 3
fare = [[0, 5, 9],
        [4, 0, 3],
        [8, 2, 0]]
records = [("A", 0), ("B", 2), ("A", 1), ("A", 2), ("B", 1), ("A", 0)]
```

Car A pays 0, then fare[0][1] = 5, then fare[1][2] = 3, then fare[2][0] = 8, for 16. Car B pays 0, then fare[2][1] = 2, for 2. The answer is 18.

**Example 2 (repeat at the same checkpoint):** with the same table, records [("X", 1), ("X", 1)] cost fare[1][1] = 0, so the answer is 0.

**Example 3 (each car seen once):** any table with records [("P", 0), ("Q", 1), ("R", 2)] gives 0, because every record is a first sighting.

**Example 4 (overflow scale):** with every fare equal to 10^6 and 200,000 records for one plate, the total is 199,999 times 10^6, which is about 2 times 10^11. That value does not fit in a 32-bit integer.

## Variants

1. **Per-vehicle bill:** return a map from plate to its total toll for the day.
2. **Streaming processor:** records arrive one at a time, and the system must report the running total and each record's charge as it arrives.
3. **Raw text input:** parse the practice-page text format and print the single total.
4. **Multi-day log:** each record also carries a day number, and the first record of each plate on each new day is free again.

The source reports describe only the base problem and the text format. Variants 1, 2 and 4 are likely interviewer extensions and are marked as such.

## Follow-ups

1. How large can the total get, and which integer type do you need?
2. How would you handle a stream that never ends, where memory for every plate seen so far keeps growing?
3. What changes if records can arrive slightly out of time order?
4. How would you split this work across many machines when the record volume is very large?
5. How would you validate bad input, such as an unknown checkpoint ID or a malformed line?
6. The second report moved on to an object-oriented toll-system design (see g088). How would your function become classes there?

## Assumptions

- **Plate identity:** plates are case-sensitive strings compared exactly, and leading or trailing whitespace is stripped by the parser.
- **Self loops:** a vehicle seen twice in a row at the same checkpoint pays fare[c][c], which is often 0 but is read from the table.
- **Validation:** checkpoint IDs are trusted to lie in [0, N-1] for the core function, and the parser raises ValueError on an ID outside that range.
- **Empty input:** zero records give a total of 0, even though the constraints say M >= 1.
- **Order:** records are already in time order, so no sorting happens in the base problem.
- **Multi-day variant:** the day number never decreases along the record list.
