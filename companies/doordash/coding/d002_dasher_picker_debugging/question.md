# d002: Debugging round: dasher picker and load balancer

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** onsite debugging round, 60 minutes | **Reported month:** Nov 2026 (latest), with Feb 2026 and Oct 2026 reports | **Mentions:** 27

**Source:** a reported DoorDash interview (Nov 2026). The source describes the task and its versions, but it shows no starter code and no sample data. The API details, the starter file and every example below are therefore a reconstruction.

## Problem

You inherit a class of roughly 200 lines that hands incoming orders to N dashers. The interviewer may call it `LoadBalancer`, `DasherPicker` or `DasherMap`. It is supposed to work in round-robin order, and it does not work correctly.

The class stores dashers under integer slots `0 .. n-1` with no holes. It has these operations:

- `add(dasher_id)` puts a dasher in the next unused slot.
- `remove(dasher_id)` takes a dasher out of the pool.
- `adjust_key(gap)` is the helper behind `remove`. It takes out the dasher at slot `gap` and moves the last entry into that slot. Nobody else moves.
- `pick()` returns the next dasher in round-robin order. The dasher stays in the pool.

**Task 1:** Find the bugs and repair them. They concern the state, the boundaries and the removal logic. Keep every signature and the running time of each operation.

**Task 2:** Redesign the pick so that it uses consistent hashing. The same key must keep its node, and a change in membership may move only a small share of the keys. Write a working `HashRing` with `add_node`, `remove_node` and `get_node`, and then discuss virtual nodes.

You write your own tests. The interviewer also grades how you would test this code in production.

**How to drill Task 1:** `buggy_starter.py` in this folder is a broken version with the same public names. Run `cp buggy_starter.py exercise.py` and then `practicebank test d002`. Run `practicebank blank d002 --force` to get the blank exercise back.

## Examples

All nine examples are this bank's own. The source gives none.

| # | Start | Operations | Result |
|---|---|---|---|
| 1 | `DasherPicker(a, b, c)` | seven picks | `a b c a b c a` |
| 2 | `DasherPicker(a, b, c, d)` | `remove(b)` | slots `{0: a, 1: d, 2: c}` |
| 2 | the same object | `remove(d)`, then three picks | slots `{0: a, 1: c}`, then `a c a` |
| 3 | `DasherPicker(a, b, c)` | two picks, `remove(c)`, three picks | `a b`, then `a b a` |
| 4 | `DasherPicker()` | `pick()` | `None` |
| 5 | `DasherPicker(a, b, c, d)` | two picks, `remove(b)`, four picks | `a b`, then `c a d c` |
| 6 | `WeightedDasherMap` with `a: 1`, `b: 3` | many picks | about 25% `a` and 75% `b` |
| 7 | `TrafficRouter` with p0 up, p1 down, p2 up | six requests | `p0 p2 p0 p2 p0 p2` |

**Example 8, `HashRing` with one point per node:** The points are A at 10, B at 20 and C at 20. The table shows the owner for each key hash.

| Key hash | 3 | 10 | 11 | 20 | 21 |
|---|---|---|---|---|---|
| Owner | A | A | B | B | A |

**Example 9, `assign_bounded`:** The points are A at 10 and B at 20, and four keys hash to 1, 2, 3 and 4. With 0% slack the result is `A A B B`. With 50% slack it is `A A A B`.

## Constraints

- The source states no size limits.
- `add`, `remove`, `adjust_key` and `pick` must each keep their O(1) cost. A scan of the whole map is not allowed.
- Do not change the public names, the parameters or the input types.
- Use the standard library only.

## Variants

1. **Traffic router (recent, Python on HackerRank, `unittest` suite supplied):** The classes are `Pod`, `Backend`, `HttpRequest` and `TrafficRouter`.
   - Part 1 repairs `TrafficRouter.route(request)`, so that requests spread evenly over the pods that are up.
   - Part 2 is `ConsistentHashRouter`. A user keeps landing on one pod, and adding or removing a pod moves few users. The goal is a high hit rate in the session cache that each pod keeps in memory.
