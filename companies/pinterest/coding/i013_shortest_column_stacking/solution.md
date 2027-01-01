# i013: Solution

**Clarifying questions:**

- Should I return the final column heights, the column of each item, or both? The source does not say. I return both, because the viewport part needs the placement.
- Are all heights positive integers? The source says yes.
- Which column wins a tie? The source says the leftmost one.
- Do the items come as a list or as a stream? The method below works for both, because it never looks ahead.
- How large can $k$ be? For a real page it is small, and that affects which version I would ship.
- For the viewport, does a partly shown pin count? I assume yes, and I assume that a pin touching only the edge does not count.

Below, $n$ is the number of items, $k$ is the number of columns, and $m$ is the number of visible pins.

**Brute force:** Keep an array of $k$ totals. For each item, scan the array from left to right, take the first smallest total, and add the height to it. This costs $O(nk)$ time and $O(k)$ extra space. It is correct, and it is a good choice when $k$ is about 2 to 10. For 100,000 items and 20,000 columns it needs $2 \times 10^9$ steps.

**Optimal approach:** The key insight is that only one total changes per item, and it is always the smallest one. So I need a structure that gives the smallest entry and updates it quickly. A min-heap does this.

1. Fill the heap with $(0, c)$ for each column $c$. These entries are already in order, so the list is a valid heap without extra work.
2. For each item, read the smallest entry $(total, c)$. Column $c$ is the answer for this item.
3. Replace that entry with $(total + height, c)$ and let the heap restore its order.

Tuples compare the total first and the column index second. So when totals are equal, the smallest entry has the smallest index, and this is the leftmost column. The tie rule needs no extra code.

For two columns I use two running totals. The test `left <= right` picks the left column, and `<=` handles the tie.

Here is the trace of `[5, 3, 4, 2, 1, 6]` with three columns:

| Item height | Totals before | Column | Totals after |
|---|---|---|---|
| 5 | 0, 0, 0 | 0 | 5, 0, 0 |
| 3 | 5, 0, 0 | 1 | 5, 3, 0 |
| 4 | 5, 3, 0 | 2 | 5, 3, 4 |
| 2 | 5, 3, 4 | 1 | 5, 5, 4 |
| 1 | 5, 5, 4 | 2 | 5, 5, 5 |
| 6 | 5, 5, 5 | 0 | 11, 5, 5 |

**Why it is optimal:** The problem fixes the placement completely, so correctness only means following the rule. The heap minimum is exactly the column that the rule names.

For the running time, I show that a method that learns about heights only through yes or no comparisons needs $\Omega(n \log k)$ of them when $k \ge 2$ and $n \ge 2k$.

- Split the items into rounds of $k$ items. In each round, make every height larger than the gap between the tallest and the shortest column at the start of the round. Then a column that receives an item rises above every column that is still waiting for one, so each column receives exactly one item per round, in order of its height at the start of the round.
- The heights in a round are free apart from that minimum. So they can be chosen to leave the columns in any of the $k!$ height orders.
- That order is the placement sequence of the next round. So every round after the first has $k!$ possible outputs, whatever happened before.
- With $r = \lfloor n/k \rfloor$ rounds, there are at least $(k!)^{r-1}$ different outputs. A method with yes or no answers needs at least $(r-1)\log_2(k!)$ comparisons in the worst case to tell them apart. This is $\Omega(n \log k)$ because $r \ge 2$.

So the heap is optimal in this model when the placement is part of the output. A method that uses the integer values directly, such as buckets indexed by height, is outside the model and can be faster for small heights.

**Complexity:**

| Function | Time | Extra space besides the output |
|---|---|---|
| `stack_two_columns` | $O(n)$ | $O(1)$ |
| `stack_columns` | $O(k + n \log k)$ | $O(k)$ |
| `build_pins` | $O(k + n \log k)$ | $O(n + k)$, because it keeps the heights and the placement |
| `mark_visible` | $O(n)$ per viewport | $O(1)$ |
| `PinBoard.add` | $O(\log k)$, amortized for the list appends | $O(n + k)$ stored in total |
| `PinBoard.visible_items` | $O(k \log n + m \log m)$ | $O(m)$ |

The source states the $k$-column cost as $O(n \log k)$ time and $O(k)$ space. The extra $k$ in the time is the setup, and it matters only when there are more columns than items.

