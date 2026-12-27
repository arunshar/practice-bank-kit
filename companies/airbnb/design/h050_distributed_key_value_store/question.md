# h050: Design a distributed key-value store

**Metadata:** kind system-design | topic ML system design | roles SWE, MLE | level not shown | round system design, 60 minutes, stage not shown | reported month not shown, before May 2026 | mentions 4 | frequency medium | source: a reported Airbnb interview (month not shown)

**Record status:** The source shows only a two-line summary of this question. Text that was added for practice is marked as such below.

## Problem

Design a key-value store that runs on many machines and grows when you add more of them. Clients need three operations:

- `get(key)` returns the current value, or says that there is none.
- `set(key, value)` creates or replaces the value. The caller can choose a time to live (TTL), and the key disappears after that time.
- `delete(key)` removes the key.

The store must stay available when machines fail, and reads must have low latency.

The design round puts weight on the CAP trade-off and on how keys are placed on nodes. Be ready to say what the store does during a network partition and why.

## Examples

The source shows no example. This table was written for practice, and it assumes the rules in the Assumptions list.

| Time | Call | Result |
|---|---|---|
| 0 s | `get("session:7")` | not found |
| 1 s | `set("session:7", "blue", ttl=10)` | OK |
| 5 s | `get("session:7")` | `"blue"` |
| 6 s | `set("session:7", "green", ttl=20)` | OK, and the key now expires at 26 s |
| 12 s | `get("session:7")` | `"green"`, because the second call replaced the first TTL |
| 26 s | `get("session:7")` | not found |
| 27 s | `delete("session:7")` | OK, although the key is already gone |

## Constraints

- The store must scale horizontally.
- The TTL must be configurable.
- High availability and low-latency reads are both required.
- The source gives no data size, request rate, value size, latency target or consistency target. Ask for them, and state your own numbers if the interviewer leaves them open.

## Variants

1. **Coding version:** Implement a key-value store in code. The source gives no interface or rules for this version. A practice version with TTL on one machine is in `answer.md`.
2. **Full design round:** Design the distributed system, with emphasis on CAP and on placement. The source text is cut off after the word "consistent", so "consistent hashing" is a likely reading and not a confirmed one.

The introduction of the source listing names a key-value store among the questions that are worth practicing for this company. The chat design page places it in one family with the booking and notification designs.

The trend report says that this question fell from 4 mentions to 0 in its latest window (8 May to 4 Nov 2026). Keep it prepared, but give the booking, chat and job scheduler designs more time.

## Follow-ups

The source shows no follow-ups. These are practice follow-ups written for this bank:

1. What happens to reads and writes when the network splits?
2. Why use consistent hashing, and how much data moves when a node joins?
3. How does a key expire on every replica, and how do you stop an old value from coming back?
4. What happens when two clients set the same key at the same time?
5. How do you keep p99 read latency low when one replica is slow?
6. How do you handle a key that receives far more reads or writes than the others?
7. How does a node catch up after ten minutes, one day or a lost disk?
8. How would the design change if one caller needs strong consistency?
9. How would you add a second region?

## Assumptions

None of these values came from the interviewer.

| Open point | Choice |
|---|---|
| Region | One region with three availability zones |
| Live data | 500 million keys, with 1 KB values and 100 bytes of key and header |
| Value limit | 1 MB. A larger object goes to an object store, and the value holds a pointer. |
| Peak traffic | 500,000 operations per second, with 90% reads |
| Latency | p99 of 5 ms for default reads and 10 ms for writes, inside the region |
| Availability | 99.99%, which allows about 4.3 minutes of downtime in 30 days |
| Default consistency | Eventual. A caller can ask for quorum reads on each request. |
| CAP choice | Stay available where possible. Each namespace sets how many replicas a write needs. |
| Concurrent writes | The highest version wins. Conditional writes are not in the first version. |
| Durability | A write acknowledged at the default level survives the loss of one node or one zone |
| TTL rule | Optional for each key, from 1 second to 90 days, with a default for each namespace |
| TTL on overwrite | Each `set` replaces the old TTL. Reading a key does not extend it. |
| TTL precision | No replica returns a value past its expiry by that replica's clock. Clocks may differ by a small, monitored amount. |
| Delete of a missing key | It succeeds, so a retry is safe |
| Scans and transactions | Not supported |
| Store or cache | It is a store. It never evicts live data to make room. |
