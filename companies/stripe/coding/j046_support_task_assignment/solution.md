# j046: Worker task assignment on a support platform, solution

The source gives only a short summary, and its fourth rule is cut off. The rules here follow the Assumptions list of `question.md`, so ask about each of them in a real interview. The visible tags are scheduling, greedy, heap and hashmap, and this answer uses all four ideas.

**Clarifying questions:**

1. Does busy mean the number of open tasks or the amount of work in them?
2. Who wins when two workers are equally busy?
3. Does account affinity win over a much smaller load? What happens when several workers know the account?
4. Which workers does the last rule skip: those who are full, off shift or away?
5. What do I return when nobody qualifies? Does the task wait?
6. Do tasks finish during the run, or do loads only grow?

**Brute force:** For each task, scan all workers. Drop those without the skills or without room, and take the smallest key `(does not know the account, load, input position)`. With $W$ workers, $T$ tasks and at most $s$ needed skills per task, this costs $O(T \cdot W \cdot s)$ time. The single key holds all four rules, so this version is short and easy to trust. I would write it first in an interview, and `_State.best_of` in `solution.py` is exactly this scan.

**Optimal approach:** Keep one min-heap of `(load, input position)` for each distinct set of needed skills. The heap holds only workers who have those skills, so the top of the heap answers Part 2 directly.

One worker can sit in many heaps, and updating all of them after each task would be slow. The key insight is that loads only grow. A stored load can therefore be too small, but it is never too large. When an entry reaches the top, compare it with the real load:

- If the worker is full, drop the entry for good, because a full worker stays full.
- If the stored load is old, replace it with the real load and look at the new top.
- If the stored load is current, this worker is the right one. Every other entry stores a pair that is at least as large, and its real pair is at least as large as the stored one.

Affinity needs one more map, from an account to the workers who handled it. A scan of the group finds the least busy member with the skills and with room. A full worker stays full, so the scan also removes full workers from the group for good. The Complexity section shows why the group then stays small. If the group has no such member, use the top of the heap.

**Why it is optimal:** Part 1 has a lower bound that the heap meets. Take $W$ idle workers and $2W$ tasks. The first $W$ tasks have any distinct efforts $e_1, \dots, e_W$, and they go to the workers in input order. The next $W$ tasks all have one effort larger than every $e_i$. Each of them goes to the smallest load that has not been used in this second round, so the answers list the workers in sorted order of $e_i$. A program that learns about efforts only through comparisons and sums needs $\Omega(W \log W)$ comparisons to sort in the worst case. The heap uses $O(W \log W)$ on this input.

This argument covers Part 1 only. It assumes the comparison model, and small whole-number efforts could allow faster methods. I do not claim that Parts 2 to 4 are optimal, because many different skill sets make the matching itself expensive.

**Complexity:** Let $K$ be the number of distinct needed skill sets and $H$ the largest number of workers with room who know one account.

| Work | Time |
|---|---|
| Build all heaps | $O(K \cdot W \cdot s)$ |
| Part 1 | $O(W + T \log W)$ |
| Parts 2 to 4, refreshing old entries | $O(K \cdot T \log W)$ in the worst case |
| Parts 2 to 4, dropping full workers | $O(K \cdot W \log W)$ |
| Affinity scan | $O(T \cdot H \cdot s)$ |

The third row holds because each entry is refreshed at most once per load change of its worker, and there are at most $T$ load changes for each of the $K$ heaps. A single task also refreshes each entry of its heap at most once. When $K$ is close to $T$, the heaps do not help and the plain scan is the better choice.

In Parts 3 and 4, $H$ is at most $K$. A new worker joins an account's group only when no member with room has the needed skills. The group therefore gains at most one member with room for each needed skill set. Each full member is removed once, which adds $O(T)$ in total. In Variant 1 the gap can bring in more workers, so $H$ can reach $W$ there. The space is $O(K \cdot W + T)$.

