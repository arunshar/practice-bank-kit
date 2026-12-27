# n004: solution

The two directions are inverse views of one idea. A trace changes a stack one frame at a time, and two samples differ only in the frames below the point where they stop agreeing.

The interviewers talk more than they watch you type in this round. State your assumptions first, because the reports say that the interviewer looks for this.

**Clarifying questions:**

- Is the trace well formed and balanced? We raise `ValueError` on a wrong `exit`, and we allow calls that are still open at the end.
- Are `enter` and `exit` the only event types? We say yes.
- Does "duration" mean a count of steps or real time? We use counts without timestamps and durations with them.
- Does the same name at two depths mean two frames? It does, so frames are compared by position and name.
- Which time does a debounced start carry? We choose the first sample of the run and use it for all frames.
- For hidden frames, is `m` one fixed number, or may it differ from sample to sample? The answer changes the comparison rule.

**Brute force:** For the trace, replay all lines from the beginning after each new line. This takes $O(n^2)$ stack steps for $n$ lines. For debounced events, look at each depth on its own, compare the full path down to that depth in every sample, and collect the runs of length at least $N$. With $s$ samples of depth at most $D$, this takes $O(sD^2)$ name comparisons plus a sort of the events. The tests use this second method as the reference.

**Optimal approach:**

*Trace to stacks.* Keep a stack of open names. An `enter` pushes, and an `exit` must match the top before it pops. Copy the stack to a tuple after each line. To join equal neighbors, compare each stack with the last entry only.

One fact is useful to say out loud. Each line changes the depth by exactly 1, so two neighboring stacks in a plain trace always differ. Every count in `compressed_trace` is therefore 1. Joining matters when stacks come from a sampler, or when timestamps are present and a state lasts no time. In example 3 the two calls of `f` become neighbors because the state between them has length 0.

*Timed log.* Nothing changes between two neighboring lines. Charge the gap since the last timestamp to the current stack, or to its top frame for exclusive time, before you change the stack.

*Samples to events.* The key insight is that a frame survives only if every frame outside it survives. The surviving frames are therefore exactly the longest common prefix of the two stacks.

1. Walk from the outermost frame while both stacks agree. Call the number of equal frames $L$.
2. Close the old frames from the innermost one up to depth $L$.
3. Open the new frames from depth $L$ down to the innermost one.

A comparison of sets of names fails on recursion, and position solves that. In `f` then `f,f,f`, the prefix has length 1 and two new frames open.

*Debounced events.* Store for each open frame the index and time of the sample that opened it. A frame cannot be older than its parent, so streaks never get longer with depth. The frames already reported are therefore always the first few, and one integer `reported` marks them. For each sample, close reported frames below the common prefix, drop the frames that vanished, add the new ones, and then move `reported` forward while the next frame has $N$ samples.

**Why it is optimal:** Let $T$ be the total number of names in all samples. Take samples that are all equal and non-empty. If one name in one sample is replaced by a different name, the correct output changes, because that sample now ends one frame and starts another. An algorithm that skips a name cannot tell the two inputs apart, so it must read all $T$ names of such an input. The algorithm does $O(T)$ work, which matches. In the trace direction the output itself holds the sum of all depths, and the code does constant work per line plus this copying.

**Complexity:** Name comparisons are counted as $O(1)$, and $D$ is the largest depth.

| Function | Time | Working space without the output |
|---|---|---|
| `stacks_after_events` | $O(n + \text{output size})$ | $O(D)$ |
| `stack_durations` | $O(n + \text{sum of depths at the gaps})$ | $O(D)$ |
| `exclusive_times` | $O(n)$ expected | $O(D)$ plus one total per id |
| `samples_to_events`, `samples_to_debounced_events` | $O(T)$ | $O(D)$, which does not depend on $N$ |
| `merge_visible_frames`, `merge_by_leaf`, `collapse_samples` | $O(T)$ | $O(D)$ |

If the tuples in the trace output are too large, store each state as a node with a name and a link to its caller. A push creates one node and a pop follows the link, so the whole output takes $O(n)$ space. The reader rebuilds a tuple only when it needs one.

