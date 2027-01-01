# s073 solution: count matches at distance m

The source gave only a title, so this solves the standard form of the public problem on a string. Settle the meaning of "repeated" before you code.

**Clarifying questions:**

- Must the copies be next to each other, or may they appear anywhere? I assume that they are next to each other.
- May copies overlap? I assume that they may not.
- Does "k or more" include exactly `k`? I assume that it does.
- Can `k` be 1? I assume that it can, and then any block of length `m` is enough.
- Do you want a boolean, the position, or the block itself? I return a boolean first.
- Does case matter? I assume an exact match.

**Brute force:** Try every start $p$ with $p + mk \le n$. Compare `s[p : p + m*k]` with `s[p : p + m] * k`. Each start costs $O(mk)$, so the total is $O((n - mk + 1) \cdot mk)$ time. The slices take $O(mk)$ extra space.

**Optimal approach:** Compare each character with the character `m` places later. Suppose that `k` copies start at index $p$. Then `s[i] == s[i + m]` holds for every $i$ from $p$ to $p + m(k-1) - 1$, because both characters sit at the same place in neighboring copies.

The reverse is also true. If that many matches happen in a row, then the second block equals the first, the third equals the second, and so on. The question therefore becomes a simpler one. We ask whether there are $m(k-1)$ matches in a row.

Keep one counter. Add 1 on a match, and set it to 0 on a mismatch. Return `True` when the counter reaches $m(k-1)$.

Here is a trace for `s = "zababq"`, `m = 2`, `k = 2`. The target is $2 \cdot 1 = 2$ matches in a row.

| `i` | `s[i]` | `s[i + 2]` | Match | Counter |
|---|---|---|---|---|
| 0 | z | b | no | 0 |
| 1 | a | a | yes | 1 |
| 2 | b | b | yes | 2, so return `True` |

The repeat starts at $i - m(k-1) + 1 = 2 - 2 + 1 = 1$.

When `k = 1` the target is 0 matches. The code handles this case right after the length check. The loop tests the counter only after a comparison, so on its own it would return `-1` for `"aa"` with `m = 1`, where the one comparison raises the counter to 1.

**Why it is optimal:** The scan makes at most $n - m$ comparisons. The following argument shows that linear time is needed in the worst case for $k \ge 2$ and $n \ge mk$, when the alphabet is large.

1. Split the string into segments of $mk$ characters, with one separator character between neighboring segments. An adversary answers each read while the algorithm runs.
2. Every separator is a character that appears nowhere else. A repeat with $k \ge 2$ needs each of its characters to appear again $m$ places away, so no repeat can contain a separator.
3. Inside a segment, the adversary answers "a" to every read except the last unread position. That position gets its own unique character.
4. While one position of a segment is unread, the string could still be a `True` case (fill it with "a") or a `False` case (fill every open position with a unique character). The algorithm cannot answer yet.
5. So it must read every character of every segment, which is at least $mk \cdot \lfloor (n+1)/(mk+1) \rfloor$ characters. This is at least $n/3$, so the bound is $\Omega(n)$.

**Complexity:** The base problem takes $O(n)$ time and $O(1)$ extra space.

| Function | Time | Extra space |
|---|---|---|
| `contains_repeated_pattern`, `first_repeated_pattern` | $O(n)$ | $O(1)$ |
| `max_repeat_count` | $O(n)$ | $O(1)$ |
| `shortest_repeated_length` | $O(n^2 / k)$ | $O(1)$ |
| `has_frequent_block` | $O(n \log m)$ expected | $O(n)$ |
| `RepeatWatcher.push` | $O(1)$ per character | $O(m)$ in total |

**Variants:**

