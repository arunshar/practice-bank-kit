# f023 solution: Closest person and cake in a ternary array

The related page for f003 in the source suggests the one-pass scan, the assignment table and the example where the two objectives differ. The one-dimensional code is adapted from the f003 entry of this bank. The uniqueness check, the proofs and follow-ups 3 to 6 are mine.

**Clarifying questions:**

- What should I return when there is no person or no cake? I assume `-1`.
- Is the distance the difference between the indices? I assume so, so touching cells have distance 1.
- Do you want only the distance, or also the pair? I assume only the distance.
- In the follow-up, do we stop when one kind runs out? I assume so.
- In the follow-up, do you want the closest pair each time, or the smallest total? The card says the closest pair each time.

**Brute force:** Collect the indices of the $P$ people and the $Q$ cakes, and compare every person with every cake. This takes $O(n + PQ)$ time, which can reach $O(n^2)$, and $O(P + Q)$ memory. For the follow-up, repeating this search after each removal takes $O(n + PQ \cdot \min(P, Q))$ time.

**Optimal approach:** I scan the line once and remember two numbers, the latest person index and the latest cake index.

The key insight is that each pair has a right end. When I stand on a cake, the best partner on its left is the latest person, because every earlier person is farther away. The same holds for a person and the latest cake. So each cell needs one comparison, and I keep the smallest distance.

Induction shows that this is correct. Suppose that the stored value is the best over all pairs in the first $k$ cells. A new pair in the first $k + 1$ cells must use the new cell as its right end, and I compare that cell with its nearest partner on the left.

For `[0, 1, 0, 0, 2, 0, 1]`, the cake at 4 meets the person at 1 and gives 3. The person at 6 then meets the cake at 4 and gives 2.

**Why it is optimal:** Take a line that holds one person and is otherwise empty, so the answer is `-1`. Suppose that an algorithm skips one of the empty cells. If that cell held a cake, the correct answer would change, and the algorithm could not notice. So every correct algorithm reads at least $n - 1$ cells of this line, and the $O(n)$ time matches that bound. The extra memory is constant.

**Complexity:** Here $n$ is the length of the line, $P$ is the number of people, $Q$ is the number of cakes, and $m = P + Q$.

| Function | Time | Extra memory |
|---|---|---|
| `closest_person_cake` | $O(n)$ | $O(1)$ |
| `nearest_opposite_distances` | $O(n)$ | $O(1)$ besides the output |
| `closest_pairs_first`, `closest_pairs_total`, `closest_pair_is_always_unique` | $O(n + m \log m)$ | $O(m)$ |
| `best_assignment`, `assigned_cake` | $O(n + PQ)$ | $O(m + PQ)$ |

**Variants:**

1. **Nearest opposite:** One pass from the left is not enough here, because the nearest opposite may lie on the right. I run the same scan in both directions and keep the smaller distance for each cell.
2. **Smallest total:** Sort the people $p_1 < p_2 < \dots$ and the cakes $c_1 < c_2 < \dots$ by index. For two people and two cakes, the pairs $(p_1, c_1)$ and $(p_2, c_2)$ cost no more than the crossed pairs. So I can uncross any best assignment without raising its total. Let $dp[i][j]$ be the smallest total for the first $i$ people with the first $j$ cakes. Cake $j$ is either skipped or given to person $i$:

   $$dp[i][j] = \min(dp[i][j-1],\; dp[i-1][j-1] + |p_i - c_j|)$$

   The base is $dp[0][j] = 0$, and $dp[i][j]$ is infinite when $i > j$. I walk back from the last person to recover the cakes. I skip a cake whenever that costs nothing, which gives the stated tie rule. If only the total is needed, one row of the table is enough. The table is not the fastest known method. A left-to-right scan with heaps that can undo earlier choices solves this problem in $O(n + m \log m)$ time, but it is much harder to explain in an interview.
3. **Cake of one person:** I build the assignment of variant 2 and look up the person. I check the index first, because Python accepts `-1` and would silently read the last cell.

