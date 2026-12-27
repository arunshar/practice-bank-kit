# l016: solution

The source page gives one example, and its answer is 10 inclusive and 4 exclusive for `AB`. It reaches 10 with `end - start + 1`, so `target_times_whole_units` returns `(10, 4)`. A note on the same page says that this interview uses `end - start`, and `target_times` returns `(9, 4)` under that rule. The page does not settle the conflict, so the code offers both and the example is not bent to fit.

**Clarifying questions:**

- Is an end timestamp a point in time, or does it cover its whole unit as in LeetCode 636? We use a point in time, so a call from 2 to 5 lasts 3.
- When the target calls itself, does the inner call add to the inclusive time again? We say no, so the inclusive time cannot be longer than the log.
- Does one thread write the log, and are the lines in time order? We say yes to both.
- Can the log be broken, with an end that has no start or a call that never ends? We raise `ValueError`.
- Does the exclusive time leave out all called time, or only what a direct child itself runs? We leave out all of it, as LeetCode 636 does. Variant 5 holds the other rule.
- Can two lines share a timestamp? They can, and the order in the log decides.

**Brute force:** For each call of the target, scan forward to find its matching end. Scan the lines in between again to subtract the calls that it makes directly. Each scan can cover the whole log, so $n$ lines take $O(n^2)$ time when the target is deeply recursive.

**Optimal approach:** Walk through the log once and look at the gap between each pair of neighboring lines. Nothing starts or ends inside a gap, so the set of open calls is fixed there. Each gap can therefore be charged as a whole.

1. Keep a stack of the open function ids. The top is the function that is running now.
2. Keep `open_calls`, the number of open calls of the target.
3. For each line, compute `gap`, the time since the line before it.
4. If the top of the stack is the target, add `gap` to the exclusive time.
5. If `open_calls` is above 0, add `gap` to the inclusive time. This counts a moment once, however deep the recursion is.
6. Then apply the line. A start pushes its id. An end must match the top, and it pops the top.

The source suggests another layout, which is a stack of records that hold the id, the time of the last resume and the exclusive time so far. It charges the current top before it pushes a new call. It names updating only at end lines as the trap, and it advises a sketch of the call tree before any code.

The key insight is that both answers are questions about the state during a gap. Exclusive time asks whether the target is on top, and inclusive time asks whether the target is anywhere on the stack. The counter answers the second question without a search of the stack.

**Why it is optimal:** Take a log made of $n/2$ separate calls of the target with free time between them. The end time of each call can grow by 1 without breaking the log, and that changes the answer. An algorithm that does not read one of those ends cannot tell the two logs apart. Any correct algorithm must therefore read at least $n/2$ lines of such a log, which gives $\Omega(n)$ time. The single pass matches this bound.

**Complexity:** The time is $O(n)$ for $n$ lines, when ids and timestamps have bounded length. The space is $O(d)$ for a largest call depth of $d$, because the lines are read one at a time. If the log is known to be valid, the stack can hold only the depths of the open target calls. The target is running exactly when the last stored depth equals the current depth. We keep the ids because we check every end.

**Variants:**

1. **Every call counts (`target_times_every_call`):** Add `gap * open_calls` to the inclusive time. Each open call of the target contains the gap, so each one receives it. The result can be longer than the log.
2. **Whole time units (`target_times_whole_units`):** An end at $t$ is the instant $t + 1$, and a start at $t$ is the instant $t$. After this change the same pass works. The order check must look at the raw timestamps as well, or a call that starts at 5 and ends at 4 would pass as a call of length 0.
3. **All functions (`all_function_times`):** Charge each gap to the function on top, which gives every exclusive time. For the inclusive time, store when the outermost open call of each function began, and add the length when its count returns to 0. Each line costs $O(1)$ expected time. The space is $O(d + k)$ for $k$ different functions.
4. **Still running (`target_times_so_far`):** Treat `now` as one last line that starts and ends nothing. The last gap is charged by the same two rules.
5. **Grandchildren stay with the target (`target_times_keep_grandchildren`):** Charge a gap to the exclusive time while the target is open, except when a child is running. A child is running when the top of the stack is not the target and the entry just below it is the target. This needs only the top two entries, so the cost stays $O(n)$ time. The source states this rule in a way that conflicts with its own example, which gives 4 and not the 5 that this function returns. Say that conflict to the interviewer and ask which answer they expect.

**Follow-ups:**

1. **Many threads:** Calls nest only inside one thread, so each line needs a thread id. Keep one stack, one last timestamp and one counter per thread, in a dictionary keyed by thread id. The sum over threads is thread time, and it can be longer than the wall clock time. If the team wants wall clock time, collect the target's intervals from all threads and take the length of their union.
2. **A log larger than memory:** The pass reads one line at a time and stores only the open calls, so it already works on a stream. To split the work over machines, split by thread or by process first. A cut in the middle of one thread needs the open stack at the cut, so each part would return its unmatched ends and starts for a later merge.
3. **Crash or dropped lines:** After a crash, the open calls can be charged up to the last known timestamp, as in variant 4, and the result should be marked as partial. A dropped end shows up when an end names a function deeper in the stack. One repair is to close the calls above it at that moment, count each repair and report the count. A dropped start leaves an end that matches nothing, and that line can only be skipped and counted. If each call had its own id, matching would be exact.
4. **Many targets:** Run variant 3 once and keep the table, so each question is one lookup. If users also choose a time range, split each gap at the bucket edges, store totals per time bucket and add up the buckets. This is exact only when the range starts and ends on bucket edges.
5. **Lines out of order:** Sorting by timestamp alone is not safe, because it cannot order an end and a start at the same time. Ask the logger to write a sequence number per thread and sort by it. For small delays, hold lines in a heap and release a line when its sequence number is the next one.
6. **Which callers are slow:** Build a call tree in which each node is a path of function names, and add the gap to the node that is running. The inclusive time of a node is its own time plus that of its children. This is the data behind a flame graph. The tree can be large with deep recursion, so repeated names can be folded into one node.

**Pitfalls:**

- Adding the length of every target call counts recursive time more than once. Ask which rule is wanted.
- Charging the gap after the push or pop gives the time to the wrong function.
- Updating totals only at end lines, without subtracting child time, counts the same time for a caller and its child.
- Subtracting the full length of every descendant removes a grandchild twice, because the child's length already holds it.
- Mixing the two end rules puts every call off by 1. Say the rule out loud before writing code.
- Starting the previous time at 0 is safe only because idle time is charged to nobody.
- Splitting on the first colon breaks an id such as `net::send`.
- `str.isdigit` accepts digits from other alphabets and characters such as a superscript two.
- A recursive parser of the call tree fails at Python's default recursion limit of 1000, so use an explicit stack.

**How to say it in the interview:**

1. "I first want to fix three rules. Is an end a point in time, does a recursive call count twice in the inclusive time, and do grandchildren stay with the target?"
2. "The simple method finds the matching end for each target call and subtracts its children. It is quadratic when the calls are deep."
3. "Between two neighboring lines nothing changes, so I can charge each gap once."
4. "The function on top of the stack gets the exclusive time. The target gets inclusive time while at least one of its calls is open, and I keep a counter for that."
5. "I will trace the recursive example by hand. It gives 10 inclusive and 7 exclusive for `f`."
6. "This takes linear time and space equal to the call depth. It also works on a stream, and with threads I would keep one stack per thread."
