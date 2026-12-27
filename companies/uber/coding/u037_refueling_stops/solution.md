# u037 solution: Minimum number of refueling stops

The source gave no examples, so the examples in `question.md` are mine and the tests check each one.

**Clarifying questions:**

- How does your version differ from the standard problem? The report says "variant" without details, so ask this first.
- Is the tank unlimited, and does a stop take all of the fuel?
- Does arriving with exactly 0 units count? I assume that it does.
- Are the stations sorted by position, and can two share a position?
- May I reorder the input list? This decides whether constant extra space is possible with my method.

**Brute force:** Try every subset of stations, from the smallest size up, and simulate the drive. This takes $O(2^n \cdot n)$ time. A better first step is dynamic programming. Let `best[k]` be the farthest reach with exactly $k$ stops, and update it for each station with $k$ going down. That takes $O(n^2)$ time and $O(n)$ space, which is too slow for $n = 10^5$.

**Optimal approach:** The key insight is that the decision to stop can be made late. When the car passes a station, imagine that it keeps the station's fuel as an unused voucher. When the fuel runs out before the next station, the car cashes the largest voucher, as if it had stopped there earlier.

1. Keep `reach`, the farthest position that the fuel taken so far allows. It starts at `start_fuel`.
2. Push the fuel of every station at a position up to `reach` onto a max-heap.
3. If `reach` is below `target`, pop the largest fuel, add it to `reach` and count one stop. If the heap is empty, return -1.
4. Repeat steps 2 and 3 until `reach` is at least `target`.

Example 1 has `target = 50` and `start_fuel = 15`. Stations 10 and 15 are in reach, so the heap holds 20 and 5. Popping 20 moves the reach to 35, and station 30 adds 25 to the heap. Popping 25 moves the reach to 60, so the answer is 2.

**Why it is optimal:** Let $r_j$ be the reach after the greedy has popped $j$ stations. I claim that no plan with $j$ stops reaches farther than $r_j$. The proof is by induction on $j$, and $r_0$ is the starting fuel.

- Take any workable plan with $j$ stops in road order, $p_1, \dots, p_j$. The car reaches $p_t$ using only the first $t - 1$ stops, so $p_t$ is at most $r_{t-1}$ by induction. So $p_1, \dots, p_t$ are all available to the greedy at its pop number $t$.
- Fix any fuel amount $x$, and suppose that $m$ stops of the plan hold at least $x$. The first $i$ of them are available by pop $j - m + i$, because $m - i$ more of them come later in the plan.
- If the greedy holds only $i - 1$ stations of size at least $x$ before that pop, then one of those $i$ stations is unused, and the greedy pops at least $x$. So after pop $j$ the greedy holds at least $m$ stations of size at least $x$.
- This is true for every $x$, so the greedy's total fuel is at least the plan's total fuel. That proves the claim.

The greedy pops again only when $r_j < target$, so no plan with $j$ or fewer stops reaches the target. If the heap is empty, the greedy has used every station up to its reach. Any plan would need fuel from a station beyond that point, and it cannot get there. So -1 is correct.

For time, every algorithm must read all the stations in the worst case. Take `start_fuel = n`, stations at 1 to $n$ with 2 units each, and `target = 3n`. Every station is needed, and lowering any single one to 1 changes the answer to -1. So $\Omega(n)$ is a lower bound. The heap adds a $\log n$ factor. I do not have a proof that this factor is necessary, so do not claim one in the interview.

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| Subsets | $O(2^n \cdot n)$ | $O(n)$ |
| Dynamic programming | $O(n^2)$ | $O(n)$ |
| Max-heap | $O(n \log n)$ | $O(n)$ |
| Max-heap inside the input list | $O(n \log n)$ | $O(1)$ |

Each station is pushed once and popped at most once. Validation is one $O(n)$ pass.

**Variants:**

- **Constant extra memory:** The heap never holds more stations than the car has passed, so it fits in the front of the input list. The list has three parts, which are the heap, the used stations and the unread stations. A push swaps the next unread station into the slot after the heap. A pop swaps the root to the end of the heap and shrinks the heap by one. All moves are swaps, so the list keeps every station but loses its order. Python's `heapq` works only on a whole list, so the code writes its own sift steps.
- **Return the plan:** Store `(-fuel, position)` in the heap, record each popped position and sort the record at the end. The plan works in road order, because each popped station was already within the reach given by the earlier pops.
- **Limited tank:** The late decision is no longer valid, because how much fuel fits depends on when the car stops. The code uses dynamic programming. `best[k]` is the most fuel left at the current station after exactly $k$ stops. More fuel at the same place with the same number of stops is never worse, so one number per $k$ is enough. This takes $O(n^2)$ time and $O(n)$ space, so it suits a few thousand stations and not $10^5$.

**Follow-ups:**

1. **Optimal time and space:** Present the heap with $O(n \log n)$ time and $O(n)$ space first. Then offer the version inside the input list, which cuts the extra space to $O(1)$. State the cost, which is that the caller's list is reordered.
2. **Proof:** Give the short form. After $j$ pops, the greedy reaches at least as far as any plan with $j$ stops. The full argument is above.
3. **Stream or unsorted input:** A stream in road order works directly, because the algorithm reads stations once and stores only the unused ones. Unsorted input must be sorted first, which costs $O(n \log n)$ and does not change the total. A stream in random order must be collected before the answer is final, because a late station near the start can change the result.
4. **At most $k$ stops:** Run the same loop, but end it after $k$ pops or when the heap is empty. The claim above says that the reach after $k$ pops is the farthest for $k$ stops.
5. **Fuel prices:** This is a different problem. With a limited tank and partial fills, use this greedy rule. Treat the target as a last station with a price of 0. At each station, look for the first station within one full tank that is no more expensive. If there is one, buy just enough to get there. Otherwise fill the tank. Without the free last station, the rule would buy fuel that the car never burns. If a stop must take all of the fuel, the choice becomes a knapsack-style problem, and this greedy no longer applies.

**Pitfalls:**

- The comparison for a station in reach is `position <= reach`. Using `<` breaks the case where the car arrives with 0 units.
- One pop may not be enough to reach the next station, so popping must be in a loop.
- The final leg to the target needs the same check as every other leg. Forgetting it is a common bug.
- Python's heap is a min-heap, so store negated fuel and negate it again after the pop.
- `stations + [[target, 0]]` copies the list, which costs $O(n)$ extra space. The loop in `solution.py` avoids the copy.
- In a language with 32-bit integers, the reach can overflow. Before each pop it is below $10^9$, and one pop adds at most $10^9$, so it stays below $2 \cdot 10^9$. That fits in a signed 32-bit integer for these limits, but a 64-bit type is safer.

**How to say it in the interview:**

1. "Let me confirm the rules. The tank is unlimited, a stop takes all the fuel, and arriving with zero counts. Does your version change any of these?"
2. "A dynamic program over the number of stops takes $O(n^2)$ time, which is too slow for $10^5$ stations."
3. "I can decide late. I drive as far as I can, and when I run short I use the largest station that I already passed."
4. "A max-heap gives me that station. Each station enters once and leaves at most once, so the time is $O(n \log n)$."
5. "It is correct because after $j$ stops this method reaches at least as far as any other plan with $j$ stops."
6. "I will test an exact arrival, an unreachable first station and zero stops. If you want less memory, I can keep the heap inside the input list."
