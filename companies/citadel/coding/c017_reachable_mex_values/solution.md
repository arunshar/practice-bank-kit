# c017 solution: smallest missing values reachable with one increment

Write $n$ for the number of blocks, $c[x]$ for the number of copies of the value $x$, and $m$ for the MEX of the original array.

**Clarifying questions:**

- Should I return only the MEX values that some choice produces, or every size up to the largest one? For `[0, 0]` the first definition gives `[1, 2]` and the second gives `[0, 1, 2]`.
- Is doing nothing allowed? The source says yes.
- Is the cap strict, so that a block holding $n - 1$ stays fixed? The source says that only a value below $n - 1$ may be raised.
- How large is $n$, and can the array be empty? The source gives neither, so I assume $1 \le n \le 200000$.

**Brute force:** Compute the MEX of the original array. Then raise each allowed block in turn, compute the MEX again, and undo the change. Each MEX costs $O(n)$, so the total is $O(n^2)$ time and $O(n)$ space. That is $4 \cdot 10^{10}$ steps for $n = 200000$, which is too slow. It is still a good way to check the fast version.

**Optimal approach:** Count the copies of each value and find $m$. Raising a block with value $x$ removes one copy of $x$ and adds one copy of $x + 1$. The effect depends only on $x$ and $c[x]$, so four cases cover every change.

1. **A single copy below the MEX:** Here $x < m$ and $c[x] = 1$. The value $x$ disappears, and everything below $x$ is still present. The new MEX is $x$.
2. **A spare copy right below the MEX:** Here $x = m - 1$ and $c[x] \ge 2$. The value $x$ stays present and the hole at $m$ is filled. The new MEX is the first missing value after $m$, which I call $m'$.
3. **A spare copy further below:** Here $x < m - 1$ and $c[x] \ge 2$. Nothing disappears and $m$ is still missing. The MEX stays $m$.
4. **A value above the MEX:** Here $x > m$. The change touches only values above $m$, so the MEX stays $m$.

The case $x = m$ does not occur, because $m$ is absent. The key insight is that one change can lower the MEX to any single-copy value, but it can raise the MEX in only one way.

The answer is each $x < \min(m, n - 1)$ with $c[x] = 1$, then $m$, then $m'$ when $m \ge 1$ and $c[m - 1] \ge 2$. These parts are already in ascending order, so no sort is needed.

The bound $n - 1$ applies the cap. It matters only when the array is a permutation of $0$ to $n - 1$, because only then is $n - 1$ below the MEX. Case 2 needs no cap check. A spare copy of $m - 1$ means at least $m + 1$ blocks, so $m - 1 < n - 1$.

The table traces example 7, `[0, 1, 1, 3]`, where $m = 2$.

| choice | array | MEX | case |
|---|---|---|---|
| nothing | `[0, 1, 1, 3]` | 2 | original |
| raise the 0 | `[1, 1, 1, 3]` | 0 | 1 |
| raise a 1 | `[0, 1, 2, 3]` | 4 | 2 |
| raise the 3 | not allowed | none | cap |

**Why it is optimal:** Any correct method must read every block when $n \ge 3$. Suppose that it skips one block and every block that it reads holds 0. If the skipped block holds 0, the answer is $\{1, 2\}$. If it holds 2, the answer is $\{1, 3\}$. The method cannot tell these inputs apart, so it needs $\Omega(n)$ time.

**Complexity:** Counting takes $O(n)$ time. The two scans for missing values together move forward at most $n + 1$ steps. The total is $O(n)$ time and $O(n)$ space.

**Variants:**

1. **Every valid size:** Size $k$ is valid exactly when some choice gives a MEX of at least $k$. The valid sizes are therefore $0, 1, \ldots, M$, where $M$ is the largest reachable MEX. $M$ is $m'$ when case 2 applies, and it is $m$ otherwise. The time is $O(n)$.
2. **Standard input:** `solve` splits the text, checks that each token uses only ASCII digits, checks the count, and joins the answers with newlines.

