# l041 solution: K smallest products from two sorted arrays

The source gives only a short summary, so the exact rules below follow the Assumptions in question.md. Let $m$ be the length of the shorter array, $n$ the length of the longer one, $A$ the shorter array and $B$ the longer one.

**Clarifying questions:**

- Can values be negative? This is the most important question, because negative values change the algorithm.
- Must the result be in ascending order?
- Do equal products from different index pairs count separately? I assume yes.
- Can `k` be larger than the number of pairs? I return all the products in that case.
- How large are the arrays and `k`? A `k` near $mn$ calls for a different method.
- Do you want the products or the pairs?

**Brute force:** Build all $mn$ products, sort them and keep the first $k$. This takes $O(mn \log(mn))$ time and $O(mn)$ space. A heap of size $k$ over all the products lowers this to $O(mn \log k)$ time and $O(k)$ space. Both versions still form every product and ignore the sorted order.

**Optimal approach:** Use a priority queue, which is the improvement that the source names. Picture a table in which row $i$ holds the products $A[i] \cdot B[0], A[i] \cdot B[1], \ldots$. With no negative values, each row is sorted from left to right, and each column is sorted from top to bottom. The task is then to merge sorted rows and stop after $k$ values.

1. Put the top left product into a min-heap as the tuple (product, row, column).
2. Pop the smallest entry and append its product to the result.
3. Push the next entry to the right in the same row, if there is one.
4. If the popped entry was the first in its row, also push the first entry of the next row.
5. Stop after $k$ pops, or when the heap is empty.

The key insight is that an entry cannot be smaller than the entry on its left, and the first entry of a row cannot be smaller than the first entry of the row above. Each table entry therefore has exactly one parent that must leave the heap first. No pair enters the heap twice, so the code needs no visited set.

**Why it is correct:** Take any entry that has not been popped. Follow its parents until you reach one that is in the heap. Such a parent exists, because the chain ends at the top left entry, which was pushed at the start. Products do not grow along the way to the parent, so some heap entry is at most as large as the entry we started with. The heap minimum is therefore a smallest remaining product at every step.

**Why it is optimal:** The output has $k$ values, so any method needs $\Omega(k)$ time to write it. The heap method is above this bound by a factor of $\log \min(k, m)$ at most. I do not claim that this factor is necessary when the output is sorted. Follow-up 5 shows how it goes away when the order does not matter.

**Complexity:** Here $k$ is first capped at $mn$, and $R$ is the difference between the largest and the smallest product.

| Function | Time | Extra space besides the result |
| --- | --- | --- |
| `k_smallest_products_simple` | $O(mn \log(mn))$ | $O(mn)$ |
| `k_smallest_products` | $O(k \log \min(k, m))$ | $O(\min(k, m))$ |
| `k_smallest_products_signed` | $O(m + k \log m)$ | $O(m)$ |
| `kth_smallest_product` | $O(m \log n \log R)$ | $O(1)$ |

The heap in the base version holds at most one entry per row, and each pop adds at most one entry to its size. This gives the $\min(k, m)$. The table writes $\log$ for $\log(2 + \cdot)$, so that a single row still costs $O(k)$.

**Variants:**

1. **Negative values:** Multiplying by a negative number reverses the order. The row of a negative $A[i]$ is therefore sorted from right to left. `k_smallest_products_signed` starts such a row at the last column and moves left. A row with $A[i] \ge 0$ starts at column 0 and moves right. Every row is then a sorted sequence, and the heap merges them as before.
   - The first entries of the rows are no longer sorted from top to bottom, so the code puts the first entry of every row into the heap. `heapify` does this in $O(m)$ time.
   - The $O(m)$ start can be avoided. Treat the rows with negative $A[i]$ and the other rows as two groups. In each group, the first entries all use the same element of $B$, so they are sorted in one direction. A binary search finds the border between the groups, and each group can then open its rows one at a time. I would mention this and write the simpler version.
2. **Only the kth product:** `kth_smallest_product` searches over the answer. Let $c(x)$ be the number of pairs with a product of at most $x$. This count does not fall as $x$ grows, and the answer is the smallest integer $x$ with $c(x) \ge k$. The count rises only at values that are real products, so the search ends on a real product.
   - For $A[i] > 0$, the condition is $b \le \lfloor x / A[i] \rfloor$, and `bisect_right` counts those columns.
   - For $A[i] < 0$, dividing flips the condition to $b \ge \lceil x / A[i] \rceil$, and `bisect_left` finds the first such column.
   - For $A[i] = 0$, all $n$ products are 0. They count when $x \ge 0$.
   - The range starts with the smallest and the largest of the four corner products. For a fixed $a$, the product is linear in $b$, so its extremes are at the ends of $B$. The same argument holds for $a$.
   - The counting step can also run in $O(m + n)$ time. Among the positive $A[i]$, the border column moves in only one direction as $i$ grows, and the same is true among the negative ones. A pointer can therefore replace the binary search. This is faster when $m$ and $n$ are close, and the binary search is faster when $m$ is much smaller than $n$. I do not claim that either version is optimal.

