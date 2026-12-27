# o078 solution: Cheapest daily shirt colors

**Clarifying questions:**

1. Do you want the color sequence, the total, or both? The source asks for the sequence only.
2. If two sequences cost the same, which one should I return? The source promises that one sequence is best.
3. How large can `n` be? The source gives no bound, so I plan for a single pass over the days.
4. Are all prices positive integers, and is `n` at least 1?
5. Are there always exactly three colors?

**Brute force:** List every sequence with no repeated neighbor, add up each one and keep the cheapest. There are $3 \cdot 2^{n-1}$ such sequences, so the time is $O(n \cdot 2^n)$. It is useful as a test oracle for small $n$.

**Optimal approach:** The only thing that limits tomorrow is the color bought today. So the best cost of the remaining days depends on two values, the day and the color of that day. This method is called dynamic programming.

Let $A_i(c)$ be the cheapest price of days $i$ to $n-1$ when day $i$ has color $c$. The prices of day $i$ are $p_i$. Then $A_{n-1}(c) = p_{n-1}(c)$ and
$$A_i(c) = p_i(c) + \min_{d \ne c} A_{i+1}(d).$$

I fill the days from last to first and keep only three running costs. For each day and color, I also store which color should come next. I then start with the color that has the smallest $A_0$ and follow the stored choices forward.

Working from the back makes the tie rule simple. Each forward step picks the lowest color among the best ones, so the result is first in dictionary order. The more common version fills from the first day and walks the choices backward. It is also correct when the best sequence is unique.

**Why it is optimal:** The formula is correct by induction on the day, counting from the end. A cheapest way to finish from day $i$ must use a cheapest way to finish from day $i+1$ among the allowed colors. Otherwise, swapping in the cheaper ending would lower the total. For the running time, the output itself has $n$ entries, so no algorithm can use less than order $n$ time.

**Complexity:** The time is $O(n)$. The stored choices take $O(n)$ memory, three small entries per day. The running costs take $O(1)$ memory.

**Variants:**

- **Total only (`lowest_total`):** Drop the stored choices and keep three running totals. The method needs $O(1)$ extra memory. My code also builds a checked copy of the rows for input validation, which a short interview version can skip.
- **`k` colors (`lowest_cost_colors`):** For each day, find the best and the second best color of the next day. A color uses the best one, unless that is the same color, and then it uses the second best. The time is $O(nk)$ and the stored choices take $O(n)$ memory, plus $O(k)$ for the running costs.
- **Standard input and output (`run_json`):** Parse the object, call `lowest_cost` and print the array.

**Follow-ups:**

1. **Memory for the total only:** Three numbers are enough, because each day reads only the day next to it.
2. **Large `n` and `k`:** A direct formula checks every pair of colors and costs $O(nk^2)$. Keeping the two smallest values of the next day lowers this to $O(nk)$, which matches the size of the price table.
3. **Ties:** I would agree on a rule with the interviewer. My rule is dictionary order with `b` before `g` before `r`. The backward fill gives it without extra work.
4. **Prices arriving day by day:** The forward version keeps three totals and stores one previous color for each day and color. It can report the best total after every day. The sequence can change when a new day arrives. An earlier color is certainly final once all three best paths share it. It can be final sooner, because a path whose total is strictly the highest of the three can never be extended.

**Pitfalls:**

- Taking the cheapest allowed color each day is wrong. With blue `[1,1]`, green `[2,100]` and red `[3,100]`, that rule pays 101. The best sequence `g`, `b` pays 3.
- Returning the total when the question asks for the sequence misses the task.
- Copying a whole path list into each state every day costs $O(n^2)$ time.
- A recursive solution reaches Python's default recursion limit of 1000 on long inputs.
- Updating the three totals one at a time overwrites values that the other colors still need. Assign all three together.
- The source output has no spaces in the JSON. A grader that compares JSON values will not care, but a text comparison may.

**How to say it in the interview:**

1. "I will confirm that you want the color list, that prices are positive and that the best list is unique."
2. "Picking the cheapest color each day fails, and here is a two-day example."
3. "Tomorrow depends only on today's color, so I need one value per day and color."
4. "I keep three running costs, and I store the next color so that I can rebuild the list."
5. "The time is linear in the number of days, and the stored choices are linear in memory."
6. "I will test one day, the three examples, a tie and a long input."
