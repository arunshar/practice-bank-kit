# g144 solution: Remove one link, then cut into two equal pieces

The source tags this question with array and hash map.

**Clarifying questions:**

- Are the weights positive integers? I assume yes, and then no removed link can have two valid cuts.
- May a piece be empty? I assume not.
- Is the removal required? The problem says exactly one link is removed.
- How should I report a cut? I use the number of links in the left piece of the shorter chain.

**Brute force:** Remove each link, and walk over the shorter chain with a running sum to test every cut. This takes $O(n^2)$ time for $n$ links and $O(1)$ extra space if the walk skips the removed link.

**Optimal approach:** Let $S$ be the total weight, and let $P[c]$ be the weight of the first $c$ links of the original chain. Store a hash map from each value $P[c]$ to $c$.

For each removed link $r$, the rest weighs $S - a[r]$. An odd weight cannot be halved, so skip that link. Otherwise each piece must weigh $T = (S - a[r]) / 2$. The cut is in one of two places.

1. **Before the removed link, or exactly where it was:** The left piece is the first $c$ links with $1 \le c \le r$. It works when $P[c] = T$. The cut number is $c$.
2. **After the removed link:** The left piece is the first $c$ links without link $r$, with $c \ge r + 2$. It works when $P[c] = T + a[r]$. The cut number is $c - 1$, because one of those links is gone.

The value $c = r + 1$ is left out of the second case on purpose. It describes the cut just after the removed link, and after joining this is the same cut as $c = r$.

**Why it is correct:** Every cut of the shorter chain has a left piece with some number of links. That piece either ends at or before the gap, or it contains links from both sides of the gap. These are the two cases, and they do not overlap. Each lookup tests the exact weight of the left piece, and the right piece then weighs $S - a[r] - T = T$ as well. Positive weights make $P$ strictly increasing, so a value has one position, and the two cases together give at most one cut for each $r$. The right piece weighs $T > 0$, so it is never empty.

**Why it is optimal:** Take a chain with an even number of links, at least four, that all weigh 2. The answer is false, because the rest has an odd number of equal links. If any single link weighed 4, the answer would be true. A correct method must therefore read every link, which takes $\Omega(n)$ time. A test checks this example for several lengths.

**Complexity:** Building the prefix sums and the map takes $O(n)$ time, and each link needs at most two lookups. The expected time is $O(n)$ for both the yes/no version and the list of pairs, and the space is $O(n)$. There are at most $n$ pairs.

**Variants:**

1. **The cut must be where the link was:** No map is needed. Keep the weight on the left, and check whether twice that weight plus the current link equals $S$. This takes $O(n)$ time and $O(1)$ space. It is stricter than the main problem. For example, `[9, 3, 1, 2]` has a valid pair, but it has no balance link.
2. **Weights can be zero or negative:** A prefix value can now appear many times, so the map stores a sorted list of positions for each value. For each removed link, binary search picks the positions that are in the allowed range. The range must also keep one link on the right when the last link is removed, because a zero weight no longer rules that out. The expected time is $O(n \log n + A)$ for $A$ pairs. If all $n$ links weigh 0 and $n \ge 2$, there are $n(n-2)$ pairs, so the output alone can be quadratic.

**Follow-ups:**

1. **Cut into $p$ equal pieces:** Now $T = (S - a[r]) / p$, and the piece edges are at $T, 2T, \dots, (p-1)T$. An edge that is at most $P[r]$ must be a prefix sum. An edge beyond it must be a prefix sum after adding $a[r]$. This takes $O(np)$ expected time and $O(n)$ space.
2. **A guaranteed time:** The $O(n)$ bound is an expected time, because many keys can collide in a hash map. The prefix sums are sorted, so binary search can replace each lookup. That gives $O(n \log n)$ time in the worst case, with no dependence on hashing.
3. **Removal is optional:** Also check whether $S$ is even and $S/2$ is a prefix sum. This is one more lookup.
4. **Decimal weights:** Sums of floating-point numbers are not exact, so equal pieces can look different. I would convert every weight to a whole number of the smallest unit, such as milligrams. If I had to keep decimals, I would ask for a tolerance and use binary search to find a close prefix sum.

**Pitfalls:**

- **Listing one cut twice:** The cuts just before and just after the removed link are the same. Example 2 shows this case.
- **Forgetting to add the removed weight back:** For a cut after link $r$, the prefix sum of the original chain still contains $a[r]$.
- **An empty piece:** Without the lower limit on $c$, a chain with one link is accepted, because both sides weigh 0.
- **Using integer division before the parity check:** With an odd rest, rounding down can match a prefix sum by accident.
- **Solving a harder problem:** Choosing any subset of links with half the weight is the partition problem. Here each piece is a block of neighboring links.

**How to say it in the interview:**

1. "Trying every removal and every cut is quadratic. I can fix the removed link and ask for the cut directly."
2. "After I remove link $r$, each piece must weigh half of the rest. If the rest is odd, I skip it."
3. "If the cut is before the removed link, I look for a prefix sum of $T$. If it is after, I look for $T + a[r]$, because the original prefix still has that link."
4. "With positive weights, each value appears once, so there is at most one cut for each removal. The list version has the same $O(n)$ cost."
5. "I have to be careful next to the removed link. Cutting on either side of the gap is the same cut, so I count it once."
6. "I will test two links, three equal links, a cut at the gap, a cut on each side, and a chain with no answer."
