# g018 solution: Count Perfect Wake Numbers up to N

**Clarifying questions:**

- Which third rule applies: "no strict valley" or "no digit has a higher neighbor"? The record shows 123 changes answer between them.
- Do the first and last digits count as possible valleys? The usual answer is no, because each has only one neighbor.
- How large can `n` get? Is it a fixed bound such as 9999, or up to $10^{18}$?
- Is the count over `[1, n]` inclusive, and should `n <= 0` return 0?
- Does the interviewer want a general digit DP, or would a closed form be acceptable?

**Brute force:**

Loop over every value from 1 to `n` and run the Part 1 checker on it. The checker scans the $d$ digits once with a bitmask for repeats, so it costs $O(d)$. The full count costs $O(n \log_{10} n)$ time and $O(1)$ extra space. That is fine for 9999 but impossible for $n = 10^{18}$.

A smarter brute force uses backtracking. It builds numbers digit by digit, only adds unused nonzero digits, and prunes as soon as the last three digits form a valley. It visits only valid prefixes, and there are at most 9841 perfect numbers, so it is fast. It is a good cross-check, and `generate_perfect_wake` implements it.

**Optimal approach:**

Use a digit DP over the decimal digits of `n`. The key insight is that the neighbor rule only looks at three consecutive digits. When we place a new digit $c$, we only need the previous two digits $a$ and $b$ to decide whether $b$ just became a valley. The distinct-digit rule needs a 9-bit mask of the digits already used.

The state is `(pos, mask, p2, p1, tight, started)`.

- `pos` is the current position in the digit string of `n`.
- `mask` holds the digits used so far.
- `p2` and `p1` are the last two digits, with 0 meaning "none yet."
- `tight` is true while the prefix equals the prefix of `n`, so the next digit is capped at `n`'s digit.
- `started` is false while we are still in leading positions that we leave empty. This handles numbers shorter than `n`.

At each position we may stay unstarted (only if not started yet), or we place a digit $d$ from 1 to the cap. We skip $d$ when it is already in the mask. We also skip it when `p2` exists and $p_1 < p_2$ and $p_1 < d$, because then $p_1$ is a valley. At the end we count 1 when `started` is true.

A useful structural fact helps both the explanation and the checks. With distinct digits, "no strict valley" means the digits rise to one peak and then fall. If the sequence ever went down and then up, the turning point would be a valley. So a perfect number with $k$ digits is a choice of $k$ digits, with the largest as the peak, and every other digit placed left or right of it. That gives the closed form

$$\text{count}(k) = \binom{9}{k} \cdot 2^{k-1}, \qquad \sum_{k=1}^{9} \binom{9}{k} 2^{k-1} = \frac{3^9 - 1}{2} = 9841.$$

**Why it is optimal:**

The input has $d = \lfloor \log_{10} n \rfloor + 1$ digits, and any correct method must read them, so $\Omega(d)$ is a lower bound. The number of DP states at each position is bounded by a constant, because there are at most $2^9$ masks, $10 \times 10$ pairs of last digits and two values for each flag. So the DP runs in $O(d)$ time for fixed base 10, which matches the lower bound up to a constant. When $n \ge 987654321$, the answer is the constant 9841, because no tenth distinct digit exists. The code has no special case for this, so it still runs the DP over every position of $n$.

**Complexity:**

- Time: $O(d \cdot 2^9 \cdot 10^2 \cdot 9)$ in the worst case, which is $O(d)$ for base 10. In practice only reachable states are visited, so it runs in a few milliseconds.
- Space: $O(d \cdot 2^9 \cdot 10^2)$ for the memo, which is $O(d)$ for base 10.
- Part 1 checker: $O(d)$ time and $O(1)$ space.

**Variants:**

- **Minority rule:** Change only the triple check. The middle digit $b$ is allowed only when $b > a$ and $b > c$. The same DP works because the rule still looks at three digits. Under this rule no number with four or more digits can pass, since two neighboring interior digits cannot both be above each other. Up to 9999 the count is 249 (9 one-digit, 72 two-digit, 168 three-digit).
- **Fixed range [1, 9999]:** Call the DP with `n = 9999`. The answer is $9 + 72 + 336 + 1008 = 1425$. With so small a range, brute force is also acceptable, but state its cost first.
- **Exactly K digits:** Use the prefix difference `count(10^K - 1) - count(10^(K-1) - 1)`. Under the main rule the closed form $\binom{9}{K} 2^{K-1}$ gives the same value in $O(1)$. Any $K > 9$ gives 0.

**Follow-ups:**

1. **Complexity of Part 1 and brute force:** The checker is $O(d)$ time and $O(1)$ space. The brute-force count is $O(n \log n)$, so it fails once $n$ reaches about $10^9$.
2. **Generalizing from the first two digits:** With two digits, the only rules are "different" and "nonzero," so the count is $9 \times 8 = 72$. A third digit introduces the valley check, which needs the previous two digits. That observation tells us exactly which state to carry, and the DP follows.
3. **Exactly K digits:** Use the prefix difference or the closed form, as described above.
4. **Huge n:** The DP state does not grow with $n$ beyond the position count. Every perfect number has at most 9 digits, so any $n \ge 987654321$ returns 9841. Python integers handle $10^{18}$ without trouble.
5. **Range [L, R]:** Return `count(R) - count(L - 1)`, and clamp `L` to at least 1.
6. **Verification:** Compare the DP with the backtracking generator for random `n`, and compare full-length counts with the closed form. The test file does both and also checks every `n` up to 30000 against a plain loop.

**Pitfalls:**

- Forgetting leading positions. Without the `started` flag, the DP counts only numbers with exactly as many digits as `n`, or it lets a leading 0 sneak in as a real digit.
- Keeping `tight` true after an unstarted position. A shorter number is always below `n`, so `tight` must drop to false.
- Checking the valley at the wrong digit. The new digit $c$ completes the triple for the previous digit $p_1$. It does not test $c$ itself, because $c$ might be the last digit.
- Treating the end digits as possible valleys. They have only one neighbor.
- Mixing up the two rules. Ask first, because 123 flips between them.
- Memoizing on `tight` and `started` is fine but must include them in the key. Otherwise a tight state reuses a loose state's answer.
- Returning 1 for `n = 0`. The range starts at 1, so the count is 0.

**How to say it in the interview:**

1. "I will confirm the rule first. Is 123 perfect, and are the end digits allowed to be lower than their single neighbor?"
2. "Part 1 is a single pass with a 9-bit mask for repeats and a check on each interior triple. It runs in O(d) time."
3. "Brute force over 1 to n costs O(n log n), which is fine for 9999 but not for large n. So I will count with a digit DP."
4. "The rule only looks at three consecutive digits, so my state is the position, the used-digit mask, the last two digits, a tight flag and a started flag."
5. "When I place a digit, I skip it if it is used, or if it makes the previous digit a valley. The number of states per position is constant for base 10, so the DP is O(d)."
6. "I can check it two ways. A backtracking generator should give the same count, and the full-length count should equal C(9, k) times 2 to the k minus 1, because a valid number rises to one peak and then falls."
