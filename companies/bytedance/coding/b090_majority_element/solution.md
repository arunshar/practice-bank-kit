# b090: Majority element in linear time without sorting, solution

**Clarifying questions:**

1. Does "majority" mean strictly more than $n/2$? I assume yes, so exactly half is not enough.
2. Is a majority promised to exist? The standard form says yes. I still ask, because without the promise I need a second pass.
3. Can the list be empty? I raise `ValueError` in the promised form and return `None` in the other form.
4. Is $O(1)$ extra space required, or is a hash map acceptable?
5. The source calls this a variant without saying what changed. I ask whether the threshold is $n/2$ or $n/k$, and whether the data is a list or a stream.

**Brute force:** For each value, scan the list and count it. This takes $O(n^2)$ time and $O(1)$ extra space. A hash map of counts is the easy improvement. It takes $O(n)$ expected time and $O(n)$ extra space, so it already meets the linear-time request. Say it first, and then improve the space.

**Optimal approach:** Use Boyer-Moore voting. Keep one `candidate` and one counter named `lead`.

- If `lead` is 0, take the current item as the new candidate and set `lead` to 1.
- If the item equals the candidate, add 1 to `lead`.
- Otherwise subtract 1 from `lead`.

The key insight is that you may throw away two different values together. Such a pair holds at most one copy of the majority element. The majority has more copies than all other values combined, so the others run out first. Subtracting 1 is exactly this step, because it pairs the current item with one earlier copy of the candidate.

Here is a trace on `[2,2,1,1,1,2,2]`:

| Item read | Action | Candidate | Lead |
|---|---|---|---|
| 2 | new candidate | 2 | 1 |
| 2 | same value | 2 | 2 |
| 1 | pair removed | 2 | 1 |
| 1 | pair removed | 2 | 0 |
| 1 | new candidate | 1 | 1 |
| 2 | pair removed | 1 | 0 |
| 2 | new candidate | 2 | 1 |

A second pass counts the candidate. It is optional when the promise holds. The code keeps it, so a broken promise raises an error.

**Why it is optimal:** Any deterministic algorithm must read at least $\lceil n/2 \rceil$ items, even with the promise. Suppose it reads fewer. Then at least $\lfloor n/2 \rfloor + 1$ items are unread, and that many equal items form a majority. The unread items could all be $x$ or all be $y$, and the algorithm has seen nothing that separates the two cases. Its answer is wrong in one of them. So $\Omega(n)$ time is needed, and voting takes $O(n)$ time. The extra space is already a constant number of words.

**Complexity:** Let $n$ be the number of items. The hash map costs below are expected costs.

| Function | Time | Extra space without the output |
|---|---|---|
| `majority_element`, `majority_or_none` | $O(n)$ | $O(1)$ |
| `frequent_elements` | $O(n)$ expected | $O(k)$ |
| `majority_fixed_width` | $O(n \cdot bits)$ | $O(1)$ |
| `majority_from_chunks` with $m$ chunks | $O(n + m)$ | $O(1)$, and $O(m)$ words are sent |

**Variants:**

1. **No promise:** The first pass gives the only possible answer, and the second pass counts it. For `[1,2,3]` the first pass ends with candidate 3, which occurs once. The count rejects it.
2. **More than n/k times:** Use the Misra-Gries method, which keeps at most $k-1$ counters. When a new value finds no free counter, drop it together with one copy of each kept value. Each such step removes $k$ different values, so there are at most $n/k$ steps. A value with more than $n/k$ copies loses at most one copy per step, so it still has a counter at the end. A second pass counts the survivors exactly. One removal step costs $O(k)$ and there are at most $n/k$ of them, so the total stays $O(n)$. At most $k-1$ values can pass, because $k$ of them would need more than $n$ positions.
3. **Fixed-width integers:** Look at one bit position at a time. If the majority has a 1 there, more than half of the items have a 1. If it has a 0, fewer than half do. So the majority vote in each position rebuilds the value. The top bit is the sign, so subtract $2^{bits}$ when it is set. Voting is simpler and faster, but this method needs no candidate and it treats the positions independently.
4. **Data in chunks:** Each machine sends its candidate and its lead. Two summaries with the same candidate add their leads. Two summaries with different candidates keep the one with the larger lead and subtract the smaller lead. This is the same pair removal as before, so the invariant still holds. A second round collects the exact count of the one surviving candidate.

