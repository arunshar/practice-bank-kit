# t021: Solution

The source gives no examples, so every example and every expected answer here belongs to this bank. The tests check them against a brute force.

**Clarifying questions:**

- Can the list be empty or hold one house? I return 0 for an empty list, and I return the amount itself for one house.
- Can an amount be negative? I assume no, and I raise `ValueError`.
- Do you want only the total, or also the houses? The base task needs only the total, and variant 3 returns the houses.
- Is the street straight? I start with a straight street, and I expect the ring and the tree as follow-ups.

**Brute force:** Try every subset of houses, reject the ones that contain two neighbors, and keep the largest total. There are $2^n$ subsets and each check takes $O(n)$ time, so the cost is $O(n \cdot 2^n)$ time and $O(n)$ space.

**Optimal approach:** Walk from left to right and keep two numbers. The first is the best total up to the previous house, and the second is the best total up to the house before that.

At a house with amount $v$ there are two choices. We skip it and keep `previous`, or we take it and get `before_previous + v`. The new best is the larger one.

The key insight is that the past matters only through these two numbers. If we take a house, only its left neighbor becomes unavailable, so the best total from two houses back is still open to us.

For `[2, 7, 9, 3, 1]`, the best totals after each house are 2, 7, 11, 11 and 12, so the answer is 12.

**Why it is optimal:**

*The recurrence is correct.* Let $B_k$ be the best total for the first $k$ houses, with $B_0 = 0$ and $B_1 = v_1$. A best choice for $k \ge 2$ houses either skips house $k$ or takes it. If it skips the house, it is worth at most $B_{k-1}$. If it takes the house, house $k-1$ is out, and the rest is worth at most $B_{k-2}$. Both values can be reached, so $B_k = \max(B_{k-1}, B_{k-2} + v_k)$. The code gets $B_1$ from the same line, because both variables start at 0 and $v_1 \ge 0$.

*Linear time is needed.* Take the input where every amount is 0, so the answer is 0. Suppose a correct algorithm answers without reading house $i$. Changing that amount to 1 makes the right answer 1, but the algorithm sees the same data and still says 0. Every correct algorithm must therefore read all $n$ amounts on this input, so $\Omega(n)$ time is a lower bound. The same argument holds for the ring and for the tree.

**Complexity:** The base task takes $O(n)$ time and $O(1)$ extra space.

**Variants:** Variants 1 and 2 come from the source. Variants 3 and 4 are practice additions.

1. **Circular street:** The first and last houses are neighbors, so a valid choice leaves out at least one of them. Solve the street without the last house, then the street without the first house, and return the larger result.
   - This is correct for $n \ge 2$. Each valid ring choice is a valid choice on one of the two streets. In the other direction, a choice on either street is valid on the ring, because each street lacks one end of the pair $(0, n-1)$.
   - One house is a special case, because both streets would be empty.
   - The cost is $O(n)$ time and $O(1)$ extra space. The code uses index ranges, because list slices would copy $O(n)$ values.
2. **Binary tree:** Compute two totals for the subtree under each house. `take` is its amount plus the `skip` totals of its children. `skip` is the sum over its children of the larger of `take` and `skip`. The answer is the larger total at the root.
   - This is correct because the two child subtrees share no edge. Once the state of the top house is fixed, the subtrees can be solved separately. Taking the top forces both children to be skipped, and skipping it leaves each child free.
   - The code lists every house after its parent and then works through that list backwards, so children are finished first. A recursive version is shorter, but a path of 100000 houses passes Python's default recursion limit of 1000.
   - The cost is $O(n)$ time and $O(n)$ space.
   - An interviewer may give node objects with `val`, `left` and `right`. Only the line that unpacks the tuple and the shape check above it change.
