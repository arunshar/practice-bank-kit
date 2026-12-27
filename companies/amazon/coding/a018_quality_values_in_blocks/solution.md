# a018: solution

Here $n$ is the number of products and $k$ is the number of distinct values. The span of a value runs from its first position to its last position.

**Clarifying questions:**

- Does one operation change every product with value `x`, wherever it sits in the row?
- Is the cost the number of changed products, and not the number of operations?
- Must the final runs be sorted, or is any order fine?
- May `y` be a value that is not in the row? The answer turns out to be the same either way.
- Can values be negative? They can here, so I use a hash map and never index a list by value.

**Brute force:** Assign a final value to each distinct value, build the row, check that each remaining value is one run, and keep the cheapest valid choice. There are $k^k$ assignments and each check takes $O(n)$, so the time is $O(k^k \cdot n)$. The tests use a more literal version. It runs a shortest-path search over real rows, and each step is one operation exactly as the question states it.

**Optimal approach:** The key insight is that values with overlapping spans have to end up equal. If a 7 sits on both sides of a 5, then the 7s can only become one run when the 5 between them matches. This carries through chains. If A overlaps B and B overlaps C, then all three must match, even when A and C never overlap.

1. Record the last position and the count of each value in one pass.
2. Walk the row again and look only at first appearances. Keep `reach`, the furthest last position in the current group.
3. If a new value starts after `reach`, it opens a new group. Otherwise it joins the current group and may extend `reach`.
4. Each group must become one value, so keep the most frequent one. The group costs its size minus its largest count.
5. Add the costs over all groups.

The source sorts the spans by first position. A left-to-right walk already meets the values in that order, so the sort is not needed.

For `[7, 7, 5, 7, 3, 5, 3]`, the spans are 7 at 0 to 3, 5 at 2 to 5, and 3 at 4 to 6. They form one chain with counts 3, 2 and 2. The cost is $7 - 3 = 4$, which matches the source.

**Why it is optimal:** The argument has three parts.

- **A group must become one value:** Take two neighboring positions $p$ and $p + 1$ inside a group. The walk did not start a new group at $p + 1$, so some value $v$ occurs at or before $p$ and also at or after $p + 1$. All copies of $v$ change together, so they hold the same value at the end. That value must form one run, and the run covers both $p$ and $p + 1$. So neighbors in a group end up equal, and the whole group ends up equal.
- **Lower bound on the cost:** Suppose a group of size $s$ ends with value $w$. Every product in it that did not start as $w$ must change at least once. The group therefore costs at least $s$ minus the count of $w$ in it, which is at least $s$ minus the largest count. Groups have separate products, so these bounds add up.
- **The bound is reached:** Replacing each other value in a group directly with the most frequent one costs exactly that amount. Groups share no values, so the edits in one group do not touch another group.

The time also has a matching bound. Take a row of all 1s with $n \ge 3$, whose answer is 0. If an algorithm skips an inner position, that position could hold a 2, and the answer would be 1. So any correct algorithm must read at least $n - 2$ positions on that row, which is $\Omega(n)$.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Try every assignment | $O(k^k \cdot n)$ | $O(n)$ |
| Sort the spans, as in the source | $O(n + k \log k)$ | $O(k)$ |
| Walk first appearances | $O(n)$ | $O(k)$ |

The times are expected, because they rely on a hash map. `get_min_amount` in the bank calls the weighted version with a list of ones, so it uses $O(n)$ extra space. Plain counts bring that back to $O(k)$.

**Variants:**

1. **Return the edits:** `replacement_plan` uses the same groups. For each group it lists `(value, keep)` for every value that is not kept. Each value changes at most once, so the plan costs exactly the minimum. Python's `max` returns the first of several equal items, and that gives the stated tie rule.
2. **Products with different costs:** The groups depend only on positions, so they stay the same. Each group keeps the value with the largest total weight, and not the largest count. The lower bound still holds because weights are never negative. In `[1, 2, 1]` with weights `[1, 5, 1]`, keeping the single 2 costs 2, while keeping the 1s costs 5.

The related question a033 counts operations. There, a group with $d$ distinct values needs $d - 1$ operations whichever of its values is kept, so counts do not matter.

**Follow-ups:**

1. **Explain the choice:** All seven products must end up equal, because the three spans form one chain. The products that already hold the kept value are the only free ones. Keeping 7 leaves 3 products alone and costs 4. Keeping 5 or 3 leaves only 2 products alone, so each costs $7 - 2 = 5$. The tests check all three numbers.
2. **Products arrive one at a time:** Keep a stack of groups from left to right, and store the start and the largest count of each. A new value pushes a group of its own. A repeated value now spans every group after its own, so pop those groups and join them. Joining two groups adds the smaller of their largest counts to the cost, because the products behind that count must now change. The new product then adds 1, unless it raises the largest count of its group. Each group is pushed once and popped at most once, so $n$ products take $O(n)$ expected time in total. One arrival can still take $O(k)$ time. The function is `running_min_amounts`.
3. **Values from outside the row:** It is allowed under our assumption, and it does not lower the cost. If a group ends with a value that it did not contain, all of its products must change. Keeping the most frequent value saves at least one change.

**Pitfalls:**

- Comparing a span only with the previous one misses a long span that covers several later ones. Track the furthest last position so far.
- Checking only pairs that overlap directly misses chains such as `[1, 2, 1, 3, 2, 3]`, which costs 4.
- Keeping the first or the outermost value is wrong. In `[1, 2, 2, 2, 1]`, the inner value is cheaper to keep.
- Taking one largest count over the whole row is wrong. Each group keeps its own winner.
- Using a value as a list index fails without an error for negative values in Python.
- Replacing in steps, such as 3 to 5 and then 5 to 7, pays twice for the 3s.

**How to say it in the interview:**

This one was reported in an online assessment, where nobody listens. Use these steps as a plan there, and say them aloud if it comes up in a live round.

1. "An operation changes all copies of a value, and I pay per changed product. The runs can be in any order."
2. "If one value appears on both sides of another, both must end up equal. So overlapping spans form groups, and the overlap carries through chains."
3. "Each group ends as one value. The cheapest choice keeps the most frequent value, so the cost is the group size minus the largest count."
4. "I store last positions and counts, then walk the first appearances and keep the furthest reach. That takes $O(n)$ expected time and $O(k)$ space."
5. "On the example, the counts are 3, 2 and 2 in one group, so the answer is 7 minus 3, which is 4."
6. "I would test all equal, all distinct, nested spans, a chain, and negative values."
