# j046: Worker task assignment on a support platform, solution

**Clarifying questions:**

1. Does a task need one of its listed specialties or all of them? Example 2 shows that one is enough.
2. Does history win over a much smaller workload? Yes, and the least busy worker wins among several who know the account.
3. What do I return for a task that nobody can take? The task is left out of the output.
4. Does an offline event apply when its task was skipped? Yes. The event belongs to the position in the list.
5. Can an offline worker come back? Not in this version, but the history has to stay.
6. Do tasks finish during the run, or do workloads only grow? They only grow here.

**Brute force:** For each task, scan all workers. Drop those who are offline or lack the skill, and take the smallest key `(does not know the account, workload, list position)`. With $W$ workers and $T$ tasks, this costs $O(T \cdot W)$ time when a skill check takes constant time. The single key holds all four rules, so this version is short and easy to trust. I would write it first in an interview, and it is enough for small inputs. `_State.choose` in `solution.py` is this scan, and the variants use it.

**Optimal approach:** Each worker has exactly one specialty. So I keep one min-heap of `(workload, list position)` per specialty, and each worker sits in exactly one heap. A task looks at the heaps of its required specialties and takes the smallest top.

The key insight is that workloads only grow. A stored workload can therefore be too small, but it is never too large. When an entry reaches the top, compare it with the real state:

- If the worker is offline, drop the entry for good, because nobody comes back.
- If the stored workload is old, replace it with the real one and look at the new top.
- If it is current, this worker is the least busy one in the heap. Every other entry stores a pair that is at least as large, and its real pair is at least as large as the stored one.

History needs one more map, from an account to its last worker for each specialty. One worker per specialty is enough. Suppose alice does billing, knows acme and is online. Then every acme task that bob could take through his billing specialty also fits alice, and her history puts her first. Another billing worker gets an acme task only after she is offline. So the map never has to hold two online workers with one specialty.

The loop for each task has four steps:

1. Apply the offline events of the task index before this one.
2. Look up the workers who know the account in the map, one for each required specialty, and keep those who are online.
3. If there are none, take the current top of each required heap.
4. If there are candidates, choose the smallest `(workload, list position)`, and update the workload and the map.

Step 1 sits at the top of the loop on purpose. Code at the bottom of the loop body is never reached when a skipped task runs `continue`, and the worker would then stay online forever.

**Why it is optimal:** Step 1 of the problem has a lower bound that the heap meets. Take $W$ idle workers and $2W$ tasks. The first $W$ tasks have any distinct durations $e_1, \dots, e_W$ above 0, and they go to the workers in list order. The next $W$ tasks all have one duration larger than every $e_i$. Each of them goes to the smallest workload that has not been used in this second round, so the answers list the workers in sorted order of $e_i$. A program that learns about durations only through comparisons and sums needs $\Omega(W \log W)$ comparisons to sort in the worst case. The heap uses $O(W \log W)$ on this input.

This argument assumes the comparison model, and small whole-number durations could allow faster methods. For Steps 2 to 4, I only claim that the program must read its whole input, which is the $O(W + T + A + E)$ part of the cost below.

**Complexity:** Let $A$ be the total length of all `requiredSpecialties` lists and $E$ the number of events. A name is treated as a constant amount of text, and dictionary operations take expected constant time.

| Work | Time |
|---|---|
| Read the input and build the heaps | $O(W + T + A + E)$ |
| Look up history and heap tops | $O(A)$, plus one step per specialty for each task without a skill list |
| Refresh old entries | $O(T \log W)$, because each refresh pays for one change of a workload |
| Drop offline workers | $O(W \log W)$, because each worker is dropped at most once |

The total for tasks with skill lists is $O(T + A + E + (T + W) \log W)$ time and $O(W + T + A + E)$ space. In Step 1 there is only one heap, so the time is $O(W + T \log W)$.

**Variants:**

1. **Workers come back:** The entry of an offline worker cannot be dropped for good, and two online workers with one specialty can now know the same account. The code uses the scan, which costs $O(T \cdot W)$ time. For speed, push a fresh entry when a worker returns, and keep a set of workers per account and specialty.
2. **Limited affinity:** Find the smallest workload among the workers who can take the task and add `max_gap` to it. Ignore the history of workers above that sum. A gap of 0 turns history into a tie rule, and a very large gap gives Step 4 back.
3. **Every skill and task limits:** One heap per specialty does not answer "has both skills". A heap for each distinct set of required skills does, and the same refresh at the top works, because workloads still only grow. That helps when few distinct sets appear among the tasks. The code uses the scan, with a subset test and a count check.
4. **Live desk:** Workloads can now fall, so a stored workload can be too large and the argument above breaks. The code uses the scan. Follow-up 6 gives the faster structure.

