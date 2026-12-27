# a112 solution: Sort error codes by frequency, then value

Let $n$ be the length of the list, and let $d$ be the number of distinct codes, so $d \le n$.

**Clarifying questions:**

- Do you want every occurrence back, or each code once? The source says that duplicates stay.
- Does the smaller code win a tie by numeric value? The source says yes.
- Can codes be negative, and is there a known maximum? A small known range allows a linear-time method.
- May I return a new list, or must I change the input? I return a new list.
- Can the list be empty? I return an empty list.

**Brute force:** Repeatedly scan the remaining codes for the one that should come next, and recount its frequency on each comparison. There are $O(n^2)$ comparisons, and each recount costs $O(n)$, so the total is $O(n^3)$ time. Counting once first reduces this to $O(n^2)$.

**Optimal approach:** Count every code in one pass with a hash map. Then sort the distinct codes by the pair (frequency, code), and write each code as many times as it was counted.

The key insight is that all copies of one code have the same pair. They must end up next to each other, so sorting the copies separately is wasted work. Python compares pairs from left to right, so the frequency decides first and the code decides ties.

For `[8, 5, 8, 5, 2]`, the counts are 8:2, 5:2 and 2:1. The sorted pairs are (1, 2), (2, 5) and (2, 8). The output is `[2, 5, 5, 8, 8]`.

A shorter version is also correct. It is `sorted(codes, key=lambda c: (counts[c], c))`, and it takes $O(n \log n)$ time because it sorts all $n$ items.

**Why it is optimal:** Every algorithm must read all $n$ codes, because one unread code can change the output. This gives $\Omega(n)$.

For the sorting part, take an input where every code is different. All frequencies are 1, so the output is the codes in increasing order. Assume that the algorithm learns about order only through comparisons. Hashing tells it which codes are equal, and here it learns only that none are. There are $d!$ possible orders, and each comparison has two outcomes, so it needs at least $\log_2(d!) = \Omega(d \log d)$ comparisons in the worst case. The method matches both bounds in expected time.

This bound does not cover algorithms that use codes as array indices. Variant 3 is one of those, and it runs in linear time when the range is small.

**Complexity:**

| Method | Time | Extra space, without the output |
|---|---|---|
| Count, then sort distinct codes | $O(n + d \log d)$ expected | $O(d)$ |
| Count, then sort every item | $O(n \log n)$ expected | $O(n)$ |
| Known range from 0 to $M$ | $O(n + M)$ worst case | $O(n + M)$, because the highest frequency can reach $n$ |

The word "expected" is there because hash map operations take constant time on average.

**Variants:**

1. **Most frequent first:** Sort by (negative frequency, code). Using `reverse=True` on the base key is wrong, because it also puts the larger code first on ties.
2. **Ties by first appearance:** A Python `Counter` remembers the order in which codes were first added, and `sorted` is stable. Sorting the distinct codes by frequency alone therefore keeps tied codes in order of arrival. In a language with an unordered hash map, store the first index and use it as the second part of the key.
3. **Known small range:** Count into an array of size $M + 1$. Scan the array from code 0 upward, and append each code to a group for its frequency. Each group is already sorted by value, so reading the groups from low to high frequency gives the answer without comparisons between codes. The highest frequency is at most $n$, so there are at most $n + 1$ groups. This method is a poor choice when $M$ is much larger than $n$.

**Follow-ups:**

1. **Time that depends on the distinct codes:** This is possible. Sorting only the distinct codes gives $O(n + d \log d)$. A service often has a few hundred distinct codes and millions of log lines, so the counting pass then dominates.
2. **Codes that keep arriving:** Keep the hash map of counts and update it in $O(1)$ expected time per code. If reads are rare, sort the distinct codes on each read in $O(d \log d)$. If reads are frequent, also keep a balanced search tree of (frequency, code) pairs. Each new code removes its old pair and inserts the new one in $O(\log d)$, and a read walks the tree in order. I would also ask whether the dashboard needs a time window, because old events must then be subtracted.
3. **A log too large for one machine:** Count on each machine first and send only (code, count) pairs. Route the pairs by a hash of the code so that one reducer adds up all counts for a code. If the distinct codes fit in memory, one machine sorts the totals. If they do not, sort the totals with an external or range-partitioned sort on (frequency, code). The output can stay as (code, count) pairs, because writing every copy adds size and no information.
4. **Only the $k$ rarest codes:** Count as before, then keep a max-heap of size $k$ over the pairs. This takes $O(n + d \log k)$ expected time. In Python, `heapq.nsmallest(k, counts, key=...)` does this. The counting pass must finish first, because a code that looks rare now can become common later.

**Pitfalls:**

- Sorting all items by frequency alone leaves tied codes in input order. With `[8, 5, 8, 5]`, the result is `[8, 5, 8, 5]`, which breaks both the grouping and the tie rule.
- Calling `codes.count(c)` inside the sort key takes $O(n)$ for each item, so the total becomes $O(n^2)$.
- Returning each code once loses the duplicates that the problem keeps.
- A Java or C++ comparator that returns `a - b` can overflow for large codes of opposite sign. Use `Integer.compare(a, b)` in Java and `a < b` in C++.
- In variant 3, code -1 would update the last cell of a Python list without an error. The code checks the range first.

**How to say it in the interview:**

1. "I will confirm the rules first. Rare codes come first, the smaller code wins a tie, and every duplicate stays."
2. "All copies of a code share one frequency, so they form a block. I only need to order the distinct codes."
3. "I count with a hash map, sort the distinct codes by frequency and then value, and write each code out by its count."
4. "This takes n plus d log d expected time and order d extra space, where d is the number of distinct codes."
5. "I will trace 8, 5, 8, 5, 2 by hand. Code 2 occurs once, and 5 and 8 tie at two, so I get 2, 5, 5, 8, 8. I will also check the empty list."
6. "If the codes have a small known range, I can replace the sort with counting arrays and get linear time."