1. **Return the position:** The counter first reaches the target at the end of the leftmost repeat. The start is `i - m*(k-1) + 1`. Slice `s[start : start + m]` when the interviewer wants the block itself.
2. **Return the largest count:** Find the longest run of matches $r$. That run covers $r + m$ characters, so it holds $\lfloor r/m \rfloor + 1$ whole copies. Return 0 when no block fits.
3. **The block length is not given:** Try each `m` from 1 to $\lfloor n/k \rfloor$ and run the same scan. This is $O(n^2/k)$. The first `m` that works is the shortest one. For $n = 100{,}000$ and $k = 2$ with no repeat, the loop makes about $3.75 \cdot 10^9$ comparisons, so it is too slow in Python at the full size. Follow-up 3 names a faster method.
4. **Copies may be anywhere:** The short version counts every slice of length `m` in a hash map. It takes $O(nm)$ time and memory in the worst case. With $n = 100{,}000$ and $m = 50{,}000$ the slices alone could need about 2.5 GB. The code gives each block a small id instead. It starts with ids for single characters. The pair of ids at `i` and `i + size` identifies the block of twice the size, so about $\log_2 m$ doubling steps reach length `m`, with one extra character added when a bit of `m` is 1. Every step renames the pairs through a hash map, so equal ids always mean equal blocks. A rolling hash needs only $O(n)$ steps, but equal hashes can come from different blocks, so a match must be checked against the real text.
5. **Characters arrive one at a time:** Keep the last `m` characters in a ring buffer. The oldest one is exactly the character `m` places back, so the same counter works.

The list form needs no change, because the scan only compares elements for equality.

**Follow-ups:**

1. **Constant extra memory:** Yes, it is possible. The scan keeps one counter and one index, and it makes no slices.
2. **Text too large for memory:** Keep the last `m` characters and the counter. Read the file in chunks and feed each character to the watcher. When the file allows random access, two read positions that are `m` apart also work.
3. **Unknown `m`:** Trying every length costs $O(n^2/k)$. For $k = 2$ this is the problem of finding a square in a string, and the Main and Lorentz divide and conquer method solves it in $O(n \log n)$. Another way works for every $k \ge 2$. For a fixed `m`, a run of $m(k-1)$ matches must cover an index that is a multiple of `m`. So it is enough to measure the run around each such index, which takes two longest-common-extension queries. All lengths together need $O(n \log n)$ queries, and a suffix array with range-minimum tables answers each one in $O(1)$. I would code the simple loop first and mention the faster method.
4. **Copies that need not touch:** The match counter no longer helps, because it only sees copies that are `m` apart. Count the blocks in a hash map as in variant 4. Ask whether overlaps count, because `"aaa"` holds "aa" twice only when they do.
5. **Many machines:** Give each machine a range of indices `i`, plus the next `m` characters after its range. Each machine returns the length of its range, the run of matches at its left edge, the run at its right edge, and its longest run. Two neighbors merge by adding the right run of the first to the left run of the second. When a whole range matches, its edge run extends through it. This merge is associative, so a tree of merges works.
6. **Testing:** I would test a repeat at the start and at the end, a string that is one character too short, `k = 1`, an empty string, and overlapping copies. Then I would compare it with the brute force on many short random strings over two letters, because a small alphabet produces many repeats.

**Pitfalls:**

- The target is $m(k-1)$ matches and not $mk$. The first copy has nothing before it to match.
- The counter must go back to 0 on a mismatch. A total count of matches gives a wrong `True` on `"aabaab"` with `m = 1` and `k = 3`.
- The loop must stop at `n - m`, or `s[i + m]` runs past the end.
- `k = 1` needs its own check, because the target is 0.
- Jumping ahead by `m` after each block misses repeats that start at other offsets, such as the one in `"zababq"`.
- The regular expression `(.{m})\1{k-1}` can express the task, but `.` skips newlines by default and a backtracking engine is slower in the worst case. Offer it only as a remark.

**How to say it in the interview:**

1. "I want to confirm that the copies must be next to each other and must not overlap."
2. "The direct way checks every start and compares `k` blocks, which costs about $n \cdot mk$ steps."
3. "Neighboring copies are `m` apart, so inside a repeat every character equals the one `m` places later."
4. "So I only need $m(k-1)$ such matches in a row. I keep one counter and reset it on a mismatch."
5. "This is one pass with constant memory. I will trace `zababq` with `m = 2` and `k = 2`, and then check `k = 1` and a short string."
6. "If you want the position, the largest count, or a streaming version, the same counter gives all three."
