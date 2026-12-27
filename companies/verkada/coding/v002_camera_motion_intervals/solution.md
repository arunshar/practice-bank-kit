# v002: Camera motion intervals, solution

**Clarifying questions:**

- Does a reading equal to the threshold count? Both rules are reported, so ask first.
- What happens between two readings? I assume that a run stays continuous.
- Can one camera repeat a timestamp, and do cameras share a clock?
- Is one qualifying reading an interval of length zero?
- How should several cameras be passed in, and what should zero cameras return?

**Brute force:** For each pair of readings $(i, j)$, check that every reading between them qualifies, and keep the pairs that cannot be extended. This costs $O(n^3)$ for one camera. For several cameras, you can test every point of time against every camera. That cost grows with the size of the time range.

**Optimal approach:**

- **One camera:** Read the readings once. Remember the start of the open run and the latest qualifying timestamp. A failing reading closes the run at the remembered timestamp, so the failing time never enters the answer. Close any open run after the loop.
- **Two cameras:** Both interval lists are sorted and have no overlaps. Compare one interval from each. Their overlap runs from the larger start to the smaller end, and it exists when start $\le$ end.
- **Key insight:** The interval that ends first cannot overlap any later interval of the other list. You can drop it. When both ends are equal, you drop both.
- **All cameras:** Overlap the running answer with the next camera, and stop early when the answer is empty.

**Why it is optimal:** For one camera, an algorithm must look at every reading in the worst case. Suppose that it skips one reading, and that the threshold rule allows both outcomes. Changing that reading between passing and failing changes the correct answer, but not what the algorithm saw. So $\Omega(n)$ time is needed. The two-list overlap is linear in the two list lengths, which is also linear in the readings. For many cameras I do not claim a matching lower bound for the $\log k$ factor in follow-up 1.

**Complexity:**

| Step | Time | Extra space beyond the output |
|---|---|---|
| One camera, $n$ readings | $O(n)$ | $O(1)$ |
| Two lists with $P$ and $Q$ intervals | $O(P + Q)$ | $O(1)$ |
| $k$ cameras, one after another, $N$ readings in total | $O(kN)$ worst case | $O(N)$ |
| $k$ cameras together | $O(N + T \log k)$ with $T \le N$ intervals | $O(N)$ here |

**Variants:**

- **Strictly above:** Change only the comparison from `>=` to `>`. Keep that test in one place.

**Follow-ups:**

1. **Many cameras:** The cost of the one-after-another method depends on the size of the running answer. Two lists of $P$ and $Q$ intervals can give up to $P + Q - 1$ intervals. So the running answer can stay large and be read again for every later camera. For example, one camera has very many short runs and every other camera has one long run. The better method keeps one current interval per camera. It tracks the latest start in a variable and the earliest end in a min-heap. It reports the range when the latest start is not after the earliest end. It then advances the camera with the earliest end, and it stops when that camera has no interval left. This is `common_motion_intervals_many_cameras`. In a real system the other bottleneck is reading $k$ streams. Each camera can turn readings into intervals near the source, and a server then combines only the intervals. Groups of cameras can also be combined in a tree, because overlap is associative.
2. **Live readings:** One camera's interval is final when its first failing reading arrives. The last run also needs an end of stream signal. `MotionTracker` does this with constant memory. For all cameras, time `t` can be decided only after every camera has reported up to `t`. A silent camera therefore holds back the output, so a real system needs a timeout.
3. **Missing readings:** Agree on a largest allowed gap $g$. Close the open run when the next timestamp is more than $g$ after the last one, and then process the new reading as usual. Do not invent a zero reading unless the interviewer agrees on that rule.
4. **At least m of k:** Make a `+1` event at each start and a `-1` event at each end. Sort the events by time, and put starts before ends at equal times because the ends are inclusive. Keep a count of active cameras. An interval opens when the count reaches $m$ and closes when it falls below $m$. This costs $O(N + T \log T)$, or $O(N + T \log k)$ if you merge the $k$ sorted event lists.

**Practice suggestions from the source:**

- In 15 minutes, write the one-camera version. Test an empty stream, a reading equal to the threshold, one qualifying reading and a run that reaches the end.
- In 20 minutes, extend it to three cameras. Test a shared endpoint and a camera that never qualifies.

**Pitfalls:**

- Closing a run at the failing timestamp is wrong. The end is the last qualifying timestamp.
- Forgetting to close the run after the loop loses the final interval.
- Writing `if start:` fails when a run starts at time 0.
- Using `start < end` for the overlap drops the shared instant of closed intervals.
- Advancing only one list on equal ends is safe but does one wasted step. Advancing the wrong list loses answers.
- A NaN intensity fails every comparison without any error.
- One report says that a candidate lost unsaved edits by refreshing the coding environment between the parts. Save your code before you move to Part 2.

**How to say it in the interview:**

1. "I will confirm the comparison rule, the meaning of the time between readings, and the single-reading case."
2. "For one camera I scan once and remember the start and the last qualifying time."
3. "I will test an empty list, equality, a single reading and a run that reaches the end."
4. "For all cameras I reduce each one to intervals, then overlap the lists two at a time."
5. "Closed ends mean that a shared instant counts. I drop whichever interval ends first."
6. "With many cameras the running answer can be read many times. I would then keep one interval per camera and a min-heap of ends."
