# b027: Task scheduler ordered by start time (solution)

**Clarifying questions:**

1. How do I order equal timestamps? I will use the order of addition.
2. What does a second `addTask` with the same ID do? I will let it replace the timestamp and count as a new addition.
3. What should `removeTask` do for a missing ID? I will return `False` and change nothing.
4. What if fewer than `num` tasks remain? I will return the ones that are left.
5. Does `popTask` delete the tasks, and does it look at the current time? I read it as a deleting call that ignores the clock.
6. Are removals and reschedules common compared with pops? The answer decides how much old data a lazy design would hold.

**Brute force:** Keep a plain list of tasks in order of addition. `addTask` and `removeTask` scan the list for the ID, which takes $O(n)$ time for $n$ stored tasks. `popTask` sorts the list by timestamp and takes the first `num` tasks, which costs $O(n \log n)$. The sort is stable, so equal timestamps keep their order. The space is $O(n)$. The tests use this version as the reference model.

**Optimal approach:** The three operations need two different views of the tasks. `popTask` needs the earliest task, and a min-heap finds it. `removeTask` needs one task by its ID, and a hash map finds it. The difficulty is that a plain heap cannot find or delete an item in its middle quickly.

The key insight is that a deleted record can stay in the heap, because it causes no harm until it reaches the top. This is called lazy deletion.

- Each `addTask` call gets the next sequence number. It pushes `(timestamp, sequence, taskID)` on the heap and sets `live[taskID] = sequence`.
- `removeTask` deletes the ID from the map and leaves the heap alone.
- `popTask` pops the top record. The record is live when `live.get(taskID) == sequence`, and then the task goes into the answer. Any other record is stale and is thrown away.

The sequence number does three jobs. It breaks ties by order of addition, it stops Python from comparing two IDs, and it identifies stale records.

The invariant is that every stored task has exactly one live record in the heap. The heap yields records in order of timestamp and then sequence. So the first live record that comes out is the correct next task.

This is the trace of Example 3:

```text
add a 10   heap: (10,0,a)                       live: a->0
add b 20   heap: (10,0,a) (20,1,b)              live: a->0, b->1
add a 30   heap: (10,0,a) (20,1,b) (30,2,a)     live: a->2, b->1
pop 1      (10,0,a): live[a] is 2, so skip it
           (20,1,b): live[b] is 1, so return b  live: a->2
```

**Why it is optimal:** The scheduler can sort. Add $n$ tasks with distinct timestamps and then call `popTask(n)`. The result is the sorted order, and there are $n!$ possible orders. A method that learns the order only by comparing timestamps therefore needs at least $\log_2 n! = \Theta(n \log n)$ comparisons in the worst case. The heap does this work in $O(n \log n)$ time, so the total for adds and pops cannot be improved by more than a constant factor. `removeTask` takes $O(1)$ average time, and any call takes at least constant time. The bound covers comparison methods only. Buckets can beat it when timestamps are integers in a small range.

**Complexity:** Let $n$ be the largest number of tasks stored at one time. Let $m$ be the largest number of heap records, stale ones included. Let $k$ be the number of tasks that a pop returns, and let $s$ be the number of stale records that it throws away.

| Class | `addTask` | `removeTask` | `popTask` | Space |
|---|---|---|---|---|
| `TaskScheduler` | $O(\log m)$ | $O(1)$ | $O((k + s) \log m)$ | $O(m)$ |
| `CompactingTaskScheduler` | $O(\log n)$ amortized | $O(1)$ amortized | $O(k \log n)$ amortized | $O(n)$ |
| `IndexedTaskScheduler` | $O(\log n)$ | $O(\log n)$ | $O(k \log n)$ | $O(n)$ |

Hash map steps are counted at their average cost. One `popTask(1)` call can be slow when $s$ is large. Each record is pushed once and popped at most once, so the cost of throwing it away can be charged to the `addTask` call that pushed it. In the base class, $m$ can grow up to the total number of `addTask` calls.

**Variants:**

1. **Bounded memory (`CompactingTaskScheduler`):** A task that starts far in the future can be rescheduled a million times. The base class then holds a million records for one task, because none of them reaches the top. The fix is to rebuild the heap from its live records when stale records outnumber live ones. At that moment the heap has fewer than $2s$ records, where $s$ is the number of stale ones, so the rebuild takes $O(s)$ time. Each stale record comes from one removal or one replacement, and a rebuild deletes it. The rebuilds therefore add $O(1)$ amortized time to those calls. The check must also run after `popTask`, because a pop lowers the number of live tasks.
2. **Direct deletion (`IndexedTaskScheduler`):** The map stores the heap slot of each task. To delete slot $i$, move the last record into slot $i$ and repair the heap from there. The moved record may have to go up or down, because it can come from a different branch. Each swap must also update the map. This costs more code, but it leaves no stale records and no amortized bounds.

**Follow-ups:**

