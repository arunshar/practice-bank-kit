# f013 solution: Stream filter with a changing blacklist

**Clarifying questions:**

1. Does the base filter call flip the status, or does it carry a sign? I assume a flip for the base problem and a flag for the follow-up.
2. Does `updateFlag = true` on the filter call mean "add to the blacklist"? I assume yes. Then a filter call with `true` leads to an output with `false`.
3. Does a value count as already arrived when it was blocked on arrival? The source trace says yes, because removing 1 sends `+1`.
4. Is every repeated visible input sent again, or only the first one? I assume every one.
5. Must an edit that changes nothing stay silent? I assume yes, because visibility did not flip.

**Brute force:** Keep a log of every call. For each input, replay the filter calls for that value to learn whether it is blocked. For each filter edit in the follow-up, also scan the log to see whether the value ever arrived. One call costs $O(n)$ after $n$ calls, so the whole run costs $O(n^2)$ time and $O(n)$ memory.

**Optimal approach:** The output for a value depends on two facts about that value only. The first fact is whether it is blocked now. The second fact, needed only in the follow-up, is whether it has ever arrived. Two hash sets hold these facts.

- `blocked` holds the values on the blacklist now.
- `seen` holds every value that has arrived, and this includes arrivals that were blocked.

The base class needs only `blocked`. A filter call adds or removes the value, and an input call checks membership.

In the follow-up, a filter edit does three steps. It returns at once if the blacklist already has the requested state. Otherwise it updates `blocked`. Then it calls `emit(not update_flag, value)` if the value is in `seen`. An input call adds the value to `seen` and sends `emit(True, value)` if the value is not blocked.

The key invariant is that the reader's set of visible values equals `seen` minus `blocked` after every call. One call touches one value, so at most one element of that difference can change. That is why no scan is needed.

Here is the source trace with both sets.

| Call | `blocked` after | `seen` after | Output |
|---|---|---|---|
| filter `+1` | {1} | {} | none |
| filter `+2` | {1, 2} | {} | none |
| input 1 | {1, 2} | {1} | none |
| input 3 | {1, 2} | {1, 3} | `+3` |
| filter `-1` | {2} | {1, 3} | `+1` |
| filter `+3` | {2, 3} | {1, 3} | `-3` |

The output is `+3 +1 -3`, which agrees with the source.

**Why it is optimal:** Each call must at least read its argument, so constant time per call cannot be improved in order of growth. The memory is also needed for an exact answer in the follow-up. Suppose the values come from a universe of $U$ integers and nothing is blocked. Take two histories whose sets of arrived values differ in some value $v$. The call `process_filter(True, v)` must send output in one case and stay silent in the other, so the two histories need different internal states. There are $2^U$ possible sets, so some history needs at least $U$ bits. The same argument with `process_input(v)` covers the blacklist in the base problem.

**Complexity:** Let $b$ be the number of blocked values and $s$ the number of distinct arrived values.

| Class | Time per call | Memory |
|---|---|---|
| `BlacklistStream` | $O(1)$ expected | $O(b)$ |
| `BlacklistUpdateStream` | $O(1)$ expected | $O(b + s)$ |
| `BlacklistCountStream` | $O(1)$ expected | $O(b + s)$ |

The time is expected because hash sets can have collisions. It does not include the work inside `emit`.

**Variants:**

1. **Filter edits also produce output:** `BlacklistUpdateStream` is the class described above. The base class has a flip, and this class has an explicit flag. An explicit flag is safer, because sending the same edit twice has the same effect as sending it once.
2. **Report how many copies change:** `BlacklistCountStream` replaces `seen` with a dictionary from each value to its number of arrivals. A filter edit sends one call with the full count, so the cost stays constant even when a million copies change. Blocked arrivals add to the count, because they become visible when the block ends.

**Follow-ups:**

