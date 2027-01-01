# g149: solution

Let $n$ be the length of the string, and let $d$ be the number of distinct letters in it, so $d \le 26$.

**Clarifying questions:**

- Do letter counts matter, or only which letters appear? Only the set matters.
- Must the substrings touch? Yes, they meet right after index `j`.
- How long can the string be? This decides whether a quadratic method is enough.
- Are there only lowercase letters?

**Brute force:** Try every triplet and compare the two sets. There are $(n-1)n(n+1)/6$ triplets. With sets that grow as `k` moves, each triplet costs $O(1)$, so the time is $O(n^3)$.

**A quadratic method:** Fix the split after index `j`. Move `i` to the left from `j` and keep the letter set as a 26-bit number. Count in a hash map how often each set appears. Do the same on the right side with `k`, and add the left count for each set that you see. This takes $O(n)$ expected time for one split and $O(n^2)$ in all, with $O(d)$ extra space. It is easy to write, and it is a good first version.

**Optimal approach:** For one split, the left set changes only when `i` reaches a letter that was not seen yet. That happens at the last place of each letter at or before `j`. So there are at most $d$ different left sets. The right set changes only at the first place of each letter after `j`.

1. Keep a list `behind` with the last place of each letter at or before `j`, nearest first.
2. Keep a list `ahead` with the first place of each letter after `j`, nearest first.
3. For $t = 1, 2, \ldots$, add the $t$-th letter of each list to the set of its side. After this step each side has exactly $t$ letters.
4. If the two sets are equal, multiply the number of starts by the number of ends that give this set, and add the product to the total.

The starts for size $t$ run from just after `behind[t+1]` up to `behind[t]`. If there is no next letter, they begin at index 0. The ends are the mirror image, up to the end of the string.

The key insight in step 3 is that equal sets have equal sizes. The left set with $t$ letters can match only the right set with $t$ letters. One comparison for each size is enough, and no hash map is needed.

Moving the split by one changes little. The letter at the new `j` leaves the front of `ahead` and returns at its next place, if it has one. In `behind` its old place is removed and `j` goes to the front.

Here is the split of `"abab"` at `j = 1`. `behind` is `[1, 0]`, for the letters b and a. `ahead` is `[2, 3]`, for the letters a and b.

| $t$ | left set | right set | starts | ends | added |
|---|---|---|---|---|---|
| 1 | {b} | {a} | 1 | 2 | 0 |
| 2 | {a, b} | {a, b} | 0 | 3 | $1 \cdot 1 = 1$ |

The splits at `j = 0` and `j = 2` add 0, so the answer is 1.

**Why it is optimal:** Take a string of $n \ge 2$ copies of `a`, where every triplet matches. Suppose a method never reads index $p$. If that letter is `b`, every triplet that covers $p$ has a `b` on one side only, so it no longer matches. The answer is then smaller, and the method cannot notice. It must therefore read all $n$ letters, which takes $\Omega(n)$ time. For a fixed alphabet of 26 letters the method above is $O(n)$, so it matches the bound up to a constant factor.

**Complexity:** Each split costs $O(d)$ for updating the two lists and $O(d)$ for the comparison. The time is $O(n \cdot d)$, which is at most about $26n$ set comparisons. The space is $O(n)$ for the table of next places. The method that counts triplets never looks at them one by one.

**Variants:**

1. **The longest pair:** For a split and a set that match, the longest pair uses the smallest start and the largest end. Compare these candidates over all splits. The cost does not change.
2. **Equal numbers of each letter:** Equal counts force equal lengths. For each split, grow both sides by one letter at a time. Keep the surplus of each letter and the number of letters whose surplus is not 0. The two sides match when that number is 0. There are $\lfloor n^2/4 \rfloor$ steps of $O(1)$ each, and each split also clears 26 counters. The time is $O(n^2 + 26n)$ and the extra space is $O(n)$. I do not claim that a quadratic time is needed.

**Follow-ups:**

1. **Limit on the length:** For $n = 2000$ the quadratic method needs about $4 \times 10^6$ steps, which is fine. For $n = 10^5$ it needs about $10^{10}$, which is too slow. The faster method needs about $2.6 \times 10^6$ comparisons there. Ask for the limit before you code.
2. **A larger alphabet:** The time becomes $O(n \cdot d)$ for $d$ distinct characters, which is quadratic when almost all characters differ. A set no longer fits in one machine word. Keep the number of letters that are on exactly one side, and update it in $O(1)$ when a letter joins. The sets are equal when that number is 0.
3. **Substrings that only must not overlap:** Sweep `j` in the same way, and keep a hash map from letter set to the number of substrings that end at or before `j`. Each split adds at most $d$ groups to the map. Then look up the at most $d$ groups of substrings that start at `j + 1`, and multiply. Each pair is counted once, at the start of its second substring. The time is $O(n \cdot d)$ expected. This version is not in `solution.py`.
4. **Size of the answer:** The largest value is $(n-1)n(n+1)/6$, for a string with one repeated letter. For $n = 10^5$ that is about $1.67 \times 10^{14}$. It overflows a 32-bit integer and fits in a 64-bit one.
5. **Several machines:** The splits are independent, so give each machine a range of `j` and add the results. Each machine first needs the two lists for its first split. It also needs the whole string near its range, until all letters have appeared on both sides. In the worst case that is the full string.

**Pitfalls:**

- **Empty sides:** Both substrings need at least one letter, so `j` stops at $n - 2$.
- **Off by one in a group:** The starts for a set end at the place where its last new letter appears. They begin one index after the next new letter.
- **The last group:** When no further letter exists, the group reaches the end of the string. Forgetting this loses `"aaa"`.
- **Comparing every left set with every right set:** That costs $d^2$ per split. Equal sizes make it $d$.
- **Mixing up sets and counts:** `aab` and `ba` match here. They do not match in variant 2.
- **Checking letters with `islower`:** In Python it accepts accented letters. Compare with `a` and `z`.

**How to say it in the interview:**

1. "I will fix the split, because then the two sides are independent."
2. "A simple version stores the letter set as a bit mask and counts masks on both sides. That is quadratic. May I ask how long the string can be?"
3. "For one split the left mask changes only at the last place of each letter, so there are at most 26 different masks on each side."
4. "Equal sets have equal sizes, so I compare the set of size one with size one, two with two, and so on."
5. "For each match I multiply the number of starts by the number of ends."
6. "When the split moves by one, only one letter changes its place in each list. The total is about 26 times $n$."
7. "I will check `abab`, which gives 1, and `aaa`, which gives 4."
