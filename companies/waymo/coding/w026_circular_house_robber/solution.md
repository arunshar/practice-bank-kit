# w026: Solution

**Clarifying questions:**

- Can the list be empty or hold one house? I return 0 for an empty list, and I return the amount itself for one house.
- Are two houses neighbors of each other? I assume yes, so only one of them can be used.
- Can an amount be negative? I assume no, and I raise `ValueError`.
- Do you want only the total, or also the houses? The base task needs only the total, and variant 2 returns the houses.

**Brute force:** Try every subset of houses, reject the ones that contain two neighbors, and keep the largest total. There are $2^n$ subsets and each check takes $O(n)$ time, so the cost is $O(n \cdot 2^n)$ time and $O(n)$ space.

**Optimal approach:** First solve a straight street. Walk from left to right and keep two numbers: the best total up to the previous house, and the best total up to the house before that. At a house with amount $v$ there are two choices. We skip it and keep `previous`, or we take it and get `before_previous + v`. The new best is the larger one.

The key insight handles the ring. The first and last houses are neighbors, so a valid choice leaves out at least one of them. We solve the straight street without the last house, then the straight street without the first house, and return the larger result. One house is a special case, because both of these streets would be empty.

For `[2, 3, 2]`, the street `[2, 3]` gives 3 and the street `[3, 2]` gives 3, so the answer is 3.

**Why it is optimal:**

*The street step is correct.* Let $B_k$ be the best total for the first $k$ houses, with $B_0 = 0$ and $B_1 = v_1$. A best choice for $k \ge 2$ houses either skips house $k$, and then it is worth at most $B_{k-1}$, or takes it. If it takes house $k$, house $k-1$ is out, and the rest is worth at most $B_{k-2}$. Both values can be reached, so $B_k = \max(B_{k-1}, B_{k-2} + v_k)$. The code gets $B_1$ from the same line, because both variables start at 0 and $v_1 \ge 0$.

*The ring step is correct.* Let $n \ge 2$. Each valid ring choice leaves out house $0$ or house $n-1$, so it is a valid choice on one of the two streets. In the other direction, a valid choice on either street is also valid on the ring. The only extra ring pair is $(0, n-1)$, and each street lacks one of those two houses. The two sides therefore have the same maximum.

*Linear time is needed.* Take the input where every amount is 0, so the answer is 0. Suppose a correct algorithm answers without reading house $i$. Changing that amount to 1 makes the right answer 1, but the algorithm sees the same data and still says 0. Every correct algorithm must read all $n$ amounts on this input, so $\Omega(n)$ time is a lower bound.

**Complexity:** The two passes take $O(n)$ time and $O(1)$ extra space. The code uses index ranges, because list slices would copy $O(n)$ values.

**Variants:** The source reports none. These three are practice additions.

1. **Straight street:** One pass over the whole list is enough. It takes $O(n)$ time and $O(1)$ extra space.
2. **Report the houses:** Keep the full table $B_0, \ldots, B_m$ for each street, where $m$ is the street length. Walk back from the end. If $B_k = B_{k-1}$, skip house $k$. Otherwise take it and move back two houses. This takes $O(n)$ time and $O(n)$ space.
3. **Wider spacing:** Let $g$ be the gap. If $g \ge \lfloor n/2 \rfloor$, no two houses are far enough apart, so the answer is the largest single amount. Otherwise look at the first $g$ houses. They are all within $g - 1$ steps of each other, so at most one of them is chosen.
   - If none is chosen, solve the street from house $g$ to house $n-1$. Two houses there differ by at most $n-1-g$, so the way around the end is at least $g+1$ steps and causes no conflict.
   - If house $f$ is chosen, it blocks $g$ houses on each side. Solve the street from $f+g+1$ to $n-g+f-1$ and add the amount of house $f$. The way around the end is again long enough.
   - The street rule becomes $B_k = \max(B_{k-1}, B_{\max(0,\,k-g-1)} + v_k)$. There are $g+1$ streets, so the time is $O(n(g+1))$ and the space is $O(n)$. I do not claim that this is the fastest method for a large gap.

**Follow-ups:**

1. **Correctness and cost:** I give the two proofs above in short form. On a street, the last house is skipped or taken, and each case leaves a shorter street. On the ring, one end is missing from every valid choice, so two streets cover every case. The cost is $O(n)$ time and $O(1)$ extra space.
2. **Negative amounts:** I would ask whether choosing no house is allowed. If it is, the street code already works, because `previous` starts at 0 and skipping never lowers the total. The case of one house must return `max(0, nums[0])`. If at least one house is required and no amount is positive, the answer is the largest amount.
3. **Houses that arrive one at a time:** I keep two running street results with constant memory. Run A starts at house 0, and run B starts at house 1. After house $n-1$ arrives, with $n \ge 2$, the ring answer is the larger of run A before the last house and run B after it. Run A already stores its value from one house back. Each arrival costs $O(1)$ time.
4. **Frequent changes:** I would build a segment tree over the houses. Each node stores four best totals, one for each combination of "the leftmost house is taken or not" and "the rightmost house is taken or not". A merge forbids taking both the right end of the left part and the left end of the right part. The ring answer is the best root entry that does not take both ends. One update costs $O(\log n)$ and the tree uses $O(n)$ space. One house is handled apart. I have not coded or tested this version here.
5. **Houses in a tree:** For each house I compute two totals for its subtree. `take` is its amount plus the `skip` totals of its children. `skip` is the sum over the children of the larger of `take` and `skip`. The answer is the larger value at the root. This takes $O(n)$ time. I would use an explicit stack, because a tree that is one long path would pass Python's default recursion limit of 1000. I have not coded this version here.

**Pitfalls:**

- One house needs its own branch. Without it, both streets are empty and the code returns 0.
- The sum of even positions against the sum of odd positions is not enough. For `[5, 1, 1, 5, 1, 1]` both sums are 7, and the answer is 10.
- Taking the richest house first is also wrong. For `[3, 4, 3, 0]` that gives 4, and the answer is 6.
- "Without the last house" only means that the last house is not available. It does not force the first house to be taken.
- The two variables must be updated together. If `previous` changes first, `before_previous` receives the wrong value.

**How to say it in the interview:**

1. "The first and last houses are neighbors. I will assume that amounts are not negative, and I will handle zero houses and one house directly."
2. "Trying every subset takes exponential time, so I start with the simpler case of a straight street."
3. "On a street, I either skip the current house or take it and add the best total from two houses back. Two variables are enough."
4. "On the ring, no valid choice has both ends. I solve the street without the last house and the street without the first house, and I return the larger total."
5. "This covers everything, because each ring choice fits one of the two streets, and each street choice is allowed on the ring."
6. "I will test one house, two houses, and `[10, 1, 1, 10]`, where the ends compete and the answer is 11. The cost is linear time and constant extra space."