**Follow-ups:**

1. **Correctness:** After every step, the items read so far split into pairs of different values, plus `lead` copies of the candidate. Suppose $x$ is the majority and is not the final candidate. Then every copy of $x$ lies in a pair, and each pair holds at most one copy. So $x$ occurs at most $(n - lead)/2 \le n/2$ times, which contradicts the majority. If `lead` ends at 0, the same argument shows that no majority exists.
2. **One pass over a stream:** With the promise, one pass is enough. Without it, one pass in constant space cannot give a certain answer. Take $n$ even and values from a set of $n$ numbers. Let the first half of the stream be any $n/2$ different values, and let the second half be $n/2$ copies of one value $x$. Then $x$ is a majority exactly when it also appeared in the first half. A deterministic algorithm must therefore end the first half in a different memory state for each possible subset. There are $\binom{n}{n/2} \ge 2^{n/2}$ subsets, so it needs at least $n/2$ bits. In practice, I return the candidate and mark it as unverified, or I ask for a second read.
3. **Sorted input:** A majority fills at least $\lfloor n/2 \rfloor + 1$ consecutive positions, so it must cover index $\lfloor n/2 \rfloor$. Take that value, find its first position $f$ with binary search, and check that index $f + \lfloor n/2 \rfloor$ exists and holds the same value. This takes $O(\log n)$ time. With the promise, reading the middle item is enough, so it takes $O(1)$ time.
4. **At least half:** Two values can now both qualify, as in `[1,1,2,2]`. One candidate is not enough. Run the method of variant 2 with $k = 3$, because at least $n/2$ is more than $n/3$. Then keep each survivor whose exact count satisfies $2 \cdot count \ge n$.
5. **Random choice:** Pick a random position, count its value, and repeat until the count passes $n/2$. Each try succeeds with probability above $1/2$, so fewer than 2 tries are expected and the expected time is $O(n)$. The chance that 20 tries all fail is below $2^{-20}$, which is about one in a million. No fixed number of tries is certain to succeed, and the loop does not end if the promise is broken. Voting has neither problem.
6. **Many range queries:** Build a segment tree whose nodes store the summary from variant 4. A query joins $O(\log n)$ nodes to get one candidate. Then use a sorted list of positions for each value, and two binary searches give the exact count inside the range. Building takes $O(n)$ time and space, and each query takes $O(\log n)$ time.

**Pitfalls:**

- The final `lead` is not the count of the candidate, and it is not its margin over the other values. In `[1,2,3]` it is 1 for the value 3.
- Skipping the counting pass is wrong when no majority is promised.
- Using `>=` in the last comparison accepts a value that fills exactly half.
- Checking `value == candidate` before `lead == 0` works only if the code still replaces the candidate at 0. Testing for 0 first avoids the mistake.
- In variant 2, the item that triggers a removal is dropped too. Do not give it a counter after the removal.
- When a counter reaches 0 in variant 2, delete it. A dead entry would block a free place.
- In variant 3, a missing sign step returns 4294967295 where the answer is -1.
- In variant 4, sending only a candidate from each machine loses the lead, and the leads are needed to join summaries.
- Testing the result with `if answer:` treats a majority of 0 as missing. Compare with `None`.

The source gives no example, so there was no source example to check.

**How to say it in the interview:**

1. "Majority means strictly more than half. Is it promised to exist, and can the list be empty?"
2. "A hash map of counts gives linear time and linear space. I can bring the space down to constant."
3. "If I remove two different values together, the majority stays the majority. So I keep one candidate and a counter, and a different value cancels one copy."
4. Write the loop with the `lead == 0` case first, and then write the counting pass. Say that the count is needed only when the promise is missing.
5. Trace `[2,2,1,1,1,2,2]`, where the candidate changes twice. Then name the single item, the exact-half case and `[1,2,3]`.
6. "It takes $O(n)$ time and $O(1)$ extra space. For more than $n/k$ I keep $k-1$ counters, and for split data I join the candidate and lead pairs."
