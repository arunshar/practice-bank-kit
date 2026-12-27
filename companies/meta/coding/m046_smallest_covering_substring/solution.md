# m046 solution: smallest covering substring

The source gives only a short summary, so the examples, variants and follow-ups are mine. No source example needed a correction.

**Clarifying questions:**

- Do repeated characters in `t` count? The source says that counts are respected.
- Does the order of the characters matter? I assume that it does not in the base problem.
- Which answer do you want on a tie? I return the leftmost one.
- What do I return when no answer exists, or when `t` is empty? I return the empty string in both cases.
- Which characters can appear? I use a hash map, so any character works.

**Brute force:** Let $n$ be the length of `s` and $m$ the length of `t`. Try every substring and count its characters. There are $O(n^2)$ substrings and each count costs $O(n)$, so the time is $O(n^3 + m)$. Growing one running count from each start lowers this to $O(n^2 + m)$.

**Optimal approach:** Keep a window over `s` with a left edge and a right edge. Both edges only move forward.

1. Count what `t` needs. For each needed character, `owed` holds the copies that are still missing. A negative value means that the window has spare copies.
2. Keep one number, `missing`, which is the total of missing copies over all characters.
3. Move the right edge by one character. If that character is owed, lower `missing` by one. Then lower its `owed` value.
4. When `missing` is 0, the window covers `t`. Move the left edge forward while its character is not needed or has a spare copy.
5. The window is now the shortest cover that ends at this right edge. Compare it with the best one so far, and replace the best only when the new one is strictly shorter.

The key insight is that the best left edge never moves back. If a window from `left` to `right` covers `t`, then the window from `left` to `right + 1` covers it too. So the best left edge for the next right edge is at the same place or further right. The single number `missing` makes the coverage check $O(1)$.

Here is a trace for `s = "xaybzcab"` and `t = "abc"`. The first cover appears at right index 5, and trimming gives `"aybzc"` with length 5. At index 6 the new `a` makes the old `a` a spare, so trimming gives `"bzca"` with length 4. At index 7 the new `b` frees the old `b`, and trimming gives `"cab"` with length 3. That is the answer.

**Why it is optimal:** For correctness, fix a right edge that allows a cover. The starts that give a cover are exactly those from 0 up to some largest start, because extending a cover to the left keeps it a cover. The trimming stops at a needed character with no spare copy. Dropping that character breaks the cover, so the stop is at the largest start. The method therefore sees the shortest cover for every right edge, and one of them is the overall shortest.

For the time bound, take `t = "a"` and an `s` with no `a`. The answer is empty. If an algorithm skips one character of `s`, that character could be an `a`, and the answer would change. So any correct algorithm must read all $n$ characters on this input, which gives a worst-case lower bound of $\Omega(n)$. When $m > n$ the code returns at once after comparing lengths. Otherwise $m \le n$, so the total time $O(n + m)$ is $O(n)$ and matches the bound.

**Complexity:** The time is $O(n + m)$ on average with hash maps. The right edge moves $n$ times and the left edge moves at most $n$ times in total. The extra space is $O(k)$ for $k$ distinct characters in `t`, plus the returned string.

**Variants:**

- **Each distinct character once:** `smallest_cover_distinct` uses the same window with a need of 1 for each distinct character. The shortcut that compares the two lengths is wrong here, because `"ab"` covers `"aaabbb"` under this rule. The time is $O(n + m)$.
- **Every shortest piece:** `all_smallest_cover_starts` clears the list on a strictly shorter window and appends on an equal one. Each right edge gives one window, so no start appears twice. The time is $O(n + m)$.
- **Stream:** `smallest_cover_span_from_stream` keeps only the latest `need[c]` positions of each needed character `c`. The best window that ends now must start at the oldest kept position. An ordered dictionary holds the kept positions in increasing order, so removing one and reading the oldest both take $O(1)$ on average. The state is $O(m)$ positions for any stream length.
- **Order matters:** `smallest_cover_in_order` uses dynamic programming. Let $L(j)$ be the latest start such that the text up to the current character holds the first $j$ characters of `t` in order. When the current character equals $t_j$, set $L(j) = L(j-1)$, and let $L(0)$ be the current index. Update the larger $j$ first, so that one character of `s` does not match two characters of `t`. The time is $O(nm)$ in the worst case and the space is $O(m)$. I do not claim that this time is the best possible.

**Follow-ups:**

1. **Running time:** The code has a loop inside a loop, but it is not quadratic. The inner loop moves the left edge, and that edge never moves back. It can move at most $n$ times over the whole run. The two edges make at most $2n$ moves together.
2. **Why the answer is the shortest:** Look at the right edge where the best piece ends. At that edge, trimming finds the largest start that still covers `t`. That is the shortest cover for that edge, so its length equals the best length. A strict comparison then keeps the first such piece, which is the leftmost one.
3. **Rare characters:** First build a list of (index, character) for the needed characters only, and run the window over that list. The window then moves over $r$ entries, where $r$ is the number of needed characters in `s`. The filter still reads `s` once, so the bound stays $O(n + m)$, but the left edge does less work.
4. **Many `t` strings for one `s`:** Store a sorted list of positions for each character of `s` once, which takes $O(n)$ time and space. For a query with $k$ distinct characters and $r$ matching positions in total, merge the $k$ lists with a heap and run the window over the merged positions. This costs $O(m + r \log k)$ for each query. It helps when $r \log k$ is much smaller than $n$. I would also cache answers under the sorted character counts of `t`, because reordering `t` does not change the answer.
5. **Text that can be read once:** The normal window needs `s[left]`, so it would have to store the current window, and that window can grow with the stream. Keep the latest `need[c]` positions of each character, as in variant 3. The function returns positions. Returning the text itself would need a buffer or a second read.
6. **Characters in order:** Counts are no longer enough, because `"ba"` has the right counts for `"ab"` and the wrong order. Use the table of latest starts from variant 4.

**Pitfalls:**

- Comparing sets of characters loses the counts, so `"ab"` would wrongly cover `"aab"`.
- Lowering `missing` for a spare copy makes the window look complete too early. Lower it only while the character is still owed.
- Comparing two full count maps at every step costs $O(k)$ each time. The single `missing` number avoids this.
- Slicing `s` each time the best improves can cost $O(n^2)$ in total. Store the two indices and slice once at the end.
- Using `<=` in the comparison returns the rightmost piece on a tie.
- An empty `t` needs its own check, because the trimming loop has no needed character to stop at.
- An array of 26 counts fails on upper case, digits and other characters.

**How to say it in the interview:** The source allots 25 minutes, and it says that missing the optimal approach ends the loop. State the linear plan early.

1. "Counts matter, order does not, and I will return the leftmost piece on a tie. Is that right?"
2. "Checking every start and end is quadratic at best. The best left edge never moves back when the right edge moves forward, so two forward edges are enough."
3. "I keep the number of copies owed for each character, and one total of missing copies. The total tells me in constant time whether the window covers `t`."
4. "I write it now: grow on the right, trim on the left while the first character is a spare, then compare lengths."
5. "I trace `xaybzcab` with `abc`. The covers have lengths 5, 4 and 3, and the answer is `cab`. I also check a repeated character, no answer and an empty `t`."
6. "Each edge moves at most $n$ times, so the time is $O(n + m)$. The space is one count for each distinct character of `t`."
