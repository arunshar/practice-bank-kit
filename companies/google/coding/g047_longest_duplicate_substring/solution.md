# g047: Longest Duplicate Substring, solution notes

**Clarifying questions:**

- What is the largest input length? This decides whether $O(n^2)$ is acceptable.
- What is the alphabet? Is it lowercase letters only, or arbitrary characters?
- May the two occurrences overlap? The statement says yes, and confirming it shows care.
- If several answers tie, may I return any one of them?
- Do you want the substring or only its length?

**Brute force:**

For every pair of start positions `i < j`, compute the length of the common prefix of the suffixes at `i` and `j`, and keep the largest. This costs $O(n^3)$ in the worst case, because each comparison can take $O(n)$ time. A slightly better baseline stores every substring of each length in a set, which still costs $O(n^2)$ substrings of average length $O(n)$, so the work is about $O(n^3)$ characters. A dynamic program over pairs, where `dp[i][j] = dp[i+1][j+1] + 1` when `s[i] == s[j]`, brings this down to $O(n^2)$ time. For $n = 3 \times 10^4$ that is about $9 \times 10^8$ steps, which is too slow.

**Optimal approach:**

The key fact is monotonicity. If some substring of length $L$ occurs twice, then its first $L-1$ characters also occur twice. So the predicate "a duplicate of length $L$ exists" is true for every length up to the answer and false above it. This lets us binary search on $L$ between 0 and $n$.

For a fixed $L$, we check for a duplicate with a Rabin-Karp rolling hash. We compute the hash of the first window of length $L$. To slide the window one step, we multiply the hash by the base $B$, subtract the outgoing character times $B^L$, and add the incoming character, all modulo a large prime $M$. We keep a hash table from each hash value to the start positions seen so far. When a new window's hash is already in the table, we compare the actual substrings. A true match means a duplicate of length $L$ exists. The binary search keeps the start index of the last successful length, so we can slice the answer at the end.

The code uses $M = 2^{61} - 1$ and $B = 131$. It confirms every hash match with a slice comparison, so the answer is always correct even if a collision happens.

**Why it is optimal:**

Any correct method must at least read the whole string, so $\Omega(n)$ is a lower bound. Linear-time methods exist with a suffix automaton or a linear suffix array (SA-IS), but they are too long to write in 45 minutes. The binary search method does $O(\log n)$ passes of $O(n)$ expected work, so it reaches $O(n \log n)$ with short, clear code. That is the expected target in an interview. The suffix array method in `solution.py` gives a deterministic alternative.

**Complexity:**

- Time: $O(n \log n)$ expected. Each check is $O(n)$ when collisions are rare, and the binary search runs $O(\log n)$ checks. The slice comparisons cost $O(L)$ only on real matches or rare collisions.
- Space: $O(n)$ for the hash table of window starts.
- The code slices a window only on a hash hit. Slicing every window would add $O(L)$ per window and make each check $O(nL)$.
- The k-times and non-overlapping checks keep going after a verified match that does not yet succeed. Each such match costs an $O(L)$ comparison, so a periodic input such as `"abab..."` makes those checks $O(nL)$ in the worst case. Trusting a 61-bit hash, or a pair of hashes, without the comparison brings each check back to $O(n)$ with a tiny error chance.
- Suffix array version: $O(n \log^2 n)$ time with a comparison sort in each doubling round, and $O(n)$ space. A radix sort per round gives $O(n \log n)$.

**Variants:**

- **Length only:** Run the same binary search and return the final `lo`. The function is `longest_dup_length`.
- **At least k times:** Monotonicity still holds, because every occurrence of a length-$L$ string contains an occurrence of its prefix. The check counts occurrences of each distinct window and succeeds when one reaches `k`. The function is `longest_substring_at_least_k`. With a suffix array, the answer is the largest minimum LCP over any `k - 1` adjacent LCP values, which a sliding-window minimum finds.
- **Non-overlapping:** Monotonicity still holds, because if two copies of length $L$ start at `i` and `j` with `j - i >= L`, their prefixes of length $L-1$ are also disjoint. The check stores the earliest start of each distinct window and succeeds when a later start is at least $L$ positions away. The earliest start is the best partner, so storing only it is enough. The function is `longest_non_overlapping_dup`.

**Follow-ups:**

1. **Why binary search is valid:** The predicate is monotone in $L$, as argued above. A duplicate of length $L$ gives a duplicate of every shorter length, so the set of good lengths is a prefix of $0, 1, \dots, n$.
2. **Target complexity and plan:** State $O(n \log n)$ before writing code. The plan is to write the $O(n^2)$ baseline in words, argue monotonicity, write the rolling-hash check as its own function, and then wrap it in the binary search.
3. **Hash collisions:** With one modulus $M \approx 2.3 \times 10^{18}$, the chance that two different windows of length $L$ collide is at most about $L/M$ per pair when the base is chosen at random. Over $n$ windows the chance of any collision is at most about $n^2 L/M$, which is still tiny at $n = 3 \times 10^4$. The code still confirms every match with a direct comparison, so a collision can only cost time and never correctness. An adversary who knows $B$ and $M$ could force collisions, so a random base defends against that case.
4. **Testing the check alone:** Call `_find_repeat(s, L)` on small strings with known answers, such as `"banana"` with $L = 3$ (a hit) and $L = 4$ (a miss). Then compare the full function against a brute force on random short strings over a small alphabet, which produces many repeats.
5. **Deterministic method:** Build a suffix array and the LCP array with Kasai's algorithm. The answer is the suffix at the position with the largest adjacent LCP value, cut to that length. Any repeated substring is a common prefix of two suffixes, and the longest common prefix among all pairs always appears between two neighbors in sorted order.
6. **Cost of the baseline:** The DP over pairs is $O(n^2)$ time and can use $O(n)$ space with a rolling row. At $n = 3 \times 10^4$ it does close to $10^9$ steps, which is far too slow in Python and borderline in C++.

**Pitfalls:**

- Negative values after the subtraction step. Python's `%` returns a non-negative result, but in Java or C++ you must add $M$ before taking the modulus.
- Overflow in other languages. A product of two values near $2^{61}$ overflows 64-bit integers, so use 128-bit multiplication or a smaller modulus such as $10^9 + 7$ with double hashing.
- Trusting the hash without comparing substrings. This can return a wrong answer on a collision.
- Off-by-one errors in the binary search. Use the upper-middle `mid = (lo + hi + 1) // 2` with `lo = mid` on success, or the loop never ends.
- Forgetting the empty and one-character inputs, which must return `""`.
- Losing the start index. Record the start from the last successful check, because the final check may fail.

**How to say it in the interview:**

1. Restate the problem, confirm that overlap is allowed and ask for the input size. Say that $n$ near $3 \times 10^4$ rules out $O(n^2)$.
2. Describe the $O(n^2)$ DP baseline in two sentences, and explain why it is too slow.
3. State the monotonicity fact and say that it makes binary search on the length valid, giving $O(\log n)$ checks.
4. Explain the rolling-hash check for one length, including how the outgoing character is removed, and say that every hash hit is confirmed by a direct comparison.
5. Write the check as its own function, test it on `"banana"` with lengths 3 and 4, and then write the binary search around it.
6. Close with the complexity, $O(n \log n)$ expected time and $O(n)$ space, and mention the suffix array plus LCP method as a deterministic alternative.

**Source examples:** Both reference examples (`"banana"` gives `"ana"` and `"abcd"` gives `""`) match the code, so no example needed correction.
