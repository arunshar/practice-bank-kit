# p131: Most apples eaten at one per day before they rot

**Clarifying questions:**

- Is an apple from day $i$ still good on day $i + \text{days}[i]$? No. Example 1 gives 7 only when that day is too late. If that day still counted, the answer would be 8.
- May I eat an apple on the day it grows? Yes, otherwise Example 2 could not reach 5.
- Can I eat after the last growing day? Yes.
- Do I return the number of apples or the plan? The question asks for the number.
- How large can `days[i]` be? The limit is $2 \cdot 10^4$, so at most $4 \cdot 10^4$ days matter.

**Brute force:** Try every available batch on every day and keep the best total. The number of choices grows exponentially with the number of days. A simple polynomial method already uses the right rule. On each day it scans all batches for the good one that rots first. With $D$ as the largest lifetime, this takes $O(n(n + D))$ time, which is up to about $8 \cdot 10^8$ steps at the limits.

**Optimal approach:** On each day, eat an apple from the good batch that rots first. The key insight is that two good apples differ only in how long they last, so the one that lasts longer can wait.

Keep the batches in a min-heap with the rot day as the key. One entry holds the rot day and the number of apples left.

1. On day $i$, push `[i + days[i], apples[i]]` if the count is not 0.
2. Pop every batch at the top whose rot day is $i$ or earlier.
3. If a batch remains, eat one apple from the top entry. Pop the entry when it is empty.
4. After day $n - 1$ nothing grows. Pop the batches in order of rot day. From each one, eat `min(left, rot - today)` apples and move `today` forward by that number.

This is the plan for Example 1, where each batch is named by its growing day:

| Day | Good batches as (batch, rot day, apples left) | Eaten from |
|---|---|---|
| 0 | (0, 3, 1) | 0 |
| 1 | (1, 3, 2) | 1 |
| 2 | (1, 3, 1), (2, 3, 3) | 1 |
| 3 | (3, 7, 5) | 3 |
| 4 | (3, 7, 4), (4, 6, 2) | 4 |
| 5 | (3, 7, 4), (4, 6, 1) | 4 |
| 6 | (3, 7, 4) | 3 |

On day 7 the last batch is rotten, so the total is 7.

**Why it is optimal:** Take a best plan that matches the greedy plan for as many days as possible. Suppose that the two first differ on day $t$, where the greedy plan eats apple $g$. Apple $g$ rots no later than any other good apple of that day.

- **The best plan eats nothing on day $t$:** If it eats $g$ later, move $g$ to day $t$. If it never eats $g$, add $g$ on day $t$, which would give a larger total and contradict that the plan is best.
- **The best plan eats another apple $x$ on day $t$ and never eats $g$:** Put $g$ in the place of $x$. The total stays the same.
- **The best plan eats $x$ on day $t$ and $g$ on a later day $t'$:** Swap them. Day $t'$ is before the rot day of $g$, so it is also before the rot day of $x$. Both apples are still good when eaten.

In each case there is a best plan that matches the greedy plan for one more day, which contradicts the choice. The greedy plan eats nothing only when no good apple exists, and then no other plan can eat either. So the greedy plan is a best plan.

Any correct algorithm also needs $\Omega(n)$ time. Take the input where every count and every lifetime is 0, so the answer is 0. If a deterministic algorithm reads neither number of some day, change both of them to 1. The correct answer becomes 1, but the algorithm still returns 0. I do not claim that the extra $\log n$ factor of the heap is necessary.

**Complexity:** Each batch enters the heap once and leaves it once, so the time is $O(n \log n)$. The last phase handles whole batches, so the time does not depend on `days[i]`. The heap holds at most $n$ entries, so the extra space is $O(n)$.

**Variants:** The source shows none. These three are mine.

- **A, the plan:** Store the growing day in each heap entry as the second key and record one pair per eaten apple. The second key also settles ties in favor of the older batch, so the plan does not change from run to run. With $P$ pairs in the plan, the time is $O(n \log n + P)$, and $P$ is at most $n + D$.
- **B, a larger appetite:** On each day, keep taking from the top batch until the day's `limit` is used or no good batch is left. Each step of that loop removes a batch or ends the day, so there are at most $2n$ steps and the time stays $O(n \log n)$. After the last growing day, a batch with rot day $r$ has $(r - n) \cdot \text{limit}$ places before it rots. Subtract the places that are already used, and eat the smaller of that number and the batch size.
- **C, far apart days:** Sort the batches by growing day and jump between events. An event is the moment when the current batch ends, when it rots, or when a new batch grows. Between two events, eat from the same batch in one step. When nothing is good, jump to the next growing day. For $m$ batches there are at most $2m$ steps, so the time is $O(m \log m)$ and the space is $O(m)$.

**Follow-ups:** The source shows none, so I wrote these questions and answers.

1. **Proof of the choice:** I use the exchange argument above. The short version is that the apple I eat rots first, so any plan that saves it for later can swap it with the apple that it eats today.
2. **The future is unknown:** The method still works without a change. The decision on day $i$ uses only batches that have already grown. The proof shows that the total is as good as that of a planner who knows every future day.
3. **Very long lifetimes:** `max_apples` already handles this, because its last phase works on whole batches. A simulation that walks day by day would need up to $10^9$ steps. The plan from variant A could also be that long, so I would return ranges of days and not single pairs.
4. **Different taste scores:** Eating by rot day alone is now wrong. With one apple of score 1 and one of score 5 that both rot tonight, the rot day does not tell me which one to eat. I process the batches from the highest score to the lowest. I keep as many apples of each batch as possible while everything kept can still be eaten in time. The base method answers that check, because it eats all the kept apples exactly when a full plan exists. This is correct because the sets of apples that fit into different days form a matroid. A binary search finds the number to keep for each batch, so the cost is $O(n^2 \log n \log A)$ for the largest batch size $A$. I would ask about the limits before I look for something faster.
5. **Data systems:** An apple is a unit task that arrives at some time and has a deadline, and one worker handles one task per time slot. Picking the task with the earliest deadline finishes the largest number of tasks on time. If tasks have different lengths and cannot be paused, this rule can fail, and the problem with arrival times is NP-hard.

**Pitfalls:**

- Reading the rot day as the last good day gives 8 on Example 1.
- Eating from the oldest batch first gives 2 on Example 3, because the newer batch rots sooner.
- Stopping at day $n - 1$ gives 1 on Example 5.
- Adding all the remaining apples at the end ignores the rot days. Example 4 would give 5.
- Using the number of apples as the heap key breaks the proof. The key must be the rot day.
- Pushing one heap entry per apple can create $4 \cdot 10^8$ entries at the limits.

**How to say it in the interview:**

1. "I will settle the rot rule with your first example. It gives 7 only if an apple from day i is already rotten on day i plus its lifetime."
2. "On each day I should eat the apple that rots first, because any other good apple can wait at least as long."
3. "I need the earliest rot day quickly while new batches arrive, so I keep the batches in a min-heap keyed by rot day."
4. "Each day I push the new batch, drop the rotten ones and eat one apple from the top."
5. "After the last growing day I do not walk day by day. I take a whole batch at once, limited by its size and by the days left before it rots."
6. "That is $O(n \log n)$ time and $O(n)$ space. I will test a newer batch that rots sooner, days with no apples, and a batch that outlasts the growing days."
