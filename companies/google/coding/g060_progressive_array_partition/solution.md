# g060 solution: Progressive array partitioning

**Clarifying questions:**

1. Can values be negative or very large? The answer decides between a hash map and an array indexed by value.
2. Is an empty array valid in each stage?
3. In Stage 2, must every element be used exactly once? Can a straight hold the same value twice?
4. How long must a straight be? Is the length a fixed input k, a shared length I may choose, or only a minimum?
5. Is a straight of length 1 allowed? If it is, every array passes Stage 2, so the negative example shows that it is not.
6. Should Stage 2 return a boolean or the actual groups?

The length question matters most. The reported negative example [4,5,6,7,7,8,9] is false under a fixed k such as 2 or 5, and it is false under a shared length of at least 2. It is true under the "each straight has at least 3 elements" rule, because [4,5,6,7] and [7,8,9] cover it. So the interviewer meant an equal-length rule, and the minimum-length reading contradicts the example. The code keeps that reading as Variant 3 and a test pins down this contradiction.

**Brute force:**

Stage 1 can compare the counts of every pair of distinct values, which costs $O(n + u^2)$ for $u$ distinct values. Stage 2 can try every possible straight that covers the smallest remaining value and recurse on what is left. That search is exponential in the worst case, although memoizing on the remaining multiset helps on small inputs. The test file uses this search as its reference.

**Optimal approach:**

Both stages start from one shared data model, a hash map from each value to its count. Building it once makes the Stage 2 switch cheap.

Stage 1 walks the counts and keeps a set of sizes it has seen. A size that appears twice means two groups share a size, so the answer is false.

Stage 2 with a given length $k$ first rejects the input when $n \bmod k \ne 0$. It then visits the distinct values in ascending order. Let $x$ be the smallest value that still has copies left, with count $c$. The key insight is that $x$ can never sit in the middle or at the end of a straight, because no smaller value is left to come before it. So every one of the $c$ copies of $x$ must start a straight $x, x+1, \dots, x+k-1$. The code subtracts $c$ from each of those $k$ counts, and any count that would drop below zero proves that no split exists.

For the free common length (Variant 2), a straight of length $L$ holds $L$ different values, so $L$ must divide $n$ and satisfy $2 \le L \le u$. The code sorts the keys once and tries each such $L$ with the same greedy check on a fresh copy of the counts. Sorting inside every try would add a $\log u$ factor per divisor.

**Why it is optimal:**

Any algorithm must read all $n$ elements, because one changed element can flip the answer in either stage. So $\Omega(n)$ is a lower bound. Stage 1 runs in $O(n)$ and meets it. Stage 2 adds a sort of the $u$ distinct keys, which costs $O(u \log u)$. The greedy itself is exact because the smallest remaining value has only one possible role, so the algorithm never makes a choice it could regret. The follow-up below shows how to drop the sort.

**Complexity:**

| Function | Time | Space |
|---|---|---|
| Stage 1, `has_unique_group_sizes` | $O(n)$ | $O(u)$ |
| Stage 2, `can_split_into_straights` | $O(n + u \log u)$ | $O(u)$ |
| Variant 2, `can_split_equal_straights_any_length` | $O(d(n) \cdot n + u \log u)$, where $d(n)$ is the number of divisors of $n$ | $O(u)$ |
| Variant 3, `can_split_min_length` | $O(n + u \log u + u m)$ | $O(u + m)$ |
| Follow-up, `min_deletions_for_unique_sizes` | $O(n + u \log u)$ | $O(u)$ |

The Stage 2 inner loop looks like $O(u k)$, but it is bounded by $n$. Each group start with $c$ copies removes $c \cdot k \ge k$ elements, so at most $n/k$ starts happen, and each start touches $k$ keys.

**Variants:**

1. **Given length k:** This is the base Stage 2 described above.
2. **Free common length:** Try every divisor $L$ of $n$ with $2 \le L \le u$, and run the greedy check for each one. This version reproduces both reported Stage 2 examples without any extra input.
3. **Minimum length m:** Straights may differ in length, so the greedy must decide which open straight each copy extends. The code walks the sorted distinct values and keeps, for the previous value, how many open straights have length $1, 2, \dots, m-1$, plus how many are already long enough. Copies of the current value first extend the short straights, because those straights fail if they stop now. Leftover copies then extend long straights, and any copies still left start new straights. A gap in the values closes every straight, so any short straight open at a gap means failure.
4. **Return the groups:** The same greedy records the run $[x, x+k)$ once for each of the $c$ copies. The function returns an empty list when no split exists.

**Follow-ups:**

1. **Why the greedy never fails:** The smallest remaining value $x$ has no smaller partner, so each copy of $x$ must start a straight. With a fixed length, that straight is fully determined. The algorithm therefore makes forced moves only, and a dead end proves that no split exists.
2. **Huge or negative values:** The hash map handles any integer. An array indexed by value would need memory proportional to the value range, which fails at $10^9$. Sorting the distinct keys costs $O(u \log u)$ and does not depend on the size of the values.
3. **Fewest deletions for Stage 1:** Sort the counts from largest to smallest. Each count may be at most one less than the count kept just before it, and a count may drop to zero, which removes the group. The sum of the cuts is the answer. This greedy is optimal because keeping a larger count early never hurts any later group.
4. **Streaming input:** Stage 1 keeps the count map plus a map from size to how many values have that size. Each new element moves one value from size $s$ to size $s+1$, so the code updates two buckets and tracks how many buckets hold more than one value. The answer is true when that number is zero. Stage 2 cannot answer early in general, because a later element can fill any gap, so it keeps the count map and runs the greedy on request.
5. **Stage 2 without sorting:** For any value $v$ in the map, walk down while $v-1$ is present to find the start of its run of consecutive values. Process each run from its start upward, and mark keys as done. Every key is visited a constant number of times, so the check runs in expected $O(n)$ time with a hash map.

**Pitfalls:**

1. Forgetting the $n \bmod k$ check makes the code do extra work, although the greedy still returns the right answer.
2. Starting one straight at a time still does only $O(n)$ decrements, because each straight removes $k$ elements. It becomes slow if you search all keys for the smallest remaining value before every straight, which costs $O(u \cdot n / k)$.
3. Skip keys whose count already dropped to zero. Subtracting zero changes no count, so the skip saves $k$ wasted steps per such key and does not change the answer.
4. Mutating the shared count map breaks Variant 2, which must try several lengths. Each attempt needs its own copy.
5. Allowing $k = 1$ by accident makes every input valid, which contradicts the reported negative example.
6. The empty array should return true in every stage, and a single element passes Stage 1 but fails Stage 2 when $k \ge 2$.
7. A large value such as $10^{12}$ breaks any solution that allocates an array by value.

**How to say it in the interview:**

1. "Both stages group by value, so I will build one value-to-count map first and keep it reusable for whatever rule comes next."
2. "Stage 1 asks whether all counts are distinct. I will put the counts in a set and return false on the first repeat. That is linear time and uses space for the distinct values."
3. "For Stage 2, I need the length rule first. The negative example has seven elements, so I will assume equal-length straights with a given k, or a shared length of at least 2 if you prefer. A minimum length of 3 would make that example true."
4. "The smallest remaining value cannot be in the middle of a straight. So all its copies start straights of length k, and I subtract its count from the next k keys in one step."
5. "After a sort of the distinct keys, this runs in $O(n + u \log u)$, because each straight start removes at least k elements. If needed, I can drop the sort by finding run starts with a hash map."
6. "I will test the empty array, a single value, tied counts, k equal to 1, large values, and both reported examples."
