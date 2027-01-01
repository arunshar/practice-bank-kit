# h023: Maximum profit from non-overlapping jobs, solution

The base problem is known as weighted interval scheduling. The source confirms the touching rule: a job may start at the moment when another one ends.

**Clarifying questions:**
1. If one job ends at time 5 and another starts at time 5, can I do both? I expect yes, and the source wants this question asked aloud.
2. Can a job have zero length, or a profit of zero or less? I assume that zero length is invalid. I accept low profits and leave those jobs out.
3. Do you want only the total, or the chosen jobs too? I start with the total and add the jobs afterwards.
4. How many jobs are there, and how large are the times? I assume up to 100,000 jobs and times up to $10^9$, so I cannot loop over every time unit.
5. Is the input sorted? I assume that it is not.

**Brute force:** Try every subset, check that no two of its jobs overlap, and keep the best total. There are $2^n$ subsets and each check costs $O(n^2)$, so the time is $O(2^n n^2)$. The test file uses this version as its reference.

**Optimal approach:** Sort the jobs by end time and decide about them in that order. The key insight is that taking a job only limits you to jobs that end by its start. After sorting by end time, those jobs are exactly a prefix of the list, so one number describes the rest of the problem.

1. Let `best[i]` be the largest profit that uses only the first `i` jobs. Then `best[0] = 0`.
2. For the next job, find `fits`, the number of jobs whose end is at most its start. Binary search on the sorted ends gives this number.
3. Skipping the job gives `best[i]`. Taking it gives `best[fits] + profit`. Store the larger value as `best[i + 1]`.
4. The last entry is the answer.

Here is the reported example, with jobs written as (start, end, profit).

| Job | `fits` | Skip | Take | `best` after it |
|---|---|---|---|---|
| (1, 3, 50) | 0 | 0 | 0 + 50 | 50 |
| (2, 5, 20) | 0 | 50 | 0 + 20 | 50 |
| (3, 10, 100) | 1 | 50 | 50 + 100 | 150 |
| (6, 19, 200) | 2 | 150 | 50 + 200 | 250 |

The third row depends on the touching rule, because that job starts at 3 and the first job ends at 3. Here is the second example, where the last job also touches an earlier one.

| Job | `fits` | Skip | Take | `best` after it |
|---|---|---|---|---|
| (1, 4, 30) | 0 | 0 | 0 + 30 | 30 |
| (3, 6, 45) | 0 | 30 | 0 + 45 | 45 |
| (4, 7, 25) | 1 | 45 | 30 + 25 | 55 |
| (6, 9, 20) | 2 | 55 | 45 + 20 | 65 |

**Why it is correct:** Look at a best choice among the first $i + 1$ jobs. If it leaves out the last one, its value is `best[i]`. If it takes the last one, every other chosen job ends no later than that job. It must therefore end by that job's start, so it lies in the prefix of length `fits`. The best value there is `best[fits]`. The two cases cover everything.

**Why it is optimal:** Every comparison-based method needs $\Omega(n \log n)$ comparisons in the worst case. Take $n$ jobs that do not overlap, with all endpoints distinct and every profit equal to 1, so the answer is $n$. Consider two jobs that are neighbors in time. Suppose the method never compares the end of the first with the start of the second. We can then swap these two adjacent values. All comparisons made so far keep their results, but the two jobs now overlap and the answer drops to $n - 1$. A correct method must make all of these comparisons, and together they fix the full order of the jobs. There are $n!$ orders, so a decision tree needs depth of at least $\log_2(n!) = \Omega(n \log n)$. Integer times in a small range escape this bound, as Variant 5 shows.

**Complexity:** Sorting costs $O(n \log n)$, and so do the $n$ binary searches. The scan costs $O(n)$. The space is $O(n)$.

**Variants:** Let $W$ be the number of workers and $T$ the time range.

| Function | Time | Space |
|---|---|---|
| `best_schedule` | $O(n \log n)$ | $O(n)$ |
| `max_profit_with_gap` | $O(n \log n)$ | $O(n)$ |
| `max_profit_at_most_k` | $O(n \log n + kn)$ | $O(n)$ |
| `max_profit_with_workers` | $O(W n \log n)$ | $O(n)$ |
| `max_profit_in_horizon` | $O(n + T)$ | $O(n + T)$ |
| `ProfitTracker.add` | $O(\log n)$ plus an amortized $O(1)$ append | $O(n)$ in total |

