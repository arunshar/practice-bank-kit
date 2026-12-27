# a060 solution: Ones and Zeroes

**Clarifying questions:**

- Are both budgets inclusive?
- Is each list entry usable once, and do equal strings count as separate entries?
- Can a string be empty? It would cost nothing and still count.
- How many strings are there, how long are they, and how large are `m` and `n`?
- Do you want only the size, or the chosen strings too?

I use $k$ for the number of strings and $L$ for their total length.

**Brute force:** Each string has two options, so I either leave it out or pick it when it fits. The recursion `explore(index, zeros_left, ones_left)` returns the better of the two. There are up to $2^k$ paths, and the call tree has fewer than $2^{k+1}$ nodes. Counting the characters takes $O(L)$ once. The time is $O(L + 2^k)$. The space is $O(k)$ for the counts and the call stack. This is `largest_subset_size_v1`.

**Second version:** Different choices often reach the same index with the same budgets left. The rest of the answer depends only on those three numbers, so I save each result. There are at most $(k+1)(m+1)(n+1)$ states, and each takes constant time. Time is $O(L + k(m+1)(n+1))$, and so is the space without the $L$ term. The recursion is $k$ levels deep, which is why `largest_subset_size_v2` stops at 500 strings.

**Optimal approach:** This is a 0/1 knapsack with two capacities. Each string is an item with value 1, and its cost is the pair (zeros, ones). The key insight is that the result for the first $i$ strings needs only the results for the first $i-1$ strings. One table of size $(m+1)(n+1)$ can therefore be updated in place.

1. Count the zeros and ones of each string.
2. Let `best[z][o]` be the most strings that fit in `z` zeros and `o` ones. It starts at 0 everywhere.
3. For each string with cost $(a, b)$, visit `z` from $m$ down to $a$ and `o` from $n$ down to $b$. Set `best[z][o] = max(best[z][o], best[z-a][o-b] + 1)`.
4. Return `best[m][n]`.

The code first lowers each budget to the total number of that character in the list. A larger budget cannot change the answer, and this keeps the table small.

**Trace:** Take `["01", "000", "111"]` with $m = n = 3$.

| After string | Cost | Cells that matter |
|---|---|---|
| `"01"` | (1, 1) | `best[3][3] = 1`, `best[3][0] = 0`, `best[0][3] = 0` |
| `"000"` | (3, 0) | `best[3][3] = max(1, best[0][3] + 1) = 1`, `best[3][0] = 1` |
| `"111"` | (0, 3) | `best[3][3] = max(1, best[3][0] + 1) = 2` |

**Why it is correct:** I use induction on the number of strings processed. Any best selection from the first $i$ strings within $(z, o)$ either skips string $i$ or contains it. If it skips the string, its size is the old `best[z][o]`. If it contains the string, the other picks come from the first $i-1$ strings and fit in $(z-a, o-b)$. They must also be a largest such selection, because a larger one would improve the whole. The update takes the better of these two cases.

**Why it is optimal:** I can prove only a simple lower bound. Take $m = 1$, $n = 0$ and a list where every string is `"1"`, so the answer is 0. If an algorithm skips one string, changing that string to `"0"` makes the answer 1, and the algorithm cannot notice. So $\Omega(k)$ is necessary. The table method is above that bound, and I do not claim that $O(kmn)$ is the best possible time. Follow-up 5 shows a faster method for lists with many equal costs. For limits near 100, the table is the expected answer.

The problem has a polynomial solution because the costs are counts of characters that are written out in the input. After the budgets are lowered, both are at most $L$. The ordinary knapsack problem is NP-hard when its weights are large numbers written in binary.

**Complexity:** Let $M$ and $N$ be the budgets after they are lowered, so $M \le m$ and $N \le n$.

| Version | Time | Extra space |
|---|---|---|
| Brute force | $O(L + 2^k)$ | $O(k)$ |
| Saved results | $O(L + k(M+1)(N+1))$ | $O(k(M+1)(N+1))$ |
| One table | $O(L + k(M+1)(N+1))$ | $O(k + (M+1)(N+1))$ |