**Follow-ups:**

1. **How do you go from the brute force to the improved version?** State the brute force and its cost in one or two sentences, write it quickly, and ask whether to go on. Then say what it wastes: "It forms all $mn$ products although I need only $k$, and it never uses the sorted order." That sentence leads to the priority queue.
2. **What breaks with negative values?** The top left product is no longer the smallest. For `[-3, 1]` and `[-2, 4]` it is 6, but the smallest product is -12. The rule "right and down never get smaller" fails, so without its check for negative values the base method would return wrong values and give no error. Variant 1 repairs it by choosing the direction of each row from the sign of its factor.
3. **What if `k` is close to $mn$?** The heap method costs $O(k \log m)$, which is close to sorting everything.
   - If only the kth value matters, use variant 2, because its cost does not depend on $k$.
   - If the list is needed, first find the kth value $t$ with variant 2. Then collect every product below $t$ row by row and fill up with copies of $t$ until there are $k$ values. This adds $O(m \log n + k)$ time, plus a sort if the output must be ordered.
   - With no negative values, when $k > mn / 2$, another choice is to pop the $mn - k$ largest products from a max-heap. That finds the border, but the output still needs $k$ values.
4. **What about pairs or distinct products?**
   - For pairs, the heap entry already holds the row and the column, so return those. If the arrays were swapped to make the shorter one the rows, swap the two indices back. Ask for a tie rule, because equal products then have visible differences.
   - For distinct products, append a value only when it differs from the last one in the result. Equal products leave the heap one after another, so this check is enough. The number of pops can then be much larger than $k$. For two arrays full of ones, the code pops all $mn$ entries before it knows that there is only one distinct value. Removing repeated values from each array first helps, but different factors can still give equal products.
5. **What if the order does not matter?** The parent rule makes the table a tree in which each entry has at most two children and no child is smaller than its parent. Frederickson's selection algorithm finds the $k$ smallest entries of such a heap-ordered binary tree in $O(k)$ time, which matches the $\Omega(k)$ bound. It is long and hard to code, so I would name it and keep the priority queue.
6. **What about more than two arrays?** With no negative values, fold the arrays in one at a time. Find the $k$ smallest products of the first two, and combine that list with the third array. This is correct because the prefix of a top $k$ product can be chosen from the top $k$ prefixes: replacing a prefix by a smaller one does not raise the product. For $d$ arrays this costs $O(d \, k \log k)$. With negative values the argument fails, because a large prefix can lead to a very small product.

**Pitfalls:**

- Do not start to code before you ask about negative values.
- If both the right and the lower neighbor are pushed after every pop, the same pair enters the heap twice. That version needs a visited set. The one-parent rule avoids it.
- In the signed version, a row that moves left must stop before column 0 is passed. In Python, index -1 reads the last element without an error.
- Python's `//` rounds toward negative infinity. The ceiling for a negative divisor is `-(x // -a)`. In Java and C++, integer division rounds toward zero, so both roundings need care.
- Do not divide with floats. A product near $10^{18}$ does not fit exactly in a 64-bit float.
- In Java and C++, use a 64-bit type for the products.
- Check that both arrays are nonempty before the first push.

**How to say it in the interview:**

1. "I want to confirm three points first: can values be negative, does the output need to be sorted, and do equal products count separately?"
2. "The brute force builds all $mn$ products and sorts them. I will write it first so that we have a correct version to compare with."
3. "It ignores the sorted order. If no value is negative, I can see the products as a table with sorted rows and sorted columns, and I need only the $k$ smallest entries."
4. "I keep a min-heap with at most one entry per row. I pop the smallest, push its right neighbor, and open the next row only when the first entry of the current row leaves. That takes $O(k \log \min(k, m))$ time."
5. "Now I trace `[1, 3, 5]` and `[2, 4, 6]` with $k = 4$ by hand. The heap pops 2, 4, 6 and 6. Then I check an empty array and a `k` that is too large."
6. "If values can be negative, a negative factor reverses its row, so I start that row from the other end. If you need only the kth value for a very large $k$, I would search over the answer and count the pairs."
