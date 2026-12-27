# s033: Solution

**Clarifying questions:**

- Must the packages leave in list order? The source says yes. This matters, because the any-order version is a much harder problem.
- Can a package be split across two trips? I assume that it cannot.
- Is a load equal to the capacity allowed? I assume that it is.
- Must every day be used? I assume that the ship may finish early.
- How large can the total weight be? The interviewer said that it fits in an `int`, so overflow can be ignored. Ask this before choosing a type.
- What happens for an empty list or for `D` below 1? The source does not say. I return 0 for an empty list and raise `ValueError` for `D` below 1.

**Brute force:** Let $n$ be the number of packages, $M$ the heaviest weight and $S$ the total weight. Start at capacity $M$ and add 1 until the packages fit into $D$ days. Each check walks the list once, so the time is $O(n (S - M + 1))$. This is too slow when the weights are large. Trying every set of cut points is also too slow for a long list, because a list of $n$ packages has $2^{n-1}$ splits.

**Optimal approach:** Guessing the answer and checking the guess is much easier than building the answer directly.

1. **Check one capacity:** Walk the list and load each package on the current trip while it fits. When it does not fit, start a new trip. The capacity works when the number of trips is at most $D$.
2. **Use the one-way property:** Any plan that works at capacity $C$ also works at $C + 1$. So the capacities form a block that fails, followed by a block that works.
3. **Binary search for the border:** Search from $M$ to $S$. When the middle value works, keep it with `high = middle`. When it fails, drop it with `low = middle + 1`. The loop ends when `low == high`, and that value is the answer.

For `[5, 1, 4, 2, 7, 3]` and 3 days, the search starts with the range 7 to 22.

| low | high | middle | trips needed | result |
|---|---|---|---|---|
| 7 | 22 | 14 | 2 | It works, so `high = 14`. |
| 7 | 14 | 10 | 3 | It works, so `high = 10`. |
| 7 | 10 | 8 | 4 | It fails, so `low = 9`. |
| 9 | 10 | 9 | 4 | It fails, so `low = 10`. |

The answer is 10.

**Why it is optimal:** Two facts make the method correct.

- **The check counts the fewest days:** Compare the greedy loading with any other valid plan. I claim that after each day, greedy has shipped at least as many packages as the other plan. This holds before day 1. Suppose that it holds after day $t$, and that the other plan ships up to package $j$ on day $t + 1$. Greedy starts that day at the same package or a later one. The packages it still needs to reach $j$ are part of the other plan's load, so they fit. Greedy therefore reaches at least package $j$, and it finishes no later.
- **The search finds the border:** Every value below `low` fails and `high` works. Both statements hold at the start and after every update, so the final value is the smallest one that works.

Any correct algorithm must read all $n$ weights in the worst case. When $D = 1$ the answer is the sum, so changing one unread weight would change the answer. That gives a lower bound of $\Omega(n)$. The method here has an extra log factor, so I do not claim that it meets this bound. The log factor is at most about 31 for a 32-bit total, and the code is short enough for an interview.

**Complexity:** Each check takes $O(n)$ time. The search makes $O(\log(S - M + 1))$ checks, so the total time is $O(n + n \log(S - M + 1))$. This is usually written as $O(n \log S)$. The extra space is $O(1)$.

**Variants:**

1. **Loading plan:** Find the capacity first, and then run the same loading loop once more and store the trips. The greedy argument above holds after every day, so each package leaves on the earliest day that this capacity allows. The plan needs $O(n)$ space.
2. **Package limit per trip:** The check starts a new trip when the load would be too heavy or when the trip already has `max_packages` packages. The greedy argument still works, because any part of a valid load is also valid. A solution exists exactly when $n \le D \cdot k$, where $k$ is the limit. At capacity $S$ only the limit matters, and the loop then needs $\lceil n / k \rceil$ trips. So the code tests this condition first, and then the same search is safe.
3. **Any order:** The one-way property still holds, but the simple loading loop no longer gives the fewest trips. Deciding whether the packages fit into $D$ trips is the bin packing decision problem, which is NP-complete. For at most 12 packages, the code uses a table over subsets. For each subset it stores the fewest trips and, among those, the lightest last trip. Each check takes $O(n 2^n)$ time, and the table takes $O(2^n)$ space.
4. **Fixed ship:** This is the check from step 1 on its own. One pass with greedy loading gives the fewest days in $O(n)$ time and $O(1)$ extra space.

