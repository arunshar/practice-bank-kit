# Solution b083: Subarray with the largest min plus max

**Clarifying questions:**

- Must the subarray hold at least 2 elements? The problem says yes, and I confirm it first. With length 1 allowed, one element scores twice its own value, so the answer would be twice the largest value. For `[5, 12, 9, 6, 4]` that is 24 in place of 21.
- Do you want the score or the subarray? The source signature returns one integer, so I return the score. Variant 1 returns the indices.
- What should happen with fewer than 2 elements? I raise `ValueError`.
- Are all values positive? The problem says yes, but my method does not depend on it.

**Brute force:** Fix each start index and extend the end to the right. Keep a running minimum and a running maximum, and record their sum once the subarray holds 2 elements. This takes $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Return the largest sum of two neighboring elements.

The key insight is that a longer subarray never beats the best pair inside it. Take any allowed subarray with minimum $m$ and maximum $M$. Stand on an element equal to $M$. The subarray has at least 2 elements, so this element has a neighbor $y$ inside the subarray. Every element there is at least $m$, so $y \ge m$. The pair scores $M + y \ge M + m$.

The score of a pair is just the sum of its two elements, because one is the minimum and the other is the maximum. A pair is also an allowed subarray. The best pair is therefore the best subarray, and one pass over the neighbors finds it.

For the source example `[5, 12, 9, 6, 4]`, the neighbor sums are 17, 21, 15 and 10, so the answer is 21.

Here is the trace for `[9, 1, 1, 8, 7]`. The neighbor sums are 10, 2, 9 and 15, so the answer is 15.

**Why it is optimal:** Every correct deterministic algorithm must read all $n$ values when $n \ge 2$. Suppose that it skips one value on the input where every value is 1. The correct answer there is 2. If the skipped value were 2, a pair that holds it would score 3. The algorithm sees the same data in both cases, so it is wrong on one of them. This gives an $\Omega(n)$ bound, and the single pass matches it.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$.

**Variants:**

1. **Return the location:** Remember the start index whenever the sum strictly improves. The strict comparison keeps the leftmost pair. The time stays $O(n)$.
2. **Length at least K:** The same argument shows that only windows of exactly $K$ elements matter. Take a longer subarray and keep a window of $K$ elements around its maximum. The maximum stays the same and the minimum cannot fall. Two monotonic deques then give the minimum and maximum of each window. Each index enters and leaves each deque at most once, so the time is $O(n)$ and the space is $O(K)$.
3. **Product:** The best neighbor product is the answer for all integers. Take a subarray with minimum $m$ and maximum $M$.
   - If $m \ge 0$, the pair around $M$ scores at least $M \cdot m$, as before.
   - If $M < 0$, use the pair around $m$. Its other element $y$ satisfies $y \le M < 0$, so $m \cdot y \ge m \cdot M$.
   - If $m < 0 \le M$, the score $m \cdot M$ is zero or negative. Two elements with the same sign, or with a zero, have a product of at least 0. Two elements with opposite signs have sizes of at most $M$ and $|m|$, so their product is at least $m \cdot M$. Any pair inside is good enough.
4. **Smallest score:** Use the mirror argument. The neighbor of the minimum is at most $M$, so the pair around the minimum scores at most $m + M$. The answer is the smallest neighbor sum.
5. **Range queries with updates:** Store the $n - 1$ neighbor sums in a segment tree that keeps maximums. A query on `[left, right]` is the maximum of the sums at positions `left` to `right - 1`. An update to index $i$ changes at most two sums, at $i - 1$ and $i$. The build takes $O(n)$, and each query or update takes $O(\log n)$. The code is iterative, so it has no recursion limit. Without updates, a sparse table answers each query in $O(1)$ after an $O(n \log n)$ build.

**Follow-ups:**

1. **Negative values:** Yes, the method still works. The proof uses only $y \ge m$ and never uses the sign of a value. One coding detail matters: do not start the best score at 0, because every score may be negative.
2. **Streaming:** Keep the previous value and the best sum so far. Each new value forms one new pair with the previous value. This takes $O(1)$ memory, and `largest_min_max_sum` already accepts a generator.
3. **Maximum length:** Nothing changes while the limit is at least 2, because the best pair is still allowed.
4. **Any elements:** The answer is the sum of the two largest values, with duplicates counted separately. The minimum of a choice of 2 or more elements is at most the second largest value, and its maximum is at most the largest value. One pass finds both values.
5. **Maximum minus minimum:** The largest difference comes from the whole array, because adding elements can only widen the range. The smallest difference comes from two neighbors, because a pair inside a subarray cannot have a wider range. The pair argument for the largest score needs a score that does not fall when the minimum rises. The sum has this property, and the difference does not.
6. **Circular array:** Also check the pair made of the last and the first element. The proof is the same, because each element of a circular subarray of length 2 or more has a neighbor inside it.
7. **Several machines:** Give each machine one block plus the first element of the next block, so that no pair is lost at a border. Each machine returns its best sum, and the coordinator takes the maximum.
8. **The spoken proof:** "Take any subarray with at least two elements, and look at its maximum. The maximum has a neighbor inside the subarray, and that neighbor is at least the minimum. So the pair of the two scores at least the minimum plus the maximum. Every subarray is matched or beaten by some pair of neighbors, so checking the pairs is enough."

**Practice target (from the source):** Write the one-pass loop in less than five minutes, and keep both elements of the current pair in named variables. The wider lesson is a question to ask about every subarray task: can a small piece of the subarray match the score of the whole? When it can, only the smallest allowed pieces need a check, as variant 2 shows for length $K$.

**Pitfalls:**

- Do not shorten the proof to "extending a subarray never helps". That sentence is false for one fixed pair. The pair `[1, 1]` scores 2, and extending it to `[1, 1, 8]` gives 9. The true claim is that some other pair inside the longer subarray does at least as well, and here it is `[1, 8]` with 9.
- Do not skip the question about the length. The source warns that a single element scores twice its value and changes the answer.
- A sliding window with a grow and shrink rule is not needed. The two pointers tag can push you toward one.
- The best subarray does not need to hold the largest value of the array. In `[9, 1, 1, 8, 7]`, the 9 has only a weak neighbor.
- Sorting destroys the neighbor relation, so it solves follow-up 4 and gives wrong answers to the base problem.
- Starting the best score at 0 hides the case with too few elements and breaks on negative values.
- For length at least $K$, do not reuse the pair answer. For `[9, 1, 1, 8, 7]` and $K = 3$, the answer is 10, while the best pair scores 15.
- In Python, a negative index reads from the end of a list without an error. The range query class checks its indices for this reason.

**How to say it in the interview:**

1. "I will confirm that the length is at least 2 and that I return only the score. For fewer than 2 elements I will raise an error."
2. "The brute force extends every start with a running minimum and maximum. It takes $O(n^2)$ time."
3. "Now I look at the maximum of any subarray. Its neighbor inside is at least the minimum, so that pair scores at least as much as the whole subarray. That is the whole proof."
4. "So I need only the largest neighbor sum. That is one pass with constant space, and I must read every value anyway."
5. "I will write the loop and trace your example `[5, 12, 9, 6, 4]`. The sums are 17, 21, 15 and 10, so the answer is 21."
6. "If the minimum length becomes $K$, the same argument leaves only windows of exactly $K$ elements, and two monotonic deques handle them in $O(n)$."
