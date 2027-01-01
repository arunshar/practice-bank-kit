# u122: Number of ways to reach an exact exam score

**Clarifying questions:**

- Are two questions of the same type interchangeable? The source says yes, so only the number solved per type matters.
- Are two types with the same marks still different types? I assume yes.
- Can a question give part of its points? I assume no.
- How large are `target`, the number of types and the counts? The limits are 1000, 50 and 50.

**Brute force:** Choose how many questions of each type to solve, and count the choices whose points add up to `target`. There are $\prod_i (c_i + 1)$ choices for counts $c_i$. At the limits this is $51^{50}$, so listing them is hopeless. It is still a good test oracle for small inputs.

**Optimal approach:** Let `ways[s]` count the plans that reach exactly `s` points with the types handled so far. At the start `ways[0] = 1` and every other entry is 0. Write $T$ for `target`, and let a type have count $c$ and marks $m$. Adding this type gives

$$\text{new}[s] = \text{old}[s] + \text{old}[s-m] + \text{old}[s-2m] + \dots + \text{old}[s-cm].$$

**First version:** Compute that sum directly. This is the version to write first, because it is short and fast enough:

```python
ways = [1] + [0] * target
for count, marks in types:
    for s in range(target, marks - 1, -1):
        for j in range(1, min(count, s // marks) + 1):
            ways[s] = (ways[s] + ways[s - j * marks]) % MODULUS
```

The scores go from high to low. Each smaller entry that we read is then still an old value, so a type is added only once.

**Faster version:** Neighboring sums share almost all of their terms. Comparing the sums for $s$ and $s - m$ gives

$$\text{new}[s] = \text{new}[s-m] + \text{old}[s] - \text{old}[s-(c+1)m].$$

The code does this in the same list with two passes for each type. The upward pass adds `ways[s - marks]` to `ways[s]`, which gives the sum with no limit on the count. The downward pass subtracts the entry that lies $(c+1)m$ lower, which removes every term beyond the first $c + 1$.

**Example trace:** Here are the entries for scores 0 to 6 in the source example.

| After type | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| start | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `[6,1]` | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| `[3,2]` | 1 | 1 | 2 | 2 | 3 | 3 | 4 |
| `[2,3]` | 1 | 1 | 2 | 3 | 4 | 5 | 7 |

**Why it is optimal:** The count is correct because every plan solves exactly one number $j$ of questions of the last type, with $0 \le j \le c$. Removing them leaves one plan for the earlier types that scores $s - jm$. So each plan is counted once. I do not claim that the running time is the best possible. Any method must read all $n$ types in the worst case. The table takes at most $2T$ steps for each type, which is at most 100,000 steps at the limits, and that is enough here.

**Complexity:** Let $n$ be the number of types and let $C$ be the sum of all counts.

- The first version takes $O(n + T \cdot C)$ time. Since $C \le 2500$, that is at most $2.5 \times 10^6$ additions.
- The faster version takes $O(n + nT)$ time, and it does not depend on the counts.
- Both versions use $O(T)$ extra space.
- `count_ways` returns 0 before it builds the table when `target` is larger than the sum of all marks. That check takes $O(n)$ time.

**Variants:**

1. **Every question is different:** Solving $j$ of the $c$ questions of a type can now be done in $\binom{c}{j}$ ways. The sum becomes $\text{new}[s] = \sum_j \binom{c}{j} \, \text{old}[s - jm]$. The weights change with $j$, so the two-pass trick does not apply as it stands, and the code uses the direct sum. It takes $O(n + T \sum_i \min(c_i, T/m_i))$ time once the binomials are known, and $O(T + \max_i c_i)$ space. For the source example the answer is 169.

**Follow-ups:**

1. **Work that does not depend on the count:** It can be independent. The faster version does this with the running sum above. Another way to see it is to split the scores by their remainder modulo $m$. Inside one remainder class the sum is a window of $c + 1$ neighboring entries, and a window sum moves by one addition and one subtraction.
2. **All scores at once:** The final table already holds them. `count_ways_up_to` returns the whole table, so it costs the same $O(n + nT)$ time and returns $T + 1$ numbers.
3. **A very large target:** Let $S = \sum_i c_i m_i$ be full marks. Under the limits $S \le 50 \cdot 50 \cdot 50 = 125{,}000$. If $T > S$, the answer is 0 and no table is needed. Otherwise $T \le S$. Solving a set of questions and leaving the same set unsolved are mirror images, so the scores $T$ and $S - T$ have the same number of ways. A table of size $\min(T, S - T)$ is therefore enough.
4. **Fewest questions:** Keep `best[s]`, the smallest number of questions that scores `s`, and replace the sum by $\min_j (\text{best}[s - jm] + j)$ with $0 \le j \le c$. The direct version has the same cost as the first version above. A window minimum for each remainder class removes the dependence on the count. Taking the most valuable questions first is not correct. With `target = 6` and types `[[1,4],[2,3],[2,1]]` it takes 4 + 1 + 1, but 3 + 3 uses fewer questions.
5. **Why reduce during the work:** The exact counts grow very large. In Java or C++ they would overflow a 64-bit integer. In Python they would stay correct, but the numbers would become long and slow. Reducing after each step is safe because addition and subtraction respect the modulus.

**Pitfalls:**

- The source example does not test the limit on the count. A solution that allows any number of questions per type also returns 7 there. Test `target = 4` with `[[1,1],[2,2]]`, where the right answer is 1 and the unlimited version gives 3.
- In the first version, going from low to high scores reads entries that already contain the current type, so a type is counted more than once.
- In the faster version, the second pass must go downward. Going upward subtracts entries that were already reduced.
- The entry to subtract lies $(c+1)m$ lower. Using $cm$ drops the plans that solve all $c$ questions.
- In Java or C++, a subtraction can leave a negative remainder. Add the modulus before taking the remainder again.
- Keep the loop over types on the outside. With the loop over scores on the outside, the list no longer knows which types were already handled, so the same plan can be counted once for each order of its questions.

**How to say it in the interview:**

1. "Questions of one type are interchangeable, so a way is a list that says how many of each type I solve."
2. "I keep the number of ways for every score, and I add one type at a time."
3. "For each score I sum over how many questions of this type I solve. I go from high to low so that I read only old values."
4. "That is at most 2.5 million additions with these limits, so I would write it first."
5. "If you want it faster, neighboring sums differ by one term at each end, so each type costs only two passes over the scores."
6. "I will trace the example, which gives 7, and then test a case where the count limit matters."
