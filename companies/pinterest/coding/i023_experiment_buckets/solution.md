# i023: Experiment bucket allocation and rebalancing, solution

**Clarifying questions:**

- Is a target a count of ids or a percentage? If it is a percentage, is it a share of all 1,000 ids or of the held ids?
- How do fractions of a bucket round, and must the counts still add up?
- Are the groups guaranteed to be disjoint, or should the code check?
- Must a group stay one contiguous range? Are both ends of a range included?
- Which ids should a group give up or take first, and does the output order matter?
- What happens when the targets add up to more or less than 1,000?

**Brute force:** For Part 1, test each id against each group's list. With $U$ ids in the universe and $A$ held ids, this takes $O(U \cdot A)$ time. For Part 2, try every assignment of ids to the $n$ groups or to nobody, keep those with the right sizes, and pick the one that moves the fewest ids. That is up to $(n+1)^U$ assignments, so it only works as a test oracle for tiny universes.

**Optimal approach:** Build an owner table with one slot per id, and check bounds and overlaps while filling it. The empty slots answer Part 1.

The key insight for Part 2 is that the ids are interchangeable. Only the counts decide how many ids must move. A group with $c$ ids and target $t$ can keep $\min(c, t)$ of them, and no choice made for one group limits what another group keeps. So the work splits into three passes over the table:

1. Scan the ids upward. Each group keeps an id while it still has room under its target. An id beyond the target goes on the `released` list, and an id that nobody held goes on the `free` list.
2. For each group that is still short, in the order of `targets`, take ids from `free` first and from `released` after that.
3. Scan the table again and collect the ids of each group. They come out in ascending order without a sort.

In Example 1, both groups keep their 100 ids and lack 100 more. The free list starts at 200, so control takes 200..299 and enabled_1 takes 300..399.

For percentages, `percentages_to_counts` rounds every share down and then gives the missing ids to the largest lost fractions. This is known as the largest remainder method. It uses `Fraction`, because float sums such as ten times 0.1 are not exact.

**Why it is optimal:** Let group $g$ hold $c_g$ ids and have target $t_g$. Let $D = \sum_g \max(0, t_g - c_g)$ be the total shortfall, and let $F$ be the number of free ids.

- **Fewest ids lost:** Any valid answer lets group $g$ keep at most $c_g$ ids, because it held no more, and at most $t_g$ ids, because it ends with no more. The method keeps exactly $\min(c_g, t_g)$ for every group.
- **Fewest moves between groups:** Growing groups need at least $D$ ids that they did not hold. At most $F$ of those were free, so at least $\max(0, D - F)$ came from another group. The method takes exactly that many, because it uses up the free ids first.
- **Enough supply:** The targets add up to at most $U$, so the ids that are not kept always cover $D$.

Both minimums hold at once. The tests confirm this against every valid answer on universes of up to 5 ids.

The time is also the best possible in the worst case for output as explicit ids. When no group holds anything, Part 1 must write $U$ ids. When the targets add up to $U$, Part 2 must write $U$ ids.

**Complexity:** Valid groups are disjoint, so the input holds at most $U$ ids.

| Function | Time | Space |
|---|---|---|
| `unallocated_ids`, `rebalance` | $O(U + n)$ | $O(U + n)$ |
| `percentages_to_counts` | $O(n \log n)$ | $O(n)$ |
| `ids_to_ranges` for $k$ ids | $O(k \log k)$ | $O(k)$ |
| `resize_range` for $r$ ranges | $O(r \log r)$ | $O(r)$ |

With $U$ fixed at 1,000, all of these are tiny. Clear rules matter more here than speed.

**Variants:**

- **Named ranges with a desired size:** `resize_range` keeps `first` fixed. An existing bucket can end anywhere before the next range starts, so one comparison against that limit decides whether the size fits. A new bucket scans the sorted ranges and takes the first gap that is long enough.
- **The source example does not match inclusive ends:** The range 1..99 holds 99 ids and 1..199 holds 199, yet the stated size is 200. Exact inclusive code returns `1..200`. The printed numbers would fit if the range started at 0, since 0..99 holds 100 ids and 0..199 holds 200. I cannot tell which reading the interviewer meant, so the code follows the exact size and I would ask.
- **Range output:** `ids_to_ranges` sorts the ids and extends the last pair while the ids stay consecutive. This is the form that Example 1 prints.

