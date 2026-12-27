# a074: solution

The source gave only a short summary and no examples, so there is no source example to check. The interface and the examples are mine.

**Clarifying questions:**

1. What does "evenly" mean? I assume that slot loads differ by at most one. I also ask whether the day totals should be even.
2. Can several cars share a slot? I assume that they can, because $n$ can be larger than the number of slots.
3. Which dates are in play? I assume the six calendar months from a start date, with the end date excluded.
4. How do I receive the holidays? I assume a list of dates. The source says "daily", so weekends are open.
5. Does the last slot start at 3pm? I assume yes, because it must end by 4pm. That gives 6 slots a day.
6. Who gets an earlier slot? I assume that cars are served in waiting order.

**Brute force:** Build the slot list. Then place the cars one at a time, and scan all slots for the least loaded one each time. With $n$ cars and $S$ slots, this takes $O(nS)$ time. It is correct, and the tests use it as the reference.

**Optimal approach:** Split the work into two helpers, one for slots and one for scheduling.

1. **Slots:** Walk over the days from start to end. Skip a day that is in the holiday set, and otherwise add one slot for each hour from `open_hour` to `close_hour - 1`.
2. **Loads:** Compute `base, extra = divmod(n, S)`. The first `extra` slots get `base + 1` cars, and the others get `base`.
3. **Schedule:** Cut the waiting list into consecutive pieces of those sizes, one for each slot.

The key insight is that no search is needed. All cars are alike and all slots are alike, so the final loads depend only on $n$ and $S$. One division gives them all at once.

Here is a hand check on example 1. There are 2 open days with 6 slots each, so $S = 12$. Then $14 = 1 \cdot 12 + 2$, so two slots get 2 cars and ten get 1. The total is $4 + 10 = 14$.

**Why it is optimal:** The loads are integers with sum $n$, and their average is $n/S$. In any schedule the largest load is at least $\lceil n/S \rceil$, and the smallest is at most $\lfloor n/S \rfloor$. The division reaches both bounds at the same time, so no schedule has a smaller maximum, a larger minimum or a smaller gap.

The result also has the smallest sum of squared loads. If two loads satisfy $a \ge b + 2$, moving one car from $a$ to $b$ changes the sum of squares by $2(b - a + 1) < 0$. So a schedule with the smallest sum has a gap of at most one, and the gap and the total fix how many slots have each load.

For time, the output lists $n$ cars and $S$ slots, so writing it takes at least $n + S$ steps. Scheduling meets that bound up to a constant factor.

**Complexity:** Let $D$ be the days in the window, $H$ the number of holidays, $S$ the slots and $n$ the cars. Hash costs are expected.

| Function | Time | Space |
|---|---|---|
| `open_slots` | $O(D + H + S)$ | $O(H + S)$ |
| `even_loads`, `spread_loads` | $O(S)$ | $O(S)$ |
| `schedule` | $O(n + S)$ | $O(n + S)$ |
| `top_up_loads` | $O(S \log S)$ | $O(S)$ |
| `move_closed_slots` | $O(n + S \log S)$, with $S$ counting old and new slots | $O(n + S)$ |

**Variants:**

1. **Even across days as well:** With 6 cars and two days of 6 slots, the base rule puts all 6 cars on the first day. `spread_loads` fixes the running total: the first $i$ slots hold exactly $\lceil i n / S \rceil$ cars. A run of $k$ neighboring slots then holds $\lceil (i+k)n/S \rceil - \lceil in/S \rceil$ cars. That number is $\lfloor kn/S \rfloor$ or $\lceil kn/S \rceil$ for every $i$. With $k = 1$, the slots are even. With $k = 6$, the days are even. When $n \le S$, every slot holds at most one car, so this also answers the reading in which a slot takes one car only. The cost is that some cars wait longer than they would under the base rule.
2. **Some slots already have bookings:** Think of pouring water into columns of different heights. Sort the slots by load and raise the lowest group together until it meets the next slot, which then joins the group. When the cars run out, one `divmod` over the group sets the final loads. The one-at-a-time rule gives the same loads, and a heap runs it in $O(S + n \log S)$. The sorted version does not depend on $n$, so it is better when many cars arrive in one batch. The heap is better when cars arrive one by one.