The $k$ in the last row holds the list of costs. It disappears if the counts are computed one string at a time and the budgets are not lowered. With 600 strings and budgets of 100, the table does about 6 million updates.

**Variants:** The source has none. The two staged versions are described above, and all three functions return the same number.

**Follow-ups:**

1. **No string counts twice:** The update for a cell reads a cell with smaller or equal budgets. When I go from large to small, that cell has not been updated for the current string yet, so it still describes only the earlier strings. In the other direction it might already include the current string. With `["0"]`, $m = 2$ and $n = 0$, the upward order gives `best[1] = 1` and then `best[2] = best[1] + 1 = 2`, which is wrong. A string with no zeros reads its own row, so the loop over ones must also go down.
2. **Return the strings:** I keep one byte per string and cell that records whether the string improved that cell. Then I walk back from `(m, n)`, from the last string to the first. When the byte is 1, I keep the index and subtract its cost. The time stays the same, and the space grows to $O(k(M+1)(N+1))$ bytes. That is about 6 MB for 600 strings and budgets of 100. This is `largest_subset`.
3. **Unlimited reuse:** I run both loops upward, so a cell may build on a cell that already includes the same string. Equal costs are merged first. An empty string has no cost and would give an unlimited count, so the code raises an error. With $T$ distinct costs, the time is $O(L + T(m+1)(n+1))$. This is `largest_count_with_reuse`.
4. **Huge budgets:** No selection uses more zeros or ones than the list contains, so I lower each budget to that total. If one budget then covers its whole total, it does not restrict anything. I can ignore it, sort the strings by the other character and take the cheapest ones while they fit. If only $n$ is still too large for a table, I store something else: the fewest ones needed to pick exactly $c$ strings with at most $z$ zeros. That takes $O(k^2(M+1))$ time and does not depend on $n$.
5. **Millions of strings:** The cost of a string is all that matters, so I count how often each pair (zeros, ones) occurs. Strings that exceed a budget alone are dropped, which leaves at most $(m+1)(n+1)$ pairs. Empty strings are all picked. For any other pair, only as many copies as fit alone in the budgets are useful. I split that number into groups of 1, 2, 4 and so on plus a remainder, and each group becomes one item. The work is then $O(L)$ for counting plus $O(T \log(m+n+2) \cdot (m+1)(n+1))$ for $T$ distinct pairs.
6. **Shortest first:** This fails. For `["01", "000", "111"]` with budgets 3 and 3, it takes `"01"` first, and then nothing else fits. The best answer is 2. Shortest first ignores which budget a string uses. Sorting does work when only one budget matters.

**Pitfalls:**

- Running either loop upward allows a string to be used again.
- The loops must include the cells `z == a` and `o == b`, because a string may use a budget exactly.
- `m` belongs to zeros and `n` to ones, and it is easy to swap them.
- `[[0] * (n + 1)] * (m + 1)` makes every row the same list. Build each row separately.
- An empty string is valid and adds 1 to every cell.
- Saving results by index alone is wrong, because the budgets left are part of the state.

**How to say it in the interview:**

1. "I will restate it: I pick as many strings as I can, with at most m zeros and n ones in total. Each entry is used once."
2. "The brute force tries leaving out and picking each string. That is $O(2^k)$ time and $O(k)$ stack space."
3. "The rest of the answer depends only on the index and the two budgets left. If I save those results, I get $O(kmn)$ time and space."
4. "Each string needs only the results from before it, so one m by n table is enough. I fill it from large budgets to small ones, so that no string is used twice."
5. "I will write the code and trace `01`, `000`, `111` with budgets 3 and 3. The answer is 2, and picking the shortest first would give 1."
6. "The final cost is $O(kmn)$ time and $O(mn)$ table space. I would also check an empty list, zero budgets and a string that uses a budget exactly."