1. **Deletion by ID with ordered retrieval:** "The heap keeps the order, and the map says which records are current. A removal changes only the map, and the pop skips the old record when it reaches the top. So removal takes constant average time, and the later pop pays for the clean-up. If I need the record gone at once, I store its heap slot in the map and repair the heap in $O(\log n)$."
2. **Recognizing stale entries:** "Every record carries a unique sequence number, and the map holds the current number for each ID. A record is live only when the two numbers match." Then explain why weaker checks fail. A check that the ID is in the map accepts the old record of a rescheduled task. A check of ID and timestamp also fails. Add `a` at 5, remove it, add `b` at 5, and add `a` at 5 again. The old record of `a` matches on ID and timestamp, so `a` comes out before `b`. The sequence numbers differ, so the correct check skips it.
3. **Comparison of structures:**

   | Structure | Add | Remove by ID | Pop $k$ earliest | Remark |
   |---|---|---|---|---|
   | Unsorted list | $O(n)$ with the ID check | $O(n)$ | $O(n \log n)$ | It is simple and slow. |
   | Sorted array plus map | $O(n)$ | $O(n)$ | $O(k)$ if the earliest is at the end | The shifts are fast memory moves, so it suits small inputs. |
   | Lazy heap plus map | $O(\log m)$ | $O(1)$ | $O((k + s) \log m)$ | It has the least code, and stale records use memory. |
   | Indexed heap plus map | $O(\log n)$ | $O(\log n)$ | $O(k \log n)$ | It has no stale records and needs more code. |
   | Balanced search tree plus map | $O(\log n)$ | $O(\log n)$ | $O(k \log n)$ | It can also list tasks in order without deleting them. |

   "In Python I pick the lazy heap, because `heapq` is in the standard library. In C++ or Java I would consider a `std::set` or a `TreeSet` of (timestamp, sequence, ID), because it deletes directly with little code."
4. **Tests:** "I fix the tie rule first, and then I test it with IDs that are not in alphabetical order. I test a removal between an add and a pop, a second removal, a repeated ID with an earlier, a later and an equal time, and a reused ID after a pop. I pop zero tasks, exactly all tasks and too many tasks. Then I run random calls against a plain list that sorts on every pop." The random test uses few IDs and few timestamps, so repeats and ties happen often.
5. **Workers that wait for due tasks:** "I put one lock and one condition variable around the scheduler. A worker first drops stale records from the top. If the top task is due, the worker takes it. If the task is not due, the worker waits on the condition with a timeout equal to the time that is left. If there is no task, it waits without a timeout. `addTask` wakes all waiting workers, because the new task can be earlier than the one being waited for." Waking only one worker is not safe by itself. The signal can reach a worker with a timeout, while another worker sleeps without one and misses the new task. Notifying one worker is enough only if a worker that takes a task also wakes another one. Each worker must check the top again after a wake-up, because another worker may have taken the task. The task itself must run outside the lock.

**Pitfalls:**

- `popTask` changes the state. A structure that only supports ordered reads does not solve the problem, so confirm this point before choosing one.
- Writing `if self._live.pop(task_id, None):` fails for the first task, because its sequence number is 0. Compare with `None`.
- Counting a stale record toward `num` returns too few tasks.
- Pushing `(timestamp, taskID)` breaks ties by ID, and Python raises an error when the IDs cannot be compared.
- Forgetting to delete a popped ID from the map makes a later `removeTask` return `True` by mistake.
- Looping on `while heap` and popping without a check for `num` equal to 0 deletes a task that nobody asked for.
- Accepting NaN as a timestamp breaks the heap without an error, because every order comparison with NaN is false.
- In the indexed heap, sifting only down after a deletion is wrong. The moved record can be smaller than its new parent.
- In the indexed heap, deleting the last slot needs its own check, because there is no record left to move into it.

**How to say it in the interview:**

1. "I will confirm four rules first: ties, repeated IDs, missing IDs, and a pop that asks for too many. I will also confirm that `popTask` deletes what it returns."
2. "A list that I sort on each pop is correct but slow. I need the minimum quickly and deletion by ID quickly, so I combine a min-heap and a hash map."
3. "A heap cannot delete from the middle quickly, so I delete lazily. The map holds the current sequence number for each ID, and the pop skips a record whose number does not match."
4. "My invariant is that every stored task has exactly one live record in the heap." Write `addTask`, `removeTask` and `popTask` in that order.
5. "I will trace a reschedule and a tie." Use Example 3, and point at the record that is skipped.
6. "An add costs $O(\log m)$, a removal costs $O(1)$ on average, and each record is popped at most once. If old records use too much memory, I rebuild when they are the majority, or I switch to an indexed heap."

**Notes on the source and the tests:** The source gives no example, so there was no source example to check. The random test compares each class with the plain-list model over 250 runs of 100 calls. The code uses loops only, so Python's recursion limit does not matter.
