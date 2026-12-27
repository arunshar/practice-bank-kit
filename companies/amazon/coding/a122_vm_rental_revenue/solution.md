# a122: solution

Here $n$ is the number of types, $m$ is the number of customers and $M$ is the largest starting stock. The source gave the rules and one example, `[3, 5]` with 4 people and total 26. The code reproduces it. The function names and limits follow the Assumptions in `question.md`.

**Clarifying questions:**

- Do I skip sold-out types when I look for the smallest stock? The reported version skips them.
- Is the price read before or after the unit leaves?
- What happens when people keep arriving and nothing is left?
- How large can $m$ and the stock values be? Does the answer need a modulus?
- Can units be returned or added during the run?

**Brute force:** For each person, scan the list for the largest and the smallest positive stock, add the two, and lower the largest by one. This takes $O(nm)$ time and $O(n)$ space for the copy. With $n = m = 10^5$, that is about $10^{10}$ steps, which is too slow.

**Optimal approach:** We need the largest value after every update, so a max-heap fits. The key insight is that the smallest value needs only one variable.

Call the smallest positive stock the floor. Only the largest value ever changes, and it falls by exactly one. There are three cases.

1. The largest value is above the floor. After the drop it is at least the floor, so the floor does not move.
2. The largest value equals the floor and is above 1. All types in stock are then equal, and the drop creates a new floor that is one lower.
3. The largest value is 1. Every type in stock has 1 unit. The rented type sells out and leaves the heap, and the floor stays 1 while anything remains.

The code covers the first two cases with `floor = min(floor, top - 1)`. In the third case it pops the entry and leaves the floor alone. Python's `heapq` is a min-heap, so the code stores negated values.

**Why it is optimal:** Any correct algorithm must read all $n$ values. Suppose $m = 1$ and one value was never read. If that value were larger than all the others, the price would be different, so the algorithm could not know the answer. This proves an $\Omega(n)$ bound, and building the heap meets it. I do not claim that $O(m \log n)$ is the best possible for the rest. The first follow-up removes the dependence on $m$ completely.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Rescan | $O(nm)$ | $O(n)$ |
| Heap and floor | $O(n + \min(m, S) \log n)$, where $S$ is the total stock | $O(n)$ |
| Whole levels at once | $O(n \log n)$ | $O(n)$ |
| One step per stock level | $O(n + M)$ | $O(M)$ |

These bounds treat arithmetic on the numbers as constant time.

**Variants:**

1. **Sold-out types count:** `rental_revenue_empty_counts` keeps zero entries in the heap and starts the floor at the true minimum. The line `floor = min(floor, top - 1)` then lets the floor reach 0. The loop stops when the top of the heap is 0. The cost is the same.
2. **Report each rental:** `rental_schedule` stores `(-units, index)`. Tuples compare by the second field on a tie, so the lowest index comes out first. The cost is the same, plus the output.

**Follow-ups:**

1. **Huge numbers:** `rental_revenue_bulk` sorts the positive values from high to low and handles whole levels together.
   - While the largest stock is above the floor $f$, the floor is fixed. If $w$ types sit at level $v$, they give $w$ rentals at price $v + f$. Consecutive levels form an arithmetic series, so one formula covers the drop to the next distinct value.
   - When all $k$ types in stock are equal at a level $v \ge 2$, the first person pays $2v$ and lowers the floor. The other $k - 1$ people pay $2v - 1$. The level gives $k(2v - 1) + 1$, which also sums in closed form.
   - At level 1, every rental costs 2.
   - People who do not fill a whole level are handled separately at the point where they run out.

   The time is $O(n \log n)$ for the sort, whatever $m$ is. In a language with fixed-width integers, the total can overflow 64 bits, so ask about a modulus. With a modulus, divide by 2 before you reduce.
