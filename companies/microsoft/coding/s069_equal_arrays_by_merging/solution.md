# s069: Solution

**Clarifying questions:**

- Are all values positive? The source says yes, and the simple method depends on it.
- May I merge in both arrays, and may I merge a block that already holds merged values? Yes to both.
- What do I return when the arrays cannot match? I return `-1`.
- How large are the inputs? Each array has up to $2 \cdot 10^5$ values of up to $10^9$, so sums reach $2 \cdot 10^{14}$.

**Brute force:** Merging blocks, even repeatedly, only cuts an array into consecutive segments and replaces each segment with its sum. An array of length $n$ has $2^{n-1}$ such cuttings. I can list every result for both arrays and take the longest one they share. This costs about $O(n 2^n + m 2^m)$ time, so it works only for tiny inputs. The tests use this idea by applying the operation directly.

**Optimal approach:** Think of each array as a ruler that starts at 0. The marks on the ruler are the prefix sums. A merge erases marks strictly inside the ruler, and it never moves a mark or adds one. Two arrays are identical exactly when their rulers have the same marks. So the best result keeps every mark that both rulers share, and the answer is the number of shared prefix sums, without the starting 0.

The end of the ruler is the total sum, and it cannot be erased. If the totals differ, the answer is `-1`. If they are equal, both arrays can at least shrink to one element, so the answer is at least 1.

Two pointers count the shared marks without storing them:

1. Return `-1` when the totals differ.
2. Open a segment in each array with its next element.
3. While the two segment sums differ, add the next element to the smaller one.
4. When the sums match, count one segment and go back to step 2.

For `[1, 2, 3]` and `[3, 1, 2]`, the open sums are 1 and 3. The first side adds 2 and reaches 3, so one segment closes. Then the sums are 3 and 1. The second side adds 2 and reaches 3, so the second segment closes. The answer is 2.

**Why it is optimal:**

*No longer answer exists.* Suppose both arrays become some array $C$ of length $k$. Every prefix sum of $C$ is a prefix sum of $A$ and also of $B$. The values are positive, so these $k$ prefix sums are all different and all above 0. So $k$ is at most the number of shared positive prefix sums.

*The bound is reached.* Cut both arrays at every shared prefix sum. Matching segments have equal sums, because each sum is the difference of two neighboring shared marks. The last mark is the total, so nothing is left over.

*The pointers find every shared mark.* Suppose one side is at mark $x$ and the other side is at mark $y > x$. The other side moved to $y$ from its previous mark only because that mark was below $x$ or below an earlier mark of the first side, or because it matched an earlier mark. In each case the previous mark is below $x$. So the other ruler has no mark at $x$, and it is safe to move the smaller side forward.

*The time cannot be better than linear in the worst case.* Take two arrays that match and stay below the value limit. If a method skips one element, that element could be larger by 1. The totals would then differ, and the answer would change to `-1`. So a correct method must read all $n + m$ values on such an input.

**Complexity:** The time is $O(n + m)$, because each element is added to a segment once. The extra space is $O(1)$ beyond the input.

**Variants:**

1. **Return the array:** Walk the two lists of prefix sums together. At each shared mark, append the distance from the last shared mark. The time is $O(n + m)$, and the space is only the output.
2. **Zeros allowed:** A zero repeats a mark. If a mark appears $p$ times in $A$ and $q$ times in $B$, at most $\min(p, q)$ copies can be paired. Equal marks sit next to each other when values are not negative, so all these pairs fit in order. Sum the minimums over all marks, including the starting 0, and subtract 1. The time is $O(n + m)$ on average and the space is $O(n + m)$.
3. **Any integers:** The prefix sums may now go down, so a shared value may appear in a different order in each array. We need pairs of equal prefix sums whose positions increase in both arrays. That is the longest common subsequence of the two prefix-sum lists. Both lists start with 0 and end with the total, so some longest one uses both ends. The answer is its length minus 1. The time is $O(nm)$ and the space is $O(m)$.
4. **Many arrays:** Intersect the sets of prefix sums of all the arrays. The time is linear in the total number of elements on average. The extra space is linear in the length of the first array, because the shared set only shrinks.

**Follow-ups:**

1. **Prove the method:** Use the ruler argument above. Shared marks give an upper bound, and cutting at all of them reaches it.
2. **Zeros and negative values:** Take `[3, 0]` and `[0, 3]`, where the right answer is 1. The base loop closes a segment at 3 and then has a leftover zero in the first array with no partner, so the code would read past the end of the second array. A zero can join the segment on either side, and variant 2 handles this by counting copies of each mark. With negative values, adding to the smaller side may make it smaller still, so variant 3 needs dynamic programming.
3. **Streams:** Keep only the two open sums and the count, and read from the side with the smaller sum. The totals are not known in advance, so drop the first check. If one stream ends while its sum is smaller, or if one stream has elements left after the last match, the answer is `-1`. The memory stays $O(1)$ apart from read buffers.
4. **Number types:** A sum can reach $2 \cdot 10^{14}$, which is above the 32-bit limit of about $2.1 \cdot 10^9$. In C++, use `long long` for the running sums and also for the start value of `std::accumulate`, because the type of that start value sets the type of the result. In Java, use `long`. Python integers do not overflow.
5. **Number of operations:** Each final segment that covers two or more original elements needs at least one operation, and one is enough. One operation touches one block, so it cannot serve two final segments. The count is the number of segments longer than one element in $A$ plus the same number in $B$.

**Pitfalls:**

- Checking only that one pointer reached the end. `[1, 2]` and `[1, 2, 3]` agree on every mark of the first array, but the answer is `-1`.
- Returning `0` when the totals differ. The task asks for `-1`.
- Sorting the arrays or comparing them as sets of values. The operation works on neighbors, so the order of the elements matters.
- Using 32-bit sums in C++ or Java.
- Using the base method on input with zeros or negative values without saying so.

**How to say it in the interview:**

1. "Repeated merges only cut the array into consecutive segments, so I will reason about the cut points."
2. "A cut point is a prefix sum. Merging can erase one, but it cannot create or move one."
3. "So the answer is the number of prefix sums that both arrays share, and the totals must match or I return -1."
4. "Values are positive, so prefix sums increase. I can use two pointers and extend the smaller sum until they meet."
5. "I will trace `[1, 2, 3]` and `[3, 1, 2]`. The segments close at 3 and at 6, so the answer is 2."
6. "This takes $O(n + m)$ time and $O(1)$ extra space, and I would use 64-bit sums in C++."
