# h033: solution

**Clarifying questions:**
- Which rule comes first, total capacity or the number of properties? The source says total capacity first, and it warns that candidates often swap the two.
- Is an exact fit allowed, and what should the function return when no set is large enough?
- If two sets tie on both rules, is either one accepted?
- How many properties and how many guests should the code handle? Are capacities positive integers?
- Should the function filter by neighborhood, or does the caller pass a filtered list?

**Brute force:** Try every subset, keep those with a total of at least $G$ (the group size), and take the smallest tuple (total capacity, count). With $n$ properties there are $2^n$ subsets, so this costs $O(n \cdot 2^n)$ time and $O(n)$ extra space. The tests use this version as a check.

**Optimal approach:** The source expects a search over subsets with pruning, so write that first (`best_combination`). Each step takes or skips one property. Three facts cut the search down.
1. A set that already hosts the group should not grow. Capacities are positive, so one more property would only raise the total. The branch therefore ends as soon as the total reaches $G$.
2. A branch is useless when all remaining properties together cannot reach $G$. Suffix sums answer this in $O(1)$.
3. A branch is useless when its best possible key cannot beat the best key so far. The final total is at least $G$. If $u$ more places are needed and the largest remaining capacity is $c$, at least $\lceil u / c \rceil$ more properties are needed. The bound is the tuple $(G, \text{count} + \lceil u / c \rceil)$.

The source prunes when a partial total passes the best total found. Fact 1 is stronger. Every open branch here has a total below $G$, so it never passes the best total.

The code sorts by capacity from large to small. Good answers then appear early, and the largest remaining capacity is the current one. After it skips a capacity, it also skips all equal ones, because they would repeat the same totals. An explicit stack replaces recursion, so a selection of 2,500 properties does not hit Python's recursion limit.

The key insight for longer lists is that many subsets share the same total. For each total below $G$, only the version with the fewest properties matters. This is a 0/1 knapsack table, and it is Variant 1.

**Why it is optimal:** The search is correct because each pruning rule removes only branches that cannot give a better key. In rule 3, a completion with total exactly $G$ has at least the bounded count, and any other completion has a larger total. Both cases are no better than the bound.

The problem is NP-hard when capacities can be large. The best total equals $G$ exactly when some subset adds up to $G$, so a fast solver would also decide the subset-sum problem. No polynomial-time algorithm in the input length exists unless P = NP. The table in Variant 1 does not contradict this, because its cost depends on the value of $G$ and not on its number of digits.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `best_combination` | $O(2^n)$ steps in the worst case, plus $O(n \log n)$ for sorting | $O(n)$ |
| `best_combination_long_list` | $O(n \cdot G)$ | $O(n \cdot G)$ in the worst case |
| `all_best_combinations` | $O(n \cdot G)$ for the best key, $O(n \cdot T \cdot k)$ for the table, and $O(n)$ steps plus a sort of $k$ positions per answer | $O(n \cdot T \cdot k)$ |
| `fewest_properties_combination` | $O(n \log n + n \cdot k \cdot G)$ | $O(n \cdot k \cdot G)$ in the worst case |

Here $T$ is the total and $k$ is the count of the best set for that function. The stack in the base search holds at most one waiting state per level, so it stays at $O(n)$.

**Variants:**
- **Neighborhood filter:** Filter the list once before the search. The search itself does not change. The code validates the whole list first, so bad data is reported for every neighborhood.
- **Variant 1, long list:** Keep a dictionary from each total below $G$ to its smallest count and its chain of choices. For each property, extend every entry of a snapshot of the dictionary. A new total below $G$ updates the dictionary, and a new total of at least $G$ is a candidate answer. This finds the optimum because removing any property from a best set leaves a total below $G$. Otherwise the smaller set would host the group with a smaller total.
- **Variant 2, every best set:** Find the best key first. Then compute, for every suffix of the list, which pairs (total, count) it can produce. The walk enters only states that can still be finished exactly, so it never reaches a dead end.
- **Variant 3, swapped rules:** Take the largest capacities until the group fits, which gives the smallest possible count $k$. Then find the smallest total of at least $G$ among sets of $k$ properties, with one table per count. The greedy step finds the count only. For capacities [4, 6, 7] and a group of 9, it picks 7 + 6 = 13, but 4 + 6 = 10 is better.

**Follow-ups:**
1. **Slow inputs:** The bound works well after an exact fit is found. It never becomes tight when no exact fit exists, for example when all capacities are different even numbers and the group size is odd. The search then visits a large share of the subsets. In one local run on such inputs, 24 properties took about 0.6 seconds, and two more properties multiplied the time by about 4. The table took about 1 millisecond on the same input.
2. **Forty properties with very large capacities:** The table is too big when $G$ is huge, so split the list into two halves. Each half has about $2^{20}$ subsets, which is about one million. For each total in the right half, keep the smallest count, and sort the totals. For each left subset, binary search the smallest right total that fills the gap. The time is $O(n \cdot 2^{n/2})$ and the space is $O(2^{n/2})$.
3. **Same answer on every run:** Both functions here are already deterministic for a fixed input order, but they may pick different tied sets. To fix the choice by rule, add a third key such as the sorted list of input positions. The simplest way is to return the first set of Variant 2.
4. **Dates:** Filter before the search. A property is free when none of its bookings overlaps the stay. With check-out days left open, a booking overlaps when `booking.start < stay.end` and `stay.start < booking.end`. The capacity logic stays the same.
5. **Cheapest set:** Now keep the smallest cost for each number of hosted guests, and cap that number at $G$. The answer is the cost at $G$. The cap is needed because the cheapest set may have many empty places. If you adapt the search, fact 1 still holds as long as no price is negative, because one more property then never lowers the cost.
6. **At most $k$ properties:** In Variant 1, ignore every candidate and every entry with a count above $k$. This stays correct because each total already keeps its smallest count. With no limit on the count, the result is the base problem.
7. **Live search page:** Filter by area and dates in the database first, so that the list is short. Cap the group size and the number of properties, and use the table because its cost is predictable. Check availability again when the guest books, inside one transaction, because another guest may have taken a property since the search.

**Pitfalls:**
- Do not swap the two rules. Compare one tuple `(total, count)`, and test row 5 of the examples, where three properties beat one.
- Do not stop at the first exact fit. Another exact fit may use fewer properties, as in row 3.
- Do not use `total > group_size` as the finish test. An exact fit must count.
- A greedy choice of the largest capacities does not work. In row 5, it would return the property with capacity 9.
- In the table version, one property must not be used twice. Iterate over a snapshot, or go through the totals from large to small.
- Do not spend the round on helper functions. The source says that candidates ran out of time for tests.

**How to say it in the interview:**
1. "I will confirm the ranking. The smallest total capacity comes first, and the fewest properties break a tie. I will store that as one tuple so I cannot swap the rules."
2. "The brute force tries every subset, which is exponential. I will search with take and skip steps and stop a branch once the group fits."
3. "I prune when the remaining capacity is too small, and when the best possible tuple of this branch cannot beat my current best."
4. "I will write the search now, and then run four tests: an exact fit, no solution, a capacity tie that the count breaks, and an empty list."
5. "The worst case is still exponential. For a long list with small capacities, I would keep the fewest properties for each total below the group size, which costs $O(n \cdot G)$."
6. "Next I could add date filters or a price, and I would keep those outside the search where possible."
