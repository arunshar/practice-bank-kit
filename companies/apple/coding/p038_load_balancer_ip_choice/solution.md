# Solution for p038: Weighted random choice of a load balancer IP

**Clarifying questions:**

- Is one call made for each list, or many calls on the same list? A load balancer makes many calls, so I plan to build once.
- Are the weights positive integers? The source says yes. I ask whether 0 can appear, because it changes the boundary rule.
- Can the same IP appear twice? I treat each position on its own, so the weights of a repeated IP add up.
- Do the weights change while requests arrive? I assume no first, and I handle it as a follow-up.
- May I use the random module of the language? I assume yes.

**Brute force:** Put each IP into a list as many times as its weight, and then pick one slot uniformly. This is correct, because entry $i$ owns $w_i$ of the $W = \sum w_i$ slots. The build takes $O(W)$ time and space, and a pick takes $O(1)$. The cost depends on the size of the weights, so it fails for large ones.

**Optimal approach:** Part 1 needs one line. Draw an index from 0 to $n - 1$ and return that entry.

For Part 2, picture the expanded list from the brute force without storing it. Number its slots from 1 to $W$. Entry $i$ owns one block of $w_i$ slots in a row, so only the end of each block matters. Those ends are the prefix sums.

1. Compute `prefix[i] = weights[0] + ... + weights[i]`.
2. Draw an integer $r$ uniformly from 1 to $W$, with both ends included.
3. Return the entry at the first index $i$ with `prefix[i] >= r`.

The source traces this example with weights `[1, 2, 7]` and prefix sums `[1, 3, 10]`:

| Draw $r$ | First index with `prefix[i] >= r` | IP |
|---|---|---|
| 1 | 0 | 10.0.0.1 |
| 2 or 3 | 1 | 10.0.0.2 |
| 4 to 10 | 2 | 10.0.0.3 |

A single call can scan the list, as `pick_weighted` does. For many calls, `WeightedPicker` stores the prefix sums once and finds the index with `bisect_left`.

**Correctness:** Take `prefix[-1]` before the first entry as 0. Entry $i$ is returned exactly when `prefix[i-1] < r <= prefix[i]`. That range holds $w_i$ integers, and each has probability $1/W$. The probability is therefore $w_i / W$.

**Why it is optimal:** The build has to read every weight. If one weight is never read, its value could be tiny or huge, and the right distribution differs between the two cases. The $O(n)$ build and the $O(n)$ single call therefore cannot be improved by more than a constant factor.

The $O(\log n)$ pick is what the interviewer asks for, but it is not the best possible. The alias method in follow-up 3 keeps the $O(n)$ build and picks in $O(1)$. I start with prefix sums because the code is short and easy to check.

**Complexity:** These counts treat one draw and one integer operation as $O(1)$.

| Code | Build | Pick | Update | Space |
|---|---|---|---|---|
| `pick_random`, `pick_from_fraction` | none | $O(1)$ | none | $O(1)$ |
| `pick_weighted` | none | $O(n)$ | none | $O(1)$ |
| `WeightedPicker`, `CountryPicker` | $O(n)$ | $O(\log n)$ | rebuild, $O(n)$ | $O(n)$ |
| `UpdatablePicker` | $O(n)$ | $O(\log n)$ | $O(\log n)$ | $O(n)$ |
| `RatioPicker` | $O(n)$ | $O(\log n)$ | rebuild, $O(n)$ | $O(n)$ |
| `QuickPicker` | $O(n)$ | $O(1)$ | rebuild, $O(n)$ | $O(n)$ |

**Variants:**

- **A, country by population:** This is the same code with other names. I allow a population of 0. The draw starts at 1 and the search takes the leftmost match, so an entry with an empty block is never chosen. State the two bounds aloud, because interviewers ask for them: $O(N)$ to build and $O(\log N)$ per lookup.
- **B, from `random.random()`:** The index is `int(fraction * n)`. The largest value of `random.random()` is $1 - 2^{-53}$, and the tests check that it stays in range for every size below 300. The float has 53 random bits, so the result is very slightly uneven when $n$ is not a power of two. `randrange` avoids that by drawing again when needed.
- **C, D and E:** These are the code for follow-ups 1, 2 and 3 below.

**Follow-ups:**