2. **Random `DasherMap`:** The bugs are similar, but `pick()` draws a random dasher. The redesign is a weighted draw (`WeightedDasherMap`) or a repair of the random seed. Consistent hashing is not asked.
3. **Draw and remove (like LeetCode 380):** `take()` draws a random dasher and removes it in O(1).
4. **Index map:** This is the slot layout of the base problem with a uniform random `pick()`. Picking and removing stay separate.
5. **`DeliveryAssignmentService` (minority):** `add_dasher` registers a free dasher. `pick_dasher` draws a random one and removes it. An `adjust_map` helper closes the hole with the final entry. The outside `RemoteDeliveryRecordingService` has one method, `record_delivery(delivery_id, dasher_id)`, and it is correct by assumption. Repair bugs, design problems and code quality without raising any running time. It ends with a pull request discussion, and hashing is not a general requirement here.
6. **Backends or workers:** Only the names change.
7. **Random picker plus consistent hashing (Oct 2026 report):** The second part asked for consistent hashing. The interviewer first agreed that virtual nodes could be left out, and later appeared to want them.

The version that is built from nothing and driven by commands is d014.

## Follow-ups

1. What happens when a dasher node joins or leaves?
2. How do you bound the variance of the load? (`assign_bounded` is the coded form.)
3. How would you deploy this in a real distributed system?
4. How would you test this in production code?
5. Should whole methods be synchronized, or only smaller blocks?
6. What changes when several processes share the picker? Cover membership, concurrent updates and failures.
7. If this were a pull request, what else would you change to follow conventions and good practice?
8. **Extra, added by this bank:** Example 5 makes dasher d wait behind a after a removal. Can removals leave the rotation of the others untouched? (`FairDasherPicker`)

## Assumptions

- **Pick and removal:** `pick()` keeps the dasher in the pool. Only `take()`, `pick_dasher()` and `assign_delivery()` remove one.
- **Empty pool:** Every pick, route and lookup returns `None` when nothing is available.
- **Failed ring change:** If the hash function raises during `add_node`, the ring stays unchanged.
- **Errors:** A repeated or empty name raises `ValueError`. Removing an unknown name raises `KeyError`. A slot outside `0 .. n-1` raises `ValueError`, and so does a negative slot or a boolean. `HashRing` raises `ValueError` for a `virtual_nodes` value that is not a positive integer and for a key that is not a string. `assign_bounded` raises it for a slack that is not an integer of at least 0.
- **Cursor after a removal:** The cursor keeps its slot number. It returns to 0 only when that slot no longer exists.
- **Fair rotation:** `FairDasherPicker` returns the dasher that has waited longest, and a newcomer joins at the back.
- **Random source:** The generator is a constructor argument. If it is absent, the object creates one generator and keeps it.
- **Weights:** Weights are positive integers, so the shares are exact.
- **Failed recording:** If the outside service raises, the dasher returns to the pool and the error reaches the caller. `assign_delivery` records nothing when nobody is available.
- **Traffic router:** It serves one backend and reads `backend.pods` on each call, so callers may edit that list. After a pod is used, the search continues with the pod after it.
- **Hash router membership:** `ConsistentHashRouter` copies the pods at construction. Later changes go through `add_pod` and `remove_pod`. The availability flag is read on every request.
- **Down pod on the ring:** Its users go to the next available pod clockwise, and they return when it recovers.
- **Virtual nodes:** The interviewer's position was unclear, so the ring supports them. Point `i` of a node has the hash of the text `node#i`, with `i` from 0.
- **Touching and ties:** A key belongs to the first point whose hash is at least its own, so an equal hash counts as a hit. After the last point it wraps to the first. If two nodes share a hash, the smaller name wins.
- **Load limit:** The limit is $\lceil m(100+s)/(100n) \rceil$ for $m$ keys, $n$ nodes and $s$ percent slack. Keys are placed in input order. Keys without any node raise `ValueError`.
