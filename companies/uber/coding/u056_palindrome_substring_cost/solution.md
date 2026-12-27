# u056 solution: Total replacement cost to make every substring a palindrome

**Clarifying questions:**

- Does the sum run over index pairs, so that repeated substrings count each time? I assume yes.
- Is each substring priced from the original string, with no shared edits? I assume yes.
- What is the largest $n$, and do I return the full integer or a remainder? I assume $n \le 2 \cdot 10^5$ and the full integer.
- Which characters can appear? The method below works for any characters.

**Cost of one substring:** Position $l + t$ must match position $r - t$. Each mismatched mirrored pair needs one replacement, because changing either character fixes it. The pairs do not share characters, so `cost(l, r)` is exactly the number of mismatched mirrored pairs.

**Brute force:** Pricing every substring from scratch takes $O(n^3)$ time. Expanding around each of the $2n - 1$ centers with a running mismatch count takes $O(n^2)$ time and $O(1)$ space. The source page shows this quadratic version and warns that it may time out. For $n = 2 \cdot 10^5$ there are about $2 \cdot 10^{10}$ substrings, and it does one step for each. The candidate wrote that a linear solution was what they were missing.

**Optimal approach:** Swap the order of counting. Fix a pair of positions $i < j$ and ask how many substrings mirror $i$ onto $j$.

1. Such a substring must extend past $i$ on the left and past $j$ on the right by the same amount $t$. The amount runs from 0 to $\min(i, n - 1 - j)$, so the pair appears in $w(i, j) = \min(i + 1, n - j)$ substrings.
2. The answer is the sum of $w(i, j)$ over pairs with $s_i \ne s_j$. This equals the sum over all pairs minus the sum over pairs with equal characters.
3. The sum over all pairs is easy. A substring of length $L$ has $\lfloor L/2 \rfloor$ mirrored pairs, so the sum is $\sum_{L=2}^{n} (n - L + 1) \lfloor L/2 \rfloor$.
4. For equal characters, take the sorted positions of one character and put one pointer at each end. Call the two positions $p$ and $q$, with $p < q$.
   - If $p + 1 \le n - q$, every other position $j \le q$ also has $n - j \ge n - q \ge p + 1$. So $p$ contributes exactly $p + 1$ with each of its remaining partners. Add $(p + 1)$ times the number of partners and move the left pointer.
   - Otherwise $n - q < p + 1$, and every remaining $i \ge p$ has $i + 1 > n - q$. So $q$ contributes exactly $n - q$ with each partner. Add that product and move the right pointer.

**Worked example:** For `abca`, the sum over all pairs is $3 \cdot 1 + 2 \cdot 1 + 1 \cdot 2 = 7$. The only equal pair is positions 0 and 3, with weight $\min(1, 1) = 1$. The answer is $7 - 1 = 6$.

**Why it is optimal:** Any correct algorithm must read every character when $n \ge 2$. Suppose it skips one position on the all-`a` string, where the answer is 0. Changing that position to `b` makes the answer positive, yet the algorithm would see the same input and return 0. So $\Omega(n)$ time is needed, and this method takes $O(n)$.

**Complexity:** Time is $O(n)$ expected, because grouping uses a hash map and each pointer step retires one position. Space is $O(n)$ for the position lists. The alphabet size does not appear in the time bound.

**Variants:**

- **V1, DNA letters:** The same function works unchanged, because it never assumes a particular alphabet.
- **V2, one substring:** `substring_cost` walks two pointers inward and counts mismatches. It takes $O(r - l + 1)$ time and $O(1)$ space.
- **Another way to write the fast version:** Keep prefix sums of counts and of $i + 1$ for each letter. For each $j$, split the earlier equal positions at $i + 1 \le n - j$ and read both parts from the prefix sums. This is also fast, but it needs an $n$ by 26 table or a search per position.

**Follow-ups:**

1. **Answer size:** The sum over all pairs is about $n^3 / 12$. For $n = 2 \cdot 10^5$ that is about $6.7 \cdot 10^{14}$. This overflows 32 bits and fits in a signed 64-bit integer. Python integers do not overflow, but Java needs `long` for the total and for each product.
2. **Large alphabet:** Nothing changes. The groups are stored in a hash map, and their sizes add up to $n$. A per-letter table would instead cost $O(n)$ for every letter.
3. **Many queries:** For small $n$, fill a table with `cost(l, r) = cost(l + 1, r - 1) + (s[l] != s[r])`. It takes $O(n^2)$ time and memory, and each query is then $O(1)$. For large $n$ with few queries, run the two-pointer walk per query. When the queries are known in advance, group them by center $l + r$. One expansion per distinct center answers its whole group.
4. **Insertions instead of replacements:** The pairs are no longer independent, because an insertion shifts later characters. The cost becomes the length minus the longest palindromic subsequence. The standard interval recurrence uses `f(l, r) = f(l + 1, r - 1)` when the end characters match, and `1 + min(f(l + 1, r), f(l, r - 1))` otherwise. It fills all pairs in $O(n^2)$ time, so summing the table gives the total. The counting trick here does not carry over directly.
5. **Checking the fast version:** Write the quadratic center expansion first, and compare the two on random short strings over two or three letters. Small alphabets create many equal pairs, which exercises the subtraction. Then time one string with a single repeated letter and one with alternating letters at full size.

**Related problems:** The source page links this question to Palindromic Substrings (LeetCode 647), which uses the same center expansion. It also links Minimum Insertion Steps to Make a String Palindrome (LeetCode 1312), which is follow-up 4.

**Pitfalls:**

- The weight is $\min(i + 1, n - j)$. Using $\min(i, n - 1 - j)$ drops the substring that starts at $i$ and ends at $j$.
- Looping over all equal pairs is quadratic when one letter repeats, as in a string of only `a`.
- The number of substrings containing both $i$ and $j$ is $(i + 1)(n - j)$. That is the wrong count here, because the pair must also be mirrored.
- The visible samples can pass with the quadratic version. The report says that about half of the cases timed out.
- A 32-bit total overflows without an error in Java or C++.

**How to say it in the interview:**

1. "The cost of one substring is its number of mismatched mirrored pairs, since each pair needs exactly one change."
2. "Expanding around centers gives a correct $O(n^2)$ answer. At two hundred thousand characters that is too slow, so I will count by pairs."
3. "Positions $i < j$ mirror each other in $\min(i + 1, n - j)$ substrings, because both ends must grow by the same amount."
4. "I add that weight over all pairs with a simple sum by length, then subtract the pairs with equal letters."
5. "For each letter I walk two pointers over its positions. The end with less room fixes the minimum for all its remaining partners, so I add them in one step."
6. "That is linear time and space. I check it on `abc`, which gives 3, and against the quadratic version on random strings."