1. **The weights change often:** Changing one weight changes every later prefix sum, so an array costs $O(n)$ per update. A Fenwick tree stores sums of blocks whose sizes are powers of two.
   - An update adds the change to at most about $\log_2 n$ blocks.
   - A pick walks down from the largest block. It skips a block when the block's sum is smaller than what remains of the draw, and it subtracts that sum. This takes $O(\log n)$ with no separate binary search.
   - If updates are rare and picks are frequent, I would rebuild the prefix array and swap it in with one reference assignment. Readers then see either the old array or the new one.
2. **Float ratios:** The simple change is to draw a float in $[0, W)$ and search the float prefix sums. Rounding then moves each boundary by a tiny amount, which is harmless for normal traffic ratios.
   - I check three details. The ratios must be finite, the draw must not run past the last prefix sum, and an entry with ratio 0 must not win a draw of exactly 0.
   - `RatioPicker` shows the exact way. Every finite float is a fraction whose denominator is a power of two, so one common multiplier turns all ratios into integers. The integer method then applies unchanged. Very uneven exponents make those integers long, up to about 2,100 bits each, so the arithmetic gets slower.
3. **Constant time picks:** Use Vose's alias method. Draw $n$ columns, each of height $W$, and give entry $i$ an area of $n w_i$.
   - An entry with less than $W$ fills part of its own column. An entry with more than $W$ fills the rest, and its remaining area goes back into the work list.
   - Each step finishes one column, so the build takes $O(n)$ and each column has at most two owners.
   - A pick draws a column and a height, and it returns the owner of that point. The code keeps whole numbers, so rounding does not change the probabilities.
   - The cost is more code and a full rebuild after any change. For a short list the gain may be small, so I would measure it first.
4. **Why not repeat each IP:** Memory grows with the sum of the weights. One weight of $10^9$ needs $10^9$ list slots, which is about 8 GB of 8-byte references. The idea is fine for tiny weights. Dividing all weights by their greatest common divisor helps only when they share a large factor.
5. **A real load balancer:** The picker is one small part, and the other features decide which entries it may choose.
   - **Health checks:** Set the weight of a failed server to 0, and restore it after the server passes several checks. When every weight is 0, the caller must decide what to do, so the code raises an error.
   - **Connection draining:** A weight of 0 stops new requests to a server. Its open connections continue until they finish or reach a time limit.
   - **Sticky sessions:** Look up the client's server first, and use the weighted pick only for a new client or a dead server. Another way is weighted rendezvous hashing. It hashes the client and the server to $u$ in $(0, 1)$ and picks the server with the largest $-w / \ln u$.
   - **Even spread:** Random picks match the weights only on average, so short bursts can be uneven. Smooth weighted round robin gives a steadier order. Choosing the less loaded of two random servers also reacts to current load.

**Pitfalls:**

- `random.randint(a, b)` includes both ends. `randint(0, n)` can return $n$ and run off the list, so use `randrange(n)`.
- A draw from 0 to $W$ has $W + 1$ values, and it gives the first entry one slot too many.
- The search must match the draw. Use `bisect_left` with a draw from 1 to $W$, or `bisect_right` with a draw from 0 to $W - 1$. Mixing the two shifts every boundary by one.
- A strict comparison in the scan (`running > r`) makes the same mistake.
- Recomputing the prefix sums inside `pick()` turns every request into $O(n)$ work.
- A test that expects exact counts from a random function is wrong. Fix the seed and allow a margin.

**Testing:** I use two layers, as the source does. The first layer has cases with a certain answer, such as one entry, bad input and an entry with weight 0. The second layer compares observed shares with exact ones. With 100,000 draws and a share of 0.7, the standard error is about 0.0014, so a margin of 0.01 is about seven standard errors wide. My tests also compare random small inputs with the expanded list. They allow 5.5 standard errors and use fixed seeds.

**Check of the source:** Its examples are all consistent with its method, and the tests confirm them. The page connects this question to LeetCode 528, Random Pick with Weight.

**How to say it in the interview:**

1. "For equal chances I draw an index from 0 to n minus 1 and return that entry. In Python I use `randrange`, because `randint` includes the upper end."
2. "For weights, I imagine a list where each IP is repeated weight times. That is correct, but the memory grows with the weights."
3. "Each IP owns one block of that list, so I only store where each block ends. Those are prefix sums."
4. "I draw r from 1 to the total and take the first prefix that is at least r. With weights 1, 2 and 7, a draw of 1 gives the first IP, 2 or 3 the second, and 4 to 10 the third."
5. "The build is O(n) and each pick is O(log n) with binary search. I test one entry, a dominant weight, and the shares over 100,000 draws."
6. "If weights change often I use a Fenwick tree. If each pick must be constant time I use the alias method."
