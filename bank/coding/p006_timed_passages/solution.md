# Solution: supply sled through timed ice passages

## Clarifying questions

- **May the sled wait at a camp?** Yes, and there is no limit on the waiting time.
- **Must the whole crossing fit in one window?** Yes. A check of the departure time alone is not enough.
- **Are the limits included?** Yes. A crossing may start exactly at `open` and end exactly at `close`.
- **Can windows overlap or arrive unsorted?** Yes to both.
- **Can a crossing take zero minutes?** Yes. The algorithm must accept edges of length zero.

## Brute force

Simulate the clock one minute at a time. Keep the set of camps that the sled could occupy, and try every passage from each of them. With a time horizon of `T` and `E` passages, this takes about `T * E` steps or more. The horizon can be one billion minutes, so this only works for tests. The test file uses it as the oracle.

## Key idea

**Step 1, convert windows to departure ranges:** A window `(open, close)` allows departures from `open` to `close - duration`. Drop the window if this range is empty. Sort the remaining ranges and join the ones that overlap.

Joining departure ranges is safe. Each departure in the joined range belongs to at least one original window that holds the full crossing. Joining the windows themselves before the subtraction would be wrong, because it would permit a crossing that spans two windows.

**Step 2, find the next departure:** For a sled that is ready at minute `t`, binary search finds the last range that starts at or before `t`. If `t` lies inside this range, the sled departs at once. Otherwise it waits for the start of the next range.

**Step 3, run Dijkstra on arrival times:** The key of a camp is its earliest known arrival time. The search relaxes each passage with the departure from step 2.

## Correctness argument

Let `A(t)` be the arrival time over one passage for a sled that is ready at minute `t`. Two facts hold.

1. `A(t) >= t`, because waiting and crossing never take negative time.
2. `A` never decreases when `t` grows. Any departure that is available to a later sled is also available to an earlier one, because the earlier sled can wait.

Fact 2 means that reaching a camp earlier is never a disadvantage. An optimal plan can therefore use the earliest arrival at every camp along its route.

Fact 1 gives the usual Dijkstra argument. Consider the camp with the smallest key in the heap. Any other route to it must leave the finished set through some camp with an equal or larger key. The rest of that route cannot reduce the time. The smallest key is therefore final, and the first time that `target` leaves the heap gives the answer.

## Complexity

Let `V` be the number of camps, `E` the number of passages, and `W` the number of windows.

- The preparation takes O(W log W) time in the worst case.
- Each passage is relaxed at most once per final camp, so there are at most E binary searches with cost O(log W) each.
- The heap holds at most E + 1 entries, so its work is O(E log E).
- The total is O(W log W + E log E + E log W) time and O(V + E + W) memory.

A finished camp is not expanded twice, because an old heap entry has a key that is strictly larger than `best`. Equal keys are pushed only once, because the update requires a strict improvement.

## Follow-up answers

**1. Return the plan:** Store the previous camp, the passage index and the departure time whenever `best[v]` improves. Walk back from `target` and reverse the list. The strict improvement test prevents loops, including loops of zero duration.

**2. Latest departure for a deadline:** Search backward from `target`. The key of a camp is the latest time at which the sled can still be there. For a passage from `u` to `v` with limit `L` at `v`, find the latest allowed departure `d` with `d + duration <= L`. Process camps from the largest key to the smallest. The answer is valid when the key of `source` is at least `start`.

**3. No waiting:** Fact 2 fails, because an early sled can miss a window that a later sled catches. One best time per camp is then not enough. The state must be a pair of camp and time. The number of states can grow with the time horizon, so ask for bounds or for limited waiting before choosing a method.

**4. Daily windows:** Store the departure ranges for one day of length `P`. For a ready time `t`, write `t = q * P + r`, and search with `r`. If no range remains today, use the first range of the next day and add `P`. A window that crosses midnight needs care. Compute its departure range first, and then split that range at midnight. Splitting the window itself would forbid valid crossings over midnight.

## Pitfalls

- Checking `open <= d <= close` ignores the time that the crossing needs.
- Merging raw windows allows a crossing over two touching windows.
- Skipping the merge of departure ranges breaks the binary search. A short late range can hide a long range that started earlier.
- Stopping when `target` is first pushed, before it is popped, can return a value that is too large.
- Testing `if best[v]` treats an arrival at minute 0 as missing. The code compares with `None` for this reason.
