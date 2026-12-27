# g010: Russian doll envelopes, solution

**Clarifying questions:**

- Is nesting strict in both width and height, or may one side be equal?
- May I rotate an envelope?
- Do you want only the length, or the chain itself?
- How large can n be? (Up to 100000 means $O(n^2)$ is too slow.)
- Can the list be empty, and what should I return then? (I will return 0.)

**Brute force:**

Build a graph with an edge from envelope a to envelope b when a fits in b. This graph has no cycles because fitting is strict. Sort by width, then compute `dp[i] = 1 + max(dp[j])` over all earlier j that fit inside i. This takes $O(n^2)$ time and $O(n)$ space. With n = 100000 it needs about $10^{10}$ steps, so it is too slow.

**Optimal approach:**

Sort envelopes by width ascending. When two widths are equal, sort by height descending. Then find the longest strictly increasing subsequence (LIS) of the heights with the patience-sorting method in $O(n \log n)$.

The sort makes the width condition automatic. Any increasing run of heights moves forward in the sorted order, so widths never decrease along it. The descending tie rule removes the one remaining problem. Two envelopes with the same width appear with heights falling, so a strictly increasing run can never pick both of them. That means every strictly increasing run of heights is a valid chain, and every valid chain appears as such a run.

The LIS step keeps an array `tails`. The entry `tails[k]` is the smallest height that can end an increasing run of length k + 1. For each height x, `bisect_left` finds the first entry that is at least x, and x replaces it, or x extends the array when no such entry exists. Using `bisect_left` keeps the run strictly increasing. The answer is the final length of `tails`.

**Why it is optimal:**

Sorting the input already costs $\Omega(n \log n)$ in the comparison model. LIS also has a known lower bound of $\Omega(n \log n)$ comparisons (Fredman, 1975), and the envelope problem contains LIS as a special case, because the envelopes `[i, a_i]` give exactly the LIS of `a`. So no comparison-based method can beat $O(n \log n)$ in the worst case.

**Complexity:**

The time is $O(n \log n)$ for the sort plus $O(n \log n)$ for the binary searches. The extra space is $O(n)$ for the sorted copy and the `tails` array.

**Variants:**

- **Return the chain:** Keep, for each length, the index of its current tail. When an envelope lands at position k, record the tail at position k - 1 as its parent. At the end, walk parents back from the last tail and reverse the list. The cost stays $O(n \log n)$. The `tails` array alone is not a chain, because later updates overwrite earlier entries with envelopes that come after them.
- **Rotation allowed:** Rewrite each envelope as (short side, long side) and run the base method. If a fits in b under some orientation, it also fits when both are in this form, because the smaller side of a must be below the smaller side of b and the larger side must be below the larger side.
- **Non-strict nesting:** Sort by width ascending and then height ascending, and take the longest non-decreasing run of heights with `bisect_right`. The tie rule flips here, because equal widths are now allowed to chain.
- **Three dimensions:** The sort trick handles only one dimension, so a 2D LIS remains. Use the $O(n^2)$ DP after sorting by the first dimension. A faster $O(n \log^2 n)$ method exists with divide and conquer (CDQ) plus a Fenwick tree, but it is rarely expected in a 40-minute round.
- **Plain LIS:** This is the same `tails` loop on the raw array.
- **Mountain LIS:** Compute `up[i]`, the LIS length ending at i, from the left, and `down[i]` from the right on the reversed array. The answer is the largest `up[i] + down[i] - 1` over peaks where both values are at least 2. This takes $O(n \log n)$.
- **L5 close variant:** The report did not say what changed. Before coding, restate the rule (strict or not, rotation or not, length or chain). Then pick the matching variant above.

**Follow-ups:**

- **Why descending heights on ties:** Take `[6,4]` and `[6,7]`. With ascending ties, the heights read 4 then 7, and the LIS would chain two envelopes of width 6, which is illegal. With descending ties they read 7 then 4, and no increasing run can use both.
- **Why tails is not a chain:** Each `tails[k]` is the best tail for length k + 1 so far, but different entries can come from different runs. Only the length is guaranteed, so parent pointers are needed to rebuild a real chain.
- **Beating n log n:** The lower bound above rules this out for comparison-based methods. With integer keys in a bounded range $[1, U]$, a radix sort plus a van Emde Boas tree for the `tails` searches gives $O(n \log \log U)$, but that is a theoretical point. A Fenwick tree over compressed values is still $O(n \log n)$, so it is a different technique and not a faster one.
- **Streaming input:** The tie rule needs all envelopes of one width together, so a pure stream does not work. If the stream arrives sorted by width, buffer one width group at a time, sort it by height descending, and feed it to the `tails` loop. Memory is then $O(\text{answer} + \text{largest group})$.
- **Why 2D does not extend to 3D:** The sort fixes one dimension and the LIS handles a second. A third dimension needs a dominance query in two dimensions per item, which is why the problem becomes a 2D range-max query or an $O(n^2)$ DP.

**Pitfalls:**

- Sorting heights ascending on ties is the classic bug, and it overcounts on inputs like `[[1,1],[1,2],[1,3]]`.
- Using `bisect_right` in the strict problem lets equal heights chain, which overcounts on `[[1,5],[2,5],[3,5]]`.
- An $O(n^2)$ DP times out at n = 100000.
- Returning `tails` as the chain is wrong for the reconstruction variant.
- The empty list must return 0 and must not index into an empty array.
- Duplicate envelopes must not chain under the strict rule.

**How to say it in the interview:**

1. Restate the rule: both sides strictly smaller, no rotation, each envelope once, and return the length. Ask whether the onsite version changes any of these.
2. Give the $O(n^2)$ DAG DP as the baseline, and say it is too slow for n = 100000.
3. Explain that sorting by width reduces the problem to LIS on heights, and use `[6,4]` and `[6,7]` to show why ties need descending heights.
4. Write the `tails` loop with `bisect_left`, and explain what `tails[k]` means.
5. Walk the example `[[5,4],[6,4],[6,7],[2,3]]`. The sorted order is `[2,3],[5,4],[6,7],[6,4]`, the heights are 3, 4, 7, 4, and the LIS length is 3.
6. State $O(n \log n)$ time and $O(n)$ space, then offer the chain reconstruction or the rotation variant as extensions.

**Source check:** The single reference example in the record gives 3, and the code returns 3. No reference example looked wrong.
