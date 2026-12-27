# c016: Fewest candies for children with ratings

**Clarifying questions:**

- Do equal neighbors need equal candies? The base problem has no rule for them, so they may differ.
- Is "neighbor" only the child directly to the left or right? Yes.
- Can the row be empty? The constraints start at one child, so the code raises `ValueError`.
- Do you want the total or the amount for each child? The report asks for the total.
- Can I store the ratings, or do they arrive as a stream? This decides whether the memory question matters.

**Brute force:** Give every child one candy. Scan the row and raise any child who breaks a rule to one more than that neighbor. Repeat until a full scan changes nothing. Each scan costs $O(n)$. After $k$ scans, every child whose final amount is at most $k + 1$ already has it, so $n$ scans are enough and the time is $O(n^2)$. A falling row scanned from left to right does need $n$ scans, so the bound is reached. The extra memory is $O(n)$.

**Optimal approach:** Each child has two separate demands, one from each side.

- Let $L_i$ be the number of strictly rising steps that end at child $i$ when you walk from the left. The left side forces at least $1 + L_i$ candies.
- Let $R_i$ be the same count when you walk from the right. The right side forces at least $1 + R_i$ candies.
- The key insight is that the larger demand is enough, so $c_i = 1 + \max(L_i, R_i)$.

The code computes this in two passes. The first pass goes left to right and sets `candies[i] = candies[i-1] + 1` when child `i` beats the left neighbor. The second pass goes right to left. It sets `candies[i] = max(candies[i], candies[i+1] + 1)` when child `i` beats the right neighbor. The sum is the answer.

Here is Example 5, with ratings `1 3 4 5 2`:

| Step | Candies |
|---|---|
| Start | `1 1 1 1 1` |
| After the left-to-right pass | `1 2 3 4 1` |
| After the right-to-left pass | `1 2 3 4 1` |

The child rated 5 beats the child rated 2, and the right side asks for only 2 candies. The `max` keeps the 4 that the left side needs. The total is 11.

**Why it is optimal:** The argument has two halves.

1. **No valid answer is smaller:** Take the rising chain of $L_i$ steps that ends at child $i$. Its first child has at least 1 candy, and each step adds at least 1. So child $i$ has at least $1 + L_i$ candies in every valid assignment. The same holds for $R_i$, so child $i$ has at least $c_i$.
2. **The answer is valid:** Suppose child $i$ beats the left neighbor $i-1$. Then $L_i = L_{i-1} + 1$. Also $R_{i-1} = 0$, because child $i-1$ does not beat child $i$. So $c_{i-1} = 1 + L_{i-1} < 1 + L_i \le c_i$. The right side follows by symmetry.

Every child is at its own lower bound, so the total is the smallest one. A different assignment with the same total would need some child below its bound, so the best assignment is unique. The source calls each listed assignment "one optimal" choice, and it is in fact the only one.

The time also cannot be improved beyond a constant factor for $n \ge 2$. Suppose every rating that an algorithm reads is 0, and it stops without reading child $i$. If child $i$ also has 0, the answer is $n$. If child $i$ has 1, the answer is $n + 1$. The algorithm cannot tell these apart, so it must read all $n$ ratings on that input.

**Complexity:** The two passes take $O(n)$ time and $O(n)$ extra memory for the list of candies.

**Variants:**

- **Ratings that arrive once:** Keep the length of the current rising run (`up`), the length of the current falling run (`down`), and the rising length that led to the last top (`peak`). A rising step adds `up + 1`. An equal step resets all three and adds 1. A falling step gives 1 to the new child and raises each child between the top and the new child by 1, which adds `down` in total. The top child needs one more only when `down > peak`. This takes $O(n)$ time and stores a fixed number of integers. The total is correct after every rating, so it also gives running answers.
- **Children in a circle:** A lowest-rated child never beats a neighbor, so 1 candy is enough for it. Cut the circle at that child, add a copy of it at the far end, solve the row, and subtract the 1 candy of the copy. Both ends get exactly 1, so the cut loses no rule. The time is $O(n)$ and the extra memory is $O(n)$.
- **Equal neighbors get equal candies:** Merge each block of equal neighbors into one child. Solve the shorter row, and multiply each amount by its block size. Neighboring blocks have different ratings, so the base proof applies. The time is $O(n)$. For `1 2 2` the total rises from 4 to 5.

