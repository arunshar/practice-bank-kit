# q020: Order of tasks on a single-threaded CPU (solution)

**Clarifying questions:**

- Does the CPU wait when nothing is available? I assume that it stays idle until the next arrival.
- Can a new task interrupt the running one? I assume that it cannot.
- Is a task available at the exact moment when another one finishes? I assume that it is.
- Is the input sorted by enqueue time? I assume that it is not, and I return the original indices.
- Can a processing time be zero? I assume that it is at least 1.

**Brute force:** Before each choice, scan all unfinished tasks and pick the available one with the smallest `(processing_time, index)`. If none is available, move the clock to the earliest arrival. There are $n$ choices and each scan costs $O(n)$, so the time is $O(n^2)$. For $n = 10^5$ this is about $10^{10}$ steps in the worst case, which is too slow.

**Optimal approach:** The problem uses two different orders. Tasks become available in order of enqueue time, but the CPU picks them in order of processing time. One structure serves each order.

1. Attach the original index to every task, and sort by enqueue time.
2. Keep a min-heap of the available tasks, with the key `(processing_time, index)`.
3. If the heap is empty, jump the clock to the next enqueue time when that time is later.
4. Push every task whose enqueue time is at most the clock.
5. Pop the heap, record the index, and add its processing time to the clock. Repeat from step 3 until no task is left.

The key insight is that a task never becomes unavailable while it waits. One pointer over the sorted list therefore admits each task once. The heap key contains the tie rule, so ties need no extra code.

The clock jump keeps the cost independent of the size of the time values. A loop that adds 1 to the clock could take $10^9$ steps on a single idle gap.

**Why it is optimal:** Suppose all tasks arrive at time 0 with distinct processing times. The answer is then the list of indices sorted by processing time. An algorithm that only compares values must tell apart $n!$ possible orders, so it needs at least $\log_2(n!) = \Omega(n \log n)$ comparisons in the worst case. The heap solution matches that bound. The bound covers comparison-based methods only, and it says nothing about integer sorts on small values.

**Complexity:** Sorting costs $O(n \log n)$. Each task has one push and one pop, and each costs $O(\log n)$. The total time is $O(n \log n)$, and the extra space is $O(n)$.

**Variants:**

1. **Timeline:** The same loop records the clock before and after each task. `get_order` takes the first field of each row, so the two functions cannot disagree.
2. **Interruption allowed:** The heap key becomes `(time_left, index)`. The running task can lose the CPU only at an arrival, so the code checks arrivals that come before its finish time. If a new task needs strictly less than the time left, the running task goes back into the heap with its remaining time. A run ends at a finish or at an interruption. There are $n$ finishes and at most $n - 1$ interruptions, because the first arrival has nothing to interrupt. The output has at most $2n - 1$ rows, and the time stays $O(n \log n)$.
3. **Several CPUs:** Two more heaps are enough. One holds the free CPU numbers, and the other holds `(finish, cpu)` for the busy ones. The clock moves to the next arrival or the next finish. At that moment the code frees CPUs first, then admits arrivals, and then places tasks while both a CPU and a task are available. With $k$ CPUs, at most $\min(k, n)$ of them are ever used, so the time is $O(n \log n)$ for any $k$.

**Follow-ups:**

1. **Tasks arrive while the CPU works:** The sorted list goes away, because arrivals already come in time order. An arrival pushes onto the heap, and a finish pops from it. Each event costs $O(\log m)$ for $m$ waiting tasks. In a real threaded program, a lock and a condition variable protect the heap, and the worker sleeps on the condition while the heap is empty.
2. **Waiting forever:** Yes, a long task can starve. If a task of length 1 arrives at every time unit, a task of length 5 that is waiting never wins a choice. One repair is aging, which lowers the effective cost by $\alpha$ for each unit of waiting. The score at time $t$ is $p - \alpha(t - e)$ for processing time $p$ and enqueue time $e$. The term $\alpha t$ is the same for all waiting tasks, so the fixed key $p + \alpha e$ gives the same order. The heap still works, and no key needs an update.
3. **Smallest average wait:** It does when all tasks arrive together. If a longer task runs directly before a shorter one, swapping the two lowers the total wait and leaves the other tasks unchanged. It does not in general when arrivals differ. For `[[0, 10], [1, 1]]`, the rule makes task 1 wait 9 units. Staying idle until time 1 and running task 1 first gives a total wait of only 2 units. If interruption is allowed, shortest remaining time first is the known rule that minimizes the average completion time on one CPU.
4. **Total finish time:** The order does not change it on one CPU, as long as the CPU never idles while a task is available. The amount of unfinished work at any moment then depends only on the arrivals. With several CPUs, the order can change the finish time.
5. **Clock overflow:** The last finish can reach about $10^9 + 10^5 \cdot 10^9$, which is about $10^{14}$. That does not fit in a 32-bit integer, so C++ needs `long long` and Java needs `long`. Python integers do not overflow.
6. **Testing:** I would test an idle gap at the start and in the middle, an arrival at the exact finish time, equal processing times, unsorted input and a single task. I would then compare random small inputs with the brute force. Small time ranges matter there, because they produce many ties and touching times.

**Pitfalls:**

- Sorting the tasks without keeping the original indices gives the wrong output and the wrong tie rule.
- Using `<` in place of `<=` when admitting arrivals misses a task that arrives at the finish time.
- Popping from an empty heap during an idle gap crashes the program.
- Jumping the clock to the next arrival without a `max` can move time backward, because that task may have arrived during the last run.
- Breaking ties by enqueue time is wrong here. The rule uses the index in the input.
- Placing a task as soon as one CPU frees up, before handling other events at the same moment, breaks the rule in variant 3.

**How to say it in the interview:**

1. "I will first confirm the rules. The CPU does not interrupt a task, it idles when nothing is available, and ties go to the smaller index."
2. "A direct simulation scans every task before each choice, which is quadratic."
3. "Tasks arrive in one order and get picked in another. I will sort by enqueue time and keep the available tasks in a min-heap keyed by processing time and index."
4. "If the heap is empty, I jump the clock to the next arrival. Then I admit everything that has arrived, pop one task and move the clock forward."
5. "Each task is pushed and popped once, so the time is $O(n \log n)$ and the space is $O(n)$."
6. "I will trace a case with an idle gap and a case where a task arrives exactly at a finish time, because those two break most first versions."
