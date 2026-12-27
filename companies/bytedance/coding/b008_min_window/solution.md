# b008: Shortest window that covers a target string

**Clarifying questions:**

1. Do repeats in `T` count? The source says yes, so `T = "aab"` needs two `a`.
2. What should I return when no window exists? I assume an empty string.
3. What should I return when several windows tie? I assume the leftmost one.
4. Which characters can appear, and does case matter? I assume any character and exact matching.
5. Can `T` be empty? I assume that the answer is then an empty string.

**Brute force:** Try every start and extend the end while updating the counts. Stop at the first end that covers `T`, because a longer end cannot be shorter. With a counter of unmet characters, each extension takes constant expected time. There are up to $n(n+1)/2$ pairs, so the time is $O(n^2 + m)$ for $n = |S|$ and $m = |T|$. A version that recounts every substring takes $O(n^3)$ when the alphabet size is fixed.

**Optimal approach:** Use a sliding window with a counter of unmet characters.

The key insight is that coverage is monotone. Adding a character to a window never breaks coverage, and removing one never creates it. So when the right edge moves forward, the best left edge never has to move back.

1. Count the characters of `T` in `need`. Set `unmet` to the number of distinct characters in `T`.
2. Move `right` forward by one and add that character. Lower `unmet` only when its count becomes equal to its need.
3. While `unmet` is 0, the window covers `T`. Record it if it is strictly shorter than the best one. Then remove the left character and move `left` forward.
4. When the removed character had exactly the needed count, raise `unmet` by one. This ends the inner loop.

Here is the trace for `S = "bxaacbyab"` and `T = "aab"`:

| right | character | windows recorded or checked while covered | left after |
|---|---|---|---|
| 0 to 2 | `b`, `x`, `a` | none | 0 |
| 3 | `a` | `(0, 3)` has length 4 and is saved | 1 |
| 4 | `c` | none | 1 |
| 5 | `b` | `(1, 5)` has length 5, and `(2, 5)` ties with length 4 | 3 |
| 6 | `y` | none | 3 |
| 7 | `a` | `(3, 7)` has length 5 | 4 |
| 8 | `b` | none, because only one `a` is left | 4 |