**Follow-ups:**

1. **Hours become 11am to 3pm:** Only the two hour arguments change. The day now has 4 slots, which start at 11, 12, 1 and 2 o'clock. The scheduler does not change, because it sees only a list of slots. In example 3, the slot count falls from 1074 to 716, so 384 slots get 2 cars and 332 get 1.
2. **Hours change after booking:** Building a new plan from zero would move many people who have a valid slot. `move_closed_slots` keeps every car whose slot survives and adds the others with the top-up rule. A car in a closed slot must move in any valid plan, so this moves the fewest cars. The result still has a gap of at most one when the old plan was even and the new hours only remove slots. The surviving loads start within one of each other, and each added car goes to a lowest slot, which keeps the gap at most one. If new slots are added, they start empty, and the gap can stay larger unless we agree to move more cars.
3. **New hours from a certain date:** Call `open_slots` twice, once for each part of the window, and join the two lists. The change date is the excluded end of the first part and the included start of the second, so no day is lost or repeated. For many changes, I would pass a function from a date to its opening hours.
4. **Each car has its own deadline:** Suppose every car can come from the first day. Sort the cars by deadline and fill the slots in time order with at most $L$ cars each. This works exactly when, for every deadline $t$, the number of cars due by $t$ is at most $L$ times the number of slots up to $t$. The smallest maximum load is therefore the largest value of $\lceil \text{cars due by } t / \text{slots up to } t \rceil$ over all deadlines. If a deadline has cars but no slot before it, no plan exists. If cars also have earliest dates, I would binary search on $L$. Each check walks over the slots in time order and serves the available car with the earliest deadline from a heap.
5. **Slot capacity:** With $c$ counters, all cars fit exactly when $n \le cS$, because the even plan has a maximum of $\lceil n/S \rceil$. If they do not fit, I would report the $n - cS$ cars at the end of the waiting list and let the office add hours or counters. Dropping them silently would be wrong.
6. **Concurrent online booking:** The booking must be one atomic step in the database. Keep one row per slot with its count and capacity, and run a conditional update that adds one only while the count is below the capacity. If no row changes, the slot is full and the user picks another. A unique constraint on car and registration period stops double booking when a client retries. To keep loads even, the page can offer the least loaded slots first.

**Pitfalls:**

- A 10am to 4pm day has 6 slots. Including a slot that starts at 4pm is the most likely error.
- `divmod` by zero crashes when every day is a holiday. Decide what to do with cars and no slots.
- In Python, `datetime` is a subclass of `date`, but the two never compare equal. A holiday given as a `datetime` would be ignored without an error, so the code rejects it.
- Six months is not 180 days. Adding six to the month number also fails for 31 August, because February has no day 31.
- Floating-point rounding can break the running totals in `spread_loads`. The code uses the integer ceiling `-(-a // b)`.
- Sending car $i$ to slot $i \bmod S$ also gives even loads. However, the car at position $S$ of the queue waits until the last slot, while the next car goes first.
- Hard-coded values 10 and 16 inside the loop make the reported follow-up slower to answer.

**How to say it in the interview:**

1. "Before I write code, I want to agree on what evenly means. I will take it as slot loads that differ by at most one."
2. "I will write two helpers. One lists the open slots, and the other assigns cars to any list of slots."
3. "The hours are parameters, because office rules change."
4. "I do not need to search. If I divide $n$ by the number of slots, the remainder tells me how many slots get one extra car."
5. "This is the best we can do, because the largest load is at least the average rounded up." I then trace 14 cars over 12 slots by hand.
6. "If the hours change to 11 to 3, I change two arguments. If cars are already booked, I move only those in closed slots."
