# f021: Maximum profit in job scheduling, solution

The source gave only a title, a one-line summary and the guide keywords (dynamic programming, sort by end time). It has no examples to check, so the examples and tests are mine.

**Clarifying questions:**

- May a job start exactly when another one ends? I assume yes.
- Is there one machine, and does a job run without a break once it starts? I assume yes to both.
- Are the jobs sorted? I assume they are not.
- Do you want only the total, or also the list of jobs? I return the total first and add the list as a variant.
- Can the input be empty, and can a job have zero length or a negative profit? I return 0 for empty input and reject the other two.

**Brute force:** Try all $2^n$ subsets, check each one for overlaps and keep the best total. Checking all pairs takes $O(n^2)$, so the total is $O(2^n n^2)$ time. This is useful only as a test oracle for small $n$.

**Optimal approach:** Sort the jobs by end time. Let $best[i]$ be the largest total that uses only the first $i$ sorted jobs, with $best[0] = 0$. The last job in that group gives two choices.

- Decline it, and the total is $best[i-1]$.
- Accept it. Every other accepted job in the group ends no later than this one does, so it must end by this job's start. Let $c_i$ be the number of jobs that end at or before that start. The total is $best[c_i] + profit_i$.

So $best[i] = \max(best[i-1],\ best[c_i] + profit_i)$, and the answer is $best[n]$.

The key insight is the sort order. When jobs are sorted by end time, the jobs that fit before job $i$ are exactly the first $c_i$ jobs. One number describes the whole subproblem, and a binary search on the end times finds it.

The first example runs as follows.

| Sorted job | Profit | $c_i$ | Decline | Accept | $best$ |
|---|---|---|---|---|---|
| 1 to 4 | 30 | 0 | 0 | 30 | 30 |
| 2 to 5 | 60 | 0 | 30 | 60 | 60 |
| 4 to 6 | 40 | 1 | 60 | 70 | 70 |
| 6 to 8 | 20 | 3 | 70 | 90 | 90 |

**Why it is optimal:** The recurrence is correct by induction, because an optimal set either contains the last job or does not, and each case reduces to a smaller prefix that is already solved.

The time also matches a lower bound for algorithms that learn about times only by comparing them. Take $n$ separate jobs that each pay 1, with a gap between neighbors, so the answer is $n$. Suppose the algorithm never compares the end of job $a$ with the start of $b$, the next job in time. We can then move those two points slightly past each other. No comparison that it made changes, but the answer drops to $n-1$, so the algorithm is wrong on one of the two inputs. It must therefore compare every neighboring pair, and those results fix the full order of the jobs. There are $n!$ possible orders and each comparison has at most three outcomes, so some input needs at least $\log_3(n!) = \Omega(n \log n)$ comparisons. Integer times can avoid this bound with a non-comparison sort, as follow-up 3 shows.

**Complexity:** Sorting and the $n$ binary searches take $O(n \log n)$ time. The arrays take $O(n)$ space.

**Variants:**

1. **Return the jobs:** Keep the whole $best$ array and walk back from $i = n$. If $best[i] = best[i-1]$, job $i$ is not needed, so go to $i-1$. Otherwise record job $i$ and jump to $c_i$. The walk adds $O(n)$ time.
2. **Rest time between jobs:** Search for end times that are at most `start - rest`. Nothing else changes. With integer times, `rest = 1` gives the rule that touching jobs overlap.
3. **At most K jobs:** Add the number of allowed jobs as a second dimension. The recurrence is $best_k[i] = \max(best_k[i-1],\ best_{k-1}[c_i] + profit_i)$. Compute each $c_i$ once. Only the previous row is needed, so the cost is $O(n \log n + nK)$ time and $O(n)$ space. The code caps $K$ at $n$ and stops early when a row equals the one before it.
4. **Jobs that arrive one at a time:** The recurrence looks only at earlier jobs, so each `add` appends one end time and one total. It costs $O(\log n)$ for the search, plus an amortized $O(1)$ append. If jobs could arrive in any order, a new early job could change every later total, so this structure would not be enough.

**Follow-ups:**

1. **Why greedy fails:** Greedy by pay takes the job that pays 100 in the second example and misses the three jobs that pay 120. Greedy by pay per time unit fails on jobs 1 to 2 paying 3 and 1 to 10 paying 18. It takes the first one, at a rate of 3, and the second one no longer fits.
2. **Equal pay:** The goal becomes the largest number of jobs. Sort by end time and accept each job that starts at or after the last accepted end. An exchange argument proves it, because replacing the first job of any optimal set with the earliest-ending job keeps the set valid. The sort still costs $O(n \log n)$, but the scan needs only $O(1)$ extra state.
3. **Small integer times:** Let the times range up to $T$. Group the jobs by end time and let $best[t]$ be the best total by time $t$. Then $best[t]$ is the maximum of $best[t-1]$ and $best[start] + profit$ over the jobs that end at $t$. This takes $O(n + T)$ time and space, with no comparison sort and no binary search.
4. **Too large for memory:** Write a start event and an end event for each job, and sort the events on disk by time with ends before starts. Then scan once with a running best total. At a start event, store the current best for that job. At an end event, set the best to the larger of itself and the stored value plus the profit. Memory holds only the jobs that are open at the current time, so it depends on the largest overlap. End events come first so that touching jobs can both be accepted.
5. **$m$ identical machines:** One number no longer describes the state. Model it as a minimum-cost flow. Put the distinct times on a line and join neighbors with edges of capacity $m$ and cost 0. Add one edge of capacity 1 and cost $-profit$ from each job's start to its end, and send $m$ units from the first time to the last. The network has $O(n)$ nodes and edges, so $m$ shortest-path rounds with potentials take $O(m\, n \log n)$ time. For $m = 1$ this is the longest path through the same line, which is the base problem.
6. **Negative profit:** The recurrence would still be right, because declining is always an option and a negative job never raises the total. I reject such input because it more likely signals bad data.

**Pitfalls:**

- `bisect_left` on the end times forbids touching jobs. `bisect_right` allows them, and this one word changes the first example from 90 to 80.
- The array $best$ has $n + 1$ entries, so $c_i$ is a count and not an index. Mixing the two shifts the answer by one job.
- Sorting the three arrays separately breaks the link between a job's start, end and profit.
- An array indexed by time needs up to $10^9$ entries under the standard limits.
- A recursive version with memoization can go $n$ levels deep, and Python's default recursion limit is 1000. The loop avoids that.
- A linear scan for the previous compatible job makes the whole algorithm $O(n^2)$, which is too slow for 50,000 jobs in Python.

**How to say it in the interview:**

1. "I will restate the problem. I have one machine, jobs may touch but not overlap, and I want the largest total pay. Is that right?"
2. "Trying all subsets is exponential. Greedy by pay fails, because three small jobs can beat one large job."
3. "I sort by end time. Then the jobs that fit before a given job form a prefix of the sorted list."
4. "For each prefix I keep the best total. I either decline the last job, or accept it and add the best total of its compatible prefix, which I find by binary search."
5. "That takes $O(n \log n)$ time and $O(n)$ space. I will code it and trace a small example with touching jobs."
6. "If you limit the number of jobs to $K$, I add one dimension. If you want the jobs themselves, I walk back through the table."
