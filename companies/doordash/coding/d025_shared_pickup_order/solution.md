# d025 solution: Longest shared pickup order for two drivers

The source says that this is the classic longest common subsequence problem, with the sequence itself as the answer. It suggests practicing LeetCode 1143 and adding the step that rebuilds the list. It gives no examples, so every example here is mine. It advises writing the table and the walk that reads out the list in under 25 minutes, so that time is left for a production-style follow-up.

The source builds its table over prefixes and walks backward from the last cell. I build mine over suffixes and walk forward. Both find the same length in the same time and space, but they can break a tie differently.

**Clarifying questions:**

- Do you want the list of stops or only its length? The source asks for the list, and this decides how much of the table I keep.
- If several lists tie, which one should I return? I propose the one whose stops come earliest in the first list.
- Can one list repeat a restaurant? I allow it, and a promise of no repeats would permit a faster method.
- May the car skip restaurants between two stops? The source says yes in effect, because it asks for a subsequence. I still confirm it on a small example.
- How long are the lists? With a few thousand stops, a full table fits in memory.

**Brute force:** Try every subset of the first list, from the largest size down, and check whether it appears in order in the second list. With list lengths $n$ and $m$ there are $2^n$ subsets, and one check takes $O(n + m)$ time. The total is $O(2^n (n + m))$.

**Optimal approach:** Use dynamic programming over the remaining parts of both lists. Let $L[i][j]$ be the best length when the car may still use `first[i:]` and `second[j:]`.

- If `first[i] == second[j]`, then $L[i][j] = 1 + L[i+1][j+1]$.
- Otherwise $L[i][j] = \max(L[i+1][j],\ L[i][j+1])$.
- If either part is empty, the value is 0.

The key insight is that the past does not matter. Once the car has passed position $i$ in one list and $j$ in the other, only the two remaining parts decide the best future. There are only $(n+1)(m+1)$ such pairs, although there are $2^n$ subsets.

The code fills the table from the ends of the lists back to the start. It then walks forward from $(0, 0)$ to read out the stops:

1. If the two names match, take the stop and move both positions.
2. If skipping in the second list keeps the value, skip there.
3. Otherwise skip in the first list.

Here is the table for `first = [A, B, A, C]` and `second = [A, A, C, B]`.

| | A | A | C | B | end |
|---|---|---|---|---|---|
| **A** | 3 | 2 | 1 | 1 | 0 |
| **B** | 2 | 2 | 1 | 1 | 0 |
| **A** | 2 | 2 | 1 | 0 | 0 |
| **C** | 1 | 1 | 1 | 0 | 0 |
| **end** | 0 | 0 | 0 | 0 | 0 |

The walk starts at 3 and takes A. At B against A the value is 2. Skipping in the second list would drop it to 1, so the walk skips B in the first list. It then takes A and C, and the answer is `[A, A, C]`.

**Why it is correct:** Suppose the first two names match. Take any best answer for the two parts. If it uses neither of these two entries, adding the stop in front makes it longer, which contradicts that it was best. If it uses one or both, its first stop has this same name, so that stop can move to the two front entries without blocking a later stop. Taking the match is therefore safe. If the names differ, the two entries cannot form one stop together, so at least one is unused and dropping it loses nothing.

**Why it is optimal:** I can prove a simple bound and cite a stronger one.

- When the lists are the same, every entry must be read. If an algorithm skips one entry, that entry could be a new name, and then the full list would no longer be the answer. This gives $\Omega(n + m)$.
- A known result says that an $O(n^{2 - \varepsilon})$ algorithm for two lists of length $n$, for any fixed $\varepsilon > 0$, would break the Strong Exponential Time Hypothesis. This is a widely used but unproven assumption. It is a good reason to stop looking for a much faster general method.

Special inputs can be faster, and variant 3 shows one.

**Complexity:** The time is $O(nm)$ and the space is $O(nm)$, counting a name comparison as one step. The walk adds $O(n + m)$. Two lists of 2,000 stops need about 4 million cells. For long names, map each name to an integer first, so that each comparison is cheap.

**Variants:**

1. **Count only:** Each row depends only on the row next to it, so one row and one saved diagonal value are enough. Put the shorter list across the row. The time is $O(nm)$ and the extra space is $O(\min(n, m))$.
2. **Full list with little memory:** This is Hirschberg's method. Cut the longer list in half. Compute one row for the first half going forward and one row for the second half going backward. The best cut of the shorter list is where the two values have the largest sum. Then solve the two smaller problems. The areas of the subproblems at each level add up to about half of the level above, so the total work is about $nm(1 + \frac12 + \frac14 + \dots)$, which is close to $2nm$. The time is $O(nm)$. The extra space is $O(\min(n, m))$ for the rows plus $O(\log \max(n, m))$ for the recursion, which is far from Python's limit.
3. **No repeats, long lists:** Replace each shared name in the first list with its position in the second list. A valid list of stops is now an increasing run of positions with gaps, so the task becomes the longest increasing subsequence. For `[Taco, Sushi, Pizza, Curry, Bagel]` the positions are `[1, 0, 3, 2, 4]`. The code goes from right to left and stores the best length that starts at each stop. Binary search makes each step $O(\log s)$ for $s$ shared names. The time is $O(n + m + s \log s)$ and the space is $O(n + m)$.
4. **Every best answer:** Use the same table. From each state, look at each shared name in sorted order and jump to its next copy in both lists. Keep the step only if one plus the value after it equals the current value. Every kept step leads to a full answer, so there are no dead ends. Each order of names is made exactly once, because a state has one step per name. The number of answers can be exponential. With 40 swapped pairs there are $2^{40}$ of them, and this is why the function takes a limit. With $k$ shared names and answer length $r$, each answer costs $O(r k \log(n + m))$ time after the table is built.
5. **More drivers:** Say that X can come before Y when X is earlier than Y in every list. With no repeats, the answer is the longest chain under this rule. For $d$ drivers and $s$ shared names, testing all pairs takes $O(d s^2)$ time. With repeats, a table with one dimension per driver works, but its size is the product of all the lengths. That general problem is NP-hard when the number of lists is part of the input.
6. **Nothing skipped:** A run that ends at `first[i]` and `second[j]` is one longer than the run that ends one place earlier in both lists, if the two names match. Otherwise it has length 0. Keep one row of these lengths, and remember the best length and where it ends in `first`. Replace the best only when a run is strictly longer, so the earliest one wins a tie. The time is $O(nm)$ and the extra space is $O(m)$, plus the returned list.