When every effort is 1 and all workers are equal, Part 1 is a simple rotation through the list. The answer for task $i$, counted from 0, is worker $i \bmod W$. The heap starts to matter when efforts, skills or limits make the loads uneven.

**Variants:**

1. **Limited affinity:** The top of the heap already gives the smallest load among the workers who can take the task. Add `max_gap` to it, and ignore account workers above that sum. A gap of 0 turns affinity into a tie rule, and a very large gap gives Part 4.
2. **Shifts:** An entry cannot be dropped when its worker is off shift, because the worker may come back. The code uses the scan, which costs $O(W \cdot s)$ per task and accepts minutes in any order. When minutes are sorted, two event queues for shift starts and shift ends can add and remove workers from the heaps.
3. **Live desk:** Loads can now fall, so a stored load can be too large and the argument above breaks. The code uses the scan again. Follow-up 5 gives the faster structure.

**Follow-ups:**

1. **Nobody can take the task:** Put it in a waiting queue for its skill set. When a task finishes or a worker comes back, offer that worker the oldest waiting task that fits. Raise an alert when no worker at all has the skills, because waiting cannot solve that case.
2. **One large account:** The first worker gets all of its tasks until the limit stops it, while others stay idle. Variant 1 limits the difference in load. A named team for the account is another choice, because then several people know the customer.
3. **Finishing early:** The rule is greedy and does not always give the earliest finish. With two workers and efforts 1, 1, 2 in that order, the loads become 3 and 1, while 2 and 2 is possible. Graham's result says that this greedy rule for $m$ equal workers stays within a factor of $2 - 1/m$ of the best possible largest load. That bound covers Part 1 only. Sorting the tasks by falling effort improves the bound, but live tasks arrive one at a time.
4. **Several dispatchers:** Reading the count and then writing the assignment is a race. Let the database do both in one step, with an update that adds 1 to the count only while the count is below the limit. If no row changes, choose again. Another way is to give each skill group one owner, but a worker with skills in two groups still needs the shared check. A unique task id makes a retry safe.
5. **A large live team:** Give each worker a version number that rises with each change of load or state. Push a new `(load, position, version)` entry into every heap of that worker, and skip entries with an old version. A change then costs $O(\log W)$ per heap, plus the later removal of the old entry. A balanced tree per skill set does the same without old entries. If exact balance is not needed, sample a few qualified workers and take the least busy one.
6. **Restart:** The stored assignments are the truth. Open tasks give the loads and the counts, and all past tasks give the account history. A snapshot with a log of later events makes the start faster.
7. **Hidden tests:** I would keep the scan as a reference and compare it with the heap version on small random inputs. Few workers, small efforts and few accounts produce many ties, and most mistakes show up there.

**Pitfalls:**

- Updating only the heap that was used leaves old loads in the other heaps. The check at the top must compare with the real load.
- A worker who gets a task through affinity may not be at the top of the heap. Popping the top at that moment removes the wrong worker.
- Affinity must be checked after skills and limits. A full worker who knows the account cannot take the task.
- A task that gets `None` must not create account history.
- Leaving full workers in the account group makes every later task of a large account scan them again.
- An empty account is not an account. Without this rule, all tasks with unknown accounts go to one worker.
- Comparing `(load, name)` changes the tie rule from input order to alphabetical order.
- A plain string of skills would silently become a set of letters in Python, so the code rejects it.

**How to say it in the interview:**

1. "I will confirm four rules first: what busy means, how ties break, whether affinity beats load, and what happens when nobody qualifies."
2. "I will start with one scan and one sort key. Each new part then changes the filter or the key, so I always have a working version."
3. "I will run a small example by hand after each part, because each part builds on the one before it."
4. "The scan costs $O(W)$ per task. If that is too slow, I keep one heap per needed skill set."
5. "Loads only grow here, so an old heap entry is a lower bound, and I refresh it only when it reaches the top."
6. "If tasks can finish, that argument breaks. I would then use version numbers in the heap entries."
