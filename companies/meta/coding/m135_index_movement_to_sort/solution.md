# m135: Smallest total index movement when an array is sorted (solution)

The source tags this problem as sorting, greedy and array. The source gave no hint and no solution, so the approach below is mine. Both source examples agree with it.

**Clarifying questions:**

- Are there repeated values, and may I choose how to pair them? The statement says yes.
- Do you want only the total, or also where each element goes?
- Are positions counted from 0 or 1? The total is the same either way.
- How large is $n$? At $10^5$ I cannot try pairings one by one.
- Are the values in a small range? That would allow a faster method.

**Brute force:**

Try every permutation of positions, keep those that pair equal values, and take the smallest total. This costs $O(n \cdot n!)$ time and $O(n)$ extra space. It is useful only as a test oracle for very small arrays.

**Optimal approach:**

Each value owns a fixed block of positions in the sorted array. The values therefore do not compete with each other, and I can solve each value alone.

Inside one value, I send the leftmost old copy to the leftmost new slot, the next copy to the next slot, and so on. In code, I sort the positions by their value with a stable sort. A stable sort keeps equal items in their old order. The item at new position $j$ then came from old position `order[j]`, and I add up $|\texttt{order}[j] - j|$.

For `3 1 2 5 4`, the order of old positions is `1, 2, 0, 4, 3`. The distances are $1, 1, 2, 1, 1$, and their sum is 6.

**Why it is optimal:**

Suppose two copies of one value sit at old positions $p < p'$ and go to slots $s > s'$, so their paths cross. Let $f(x) = |x|$. The uncrossed pairing costs $f(p - s') + f(p' - s)$. The crossed pairing costs $f(p - s) + f(p' - s')$.

The two pairs of arguments have the same sum. The value $p - s$ is the smallest of the four and $p' - s'$ is the largest. So the crossed arguments are spread at least as widely as the uncrossed ones. $f$ is convex, so the crossed cost is at least the uncrossed cost.

Uncrossing a pair therefore never raises the total. Each uncrossing reduces the number of crossed pairs, so the process ends at the in-order pairing.

**Is the running time the best possible?** Reading the input needs $\Omega(n)$. Listing every destination needs $\Omega(n \log n)$ comparisons for distinct values, because there are $n!$ possible outputs. That argument does not cover the total alone, and I have not proven a lower bound for it.

**Complexity:**

$O(n \log n)$ time for the sort and $O(n)$ extra space.

**Variants:**

- **Where each element goes (`destinations`):** Write $j$ into `result[order[j]]`. The cost is the same as the main problem. This pairing is also the smallest result list in dictionary order, because uncrossing two equal copies gives the earlier copy the smaller slot.
- **Neighbor swaps (`min_adjacent_swaps`):** One swap of neighbors fixes at most one out-of-order pair, and some neighbor pair is out of order until the array is sorted. So the answer is the number of pairs $i < k$ with $a_i > a_k$. A merge sort counts them in $O(n \log n)$. Equal values do not count.
- **Known value range (`min_total_movement_in_range`):** Let $k = \text{high} - \text{low} + 1$. Count each value, turn the counts into starting slots, and hand out slots from left to right. This costs $O(n + k)$ time and $O(k)$ extra space.
- **Text form (`solve_text`):** Check the tokens, then call the main function.

**Follow-ups:**

1. **How large can the answer be?** The largest total for $n$ positions is $\lfloor n^2 / 2 \rfloor$, and a reversed array of distinct values reaches it. To see the bound, write $|i - j| = 2\max(i, j) - i - j$. Each number from 0 to $n-1$ appears once as a position and once as a slot. So the sum of maxima is largest when they take the top values as often as possible. At $n = 10^5$ the total is $5 \cdot 10^9$. It does not fit in 32 bits, so C++ or Java needs a 64-bit integer.
2. **Why is the pairing of equal values best?** Two crossed paths can be uncrossed without raising the cost, as shown above.
3. **Small value range?** Use the counting method, which costs $O(n + k)$. For 32-bit values in general, a radix sort also works.
4. **Relation to neighbor swaps?** Let $I$ be the number of swaps and $D$ the total movement. Then $I \le D \le 2I$. This is the Diaconis and Graham inequality, which I cite and do not prove here. The tests check it on random arrays.
5. **Data larger than memory?** Write `(value, old position)` records and sort them externally by both fields. Then stream the result and add $|\text{old} - \text{new}|$ with a running counter. The stream needs $O(1)$ state.

**Pitfalls:**

- Pairing each element with the first matching value, such as with `sorted(a).index(x)`, reuses one slot for every copy.
- A sort that is not stable can cross equal values and overcount. Sorting `(value, position)` pairs also avoids this.
- A 32-bit total overflows in other languages.
- The total movement is not the number of swaps. `[2, 1]` needs one swap and has a total of 2.

**How to say it in the interview:**

1. Restate the task and confirm that equal values can be paired freely.
2. Note that each value has its own block of sorted slots, so values are independent.
3. Claim that equal copies keep their order, and give the uncrossing argument.
4. Code the stable sort of positions and the sum in a few lines.
5. Trace `2 2 1 1`: the order is `2, 3, 0, 1`, each distance is 2, and the total is 8.
6. State $O(n \log n)$ time and $O(n)$ space, and mention the 64-bit total.
