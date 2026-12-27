# g050: Solution notes

**Clarifying questions:**

- Are the indices zero-based? The example output `2 4 12` only works with zero-based indices, so I would confirm that.
- Is `n >= 2` guaranteed, or should I handle a missing pair?
- Does the tie rule compare `(i, j)` lexicographically, so the smaller `i` wins first?
- Can values be negative, and how large can the sum get? The answer tells me whether overflow matters.
- Should I read from standard input and print one line, or write a function that returns a tuple?

**Brute force:**

Try every pair `i < j`, compute `total` and `middle` by summing the slices, and keep the best score. Scanning pairs in lexicographic order with a strict `>` comparison keeps the smallest tied pair. Summing each slice makes this $O(n^3)$ time. With prefix sums `P`, each pair costs $O(1)$ because `total = P[j+1] - P[i]` and `middle = P[j] - P[i+1]`, so the brute force drops to $O(n^2)$ time and $O(n)$ space. Both are far too slow for $n = 2 \cdot 10^5$.

**Optimal approach:**

The key insight is algebra. The middle elements appear once in `total` and once in `middle`, so they cancel:

$$\text{total} - \text{middle} = \sum_{k=i}^{j} a_k - \sum_{k=i+1}^{j-1} a_k = a_i + a_j.$$

The task is now "find the largest `arr[i] + arr[j]` with `i < j`". I scan `j` from left to right. For each `j`, the best partner is the largest value in `arr[0..j-1]`, so I keep a running maximum and the earliest index where it occurs. I update the running maximum only on a strictly larger value, which keeps the earliest index. I then compare each candidate `(i, j, value)` to the current answer by value first and by `(i, j)` second.

The tie rule works because the true answer `(i*, j*)` must use the earliest index of the prefix maximum before `j*`. Any earlier index with the same value would give the same score with a smaller `i`. My scan evaluates exactly that candidate at step `j*`, and the comparison keeps it.

**Why it is optimal:**

Any correct algorithm must read every element. If it skipped `arr[k]`, an adversary could make `arr[k]` huge and change the answer. That gives an $\Omega(n)$ lower bound on time, and the scan matches it with $O(1)$ extra space.

**Complexity:**

Time is $O(n)$ with one pass. Extra space is $O(1)$, not counting the input.

**Variants:**

- **Value only:** Run the same scan and return the third field. The tie rule then does not matter, so a "top two values" scan also works.
- **Minimum gap `j - i >= d`:** At step `j`, index `j - d` becomes a legal left endpoint. Fold it into the running maximum before forming the candidate. The cost stays $O(n)$ time and $O(1)$ space. Return `None` when `d > n - 1`.
- **Distance penalty `arr[i] + arr[j] - (j - i)`:** Split the score into `(arr[i] + i) + (arr[j] - j)`. Keep the running maximum of `arr[i] + i` and its earliest index. The scan is still one pass.
- **Streaming:** The scan already uses only the running maximum, its index and the best answer. Each new value costs $O(1)$ time and the memory is $O(1)$. `StreamingBestPair` in `solution.py` implements this.

**Follow-ups:**

1. **From brute force to the insight:** Start with the $O(n^3)$ slice sums. Prefix sums cut each pair to $O(1)$ and give $O(n^2)$. Writing the prefix expression out shows `(P[j+1] - P[i]) - (P[j] - P[i+1]) = arr[i] + arr[j]`, and that leads to the $O(n)$ scan. Saying this chain out loud matches what the candidate in the report did.
2. **Lexicographically largest pair on ties:** The largest `i` should win now. Keep the latest index of the prefix maximum by updating on `>=`, and replace the answer on an equal score when `(i, j)` is larger. Everything else stays the same.
3. **All negative values or many equal maxima:** The scan never assumes a positive value. It starts from `arr[0]` and the pair `(0, 1)`, so it never uses a sentinel such as 0 that could beat real negative sums. With many equal maxima, the strict `>` update keeps the first copy as `i`, and the first later copy becomes `j`.
4. **Overflow:** Each value is at most $10^9$ in size, so the pair sum `arr[i] + arr[j]` lies in $[-2 \cdot 10^9, 2 \cdot 10^9]$. That range fits inside the 32-bit signed range of about $\pm 2.147 \cdot 10^9$, but the margin is thin. The prefix sums of the brute force reach $2 \cdot 10^{14}$ in size, and those do overflow 32 bits. Use `long` in Java or `long long` in C++ for safety. Python integers do not overflow.
5. **Top `k` pairs (the "Kth largest" tag):** Every pair in the top `k` uses two elements from the top `k + 1` elements ranked by value descending and index ascending. If an element `b` sits outside that set, at least `k + 1` elements outrank it. At most one of them is the partner, so pairing the partner with each of the others gives at least `k` strictly better pairs. So I select `m = min(n, k + 1)` elements with a heap in $O(n \log m)$, then rank the $O(m^2)$ pairs among them. The total is $O(n \log k + k^2 \log k)$. A heap of frontier pairs can bring the second term down when `k` is large.

**Pitfalls:**

- Initializing the best score to 0 gives a wrong answer when every value is negative.
- Updating the running maximum with `>=` moves `i` to a later index and breaks the smallest-pair tie rule.
- Forming the candidate after updating the running maximum can pair `j` with itself, which violates `i < j`.
- Picking the two largest values independently can return them in the wrong order or ignore the tie rule. Always report the smaller index first.
- Using 32-bit integers for prefix sums overflows, because they can reach $2 \cdot 10^{14}$ in size. The pair sum itself just fits, so a 64-bit type is the safe default.
- Reading input line by line can fail when the values span several lines, so read all tokens at once.

**Source check:** The reported example `[3, -2, 7, 1, 5]` with output `2 4 12` is consistent. The slice from index 2 to index 4 sums to 13, the middle element is 1, and `7 + 5 = 12`. No pair scores higher, since 7 and 5 are the two largest values.

**How to say it in the interview:**

1. Restate the score and confirm zero-based indices, the tie rule, and the value range.
2. Give the brute force, then improve it with prefix sums to $O(n^2)$.
3. Write the prefix-sum expression and show that it collapses to `arr[i] + arr[j]`, because the middle terms cancel.
4. Describe the one-pass scan with a running maximum and its earliest index, and explain why that index satisfies the tie rule.
5. Code it, then trace the example and an all-negative case such as `[-5, -1, -3, -2]`, which should give `1 3 -3`.
6. State $O(n)$ time and $O(1)$ space, mention 64-bit sums, and offer the minimum-gap and top-`k` extensions.