**Follow-ups:**

1. **Match the closest pair again and again:** The closest remaining pair is always next to each other among the remaining people and cakes. To see this, suppose that other people or cakes remain between a person and a cake. The kind must change somewhere between the two ends, and that change is a strictly closer pair.

   So I put only the neighboring pairs of different kinds in a heap. I pop the closest one and add its distance. Its two outer neighbors now stand next to each other, so I link them, and I push them as a new pair when their kinds differ. Two maps, `before` and `after`, hold the links. An entry is old when one of its members has already left, and I skip it.

   The first heap has at most $m - 1$ entries, and each match adds at most one, so the heap work is $O(m \log m)$. For people `[4, 8, 19]` and cakes `[0, 7, 14]`, the pairs are `(8, 7)`, `(4, 0)` and `(19, 14)`, and the total is $1 + 4 + 5 = 10$.

   The heap is not the best possible bound. Every distance is below $n$, and a new pair is wider than the pair that it surrounds. So I could keep one list per distance and go through the distances from 1 upward. This takes $O(n)$ time when the closest pair is always unique. I code the heap because it is easier to explain and also gives the tie order.
2. **Which objective:** Taking the closest pair each time does not always give the smallest total. With people `[0, 3]` and cakes `[2, 5]`, it takes `(3, 2)` for 1 and leaves `(0, 5)` for 5, so the total is 6. The pairs `(0, 2)` and `(3, 5)` cost 4. I say this example aloud and ask which objective is meant.
3. **Check the promise:** I run the same matching. After I pop a valid pair, I remove old entries from the top of the heap and look at the next one. If it has the same distance, the step has a tie. Tied pairs are also neighbors, by the argument in follow-up 1, so the heap holds all of them. When the promise is broken, the total can depend on the choice. For `[1, 2, 1, 0, 0, 2]`, the cake at 1 is equally close to both people. Taking person 0 gives a total of 4, and taking person 2 gives 6.
4. **Streaming input:** The scan already works this way. I store the latest person, the latest cake, the best distance and the number of cells seen. The best distance never grows, so each report is final for the cells so far.
5. **Large input:** Each block returns its first and last person, its first and last cake, and its best inner distance, all with global indices. To join two neighboring blocks, I take the smaller inner distance. I also compare the last person of the left block with the first cake of the right block, and the last cake with the first person. This join is associative, so the blocks can be combined in a tree.
6. **Circular line:** The distance becomes $\min(d, n - d)$, where $d$ is the difference between the indices. I scan the line twice in a row, with indices from $0$ to $2n - 1$. The latest index of the other kind then also covers the pairs that cross the end. The result is still found in $O(n)$ time.

**Pitfalls:**

- Index 0 is valid, so a test such as `if last_cake:` fails when the cake is at index 0. I compare with `-1`.
- Resetting both indices after a match loses pairs, because the same person can be the best partner of a later cake.
- In the follow-up, a pair that is not adjacent at first can become adjacent after a removal. Sorting only the first neighboring pairs misses it.
- Old heap entries must be skipped, or one person receives two cakes.
- Removing cells from the list with `del` shifts the indices and changes the distances.
- A single scan that matches each person with the latest free cake does not follow the closest-first order.

**How to say it in the interview:**

1. "I return the smallest index difference between a 1 and a 2, and -1 when one kind is missing. Is that what you want?"
2. "Comparing all pairs is quadratic. Each pair has a right end, and its best partner is the latest cell of the other kind, so one pass is enough."
3. "I keep two indices and the best distance. That is linear time and constant memory."
4. "I will test a pair at the two ends, touching cells, a missing kind and an empty list."
5. "For the follow-up, the closest pair is always adjacent among the remaining people and cakes. I use a heap of adjacent pairs and link the outer neighbors after each match."
6. "This rule does not always give the smallest total. If you want the smallest total, I would use a table over the sorted people and cakes."
