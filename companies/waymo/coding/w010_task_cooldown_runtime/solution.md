# w010 solution

**Clarifying questions:**

- How long does one task take? I assume 1 second.
- Does the cooldown start when the earlier task ends or when it starts? I assume the end.
- May a task start at the exact second when the cooldown expires? I assume yes.
- Is there one worker, so that tasks never overlap? I assume yes.
- Does the total include a cooldown after the last task? I assume no.

The first two answers change the result. For `"ABBCC"` with cooldown 3, the total is 11 when the cooldown runs from the end and 9 when it runs from the start.

**Brute force:** For each task, scan back to the most recent task of the same type and compute the earliest allowed start. This takes $O(n^2)$ time in the worst case, for example when all types differ. A second-by-second simulation also works, but its time grows with the cooldown value.

**Optimal approach:** Both time models reduce to one number, the smallest distance $g$ between the starts of two tasks of the same type. Let $d$ be the task time and $c$ the cooldown.

- When the cooldown runs from the end, $g = d + c$.
- When it runs from the start, $g = \max(d, c)$, because tasks cannot overlap.

Keep a hash map from each type to the start time of its latest task. Also keep the time when the worker becomes free. Each task then starts at

$$s_i = \max(\text{free},\ \text{last}[t_i] + g),$$

and the second term is dropped when the type is new. After that, set $\text{last}[t_i] = s_i$ and $\text{free} = s_i + d$. The key insight is that only the latest task of a type matters, because older ones allow an even earlier start.

Here is the trace for `"ABBCC"` with $d = 1$ and $c = 3$, so $g = 4$:

| Task | Worker free | Type allows | Start | End |
|---|---|---|---|---|
| A | 0 | none | 0 | 1 |
| B | 1 | none | 1 | 2 |
| B | 2 | 5 | 5 | 6 |
| C | 6 | none | 6 | 7 |
| C | 7 | 10 | 10 | 11 |

**Why it is optimal:** The schedule is the best one by induction. Suppose every earlier task starts as early as any valid schedule allows. Both terms in the maximum are then as small as they can be, so the next task also starts as early as possible. The last task therefore ends as early as possible.

The running time is also optimal for a deterministic algorithm when $c \ge 1$, the cooldown runs from the end, and $n \ge 2$. Take a string whose types all differ, so the answer is $nd$. If the algorithm skips one character, that character could equal its neighbor, and the answer would be $nd + c$. The algorithm cannot tell the two strings apart, so it must read all $n$ characters.

**Complexity:** The fixed-order runtime takes $O(n)$ expected time with a hash map. The map needs $O(k)$ space for $k$ distinct types. The code also stores the list of start times, which uses $O(n)$ space. A version that returns only the total can drop that list. The follow-up count takes $O(n)$ time and $O(k)$ space.

**Variants:**

1. **Cooldown measured from the start:** Only $g$ changes, and it becomes $\max(d, c)$. When the cooldown is shorter than a task, the busy worker already forces the wait. The maximum then only makes the true gap explicit, and the loop gives the same result with $g = c$.
2. **Longer tasks:** The same loop works with $d$ in place of 1. For `"ABBCC"` with $d = 2$ and $c = 3$, the start times are 0, 2, 7, 9 and 14, so the total is 16.

**Follow-ups:**

1. **Any order:** This is LeetCode 621 (Task Scheduler) when tasks take 1 second and the cooldown runs from the end. Let $m$ be the largest count of any type, and let $k_m$ be the number of types with that count. The answer is

   $$T = \max\big(n,\ (m - 1)\,g + k_m\big).$$

   - **Lower bound:** The $n$ tasks need $n$ seconds. The $k_m$ most frequent types have distinct first starts, so one of them first starts at second $k_m - 1$ or later. Its last task starts at least $(m-1)g$ seconds after that, and it needs 1 more second. This gives the second term.
   - **The bound is reached:** Make $m - 1$ frames and a tail. Put each of the $k_m$ types once in every frame and once in the tail. Deal the other types one at a time over the frames, from the last frame back to the first, and keep the copies of a type together. Frame sizes then differ by at most 1. If every frame has at most $g$ tasks, pad each one to length $g$, and the total is $(m-1)g + k_m$. Otherwise every frame has at least $g$ tasks, so no idle time is needed and the total is $n$. No frame holds two copies of the same type. The later of two consecutive copies is in the same column or one column further right, so their distance is at least $g$.
   - **Example:** For `"ABBCC"` with $g = 4$, $m = 2$ and $k_m = 2$, the answer is $\max(5, 4 + 2) = 6$.
   - **When the answer is just $n$:** This happens when there are enough other tasks to fill the frames. An example is `"AAABBBCCDD"` with cooldown 2, where the answer is 10.

2. **Show an order:** The frame construction above is `best_order`. It takes $O(n)$ expected time and $O(n)$ space. No sort is needed, because only the types with the top count must go first. The same order is optimal for every cooldown, so the code only validates that argument. The direction of the dealing matters. Dealing from the first frame forward can put a later copy one column to the left in the next frame, and the distance can then drop to $g - 1$.

3. **Endless input:** A map entry is useful only while its type is still cooling down. Keep a queue of (allowed time, type) pairs, and remove an entry once its time is not later than the time when the worker becomes free. A type that ran again has a newer time in the map, so delete its map entry only when the two times agree. When the cooldown runs from the end, at most $\lceil c / d \rceil$ types are cooling down at that moment, because their end times are at least $d$ apart. Memory then depends on the cooldown and no longer on the number of types.

4. **Different cooldowns:** The fixed-order loop still works. Store the gap per type and use `gap[t]` in the maximum, and the induction argument does not change. The counting formula does not carry over, because it assumes one shared $g$. I would say that openly, and I would start with a small exact search to check any heuristic.

**Pitfalls:**

- The time model must be settled first. Using $c$ where $c + 1$ belongs changes 11 into 9 on the sample.
- The stored time must be the actual start of the task after any wait. The index of the task in the string is wrong as soon as one wait has occurred.
- The wait for a type is not always the full cooldown. In `"ABA"` the B task already uses 1 second of it.
- The follow-up answer needs the maximum with $n$. Without it, `"ABCDE"` with cooldown 3 returns the right value 5 by luck, but `"AAABBBCCDD"` with cooldown 2 returns 8 where 10 is correct.
- A heap simulation solves the follow-up, but it takes longer to write than the count.
- The formula does not simply scale when $c$ is not a multiple of $d$. For `"AAABCD"` with $d = 2$ and $c = 3$, the scaled bound gives $\max(12,\ 2 \cdot 5 + 2) = 12$. An exhaustive search in the tests finds that the best order takes 13. For this reason, the reordering functions accept 1-second tasks only.

**How to say it in the interview:**

1. "I want to fix the time model first. I will use 1-second tasks and start the cooldown when the earlier task ends. Is that right?"
2. "On ABBCC with cooldown 3, that gives start times 0, 1, 5, 6 and 10, so the total is 11."
3. "I keep the last start time of each type in a hash map and the time when the worker is free. Each task starts at the later of the two limits."
4. "Starting each task as early as possible never hurts the later ones, so this is optimal. It takes linear time, with space for the distinct types."
5. "I will test back-to-back repeats, no repeats, a single type and an empty string."
6. "If I may reorder, the most frequent type sets the frame. The answer is the larger of the task count and (m minus 1) times (cooldown plus 1), plus the number of types tied at the top count."