**Variants:**

1. **Any number of columns:** `stack_columns` is the heap version above. It gives the same result as `stack_two_columns` when $k = 2$, and the tests check this.
2. **Visible pins:** `build_pins` records the top of each pin, which is the total of its column just before the pin lands. A pin is visible when $\min(bottom, end) > \max(top, start)$. The reported candidate walked down each column with a running height and set a flag on each visible pin. My version checks the same condition with stored tops. It also clears old flags, so a second viewport does not show pins from the first one.
3. **A live board with many viewports:** In one column, both the tops and the bottoms increase, because heights are positive. So the visible pins of a column form one continuous run. `PinBoard` finds its first pin with a binary search for the first bottom greater than `start`. It finds the end of the run with a binary search for the first top that is at least `end`.

**Follow-ups:**

1. **Generalize to $k$ columns:** Replace the two totals with a min-heap of (total, column index). Building the heap costs $O(k)$ and each item costs one heap replacement, so the total is $O(k + n \log k)$ time and $O(k)$ extra space. The index inside the entry keeps the leftmost rule.
2. **When the two-column version is better:** With exactly two columns, one comparison finds the shorter one. The code is shorter, uses constant space, and is easy to read. For a small fixed $k$, a plain scan is also fine, because $k$ steps on a tiny array are cheap. I move to the heap when $k$ is a parameter or can be large.
3. **Visible pins:** I store the top and the height of each pin and test for an overlap of positive length. One pass costs $O(n)$. I would ask whether a partly shown pin counts, because that changes the comparison.
4. **Constant scrolling:** I use the two binary searches per column from `PinBoard`, so one question costs $O(k \log n)$ plus the size of the answer and its sort. For smooth scrolling I can also keep the first and last visible index per column. A small scroll then moves these indices by a few steps.
5. **Smallest tallest column:** The rule does not guarantee this. For `[1, 1, 2]` with two columns it gives a tallest column of 3, while 2 is possible with `{1, 1}` and `{2}`. The result is at most $2 - 1/k$ times the best one. To see this, let $M$ be the tallest column and $h$ its last item. When that item was placed, every column was at least $M - h$ tall, so the sum $S$ of all heights is at least $k(M - h) + h$. This gives $M \le S/k + (1 - 1/k)h$. The best possible tallest column $B$ is at least $S/k$ and at least $h$, so $M \le (2 - 1/k)B$. Finding the best split is NP-hard in general, and it also needs all heights in advance.
6. **Column count changes:** Placement depends on $k$ from the first items on, so I run the layout again for the new $k$ in $O(k + n \log k)$ time. If image heights depend on the column width, I recompute them first. To keep the user's place, I remember the first visible pin and scroll to its new top.

**Pitfalls:**

- Writing `left < right` sends a tie to the right column, which breaks the rule.
- A heap of totals alone loses the column index, so neither the tie rule nor the placement can be recovered.
- Using `<=` in the overlap test makes pins visible when they only touch the edge.
- An empty viewport inside a pin needs care. The two binary searches alone would report that pin, so `PinBoard` returns early when `start == end`.
- Flags from an earlier viewport must be cleared.
- The final heap is not in column order. Copy each total back to its column index before returning.
- Giving only the time cost is not enough. The source says that the complexity discussion is graded, so state both time and space.

**Practice plan:** The source suggests three drills. Write the heap version with (height, index) pairs once. Write the two-total version too, and explain when each one is better. Then say the time and space costs aloud until they come easily.

**How to say it in the interview:**

1. "I will confirm the output, the tie rule and that heights are positive. I will return the column of each item and the final heights."
2. "With two columns, I keep two totals. If left is at most right, the item goes left. This is linear time and constant extra space."
3. "For $k$ columns, scanning all totals costs $n$ times $k$. Only the smallest total changes at each step, so a min-heap fits."
4. "I store the pair of height and column index. The index breaks ties to the left. Setting up the heap costs $k$ and each item costs $\log k$, so the total is $O(k + n \log k)$ time and $O(k)$ space."
5. "I will trace a short example with a tie, then check no items, one column, and more columns than items."
6. "For the viewport, I save the top of each pin and test for overlap. If there are many viewports, I binary search inside each column, because the tops are already sorted."