**Follow-ups:**

1. **Why one heap no longer fits:** In Step 1, the top of the heap is always the answer, and that same worker is the only one whose workload changes. Each later rule breaks one of these facts. With skills, the top may not qualify, and popping workers until one fits can cost $O(W \log W)$ for a single task. With history, the chosen worker can sit anywhere in the heap, so removing the top would take out the wrong person. With offline events, the top may be a worker who is gone. I would name these three reasons, offer the scan as the simple answer, and then give the heaps per specialty with refresh at the top.
2. **Nobody can take the task:** The statement says to skip it. In a real system I would put it in a waiting queue for its specialties. When a worker comes online, offer that worker the oldest waiting task that fits. Raise an alert when no worker at all has the specialty, because waiting cannot solve that case.
3. **One large account:** The first worker gets all of its tasks while others stay idle. Variant 2 limits the difference in workload. A named team for the account is another choice, because then several people know the customer.
4. **Finishing early:** The rule is greedy and does not always give the earliest finish. With two workers and durations 1, 1, 2 in that order, the workloads become 3 and 1, while 2 and 2 is possible. Graham's result says that this greedy rule for $m$ equal workers stays within a factor of $2 - 1/m$ of the best possible largest workload. That bound covers Step 1 only. Sorting the tasks by falling duration improves the bound, but live tasks arrive one at a time.
5. **Several dispatchers:** Reading the workload and then writing the assignment is a race. Let the database do both in one step, with an update that succeeds only when the worker's version has not changed. If no row changes, choose again. Another way is to give each specialty one owner, which works well here because each worker has one specialty. A unique task id makes a retry safe.
6. **A large live team:** Give each worker a version number that rises with each change of workload or state. Push a new `(workload, position, version)` entry into the heap of that worker, and skip entries with an old version. A change then costs $O(\log W)$, plus the later removal of the old entry. A balanced tree per specialty does the same without old entries. If exact balance is not needed, sample a few qualified workers and take the least busy one.
7. **Restart:** The stored assignments are the truth. Their durations give the workloads, and their accounts give the history. A snapshot with a log of later events makes the start faster.
8. **Tests:** I replay the example of each step first. Then I test an event after a skipped task, everyone offline midway, empty lists, one worker, a duration of 0, a repeated skill, many ties, and a worker who knows the account but lacks the skill. With time left, I keep the scan as a reference and compare it with the heaps on small random inputs.

**Pitfalls:**

- Requiring every listed specialty gives no worker at all for `task3` in Example 2, because each worker has only one.
- Applying offline events at the end of the loop body misses the events of skipped tasks. This is the most likely bug in Step 4.
- Comparing `index` with `afterTaskIndex` in the wrong place removes the worker one task too early. Alice still gets `tasks[2]` in Example 4.
- History must be checked after the skill and the status. An offline worker who knows the account cannot take the task.
- Going offline must not delete the history, because the statement asks to keep it.
- A skipped task must not appear in the output with a worker of `None`, and it must not create history.
- Collecting qualified workers in a set loses the list order. The key must hold the list position, or ties become random.
- Comparing `(workload, name)` changes the tie rule from list order to alphabetical order.
- After a history match, the chosen worker may not be at the top of the heap. Popping the top at that moment removes the wrong worker.
- An empty account is not an account. Without this rule, all tasks with unknown accounts go to one worker.

**How to say it in the interview:**

1. "I will confirm three rules first: one matching specialty is enough, history beats workload, and a task that nobody can take is skipped."
2. "I will start with one scan and one sort key. Each new step then changes the filter or the key, so I always have a working version."
3. "I will replay the example of each step before I go on, because each step builds on the one before it."
4. "I apply the offline events at the top of the loop, so a skipped task cannot hide them."
5. "The scan costs $O(W)$ per task. One heap is not enough after Step 1, because the best worker may lack the skill, be offline, or come from the history."
6. "Each worker has one specialty, so I can keep one heap per specialty. Workloads only grow, so an old entry is a lower bound, and I refresh it only when it reaches the top."