**Follow-ups:**

1. **Proof:** I use the argument under "Why it is correct" and then induction on the total length of the two remaining parts. In tests I also compare against the brute force on small random lists, and I check that the result follows both lists.
2. **Ties:** The walk tries to skip in the second list first. This keeps `first[i]` available for as long as a best answer can still use it, so the walk drops `first[i]` only when no best answer from the current state uses it. Moving forward in the second list also cannot hide an earlier choice. Suppose the walk has just dropped `first[i]`, and `first[i+1]` had an earlier match that is now behind the walk. If `first[i+1]` can no longer be part of a best answer, the parts after it still hold a full best answer. Adding the earlier match in front would then beat the maximum, which is a contradiction. The result is the earliest list of positions in the first list. Swapping the two skip tests breaks this rule but keeps the length right.
3. **Values:** Give each name a value of at least 0. Replace the 1 in the match case with the value of that stop. The value must depend only on the restaurant, so both entries agree. The same proof and the same complexity hold. If the value depends on the entry in each list, a match is no longer sure to be the best move, so take the maximum of all three choices. That form also handles negative values.
4. **Visit everything:** This is the shortest common supersequence. If each shared stop is written once and all the others are kept, the length is $n + m - L[0][0]$. It cannot be shorter, because the entries that serve both lists at once form a shared order, and that has at most $L[0][0]$ stops. Walk the same table and also write out each name that is skipped. This treats a name that the lists place in conflicting orders as two visits.
5. **No skipping:** This is the longest common substring. A cell becomes $1 + L[i+1][j+1]$ on a match and 0 otherwise, and the answer is the largest cell anywhere in the table. The time stays $O(nm)$. A suffix automaton or suffix array does better for long lists.
6. **Different spellings:** Match on a stable restaurant id and not on the display name. If there is no id, build one mapping step in front that cleans the names and resolves them to ids, and test that step on its own. Fuzzy equality inside the table is risky, because A may match B and B may match C while A does not match C.
7. **One more stop:** Use a table over prefixes instead of suffixes. A new stop at the end of the first list then adds one row, which costs $O(m)$ and needs only the previous last row for the length. My suffix table suits a new stop at the start of a list. Storing the prefix table allows the list itself to be read by walking backward.
8. **Less memory:** The full table uses $O(nm)$ space. Each row needs only its neighbor, so two rows, or one row and one saved value, give the length in $O(\min(n, m))$ extra space. The cost is that the simple walk no longer has the cells it reads. If the list is still needed, I use Hirschberg's method from variant 2. It keeps the time at $O(nm)$, but it does about twice the work and the code is longer.
9. **Shipping it:** The source gives no details, so this is my plan. I validate both lists and match on restaurant ids. I set a size limit, because the time grows with $nm$, and I reject or queue larger requests. I strip the matching start and end of the two lists before building the table, which saves time on similar routes. This keeps the answer under my tie rule. Every best list then ends with the stripped last stop, so the best lists keep the same order among themselves. I record list lengths, latency and empty results, and I keep the brute-force comparison in the tests.

**Pitfalls:**

- Taking the set of shared names and sorting it by the first list ignores the order of the second list.
- A greedy pass that takes the next shared name can fail. For `[A, B, C]` and `[B, C, A]` it takes A and stops at one, but `[B, C]` has two.
- Returning the length when the question asks for the list is a common miss.
- Building the table as `[[0] * (m + 1)] * (n + 1)` makes every row the same object.
- Keeping only one row saves memory but loses the information that the simple walk needs.
- A plain recursive version with a cache can pass Python's default recursion limit of 1000 on long lists. The loops here avoid that.
- Joining names into one string mixes up `["AB", "C"]` and `["A", "BC"]`.

**How to say it in the interview:**

1. "I will restate it. I need the longest list of stops that appears in order in both lists, and I may skip restaurants. I return the list itself."
2. "I want to agree on two rules. Can a list repeat a restaurant, and which answer do you want when several tie?"
3. "Trying every subset is exponential. But the best future depends only on where I am in each list, so there are only $n \times m$ situations."
4. "If the two current names match, I take the stop. Otherwise I drop one of the two and keep the better result. I fill the table from the end, then walk from the start to collect the stops."
5. "I will trace a small case with a repeat, then test empty lists, nothing shared, reversed lists and a tie. I will also compare with brute force on small random lists."
6. "Time and space are $O(nm)$. If memory is the problem, I can keep one row for the length or use Hirschberg's method for the list. If names never repeat, I can turn it into a longest increasing subsequence and handle very long lists."