3. **Report the houses:** Keep the full table $B_0, \ldots, B_m$ for each of the two streets, where $m$ is the street length. Walk back from the end. If $B_k = B_{k-1}$, skip house $k$. Otherwise take it and move back two houses. This takes $O(n)$ time and $O(n)$ space.
4. **Wider spacing:** Let $g$ be the gap. If $g \ge \lfloor n/2 \rfloor$, no two houses are far enough apart, so the answer is the largest single amount. Otherwise look at the first $g$ houses. They are all within $g - 1$ steps of each other, so at most one of them is chosen.
   - If none is chosen, solve the street from house $g$ to house $n-1$. Two houses there differ by at most $n-1-g$, so the way around the end is at least $g+1$ steps and causes no conflict.
   - If house $f$ is chosen, it blocks $g$ houses on each side. Solve the street from $f+g+1$ to $n-g+f-1$ and add the amount of house $f$. The way around the end is again long enough.
   - The street rule becomes $B_k = \max(B_{k-1}, B_{\max(0,\,k-g-1)} + v_k)$. There are $g+1$ streets, so the time is $O(n(g+1))$ and the space is $O(n)$. I do not claim that this is the fastest method for a large gap.

**Follow-ups:**

1. **Circular street:** One end is missing from every valid choice, so two street passes cover every case. Variant 1 gives the proof and the code.
2. **Binary tree:** Each house reports two totals to its parent, one with the house and one without it. Variant 2 gives the proof and the code. One total per house is not enough, because the parent must know whether the child was used.
3. **Correctness and cost:** The last house is skipped or taken, and each case leaves a shorter street whose best total is already known. By induction, every stored total is right. The cost is $O(n)$ time and $O(1)$ extra space, and the lower bound above shows that the time cannot be better by more than a constant factor.
4. **Negative amounts:** I would ask whether choosing no house is allowed. If it is, the street and tree methods already work once the check is removed, because skipping is worth at least 0. A ring with one house must return `max(0, nums[0])`. If at least one house is required and no amount is positive, the answer is the largest amount.
5. **Houses that arrive one at a time:** I keep two running street results with constant memory. Run A starts at house 0, and run B starts at house 1. After house $n-1$ arrives, with $n \ge 2$, the ring answer is the larger of run A before the last house and run B after it. Run A already stores its value from one house back. Each arrival costs $O(1)$ time.
6. **Many machines or frequent changes:** I summarize a block of houses with four best totals, one for each combination of "the leftmost house is taken or not" and "the rightmost house is taken or not". Two adjacent blocks merge in constant time, and the merge forbids taking both houses at the seam.
   - The merge is associative, so each machine can summarize one contiguous block and a driver can combine the summaries in street order. The order matters, so the block number must travel with each summary.
   - For changes, a segment tree stores these summaries. One update costs $O(\log n)$ and the tree uses $O(n)$ space.
   - A block with one house allows only "both taken" and "neither taken". The other two entries are minus infinity. I have not coded or tested this version here.
7. **Arbitrary graph:** The method does not carry over, because it needs a graph that splits into independent parts around each house. The general task is the maximum weight independent set problem, which is NP-hard. I would ask whether the graph has a special shape, such as a tree or small treewidth. Otherwise I would use an integer program or a heuristic.

**Pitfalls:**

- The sum of even positions against the sum of odd positions is not enough. For `[10, 1, 1, 10]` both sums are 11, and the answer is 20. The same mistake on a tree is to compare alternate levels.
- Taking the richest house first is also wrong. For `[3, 4, 3, 0]` that gives 4, and the answer is 6.
- The two variables must be updated together. If `previous` changes first, `before_previous` receives the wrong value.
- A ring with one house needs its own branch. Without it, both streets are empty and the code returns 0.
- "Without the last house" only means that the last house is not available. It does not force the first house to be taken.
- On a tree, skipping a house does not force its children to be taken. The `skip` total must use the larger of the two child totals.
- A plain recursion on the tree that calls itself on children and on grandchildren repeats work. Returning two totals visits each house once.

**How to say it in the interview:**

1. "I will assume that amounts are not negative and that you want only the total. An empty street gives 0."
2. "Trying every subset takes exponential time. At each house I really have two choices, so I look for a rule that uses the earlier answers."
3. "I either skip the house and keep the best so far, or take it and add the best from two houses back. Two variables are enough, so this is linear time and constant space."
4. "I will test an empty street, one house, two houses, and `[10, 1, 1, 10]`, where the best choice leaves out two houses in a row."
5. "On a ring, no valid choice has both ends. I run the same helper without the last house and without the first house, and I return the larger total."
6. "On a tree, each house returns two totals, with it and without it. I process children before parents, and I use an explicit stack in case the tree is one long path."
