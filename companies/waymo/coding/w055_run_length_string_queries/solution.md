# w055 solution: Queries on a run-length encoded string

**Clarifying questions:**

1. Can a character be a digit? (This answer says no.)
2. Can a count have several digits, and can it be zero?
3. Is there one query, or many queries on the same string? This decides whether preprocessing pays off.
4. What should an out-of-range position do, and what marks "no such character" in Part 2?
5. In Part 2, may I trust that the decoded text is sorted? Are both ends of the range included?

**Brute force:** Decode the whole string and index into it. A range query then scans the slice. With decoded length $N$, this costs $O(N)$ time and $O(N)$ space. $N$ can be far larger than the input, and the question forbids it.

**Optimal approach:** Each run covers one block of positions. Keep a running total of the counts, so that run $i$ ends just before position $E_i = c_0 + \dots + c_i$.

- **One query:** Read the string once and take the first run with $E_i > p$. The code still reads the rest to check the format.
- **Many queries:** Store the $K$ non-empty runs and their totals $E_i$. The totals strictly increase, so binary search finds the first $E_i > p$.
- **Sorted range query:** The largest character of a sorted range is its last one. So look up the character at `right`, and return it only if it is greater than `target`. `left` only matters for validation and for the empty range.

**Why it is optimal:** Let $n$ be the length of the encoded string.

- **One query:** Take $p$ as the last position. Suppose an algorithm never reads the count of an earlier run, whose character differs from the last one. Raising that count far enough moves position $p$ into that run. The algorithm would not notice, so it must read every count, which is $\Omega(n)$ work when the counts are short.
- **Many queries:** The answer can fall in any of $K$ runs. A search that only compares `p` with stored totals is a yes or no tree with at least $K$ leaves. Its height is at least $\log_2 K$. This bound is for the comparison model only.
- **Preprocessing:** It reads each character of the input once, which is needed to learn every run.

**Complexity:**

| Operation | Time | Extra space |
|---|---|---|
| `find(encoded, p)` | $O(n)$ | $O(1)$ besides the count being parsed |
| Build `RunLengthString` | $O(n)$ | $O(K)$ |
| `s.find(p)` | $O(\log K)$ | $O(1)$ |
| `s.find_by_value` | $O(\log K)$ | $O(1)$ |
| `s.find_by_value_any_order` | $O(\log K)$ | $O(1)$ |

These counts treat one integer operation as constant time.

**Variants:**

- **Any order:** The last character is no longer the largest one. Find the runs that hold `left` and `right`. Every run from the first to the second lies at least partly inside the range. So the answer is the maximum character over that block of runs. The two end runs need no special case, because a maximum ignores how many copies are inside. A segment tree (a tree that stores the maximum of each block of runs) takes $O(K)$ to build and $O(\log K)$ per query. A sparse table is another choice. It needs $O(K \log K)$ to build and gives the block maximum in $O(1)$, after the two $O(\log K)$ searches.

**Follow-ups:**

1. **Many queries:** I parse once into two arrays, the characters and the running totals. Each lookup is then one binary search.
2. **Edge cases:** A position outside the text raises `ValueError`. A reversed range is empty and returns `None`. I drop runs of length zero while parsing, so they never appear in the totals. The position check matters in Python, because a negative index reads from the end of a list.
3. **Changing runs:** A new length shifts every later total, so a plain array costs $O(K)$ per change. I would store run lengths in a Fenwick tree (a structure that updates and reads prefix sums in $O(\log K)$). The lookup walks down the tree to find the run for `p` in $O(\log K)$. The segment tree of maxima takes a point update in $O(\log K)$. Inserting or splitting runs needs a balanced tree that stores the length and maximum of each subtree. A sorted text can lose its order after a change, so I would also count the neighbor pairs that are out of order.
4. **Encode and decode:** Encoding walks the text and counts each stretch of one character. Decoding reads a character, then its digits, and repeats the character. The format cannot hold ASCII digits as characters, because a digit after a letter reads as part of the count. An escape or a separator would fix this.

**Pitfalls:**

- Reading one digit per count breaks on `A12`.
- Using `bisect_left` returns the previous run at each boundary. `bisect_right` returns the first run with $E_i > p$.
- Returning a character equal to `target` breaks the "strictly greater" rule.
- `str.isdigit` also accepts digits such as `²`, so the code compares with the ten ASCII digits.
- The source example `B1A2E3C1` is not sorted, so it cannot be used to test Part 2. This bank refuses Part 2 on unsorted text. The check is cheap because it happens once during parsing.
- A negative position silently indexes from the end of a Python list unless you check it.

**How to say it in the interview:**

1. "The decoded text can be huge, so I will work with runs. Can a character be a digit, and how many queries will there be?"
2. "For one query I scan the string, add up the counts, and take the first total greater than `p`."
3. "For many queries I store the totals once and binary search them, which is $O(\log K)$ per query."
4. "For the sorted range query, the largest character sits at `right`. I look it up and compare it with `target`."
5. "Without sorting, I take the maximum over the runs from the one holding `left` to the one holding `right`, using a segment tree."
6. "I will test run boundaries, multi-digit and zero counts, a reversed range, and positions just outside the text."

**Preparation note:** The source advises writing encode and decode from memory in 10 minutes. It also advises knowing an iterative segment tree with point update and range maximum. The source notes that the running total and binary search pattern also solves weighted random index selection.

The code in `solution.py` builds the segment tree for every stored string. It costs $O(K)$, which parsing already covers. It does not include point updates. The source's preparation advice and a follow-up added by this bank mention them, but no function here needs them.