2. **Restocking:** The one-variable floor fails here, because adding units to the smallest type can raise the minimum. `RentalDesk` keeps a max-heap and a min-heap of `(units, index)` entries. Each change pushes a new entry into both. An entry is stale when it disagrees with the current stock, and it is dropped when it reaches the top. Each change adds one entry per heap, and each entry is removed at most once. After $q$ operations the total cost is $O(n + q \log(n + q))$ time and $O(n + q)$ space. A balanced tree of `(units, index)` keeps the space at $O(n)$. The source suggests a sorted list or a segment tree over stock levels. A sorted list such as `SortedList` is a third-party package in Python. A segment tree over levels needs a known upper bound on the stock. The two heaps need neither, because they never change an entry in place.
3. **Is the rule best for the provider?** No. Take `[1, 2]` and 2 people. The largest-first rule earns $3 + 2 = 5$. If the first person gets the type with 1 unit, the price is still 3. That type is then sold out, so the floor rises to 2 and the second person pays $2 + 2 = 4$. The total is 7. Under this price formula, largest-first is a rule that the problem gives us, and we only simulate it. The greedy choice would be best under a different formula, where each person pays only the stock of the type that they rent. The units of one type are then worth $s, s-1, \dots, 1$, and taking the largest value each time collects the $m$ largest unit values overall.
4. **Many servers:** The price and the drop must happen as one atomic step, because both read the shared largest and smallest stock. The simple design sends every rental in a pool through one owner that holds the heap and writes each rental to a durable log. A request ID makes a retry safe. A version check on the pool state also works, but every rental touches the same state, so it would conflict often under load. If the business accepts slightly old prices, the owner can publish a price quote with a short lifetime, and only the stock drop stays strict.
5. **Small stock, very many people:** `rental_revenue_small_stock` counts how many types start at each level. It then visits the levels from $M$ down to 1. The number of types at the current level is the running sum of those counts, and each of them is rented once before anyone takes a lower level. Above the smallest starting stock, every such rental costs the level plus that smallest stock. At or below it, every type in stock sits at the current level, so the first rental costs one more than the others when the level is at least 2. The time is $O(n + M)$ and the extra space is $O(M)$, whatever $m$ is. The source suggests counting types per level and quotes $O(M \log M)$. A plain array indexed by level needs no sorting, so the log factor does not arise here.
6. **Tied types:** The shortcut is correct while the smallest stock stays below $M$, because no rental in the group changes it. It is wrong when every type in stock has $M$ units, $M \ge 2$ and $k \ge 2$. The first rental lowers the smallest stock to $M - 1$. Take `[2, 2]` and 2 people. The shortcut bills $4 + 4 = 8$, and the true total is $4 + 3 = 7$. At $M = 1$ the shortcut is correct again, because the smallest positive stock stays 1.
7. **Cost of your solution:** Building the heap takes $O(n)$, and each rental takes $O(\log n)$, so the total is $O(n + m \log n)$. Keeping the smallest stock costs one comparison per rental, which is $O(1)$ in the worst case. Only the rented type changes and it goes down, so the new minimum is the smaller of the old minimum and its new stock. A type that reaches 0 had 1 unit, so all other types in stock also had 1 unit, and the minimum stays 1.

**Related practice:** The source points to LeetCode 1834 (Single-Threaded CPU) and LeetCode 1942 (The Number of the Smallest Unoccupied Chair) as heap simulation drills.

**Pitfalls:**

- Leaving a sold-out type in the heap makes the floor 0 and lowers every later price.
- Reading the price after the drop gives a different total.
- Assuming that the floor never moves fails on `[2, 2]`, where the second price is $2 + 1$.
- Forgetting the empty heap crashes when people outnumber units.
- Reusing the one-variable floor after a restock gives wrong prices.
- Pushing plain values into `heapq` returns the smallest type, because it is a min-heap.
- In the bulk version, the first rental of an equal level costs one more than the others.
- Billing all tied types at one price is wrong when every type in stock is tied at 2 or more.

**How to say it in the interview:**

1. "I will confirm two rules first. I skip sold-out types when I look for the smallest stock, and I read the price before the unit leaves."
2. "The direct way rescans the list for each person, which is $O(nm)$. I only need the largest value after each update, so I will use a max-heap."
3. "The smallest value needs one variable. Only the largest value drops, and it drops by one, so the minimum changes only when all types are equal."
4. "I will write the loop. I add top plus floor, then replace the top or pop it when it reaches zero."
5. "I will trace `[3, 1, 2]` with 4 people. The prices are 4, 3, 3 and 2, so the total is 12. I also check `[2, 2]` and more people than units."
6. "The time is $O(n + m \log n)$. If $m$ is huge, I sort the values and add up whole levels with arithmetic series, so $m$ drops out of the cost."