**Why it is correct:** Let $[l, r]$ be any shortest covering window. The left edge passes $l$ only after some window $[l, r']$ covered `T`. If $r' < r$, then $[l, r']$ would be shorter than a shortest window, which is a contradiction. So the left edge is at most $l$ when `right` reaches $r$. Every window from that left edge up to $[l, r]$ contains $[l, r]$, so each of them covers `T`. The inner loop therefore keeps running until it checks $[l, r]$ itself. This proves that the loop checks every shortest window, which is also the reason that the all-ties variant works.

**Why it is optimal:** The time has a matching lower bound. Take $1 \le m \le n$, let `S` be $n$ copies of `a`, and let `T` be $m - 1$ copies of `a` and one `b`. The correct answer is an empty string. Suppose that an algorithm answers without reading some position of `S`. We can change that position to `b`. Now `S` has $n - 1 \ge m - 1$ copies of `a` and one `b`, so a window exists, but the algorithm still gives the old answer. So a correct deterministic algorithm must read all $n$ characters on this input. Since $m \le n$, we have $n \ge (n + m)/2$, and the worst case is $\Omega(n + m)$.

**Complexity:** Let $d$ be the number of distinct characters in `T`.

- **Time:** Building `need` takes $m$ steps. Each of `left` and `right` moves forward at most $n$ times, and each move does constant work. The inner loop can be long for one value of `right`, but its total over the whole run is at most $n$. The time is $O(n + m)$ in expectation with a hash table.
- **Space:** The two tables hold $O(d)$ entries. The tables store only characters of `T`, so other characters of `S` use no space.

**Variants:**

- **All ties:** Keep a list of spans. A strictly shorter window replaces the whole list, and an equal length appends to it. The proof above shows that no tied window is missed. Each left edge is recorded at most once, so there are no duplicates and the list is ordered by start. The time stays $O(n + m)$, and the output has at most $n$ index pairs. Building the text of every tied window can cost more, because $q$ windows of length $w$ hold $qw$ characters.
- **At least k copies, replacing the counts:** Set the need to `k` for each distinct character of `T`. The window loop does not change.
- **At least k copies, multiplying the counts:** Set the need to `k` times the count in `T`. The window loop does not change.
- **No hash table:** `min_window_ascii` uses one array of 128 integers. `balance[c]` holds the copies of `c` that are still needed, and a negative value counts spare copies. Here `missing` counts single copies and not distinct characters, so it starts at $m$. The array gives a strict $O(n + m)$ bound. My code also converts both strings to lists of integers, which uses $O(n + m)$ extra space.

**Follow-ups:**

1. **Each character needs at least k copies:** I would first ask whether `k` replaces the counts of `T` or multiplies them. For `T = "aab"` and `k = 2`, the first reading needs two `a` and two `b`. The second reading needs four `a` and two `b`. Only the `need` table changes. The code has both, and the linear bound holds because `k` changes the values in the table and not its size.
2. **Every tied window:** I keep index pairs, clear the list on a shorter window, and append on a tie. I would ask whether equal text at two positions counts once or twice. If it counts once, I can put the texts in a set, and the extra cost is the total length of the tied texts.
3. **Are hash-table operations really constant time?** They take constant time in expectation, when the hash function spreads the keys well and the table resizes to keep its load bounded. In the worst case all $d$ keys collide, and one lookup takes $O(d)$. The total is then $O((n + m)d)$. Two facts limit the risk here. The keys are single characters, so hashing one key takes constant time. The table holds only the $d$ distinct characters of `T`, and $d$ is at most the alphabet size, so a fixed alphabet makes even the worst case constant. A direct count array removes the question: 128 entries for ASCII or 256 for bytes. For large alphabets I can sort the distinct characters of `T` and use binary search. That gives a worst-case bound of $O((n + m)\log d)$ after sorting, and sorting all of `T` first costs $O(m \log m)$.
4. **Why is it linear when there is a loop inside a loop?** Each inner step moves `left` forward by one, and `left` never moves back or passes `right + 1`. So there are at most $n$ inner steps in the whole run, plus $n$ outer steps and $m$ steps to count `T`.

**Pitfalls:**

- Lower `unmet` only when the count becomes equal to the need. A test with `>=` counts extra copies, so `S = "aaaa"` would seem to cover `T = "ab"`.
- Record the window before the left character is removed. The removal can break the window.
- Use `while` and not `if` for the shrink step. One new character can allow many removals.
- Use strict `<` to keep the leftmost window in the base form.
- Compare the count with the need before lowering it on removal, or test for a count below the need afterward. A mix of the two orders gives an off-by-one error.
- Do not use a 26-letter array unless the interviewer gives that alphabet. Mixed case is enough to break it.
- Do not slice `S` each time a better window is found, because the copies can add up to quadratic time. Save the indices and slice once at the end.

**Practice plan:** The source suggests writing the linear version from memory first. Test a target with repeats, a case with no window and a mixed-case input. Then add the all-ties version with the same window rule.

**Source check:** The source has no worked example, so there was no source answer to check. The code agrees with a brute force on seeded random inputs.

**How to say it in the interview:**

1. "I want to confirm that repeats count, that matching is case-sensitive, and that I return an empty string when nothing works. I will return the leftmost window on a tie."
2. "The brute force extends every start, and that is quadratic. Coverage only improves when a window grows, so I can use two pointers that only move forward."
3. "I keep the needed counts, the window counts, and the number of distinct characters whose need is not met. That last number tells me in constant time whether the window is valid."
4. "I grow the right edge. While the window is valid, I record it first, and then I remove the left character."
5. "Each pointer moves at most n times, so the work is linear in the two lengths. The hash table is constant time in expectation, and a fixed array makes that strict for ASCII."
6. "I will trace a target with a repeated character, a case with no window, and a mixed-case input. Then I can extend it to all ties or to a threshold of k, because only the saved list or the need table changes."
