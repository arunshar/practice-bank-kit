# u110: solution

**Clarifying questions:**

- Does an end at `t` cover all of unit `t`? The source says yes, so a call from 2 to 5 lasts 4.
- Can a function call itself, directly or through another function? Yes, and every call of function `i` adds to the same entry.
- Is the log valid and in time order? The source promises it. I ask what to do otherwise, and my code raises `ValueError`.
- Can the program be idle between two calls? I assume that it can, and idle units belong to nobody.
- How many threads wrote the log? One thread did, so the call that started last ends first.

**Brute force:** For each start line, scan forward to find the matching end. Subtract the lengths of the calls that it makes directly. Each scan can cover the rest of the log, so $L$ lines take $O(L^2)$ time in the worst case. With at most 500 lines this is fast enough, but it is easy to subtract a call too often.

**Optimal approach:** Read the log once and split time into slices between neighboring lines. No call starts or ends inside a slice, so one function runs for the whole slice.

1. Keep a stack of the open function ids. The top of the stack is the function that is running now.
2. Keep `slice_start`, the first unit that has not been charged yet.
3. Turn each line into an instant. A start at `t` is the instant `t`. An end at `t` is the instant `t + 1`, because the end covers its whole unit.
4. Charge `instant - slice_start` units to the function on top of the stack, if there is one.
5. Then apply the line. A start pushes its id, and an end pops the top.
6. Set `slice_start` to the instant.

The key insight is that the caller stops running at the moment when it calls another function. Charging at every line, and not only at the end lines, means that nothing has to be subtracted later.

Here is the trace of example 1:

| Line | Units charged | Stack after the line | `slice_start` after the line |
|---|---|---|---|
| `0:start:0` | 0, and the stack is empty | 0 | 0 |
| `1:start:2` | 2 to function 0 | 0, 1 | 2 |
| `1:end:5` | 4 to function 1 | 0 | 6 |
| `0:end:6` | 1 to function 0 | empty | 7 |

The totals are 3 and 4.

**Why it is optimal:** Take a log of $L/2$ separate calls with a free unit after each one. The end of any call can move by one unit without breaking the log, and that changes the result. A correct algorithm must therefore read every end line of such a log, which takes $\Omega(L)$ time. It must also write $n$ numbers. The single pass matches both bounds.

**Complexity:** Let $d$ be the largest number of calls that are open at once. The time is $O(n + L)$ when ids and times have bounded length. Otherwise the total number of characters replaces $L$. The space is $O(n + d)$, and that includes the output. The lines are read one at a time and are not stored.

**Variants:**

1. **Time including called functions (`inclusive_time`):** Keep a counter of open calls for each function. When the counter of `i` goes from 0 to 1, remember the instant. When it returns to 0, add the time since then. Adding the length of every call would count recursive units more than once. The cost does not change.
2. **Times are points (`exclusive_time_points`):** An end at `t` is now the instant `t`. Only step 3 changes. Two calls may then touch at the same time, which the base rule forbids.

**Follow-ups:**

1. **Many threads:** Calls nest only inside one thread, so each line needs a thread id. I keep one stack and one `slice_start` per thread, in a dictionary with the thread id as the key. The totals over all threads are thread time, so they can be larger than the time on the wall clock.
2. **A log larger than memory:** The method already reads one line at a time and stores only the open calls. `exclusive_time` accepts any iterable, so a file reader works after it strips the line endings. To use several machines, I would split the log by thread first. A cut inside one thread needs the open stack at the cut.
3. **A crash:** I charge the open calls up to the last known time and mark the result as partial. The base code raises `ValueError`, because the source promises a complete log and a silent guess could hide a logging fault.
4. **A broken log:** An end must match the top of the stack, and time must not go back. The code checks the raw time as well as the instant. Otherwise a call that starts at 5 and ends at 4 would pass as a call of length 0.
5. **Which caller caused it:** I would build a call tree in which each node stands for a path of function ids, and charge each slice to the current node. The stack then holds nodes. This is the data behind a flame graph. Deep recursion makes the tree large, so repeated ids on a path can be folded into one node.

**Pitfalls:**

- Forgetting the `+ 1` at an end makes every call one unit too short.
- After an end at `t`, the next slice starts at `t + 1`. Using `t` counts unit `t` twice.
- Charging the slice after the push gives the caller's time to the called function.
- Assigning a total where you should add loses earlier calls of the same function.
- Parsing an id as one character breaks for ids of 10 and above.
- A recursive reader of the call tree can pass Python's default recursion limit of 1000 on a deep log, so I use my own stack.

**How to say it in the interview:**

1. "I want to confirm the end rule. A call from 2 to 5 covers four units, because the end is at the end of unit 5."
2. "I could find the matching end for each start and subtract the calls inside it, but that is quadratic."
3. "Between two neighboring log lines nothing changes, so one function owns the whole slice. It is the function on top of a stack."
4. "At each line I charge the slice to the top, and then I push or pop. An end at `t` moves my slice start to `t + 1`."
5. "I will trace the example. Function 0 gets 2 units, function 1 gets 4, and function 0 gets 1 more."
6. "Then I test a function that calls itself and two calls that directly follow each other. The time is linear, and the extra space is the call depth plus one total per function."