1. **Reporting values that already arrived:** I add the `seen` set and the early return for edits with no effect. The full answer is variant 1. I store the value in `seen` before I check the blacklist, because a blocked arrival must be reported when the block ends.
2. **The same value arrives again while visible:** There are three reasonable meanings, and I ask which one the reader wants.
   - If the output is a stream of events, I send every arrival. This is what the code does.
   - If the output describes a set, a repeat is noise. I send an input only when it is not blocked and was not in `seen` before.
   - If the reader keeps duplicates, one `false` cannot say how many copies to remove. I send a count, as in variant 2.
3. **Limited memory:** The proof above shows that an exact answer needs the full set in the worst case. I first try a compressed bitmap, which is exact and works well for dense integer ranges. Next I ask whether old arrivals can expire, for example after a day. The class then stops reporting values older than that. A Bloom filter for `seen` uses a fixed size, but it can claim that a value arrived when it did not. The reader may then get a report for an unknown value, so it must be able to ignore one. I would never use a Bloom filter for `blocked`, because it would drop good inputs, and a plain one does not support removal.
4. **Several threads:** The check, the update and the output for one value must act as one step. Without that, an input can read "not blocked", a filter edit can send `false`, and then the input sends `true`. The reader would show a blocked value. I put one lock around the state change and append the output to a queue inside the same lock. One separate thread takes items from the queue and calls `emit`, so a slow reader does not hold the lock. If the lock is busy, I use many locks and choose one by the hash of the value. Each lock then needs its own queue, and only the order for each value is kept.
5. **Several machines:** Values do not affect each other, so I send both filter calls and inputs to a machine chosen by the hash of the value. Both kinds of call for one value must travel in one ordered channel. This keeps the order for each value, but there is no global order across values. A very common value can overload one machine. Variant 2 helps there, because helper machines can add up arrivals first and send a combined count, at the price of a short delay. The input call then needs a count as an argument, and a helper must send its count before a filter edit for the same value passes. Otherwise the reports before and after the edit get the wrong counts.
6. **Crash and restart:** I save `blocked` and `seen` in a snapshot together with the position in the input log. After a restart I load the snapshot and replay the log from that position. The replay sends some outputs a second time, so each output carries the log position that caused it. The reader ignores positions that it has already applied. Replay is safe because the class has no clock and no randomness. The flip call needs this care most, because applying it twice cancels it.
7. **A large group of edits:** If the reader must never see a half-applied group, I apply all edits first and compare the status of each touched value before and after. I send only the net changes, followed by an end marker for the group. A value that is added and removed inside one group then sends nothing. The cost is proportional to the number of edits in the group.

**Pitfalls:**

- Some candidates add a value to `seen` only when it passes the filter. The source trace then loses its `+1`.
- The output flag is the opposite of the filter flag. I say this aloud before I write the line.
- An edit that changes nothing must stay silent. Without the early return, adding a value twice sends `false` twice.
- Signed integers such as `+1` and `-1` look handy for the flag, but they cannot express removing 0 and they clash with negative values. A separate boolean avoids both problems.
- The base class must not send anything from the filter call. The source trace belongs to the follow-up, and it can mislead you here.
- The state must change before `emit` runs. If `emit` calls back into the class or raises an error, the sets are already correct.
- In Python, `True` is an integer equal to 1, so an unchecked boolean would silently block the value 1.

**How to say it in the interview:**

1. "I will restate the rule. An input goes out only if it is not on the blacklist at that moment. May I confirm that the filter call is a flip?"
2. "The simple version replays the log for each call, which is linear. I only need the current status of one value, so a hash set makes each call constant time."
3. "I will write the class with `emit` passed in, so that my tests can record the output in a list."
4. "For the follow-up, I walk through your trace first. Removing 1 sends plus 1 although 1 was blocked on arrival, so I must remember every arrival, including the blocked ones."
5. "My invariant is that the reader's visible set equals seen minus blocked. One edit changes at most one value, and an edit with no effect sends nothing."
6. "I will test add then remove, input before and after a block, repeated inputs, a repeated add, and the value 0. Then I can discuss memory, threads and duplicate counts."