**Variants:**

1. **Warm-up (`Tracer`):** The buggy `exit` pops first and then writes the line only if other calls are still open. The outermost `exit` is therefore lost. Print `lines` after each call on a trace with one function, and the missing line shows at once. The fix writes the line in every case. Add a check for an `exit` with nothing open, and add a test.
2. **Samples to events:** This is described above. Frames in the last sample stay open, because nothing shows that they ended.
3. **Debounced events:** The start time can be the first sample, although the event is only known $N - 1$ samples later. The output still comes out in time order. Suppose that a frame opened at sample $i$ and is confirmed at sample $i + N - 1$. All frames outside it stayed open in between. Any frame inside it is at least as young, so it is not reported before this frame. No event can therefore come out in between with a later time than sample $i$. The first-sample choice also gives the plain conversion when $N = 1$. The choice `stamp="nth"` suits a live display, where an event should carry the time at which it is known.
4. **C++:** `solution.hpp` holds both functions with the signatures from the source, and `test_solution.cpp` tests them. It was compiled with `c++ -std=c++17 -Wall -Wextra` and run.

**Follow-ups:**

1. **Compare from the leaf:** Align the two stacks at their last frames and walk outward until they differ. For `m,a,f,g` and `m,b,f,g` the prefix rule keeps 1 frame, and the leaf rule finds that `f,g` agree. This is useful to group hot code under different callers, and `merge_by_leaf` does that with the last $k$ frames as the key. Two warnings belong in the answer.
   - A shared leaf does not prove that the call is the same one. In the example, `f` under `b` is a new call, so start and end events must still come from the prefix rule.
   - One push at the leaf moves every frame by one position. For `a,b` and `a,b,c` the leaf rule finds 0 equal frames, while the prefix rule finds 2. The leaf rule is therefore good for changes near the root and bad for changes at the leaf. The wording of the follow-up suggests that both should group, so ask the interviewer for an example. If both matter, report the common prefix, the common suffix of what remains, and the changed middle.

2. **Only the last $m$ frames are visible:** Ask first whether `m` is fixed.
   - *Fixed and unknown `m`:* The same full stack always gives the same visible part. Two samples can be the same stack exactly when their visible parts are equal, so `merge_stacks` is the answer. A shorter part next to a longer one is not a match. If any sample shows $r$ frames, then $m \ge r$, so a part with fewer than $r$ frames is a complete stack.
   - *`m` may change between samples:* Two parts can come from one stack exactly when the shorter one is a suffix of the longer one. Walk two pointers from the leaf until the shorter part ends.
   - *Groups:* This relation does not carry over from pair to pair. The part `g` fits `a,g` and also fits `b,g`, but `a,g` and `b,g` do not fit each other. Compare each new sample with the longest part in the group, and replace that part when a longer one arrives. All parts in a group are then suffixes of the longest one, so the longest one is itself a possible full stack.
   - *Cost:* Each comparison stops at the end of the shorter part, so it costs no more than reading the new sample. Do not copy or check the longest part again for each sample. With one deep sample and many short ones, that would take $O(sD)$ time.
   - *Why this is harder than the prefix case:* The root is hidden, so depth is unknown. You can no longer compare by position from `main`, and an equal suffix shows only that two samples may match.
   - *Fewest groups:* Extending the current group as far as possible is optimal. Any part of a valid group is also valid, so stopping earlier never lets a later group reach further.
   - *Recursion cases:* The first case is `f,f` next to `f,f,f`. It may be one stack or a new recursive call. The second case is a recursion deeper than a fixed `m`. The parts `f,f,f` stay equal while the real stack grows, so the calls are hidden. The third case is two functions that call each other. The parts `a,b,a` and `b,a,b` do not match, although one push links them. The fourth case is `f,f,f` after `f,f,f`, which fits no change, one push, one pop or a return followed by a new call. We report "could be the same" and never "is the same".
   - *A known root:* If each full stack begins with `main` and `main` is never called again, then a part that begins with `main` is complete. A complete part cannot match a longer one.