**Follow-ups:**

1. **Show the change:** The case analysis already names the change. The original MEX needs no change. A single-copy value $x$ needs the block that holds $x$. The value $m'$ needs any block that holds $m - 1$, and I return the first one. One pass records the first index of each value, so the time is $O(n)$.
2. **Count the choices:** There is one choice for doing nothing and one for each block below $n - 1$. Each single-copy value in the answer has exactly one choice. The value $m'$ has $c[m - 1]$ choices. Every other choice leaves the MEX at $m$, so I get that count by subtraction.
3. **A budget of changes:** I walk the values $0, 1, 2, \ldots$ and keep a stack of spare copies. When a value $v$ is missing, I take the largest spare $s$ below it and pay $v - s$. I stop at the first hole that has no spare or that the budget cannot cover.
   - The stack works because spares are pushed in ascending order, so the largest one is on top.
   - An exchange argument shows that the largest spare is a safe choice. Suppose that a plan fills $v$ with a smaller spare. If the plan uses the largest spare for a later hole, swapping the two keeps the total cost the same. If the plan never uses it, swapping lowers the cost.
   - A chain of moves, such as 0 to 1 while another 1 goes to 2, costs the same as moving the 0 straight to 2. Spare copies are therefore enough.
   - Each spare enters and leaves the stack at most once, so the time is $O(n)$ for any budget.
4. **No cap:** Only a permutation of $0$ to $n - 1$ changes its answer. Its single copy of $n - 1$ could now be raised, so $n - 1$ joins the list. In code, `range(min(mex, n - 1))` becomes `range(mex)`.
5. **Live updates:** I keep the count array and an ordered set of the missing values from $0$ to $n$. A write changes two counts, so it makes at most two set updates of $O(\log n)$ each. The first missing value is $m$ and the second is $m'$ when it is needed. The largest reachable MEX is $m'$ if $c[m - 1] \ge 2$, and it is $m$ otherwise. In C++ this is a `std::set`. The Python standard library has no ordered set, so I would use a segment tree over the counts. The full list of reachable values can have $n$ entries, so printing it after each write can cost $O(n)$.

**Pitfalls:**

- Raising a single copy of $m - 1$ does not raise the MEX. It removes $m - 1$, so the MEX drops to $m - 1$. Example 5 shows this.
- The new MEX after filling the hole can be more than $m + 1$. Example 4 goes from 1 to 3.
- The MEX can equal $n$, so the count array needs $n + 1$ slots. Without the extra slot, the scan runs off the end on a permutation.
- When $m = 0$, the expression `counts[m - 1]` reads the last slot in Python. With $n + 1$ slots that slot holds 0, so the result is still right by luck. In C++ the same read is out of bounds. Check $m \ge 1$ first.
- The value $n - 1$ is at the cap. Forgetting this adds a wrong $n - 1$ for a permutation.
- A negative block value would index from the end of the list without an error, so validate the input.

**How to say it in the interview:**

1. "I want to confirm the output first. For `[0, 0]`, do you want `[1, 2]`, which are the MEX values I can produce, or `[0, 1, 2]`, which are all the sizes I can support?"
2. "The brute force tries each block and recomputes the MEX, which takes quadratic time. I will use it to check my answer."
3. "One change moves one copy from x to x + 1. If x was the only copy below the MEX, the MEX drops to x."
4. "The MEX rises only when I have a spare copy of MEX minus 1. That copy fills the hole, and I scan on to the next hole."
5. "All other changes leave the MEX alone. I count the values, collect the single copies, and add the original MEX and possibly the higher one. This takes linear time, and the list comes out sorted."
6. "I will test `[0, 0]`, a permutation for the cap, an array with no 0, and a single copy of MEX minus 1. Then I will compare with the brute force on every array up to length 5."
