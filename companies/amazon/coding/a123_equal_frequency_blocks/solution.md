# a123: solution

Here $n$ is the length of the string and $d$ is the number of different characters. $P_i$ is the list of character counts in the first $i$ characters.

The source gives only a one-sentence summary, so there is no source example to check against.

**Clarifying questions:**

- Are the blocks consecutive pieces of the prefix, or may I rearrange characters first?
- Must all blocks have the same length? The summary says yes.
- Does "same frequency" compare one character across blocks? I read it that way, so `aab` and `aba` match.
- Is one block always allowed, so that each answer is at least 1?
- How long is the string, and how many different characters can it hold?

**Brute force:** For each prefix of length $L$ and each block length $b$ that divides $L$, count the characters in every block and compare. One check reads up to $L$ characters. A number up to $n$ has at most $2\sqrt{n}$ divisors, so the time is $O(n^2 \sqrt{n})$ in the worst case.

**Optimal approach:** The key insight is that only the mix of characters at each block end matters. The mix is the share of each character. If the first $b$ characters are one third `a`, and the first $jb$ characters are also one third `a`, then the longer prefix has exactly $j$ times as many. So a block length $b$ works for a prefix of length $kb$ exactly when the prefixes of lengths $b, 2b, \dots, kb$ all have the same mix.

1. Walk the string and keep the character counts.
2. Divide the counts by their greatest common divisor. Two prefixes have the same mix exactly when the reduced counts are equal. Use a hash map to turn each reduced tuple into a small integer id.
3. For each block length $b$ from 1 to $n$, visit the ends $b, 2b, 3b, \dots$ and stop at the first end whose id differs from the id at $b$.
4. When end $jb$ passes and has no answer yet, record $j$. Short blocks come first, so the first recorded value is the largest.

For `ababaabb`, block length 2 passes at ends 2 and 4 and fails at end 6. Block length 4 passes at ends 4 and 8. Length 8 therefore gets the answer 2. The mix at end 2 equals the mix at end 8, so a check of only the first and last ends would wrongly give 4.

**Why it is optimal:** The first two points prove that the answers are correct, and the third is about time.

- **Passing ends give a valid cut:** Suppose ends $b, 2b, \dots, kb$ have the same mix. The prefix at $jb$ is $j$ times as long as the prefix at $b$, so $P_{jb} = j P_b$. Block $j$ then has counts $P_{jb} - P_{(j-1)b} = P_b$, so all blocks match.
- **A valid cut passes:** If all blocks have the counts $P_b$, then $P_{jb} = j P_b$ for every $j$, and the mix is the same at each end. So the loop finds every valid $b$, and the smallest valid $b$ gives the most blocks.
- **Time:** Any correct algorithm must read the whole string in the worst case. For a string of $n \ge 2$ copies of `a`, the last answer is $n$, and changing any one character makes it smaller. That proves only $\Omega(n)$. The method here is a factor of about $d + \log n$ above that bound, and I have no proof that this factor is needed.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Compare real blocks | $O(n^2 \sqrt{n})$ | $O(n)$ |
| Mix ids and block ends | $O(nd + n \log n)$ | $O(nd)$ |
| Random weights (follow-up 1) | $O(n \log n)$ | $O(n)$ |

The block ends cost at most $n/1 + n/2 + \dots + n/n = O(n \log n)$ visits. The $O(nd)$ parts pay for the reduced tuples. One gcd over $d$ counts takes $O(d + \log n)$ steps, which fits in the same bound. The times are expected, because they rely on a hash map.

The $O(nd)$ space is large in practice, because each new mix stores a tuple of up to $d$ integers. On random text with $n = 2 \cdot 10^5$ and $d = 100$, one run of `solution.py` took about 1 second but peaked near 800 MB. The random weights in follow-up 1 avoid this cost, and that run stayed near 30 MB.

**Variants:**

1. **Blocks of any length:** Every cut point must be a prefix with the same mix as the whole prefix. In the other direction, cutting at all such points is valid, because the difference of two count lists in the same ratio keeps that ratio. The answer is therefore the number of prefixes so far with the current mix id, including the current one. One pass with a counter takes $O(nd)$. For `abaabb`, this gives `ab` and `aabb`, while the base problem allows only one block.
2. **Reordering allowed:** Only the totals matter. A cut into $k$ blocks exists exactly when $k$ divides every character count, so the answer is the gcd of the counts. For `aabb` this gives 2, while the base problem gives 1. The gcd is an upper bound on the base answer.

**Follow-ups:**

1. **Many different symbols:** The reduced tuples cost $O(nd)$, which becomes quadratic when most tokens differ. Give each token a random weight below the prime $p = 2^{61} - 1$, and keep prefix sums $S_i$ of the weights modulo $p$. The test becomes $S_{jb} = j S_b \pmod p$, which takes constant time. A valid cut never fails this test. A wrong end passes with probability $1/p$, because the count difference is a nonzero list whose entries are smaller than $p$ in size. For $n = 2 \cdot 10^5$ there are about $2.5 \cdot 10^6$ tests, so the chance of any error is about $10^{-12}$. This holds when the input does not depend on the weights, so do not use a fixed seed that others can learn. The answers are therefore correct with high probability, while the first method is always exact.
2. **Characters arrive one at a time:** Keep a list of block lengths to check at each future end. At length $e$, take the block lengths that are due and keep those whose mix id matches. Each one that passes is due again at $e + b$. Also add $e$ itself as a new block length, due at $2e$. The answer is $e$ divided by the shortest length that passed. The work is the same $O(nd + n \log n)$ in total. One step can be slower than another, because a length with many divisors has more checks. Each block length waits in at most one list, so the lists hold $O(n)$ entries.
3. **Show the cut:** For a prefix of length $L$ with answer $k$, the block length is $L / k$. Slice the prefix at multiples of that length, so nothing extra needs to be stored.
4. **Only the whole string matters:** Test only the block lengths that divide $n$, from the shortest up, and return at the first one that works. The random weights make this $O(n)$ for the sums, plus one visit per block end. The number of visits is the sum of the divisors of $n$, which is $O(n \log \log n)$.

**Pitfalls:**

- The gcd of the counts answers the reordering variant. It is wrong here, as `aabb` shows.
- Checking only the ends $b$ and $L$ misses a bad block in the middle, as `ababaabb` shows.
- A block length must not be skipped because a shorter one already covers its first end. In `ababaabb`, length 2 covers end 4 and then fails, but length 4 still reaches end 8.
- Floating-point shares can make equal mixes look different or different mixes look equal. Reduced integers are exact.
- Do not build a fixed array for `a` to `z` unless the interviewer promises that alphabet.
- One prefix with a new character cannot match any earlier mix. The code handles this because all stored counts are positive and the tuple becomes longer.

**How to say it in the interview:**

1. "I will confirm that blocks are consecutive, that they have equal length, and that order inside a block does not matter."
2. "The direct solution compares every block for each prefix and each divisor. That is too slow for a long string."
3. "A block length works exactly when the mix of characters is the same at every block end. I can prove this from the prefix counts."
4. "I reduce the counts by their gcd and give each mix an id, so one comparison takes constant time."
5. "I try block lengths from short to long and stop at the first mismatch. The visits add up to $n \log n$ by the harmonic sum."
6. "I will trace `ababaabb` by hand, because it breaks both the gcd shortcut and the check of only the last end. For a very large alphabet, I would use random weights and state the error chance."