**Follow-ups:**

1. **Shrink and grow:** A shrinking range gives up ids from its upper end. A growing range takes the ids right after its last one. Size 0 removes the bucket. In Part 2, the same rules apply without the need for adjacent ids.
2. **Too few free ids:** In Part 2, a shortage of free ids is fine as long as the targets add up to at most 1,000, because shrinking groups release enough. A larger total has no valid answer, so the code raises an error and changes nothing. In the range variant, the call can fail even when enough ids are free elsewhere, because they are not adjacent. The choices are to return an error, to allow several ranges per bucket, or to move a neighbor. I return an error, because moving a neighbor silently changes a live experiment.
3. **Overlap and bad ids:** I reject both. Two groups that share an id mean that the stored state is already wrong, and picking a winner would hide that. The bounds check matters in Python, because id -1 would silently write to slot 999.
4. **Proof of minimality:** Use the two counting arguments above. The first bounds how many ids each group can keep. The second bounds how many new ids can come from the free pool.
5. **One contiguous range per group:** Now the choices interact, because the position of one range limits the others. For a small number of groups, use dynamic programming over sets of placed groups. Let $f(S, p)$ be the most ids kept when the groups in $S$ sit inside the first $p$ ids. Then $f(S, p)$ is the larger of $f(S, p-1)$ and the best $f(S \setminus \{g\}, p - t_g) + k_g(p - t_g, p)$ over $g \in S$ with $t_g \le p$. Here $k_g$ counts the ids of $g$ in that window, and prefix sums give it in $O(1)$. The cost is $O(2^n n U)$. If the order of the groups is fixed, it drops to $O(nU)$. I did not code this one.
6. **Users who switch groups:** They have already seen the other version, and this can bias the comparison. That is why the rule takes free ids first. The rule has a price. Suppose A shrinks by 100, B grows by 100 and 100 ids are free. The rule touches 200 ids, because A's ids become free and B takes fresh ones. A direct handover touches 100 ids, but all of them switch from A to B. When a switch cannot be avoided, I would log the moved ids and leave those users out of the analysis, or restart the test with a new hash salt.
7. **A billion ids as ranges:** Work on ranges and not on ids. Sort the $R$ input ranges, and walk over them and the gaps between them. Keep, release or hand out whole ranges, and split one only when a target is reached inside it. Each group causes at most one split when it keeps ids and one when it takes ids, so the result has $O(R + n)$ ranges. The time is $O(R \log R + n)$, whatever the number of ids.

**Pitfalls:**

- Rounding each percentage on its own can break the total. Three groups at one third each would get 333 ids apiece and leave one id unused, and rounding up would ask for 1,002.
- Largest remainder rounding has a side effect. Take `a` and `b` at 0.05% each, which gives counts 1 and 0. When only `b` rises to 0.06%, the counts become 0 and 1, so `a` loses its id although its percentage did not change. If that matters, let teams set counts directly.
- Mixing free and released ids in one sorted pool breaks the "free first" rule. With `a = 0, 1` and `b = 2` out of 5 ids, a shrink of `a` to 1 and a growth of `b` to 2 must give id 3 to `b`, and id 1 becomes free.
- Handling the groups one after another can fail, because a group that grows early may need ids that a later group has not released yet. Do all releases first.
- An off-by-one error is easy with inclusive ends. The size of `first..last` is `last - first + 1`.

**How to say it in the interview:**

1. "First I will settle the rules: both ends are included, a percentage is a share of all 1,000 ids, groups are disjoint, and a group may hold several ranges."
2. "I will use one owner slot per id. Part 1 is then the list of empty slots, and I check bounds and overlaps while I fill the table."
3. "For Part 2, only counts matter. Each group keeps the smaller of its current size and its target, and it releases the rest."
4. "Then I fill the shortfalls from ids that were free at the start, and use released ids only when those run out. Ties go to the smallest id and to target order, so the output is deterministic."
5. "No answer can keep more ids per group, and none can use fewer ids from other groups than the shortfall minus the free ids. So this is minimal."
6. "I will run the 20% and 20% example, and then a case with too few free ids. After that I can discuss contiguous ranges and users who switch groups."
