# n040 solution

**Clarifying questions:**

- Can a worker who finishes at time $t$ take a job that starts at $t$? The source says yes.
- How are equal start times ordered? They keep input order.
- When several workers are free, which one gets the job? The smallest ID gets it.
- Is the output in input order or in start order? It is in input order.
- Are the times plain integers? I assume so, and the source limits of $0$ to $10^9$ support that.

**Brute force:** Sort the job indices by start. Keep one end time per worker. For each job, scan the workers from ID 1 and take the first one whose end time is at most the start. This costs $O(n \log n + nk)$ for $k$ workers, which is $O(n^2)$ when all jobs overlap. With $n = 200{,}000$ that is too slow.

**Optimal approach:** Keep two min-heaps. The `busy` heap holds `(end_time, worker_id)`. The `free` heap holds worker IDs. For each job in sorted order, move every busy worker with `end_time <= start` into `free`. Then pop the smallest free ID, or create a new ID.

The key insight is that start times only increase. A worker who is free for this job therefore stays free until it gets another job. So each worker moves between the heaps in a simple cycle, and nothing is ever scanned twice.

One heap ordered by end time is not enough. It would hand out the worker who finished first, and the rules ask for the smallest ID.

**Why it is optimal:** Let $d$ be the largest number of jobs that run at one moment. Those jobs need different workers, so every assignment uses at least $d$ workers. The method creates worker $k$ only when workers $1$ to $k-1$ are all busy at the current start $s$. Those $k-1$ jobs and the current job all run at time $s$, so $k \le d$. The method therefore uses exactly $d$ workers. The tie rules then fix every choice, so the output is unique.

**Complexity:** Sorting costs $O(n \log n)$. Each job enters and leaves each heap at most once, so the heap work is $O(n \log d)$. The total is $O(n \log n)$ time and $O(n)$ space. I do not claim a matching lower bound on time.

**Variants:**

- **Count only:** Sort starts and ends separately. Walk the starts in order, and advance through the ends that are at or before the current start. The largest gap between the two positions is the answer. It costs $O(n \log n)$.
- **Jobs arrive one at a time:** `WorkerPool` is the same two heaps, kept between calls. Each call costs amortized $O(\log d)$. The starts must not go backwards, because a released worker is never taken back.
- **Fixed number of workers:** If no worker is free, pop the earliest end time, with the smallest ID on a tie. The job then runs from that end time for its full duration. This costs $O(n \log n)$. At most $n$ workers can receive a job, so the code creates at most $n$ of them.

**Follow-ups:**

- **Why no fewer workers:** At the busiest moment $d$ jobs run together, and each needs its own worker. The method never uses more than $d$.
- **Cooldown:** Push `(end + cooldown, worker_id)` into `busy`. The worker count is then the peak overlap of the lengthened spans. The same proof applies to those spans.
- **Closed end:** A worker is released only when `end_time < start`. With integer times, this equals adding 1 to every duration.
- **No comparison sort:** Starts lie in $[0, 10^9]$, so a radix sort by start works. It must be stable to keep input order. Three passes of 10 bits cover the range. The heaps still cost $O(n \log d)$.
- **Too large for memory:** Sort the file on disk by `(start, input index)` with an external merge sort. Stream it through the two heaps, which hold only $d$ entries. Write `(index, worker)` pairs, and sort them on disk by index to restore input order. The first output line is $d$, so write it after the streaming pass.

**Pitfalls:**

- Releasing with `<` instead of `<=` breaks the touching case.
- Releasing only one worker per job hides a smaller free ID.
- Sorting by `(start, duration)` changes the IDs when starts are equal. The rule is input order.
- Printing in start order is wrong. Store each answer at its original index.
- Reading the times as clock times is wrong here. Example 1 treats `1030 + 30` as `1060`.
- In Python, read all input at once for $200{,}000$ lines.

**How to say it in the interview:**

1. "The fewest workers equals the most jobs running at one moment, so that is my target."
2. "I process jobs by start time, and Python's sort is stable, so equal starts keep input order."
3. "I keep one heap of busy workers by end time and one heap of free worker IDs."
4. "For each job I release every worker that has ended, then take the smallest free ID or open a new one."
5. "I open a new worker only when all others are busy, so the count is optimal. The cost is $O(n \log n)$."
6. "I will test touching jobs, equal starts and two workers that are free together."
