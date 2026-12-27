# p036: Task manager with priorities, solution

**Clarifying questions:**

- Does `execTop` return the user id or the task id? It returns the user id, which is easy to mix up.
- Who wins a tie? The larger task id wins, compared as a number.
- Can a task id come back after its task was removed or executed? The statement only says that `add` gets an id that does not exist now, so I allow reuse.
- Are the calls valid? The source promises it for `add`, `edit` and `rmv`. I raise `ValueError` for a broken promise.
- How many edits happen per execution? This decides how much memory the simple design wastes.

**Brute force:** Keep one map from task id to user and priority. Then `add`, `edit` and `rmv` take $O(1)$ time, and `execTop` scans all $n$ tasks in $O(n)$ time. With $10^5$ tasks and $10^5$ executions, the scans read up to about $5 \cdot 10^9$ entries in total, because the list shrinks by one each time. That is too slow. A sorted list has the opposite problem, because each insertion shifts up to $n$ entries.

**Optimal approach:** Keep two structures.

- A map holds the true state of each existing task: `taskId -> (userId, priority)`.
- A min-heap holds records `(-priority, -taskId)`. Python compares tuples from left to right. The smallest record therefore has the highest priority, and a tie goes to the largest task id.

The hard part is `edit` and `rmv`, because a heap cannot find a record in its middle quickly. The key insight is that an old record can stay there until it reaches the top. This technique is called lazy deletion.

- `add` writes the map and pushes a record.
- `edit` writes the new priority to the map and pushes a second record. The old record stays.
- `rmv` deletes the task from the map only.
- `execTop` pops records until one agrees with the map. A record agrees when its task exists and has the same priority now. The method then deletes the task from the map and returns the user from the map.

The answer is correct for two reasons:

1. Every existing task has at least one record with its current priority. The constructor, `add` or the latest real edit pushed it. The loop throws away only records that disagree with the map, or the record of the task that it runs.
2. Suppose the popped record agrees with the map. Every other existing task still has a true record in the heap, and none of those is smaller. So no other task has a higher priority, or the same priority with a larger id.

A priority can go from 5 to 9 and back to 5. The heap then holds two equal records for one task. Either one gives the right answer, and the task cannot run twice because the first run deletes it from the map.

The source solution also stores the user id in the heap record and compares it. That works too. My record leaves the user out, so the user can only come from the map. This matters when a task id is reused by another user with the same priority.

**Why it is optimal:** Consider solutions that learn about priorities only by comparing them. Load $n$ tasks with different priorities and call `execTop` $n$ times. When each task has its own user, the answers list the tasks in sorted order. Comparison sorting needs at least $\log_2(n!) = \Omega(n \log n)$ comparisons in the worst case. If the constructor takes $O(n)$ time, then `execTop` needs $\Omega(\log n)$ amortized time. The heap reaches this bound when the number of calls is at most polynomial in $n$. Methods that use the bits of integer priorities are outside this argument.

**Complexity:** Let $n$ be the number of starting tasks and $q$ the number of calls. Map operations count as $O(1)$ expected time.

- The constructor takes $O(n)$ time, because `heapify` is linear.
- `add` and `edit` take $O(\log(n+q))$ time.
- `rmv` takes $O(1)$ time.
- One `execTop` that pops $s$ records takes $O(1 + s \log(n+q))$ time. Every record is pushed once and popped at most once, so all calls together take $O(n + (n+q)\log(n+q))$ time. If each push pays in advance for its own pop, `execTop` is $O(\log(n+q))$ amortized.
- The space is $O(n+q)$, because old records stay until they reach the top.

**Variants:**