- **Variant 1, the schedule:** Walk back from the end of `best`. When `best[i] == best[i - 1]`, the last job is not needed. Otherwise it was taken, so record it and jump to its `fits` value. Sort positions and not jobs, so that the result can point into the input.
- **Variant 2, the break:** Search for ends that are at most `start - gap`. Nothing else changes.
- **Variant 3, at most k jobs:** Keep one row of `best` for each number of allowed jobs. Taking a job reads the row with one job fewer. Two rows are enough, and the loop stops early when a row repeats.
- **Variant 4, several workers:** Model the workers as units of flow that move along a time line. The nodes are the distinct times. An edge from each time to the next one costs 0 and has room for all workers. Each job is an edge from its start to its end with room for one worker and a cost of minus its profit. The cheapest flow of `workers` units is the best plan. All capacities are integers, so the cheapest flow can be taken as whole units, and each unit is one worker's day. The code adds one worker at a time along a cheapest path. It finds the first path with one pass in time order and the later ones with Dijkstra on adjusted costs.
- **Variant 5, small time range:** Put the jobs into buckets by end time. Let `best[t]` be the best profit from jobs that end by `t`. It is the larger of `best[t - 1]` and `best[start] + profit` over the jobs that end at `t`. No sort and no search is needed.
- **Variant 6, arrivals in order of end time:** The base method never looks ahead, so each arrival is one step of the same loop.

**Follow-ups:** Number 1 is the reported senior-staff follow-up.

1. **Can you beat this time?** In the general case no method that only compares times can, by the argument above. The stronger assumption is that all starts and ends are small bounded integers. Variant 5 then puts the jobs into buckets by end time and scans the timeline once, which costs $O(n + T)$ time and space. This beats sorting when $T$ grows more slowly than $n \log n$, and it loses when times reach $10^9$. If the range does not start at 0, subtract the smallest start from every time first. I say the condition on $T$ before the interviewer asks, because several candidates were pushed on this point. If the input is already sorted by both start and end, two pointers replace the binary search and the scan is linear.
2. **Returning the jobs and breaking ties:** Variant 1 returns one best schedule. For a fixed tie rule, such as the fewest jobs, store pairs `(profit, -count)` in `best` and compare the pairs.
3. **Several workers:** Running the one-worker solution again on the leftover jobs is wrong. Take `(0, 2, 6)`, `(1, 4, 5)`, `(4, 6, 6)` and `(3, 5, 5)`. The first run takes the two jobs worth 6 and earns 12. The two left overlap, so the second run earns 5, for a total of 17. Two workers can earn all 22. The flow model fixes this because a later path may undo part of an earlier one. If each job must be done by a specific worker, the workers are independent and the base solution runs once for each.
4. **Jobs over time:** Arrivals in order of end time cost $O(\log n)$ each with `ProfitTracker`. For any order, a job inserted at position `i` can change every later entry, so I recompute from `i` onward, which is $O(n)$ or $O(n \log n)$ in the worst case. If updates are frequent and reads are rare, I collect the updates and rebuild once before a read.
5. **More jobs than memory:** Sort the start and end events on disk and sweep over them once, with ends before starts at equal times. Keep one number, the best profit so far. At a start, store that number plus the job's profit. At the matching end, raise the best profit to the stored value if it is larger. Memory then depends on how many jobs are open at the same moment, and not on $n$. The work can also be split at any time that no job crosses, because the parts are independent and their answers add up.
6. **Greedy choices:** In one sentence, the earliest end first ignores profit, so it can accept a cheap early job that blocks a later job worth more. It earns 150 on the reported example, where 250 is possible, and 55 on the second example, where 65 is possible. Taking the largest profit first fails on `(0, 10, 90)`, `(0, 5, 50)`, `(5, 10, 50)`, because it earns 90 and the best is 100. When all profits are equal and positive, the earliest end first is right. The job with the earliest end can replace the first job of any best schedule without causing an overlap.
7. **Testing:** I compare against the brute force on small random inputs with a short time range, so that touching and equal times are common. I add fixed cases for touching jobs, equal jobs, low profits and an empty list, and one large input for speed. For the schedule I check that it is valid and that it adds up to the total, because several answers can be right.

**Pitfalls:**
- `bisect_left` in place of `bisect_right` drops jobs that end exactly at the start, so touching jobs are lost.
- Sorting by start time and then reading a prefix of ends is wrong, because the ends are no longer sorted.
- `best[i + 1] = best[fits] + profit` without the skip case lets a poor job lower the answer.
- `fits` is a count, so it indexes `best` directly. Treating it as the position of a job causes an off-by-one error.
- A recursive version with a cache can pass Python's default recursion limit of 1000. The loop has no such problem.
- An array over all time units fails when times reach $10^9$.

**How to say it in the interview:**
1. "I will first confirm that touching jobs are allowed, and that you want only the total."
2. "Trying all subsets is exponential. For each job I really have two choices, skip it or take it."
3. "If I sort by end time, the jobs that end by the start of the current one form a prefix. I can find its length with binary search."
4. "So `best[i + 1]` is the larger of `best[i]` and `best[fits] + profit`. That is $O(n \log n)$ time and $O(n)$ space."
5. "I will trace the reported example, which gives 50, 50, 150 and 250. Then I will test touching jobs, identical jobs and an empty list."
6. "In general I cannot beat $O(n \log n)$ with comparisons. If all times are small integers up to $T$, I can drop the sort and scan the timeline in $O(n + T)$."
7. "For other extensions, I can walk back to list the jobs, or move to a flow model for several workers."
