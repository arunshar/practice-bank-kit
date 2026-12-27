# a063: Solution

**Clarifying questions:**

- Does `a` equal `A`? I assume that they differ, and I support the other rule as an option.
- What should I return on failure? I assume an empty string, and I point out that an empty input returns the same value.
- Which characters can appear? I assume any characters, so I count with a dictionary.
- May I return any valid answer? The source says yes.
- How long is the string, and do the first and last characters count as neighbors? I assume up to $10^5$ characters and no wraparound.

**Brute force:** Try every permutation and return the first one with no equal neighbors. This costs $O(n \cdot n!)$ time, so it only works for very short strings. The tests use it as a reference.

**Optimal approach:** The key insight is that only the most common character can cause failure. Let $m$ be its count and $n$ be the length.

1. Count the characters. If $m > \lceil n/2 \rceil$, return the failure value.
2. List the characters group by group, with the most common group first. The order of the other groups does not matter, so no sort is needed.
3. Write that list into positions 0, 2, 4 and so on, and then into positions 1, 3, 5 and so on.

For `aabbb` the list is `bbbaa`. The `b` characters fill positions 0, 2 and 4, and the `a` characters fill positions 1 and 3. The result is `babab`.

**Why the failure test is right:** Between two copies of the same character there must be at least one other character. So $m$ copies need at least $m-1$ others, which means $n - m \ge m - 1$ and $m \le (n+1)/2$. When the test passes, the filling below succeeds, so the condition is exact.

**Why the filling is valid:** A group that stays on even positions, or on odd positions, has no two members next to each other. At most one group is split between the two passes.

- The most common group is not split, because it has at most $\lceil n/2 \rceil$ members and there are that many even positions.
- Suppose another group is split. The first group used positions $0$ to $2m-2$, so the even positions of the split group are at least $2m$.
- The split group has at most $m$ members and at least one is on an even position. At most $m-1$ are on odd positions, so these are at most $2m-3$. The two parts are at least 3 apart, so they never touch.

**Why it is optimal:** Any correct algorithm must write $n$ characters when an answer exists, so it needs $\Omega(n)$ time. This method uses expected $O(n)$ time with a hash table, which matches the bound.

**Complexity:** Time is expected $O(n)$, and extra space is $O(n)$ for the groups and the output. A version that stores counts needs only $O(U)$ space beyond the output, where $U$ is the number of distinct characters.

**Variants:**

1. **Case is ignored:** Group by `char.casefold()` and store the original characters in each group. The same count test and filling then apply. `rearrange(text, ignore_case=True)` does this.
2. **Larger gap (mine):** Let $t$ be the number of characters that occur $m$ times, and let $k$ be the gap.
   - An answer needs $(m-1)k + t \le n$. Any window of $k$ positions holds each character at most once. So the first $(m-1)k$ positions hold at most $m-1$ copies of each top character, and each of the $t$ top characters needs a place after them.
   - When the test passes, build $m-1$ blocks that each start with the $t$ top characters. Deal the other characters over the blocks in turn, and finish with one more set of top characters. Each block gets at least $k$ characters.
   - Deal the characters with exactly $m-1$ copies first. Each of them then has the same place in every block, so its copies are at least $k$ apart. If they are mixed with the rarer characters, one can sit late in one block and one place earlier in the next, at distance $k-1$.
   - A character with fewer copies may shift by one place when the dealing wraps. It then skips at least one whole block, so the distance is at least $2k-1$.
   - Time is expected $O(n)$. A heap with a waiting line of the last $k-1$ choices is the more familiar answer, and it costs $O(n \log U)$.
3. **Smallest result (mine):** Build from the left. With $r$ characters left, a character with count above $r/2$ must go now. Otherwise take the smallest character that differs from the previous one. Scanning the alphabet at each step costs $O(nU)$, which is too slow when most characters are distinct. The code keeps one heap by character and one heap by count, and it corrects an outdated entry when that entry reaches the top. Each step lowers one count, so the corrections number at most $n$, and the time is $O(n \log U)$.

**Follow-ups:**

1. **Can you build it from left to right?** Yes, and this is the heap method that the source's tags suggest. Keep the counts in a max-heap. Pop the most common character, write it, and hold it back for one step before you push it again. `rearrange_left_to_right` does this in $O(n \log U)$ time and $O(U)$ extra space.
   - It keeps a simple invariant. With $r$ characters left, every count is at most $\lceil r/2 \rceil$, and the count of the previous character is at most $\lfloor r/2 \rfloor$.
   - If some count is above $r/2$, that character is the unique most common one and it is not the previous one, so the heap picks it. If no count is above $r/2$, any choice other than the previous character keeps the invariant.
   - The same invariant proves the smallest-result variant.
2. **How few insertions make it possible?** Adding $x$ other characters gives the condition $n + x \ge 2m - 1$. The answer is $\max(0, 2m - 1 - n)$. Adding more copies of the most common character does not help.
3. **How do you test it when many answers are right?** Check properties. The output must have the same character counts as the input, and no two neighbors may be equal. A failure must agree with a brute force on short strings.
4. **What if the input is too large for memory?** Stream the input once and keep only the counts, which take $O(U)$ space. Then run the heap method and write each character as it is chosen. The counts also merge by addition, so many machines can count parts of the file.

**Pitfalls:**

- The limit is $\lceil n/2 \rceil$. Using $\lfloor n/2 \rfloor$ rejects `aab`, which has the answer `aba`.
- Filling the groups in an arbitrary order fails. For `baa`, placing `b` first gives `baa` again. The most common group must go first.
- In the heap method, push the held character back only after you pop the next one.
- An array of 26 counts breaks on uppercase letters, spaces and other characters.
- An empty return value has two meanings, so call `can_rearrange` when the caller must tell them apart.
- Sorting the characters by count one at a time can mix two groups with equal counts. Keep each group together.

**How to say it in the interview:**

1. "I will treat uppercase and lowercase as different and return an empty string on failure. Is that what you want?"
2. "Copies of one character need a separator between them. So if the top count is more than half of the length, rounded up, there is no answer."
3. "A heap can pick the most common legal character at each step, and it holds back the last one. That takes $O(n \log U)$ time."
4. "I can also do it in linear time. I place the most common character on the even positions first, and then I continue with the others and wrap to the odd positions."
5. "I will trace `aaabb`, where the top character is exactly at the limit, and then `aaab`, which must fail."
6. "If you want equal characters further apart, the count test changes to $(m-1)k + t \le n$, and I can extend the code."