**Follow-ups:**

1. **Is the total smallest, and is the assignment unique?** Yes to both. Each child has a personal lower bound of $1 + \max(L_i, R_i)$, and the method gives every child exactly that amount. The proof above shows it.
2. **Can you use a fixed amount of extra memory?** Yes, `min_candies_stream` does this in one pass. It returns only the total. It cannot hand out final amounts as it goes, because a later falling run can still raise earlier children. The two-pass code is also easier to explain and check, so I would start with it.
3. **What if ratings change one at a time?** The total has a closed form over runs. Split the row into its longest strictly rising and strictly falling runs. A run with $k$ steps adds $k(k+1)/2$. A top child with $a$ rising steps before it and $b$ falling steps after it is counted twice, so subtract $\min(a, b)$. The total is $n + \sum k(k+1)/2 - \sum \min(a, b)$. For `1 0 2` this is $3 + 1 + 1 - 0 = 5$. One change affects only the two comparisons beside that child, so only a constant number of runs split or merge. Store stretches of equal ratings as runs too, with no cost of their own. A balanced ordered map of run starts then finds the affected runs in $O(\log n)$ per change. A plain sorted Python list finds them fast, but its inserts cost $O(n)$. This part is not coded here.
4. **What about a grid or any set of neighbor pairs?** Draw an arrow from the lower-rated child to the higher-rated one for each pair. Ratings rise along every arrow, so there is no cycle. A child needs 1 plus the length of the longest chain of arrows that ends there. Process children in topological order, which costs $O(V + E)$ for $V$ children and $E$ pairs. Sorting by rating also works and costs $O(V \log V + E)$. Two directional passes are no longer enough, because a chain can turn.
5. **Can the total overflow 32 bits?** It cannot under the stated limits. A strict chain has at most 20,001 different ratings, so no child needs more than 20,001 candies. The total is at most $100{,}000 \times 20{,}001 = 2{,}000{,}100{,}000$, and the signed 32-bit limit is 2,147,483,647. Without the cap on ratings, a rising row of 100,000 children needs 5,000,050,000 candies. I would use `long long` in C++ in either case.

**Pitfalls:**

- The second pass without `max` lowers a top child that the first pass set correctly. Example 5 shows it, because the 4 would become 2.
- Comparing with `>=` treats equal ratings as a rule. That breaks Example 2.
- The second pass must go right to left. In the other direction it reads amounts that are not final yet.
- In the one-pass version, the top child must be counted once. `peak` counts steps, so the test is `down > peak`. Using `>=` adds a candy when both sides are equally long, as in `1 2 1`.
- An equal pair must reset `peak`. If it does not, the falling run in `1 2 3 3 2 1` borrows height from the wrong top.
- In Python, `True` is an `int`, and `int("٣")` accepts a digit that is not ASCII. The code checks for both.

**How to say it in the interview:** The report says that the interviewer wanted the candidate to lead, so state each step without waiting for a prompt.

1. "I will assume equal neighbors have no rule between them and that the row has at least one child. Please stop me if either is wrong."
2. "The simple method repairs broken rules until nothing changes. It is correct, but a falling row makes it quadratic."
3. "Each child has a demand from the left and a demand from the right. Each demand is the length of the rising run on that side plus one, and the larger one is enough."
4. "So I do one pass for the left rules and one pass back for the right rules. I take the maximum in the second pass so that the left rules stay true."
5. "Each amount is also a lower bound for that child, so the total is minimal. Time and memory are both linear."
6. "There is a trade-off. One pass with three counters uses constant memory and works on a stream, but it gives only the total and is easier to get wrong. I would check one child, all equal, rising, falling, and a top with a longer right side."