**Follow-ups:**

1. **Why must the answer lie from $M$ to $S$?** This is also why it is the right search range. The heaviest package must fit on some trip, so no capacity below $M$ can work. Capacity $S$ carries everything on day 1, so it works for every $D \ge 1$. The answer is therefore inside the range. Both ends are reached: $D = 1$ gives $S$, and $D \ge n$ gives $M$. A lower end of 0 or of the average load admits capacities that cannot carry the heaviest package. The simple loading loop does not notice this. For `[1, 1, 10]` and 3 days the average is 4, and at capacity 4 the loop counts two trips and puts the package of weight 10 on the second one. A search that starts at 4 would then return 4, but the correct answer is 10.
2. **What is the complexity?** The time is $O(n \log S)$ and the extra space is $O(1)$, as shown above. Checking every capacity one by one would cost $O(n S)$ in the worst case.
3. **Why does a larger capacity never need more days?** Every trip that fits in capacity $C$ also fits in $C + 1$. So the old plan is still valid, and the fewest days cannot go up.
4. **Which statement stays true, and why does the loop end correctly?** Every capacity below `low` fails, and `high` works. The middle is rounded down, so `middle < high` whenever `low < high`. Both updates then make the range strictly smaller, and the loop must stop. At the end `low == high`, so this value works and everything below it fails.
5. **Can you give tighter bounds?** Yes. Let $A = \lceil S / D \rceil$. The $D$ trips together must carry $S$, so the capacity is at least $A$. The lower end can therefore be $\max(M, A)$. The average alone is also a true lower bound, but a search from there needs a check that rejects packages heavier than the capacity. The upper end can be $\min(S, M + A - 1)$. The total is still needed there, because $M + A - 1$ exceeds $S$ when $D = 1$ and $M > 1$. To see why $M + A - 1$ is enough, load greedily at that capacity. A trip closes only when the next package does not fit, so its load is above $(M + A - 1) - M$, which means at least $A$. If the ship needed more than $D$ trips, the first $D$ trips would carry at least $D \cdot A \ge S$. Nothing would then be left for another trip, and that is a contradiction. The new range has at most $\min(M, A)$ values. A test checks both bounds on random inputs.
6. **What if many values of $D$ arrive?** Build prefix sums once in $O(n)$ time. A binary search on the prefix sums then finds the end of each trip in $O(\log n)$ time. A check can stop after $D$ trips, so it costs $O(D \log n)$. This helps when $D$ is much smaller than $n$. I would also cache answers by $D$, because every $D \ge n$ gives the same answer $M$.
7. **What if the ship makes $t$ trips per day?** The plan now has $D \cdot t$ trips, so call the same function with `days * t`. The same idea covers several equal ships when only the order of departure must be kept.
8. **What if the total does not fit in 32 bits?** Use a 64-bit type for the total, for `low` and `high`, and for the running load. Write the middle as `low + (high - low) / 2`, because `low + high` can overflow even when each end fits. Python integers do not overflow.
9. **How is this related to splitting an array into $k$ parts?** It is the same problem with $k = D$. That version asks for exactly $k$ nonempty parts. When $k \le n$, a plan with fewer parts can be cut further, and cutting never raises the largest sum. So "exactly $k$" and "at most $k$" give the same answer.

**Pitfalls:**

- A lower end of 0 or of the average is the mistake that the interviewer corrects. Start at the heaviest weight.
- The update `low = middle` can loop forever, because the middle is rounded down. Use `low = middle + 1`.
- The update `high = middle - 1` can throw away the answer in this form of the loop.
- The count must include the last trip. Starting the count at 1 for a nonempty list does this.
- The comparison is `load + weight > capacity`. Using `>=` would forbid an exact fit.
- Sorting the weights breaks the rule that packages leave in order.

**How to say it in the interview:**

1. "The packages stay in order and the ship makes one trip a day. May I assume that a package cannot be split, and that the total fits in an int?"
2. "If I fix a capacity, I can count the fewest days by filling each trip until the next package does not fit."
3. "A larger capacity never needs more days, because the old plan still fits. So I can binary search for the first capacity that works."
4. "The range starts at the heaviest package, because it must fit on some trip. It ends at the total, because that ships everything on day one."
5. "My invariant is that everything below `low` fails and `high` works." Then write the check and the loop.
6. "I will test one day, which gives the total, and n days, which gives the heaviest package. The time is $O(n \log S)$ and the space is constant."