3. **Collapse with a time limit:** Keep the first time, the last time and the count of the current entry. Begin a new entry when the stack changes, when the count reaches the limit, or when the time since the first sample passes the limit. A count alone is misleading when the sampler stalls, because two equal samples an hour apart would look like one short run. If the interviewer means repeated frames inside one stack, use `itertools.groupby` on the frames, which folds `f,f,f` to `(f, 3)`. If a gap between neighbors should end the entry, compare with `last_ts`.

4. **The last frame is still running:** Treat the innermost frame as provisional. It may be a call that has just begun, and its record may be partial. First, never write an `end` for it, because no later sample shows that it is gone. Second, compare the frames outside it as usual, but let the leaf decide only when the next sample confirms it. The debounced version with $N = 2$ already does this for starts. Third, if a name can be cut off, mark it as unknown and let unknown match any name in the next sample. The output should say that the last leaf is unconfirmed.

5. **Streaming:** `stream_events` keeps only the previous stack, which is $O(D)$. `stream_debounced_events` adds the index and time of birth for each open frame, so it is also $O(D)$. Keeping the last $N$ raw samples would cost $O(ND)$ and is not needed. The output does not count as working space, because the caller can consume each event at once. Some memory of depth $D$ is needed. With two possible names there are $2^D$ stacks of depth $D$, and the next sample can separate any two of them, so the state must hold at least $D$ bits.

6. **Only the last $N$ samples:** Separate two cases.
   - *The program saw the earlier samples and kept a summary:* The previous stack and the start time of each open frame are enough to report every event. Nothing is lost compared with the full run over samples.
   - *Only the final window exists:* Every change between two samples in the window is recovered, and a test checks this against the full history. The start times of the frames in the first sample are unknown, and events before the window are gone. For the debounced rule, a streak that touches the left edge has an unknown length. It may already have been confirmed, so report it only as "at least this long".

7. **Two runs with the same samples:** Take samples at times 1 and 2 that both show `main`. In the first run nothing happens in between. In the second run `main` calls `f` at 1.3, and `f` returns at 1.6. A second pair shows the same stack `main,f` at times 1 and 2. In one run it is a single call of `f`, and in the other `f` returns and is called again. A third pair concerns a window that begins at time 7 with `main` open. The call may have begun at 0 or at 6. Samples cannot separate the runs in any of these pairs, so the events are a convention for observed changes. They are not exact call times.

**Pitfalls:**

- Comparing names as a set or by count breaks on recursion and on a reversed stack such as example 7.
- A frame that keeps its name and depth under a new parent is a new frame. In `a,x` then `b,x`, `x` must close and open again.
- Ends go innermost first and starts go outermost first. The other order gives events that do not nest.
- Closing the frames of the last sample invents events that nobody observed.
- A streak counter keyed by name adds up separate runs. The streak belongs to one frame in one position.
- An off-by-one error in the streak is common. The opening sample counts as the first of the $N$.
- Comparing a visible part only with the sample before it joins `a,g`, `g` and `b,g` into one wrong group.
- Charging a time gap after the push or pop gives the time to the wrong function.
- A plain string passed as a stack is read one character at a time, so check the type.
- A recursive solution fails at Python's default limit of 1000 frames. This code uses loops only.

**How to say it in the interview:**

1. "Let me confirm the input first. I assume that only enter and exit occur, that an exit closes the latest open call, and that calls may stay open at the end."
2. "I keep one stack and copy it after each event. Neighbors in a plain trace always differ, so joining matters for samples and for timed logs."
3. "For samples, a frame survives only if all its callers survive. I find where the two stacks stop agreeing, close the old frames from the leaf, and open the new frames toward the leaf."
4. "I compare by position, so recursion works. I will trace `f` followed by `f, f, f`."
5. "For the N-sample rule, each open frame remembers when it was born. Older frames are always outside younger ones, so one counter marks what I have reported. The state is proportional to the depth and does not depend on N."
6. "When only the last frames are visible, I can only say that two samples could be the same stack. I would ask whether m is fixed, because that decides between equality and a suffix match."

Practice targets from the source are 15 minutes for the base problem, 20 minutes for the streaming conversion with tests, and 10 minutes for follow-up 7.