- **Limited memory:** `CompactTaskManager` stores one record per task and a map from task id to the index of its record in the heap. An edit replaces the record in place and moves it up or down. A removal puts the last record in the free slot and moves that record up or down. Both directions are needed, because the last record may come from another branch and may be smaller than its new parent. Every operation moves a record at most $O(\log n)$ levels, where $n$ is now the number of existing tasks, and the space is $O(n)$. The occasional resize of a Python list or dictionary is the one exception, so its single slowest call is linear. My constructor sorts in $O(n \log n)$ time because it is short, and a bottom-up build would be linear.
- **A simpler middle ground:** Keep lazy deletion and rebuild the heap from the map when it holds more than twice as many records as there are tasks. Space becomes $O(n)$ and the amortized time stays the same, but the call that rebuilds takes linear time.
- **Look ahead:** `peekTop(k)` pops until it has $k$ true records and then pushes them back. Two equal records leave the heap one after the other, so a comparison with the last picked record removes duplicates. With $s$ discarded records the cost is $O((k+s)\log m)$ for a heap of size $m$.
- **One user's queue:** `TaskBoard` pushes each record into a global heap and into a heap for that user. The map stays the single source of truth, so a task that runs through one heap becomes out of date in the other one. The check on a user heap must also compare the user, because the task id may now belong to someone else.

**Follow-ups:**

1. **How would you write this in Java or C++?** I would use a map plus one ordered set of `(priority, taskId)`, which is `TreeSet` in Java and `std::set` in C++. An edit removes the old pair and inserts the new one. Every operation takes $O(\log n)$ time in the worst case, and the space is $O(n)$. In Java I would compare with `Integer.compare`, because a subtraction can overflow. A Java `PriorityQueue` works with lazy deletion, but its `remove(Object)` is linear.
2. **What about many threads?** Each call changes the map and the heap together, so one lock around each method is the simple correct answer. The critical sections are short. If workers should wait for work, I add a condition variable: `add` signals it, and a worker waits in a loop while no task exists. If the lock becomes a bottleneck, I split tasks over several managers. The price is that the order then holds only inside each part.
3. **How do you break ties by age?** Give every task a sequence number from a counter when it is added, and use `(-priority, sequence)` as the record order. An edit keeps the original number unless the product wants an edited task to go to the back. The map stores the number too, and the check compares it. Otherwise an old record of a reused id could look valid and give the new task the older place in line.
4. **How do you prevent starvation?** Let the effective priority grow with waiting time, for example $p + r \cdot (now - created)$ for a rate $r > 0$. The term $r \cdot now$ is the same for every task. So I can sort by the fixed key $p - r \cdot created$, and no record needs an update as time passes. With bounded priorities, only a limited time window of later tasks can pass a waiting task.
5. **What if a worker crashes?** `execTop` deletes the task before the work is done, so a crash loses it. I would split the step in two. A claim hides the task and starts a time limit, and an acknowledgment deletes it. If the time limit passes, the task becomes visible again. A task may then run twice, so the work must be safe to repeat. The state also needs a durable log or a database, because this class lives in memory.

**Pitfalls:**

- Negating only the priority gives ties to the smallest task id. Both fields need the minus sign.
- Returning the task id from `execTop` fails the first example.
- Checking only that the task still exists is not enough. After an edit that lowers a priority, the old high record would still win.
- Storing the user in the record without checking it returns the wrong user when an id is reused.
- `list.remove` followed by `heapify` is correct but costs $O(n)$ for each edit.
- An indexed heap that only moves the replaced record down after a removal breaks the order in some shapes.
- The lazy heap grows with every edit. Say this before the interviewer asks.

**How to say it in the interview:**

1. "I will confirm three points first: execution returns the user id, ties go to the larger task id, and a task id may be used again later."
2. "A map with a scan makes execution linear, which is too slow for a hundred thousand calls. I want the best task at the top of a heap."
3. "A heap cannot edit its middle quickly. I will keep the true state in a map, push a new record on each edit, and drop an old record when it reaches the top."
4. "This is correct because every existing task has one true record in the heap. The first true record I pop therefore beats all the others."
5. "Adding and editing are logarithmic, removal is constant, and execution is logarithmic amortized because each record is popped at most once. The cost is memory for old records, and an indexed heap or a periodic rebuild fixes that."
6. "I will trace your example, then test a tie, an edit that lowers the top task, a priority that returns to its old value, a reused id, and a random comparison with the scan."
