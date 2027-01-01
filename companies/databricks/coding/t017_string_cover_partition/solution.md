# t017: Solution

**Clarifying questions:**

- Which string do the ranges point into? In the reported example, the ranges fit only when `"sabcd"` is the source.
- Are ranges 0-based, and do they include the end? I use 0-based ranges that include both ends.
- What should I return when `target` has a character that `source` lacks? I return `None`, and I can write the character as itself if you prefer that.
- May pieces overlap or repeat in `source`? I assume yes.
- When several shortest answers exist, is any of them fine? I return one fixed answer so that tests are simple.
- How long are the strings, and does one source serve many targets? This decides whether I build an index.

Below, $n$ is the length of `source`, $m$ is the length of `target`, and $k$ is the number of pieces in the answer.

**Problem with the reported example:** The reported output `[[1, 3], [4, 4], [2, 4]]` spells `"abcdbcd"` from `"sabcd"` with 3 pieces. The ranges `(1, 4)` and `(2, 4)` spell it with 2 pieces. One piece is not enough, because `target` is longer than `source`. The code returns 2 pieces, and a test shows that the reported output is a valid cover but not a shortest one.

**Brute force:** Trying every way to cut `target` means $2^{m-1}$ splits. The dynamic program from the page is much better. Let `best[i]` be the fewest pieces that spell `target[i:]`. Then `best[i]` is the minimum of `best[j] + 1` over every `j` where `target[i:j]` occurs in `source`.

- There are $O(m^2)$ pairs $(i, j)$. Each check with Python's `in` costs $O(n + m)$ in the worst case on Python 3.10 or later, so the total is $O(m^2 (n + m))$.
- This is `fewest_ranges_small`. It fills the table from the end, so it can prefer the longest first piece on a tie.
- The inner loop stops at the first piece that does not occur, because a longer piece from the same start cannot occur either.

**Optimal approach:** The key insight is that every part of a substring is also a substring. So the longest possible piece is a safe choice every time, and no table is needed.

1. Start at the first uncovered character of `target`.
2. Extend the piece while it still occurs in `source`.
3. When it cannot grow, record its range and start the next piece. If the piece is empty, the character is missing, so return `None`.

This short version is what I would write first in the interview:

```python
def fewest_ranges_simple(source, target):
    ranges, start = [], 0
    while start < len(target):
        first, end = -1, start
        while end < len(target):
            # A longer piece cannot start further left than a shorter one.
            found = source.find(target[start:end + 1], max(first, 0))
            if found == -1:
                break
            first, end = found, end + 1
        if end == start:
            return None
        ranges.append((first, first + end - start - 1))
        start = end
    return ranges
```

It runs at most $m + k$ searches, and each one costs $O(n + m)$ in the worst case.

For long strings, the search itself must be cheap. I build a **suffix automaton** of `source`. It is a graph where each path from the start state spells a substring of `source`, and every substring has exactly one path. Extending a piece by one character is then one dictionary lookup. Each state also stores where its strings first end in `source`, and this gives the leftmost range.

For `source = "sabcd"` and `target = "abcdbcd"`, the walk reads `abcd` and has no edge for the next `b`. The first piece is `(1, 4)`. The second walk reads `bcd` and reaches the end, so the second piece is `(2, 4)`.

**Why it is optimal:** Let $g_j$ be the number of characters that greedy has covered after $j$ pieces, and let $o_j$ be the same number for any other valid answer. I show by induction that $g_j \ge o_j$.

- Both start at 0.
- Assume $g_j \ge o_j$. If $o_{j+1} \le g_j$, greedy is already at or past that point.
- Otherwise, the characters from $g_j$ to $o_{j+1}$ are the end of the other answer's next piece. The end of a substring is a substring, so it occurs in `source`. Greedy takes the longest piece from $g_j$, so $g_{j+1} \ge o_{j+1}$.

So greedy finishes in no more pieces than any other answer.

The running time is also the best possible up to constant factors. With `source = "aaa...a"` and `target = "b"`, an unread source character could be `b`, and that would change the answer. With `source = "a"` and `target = "aaa...a"`, an unread target character could be `b`. So the worst case needs $\Omega(n + m)$ time.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `fewest_ranges` | $O(n + m)$ | $O(n + k)$ |
| `fewest_ranges_small` | $O(m^2 (n + m))$ | $O(m)$ |
| `fewest_ranges_with_literals` | $O(n + m)$ | $O(n + k)$ |
| `SourceIndex` | $O(n)$ once, then $O(m)$ per target | $O(n)$ stored |
| `ranges_after_target_deletion`, `ranges_after_source_deletion` | $O(n + m)$ | $O(n + m)$ |
| `counts_after_each_target_deletion` | $O(n + mL)$ | $O(n + m)$ |

$L$ is the length of the longest greedy piece from either end of `target`. The times count a dictionary lookup as $O(1)$, which is the expected cost, and they treat the alphabet size as a constant. With a large alphabet, copying edges during a split can add a factor of up to the alphabet size. The automaton has at most $2n - 1$ states for $n \ge 2$.

**Variants:**

1. **Short inputs:** `fewest_ranges_small` is the dynamic program above. It is also a good check for the fast version.
2. **Unmatched characters are allowed:** A missing character cannot be inside any range, so it must be its own entry. It cuts `target` into independent parts, and greedy is optimal in each part.
3. **One source and many targets:** `SourceIndex` is built once. A call to `ranges` changes no stored state, so many threads can read the same index.

If the interviewer wants 1-based ranges, I add 1 to both ends at the output step and change nothing else.

**Follow-ups:**

1. **One deletion:** The answer to both readings can be a full rerun in $O(n + m)$.
   - **Deletion from `target`:** The index of `source` stays valid, so a rerun with a stored `SourceIndex` costs only $O(m)$. Greedy pieces that end strictly before the character just left of the deleted one do not change, because the character that stopped them is still there. I can restart from the first piece after those. Once a new piece starts at the same character as an old piece to the right of the deletion, all later pieces are the same too.
   - **Deletion from `source`:** The two neighbors of the deleted character now touch. This removes some substrings and creates new ones, so the count can rise, fall or become undefined. If no old range holds the deleted index, the old ranges still give a valid cover once the indexes after it move down by one, but that cover may not be the shortest. I rebuild the index.
2. **Every deletion from `target`:** I compute `before[i]`, the fewest pieces for `target[:i]`, with one greedy pass. A greedy pass over the reversed strings gives `after[i]`, the fewest pieces for `target[i:]`. For a deletion at `d`, let $P$ be `before[d]` and $S$ be `after[d + 1]`.
   - Joining the two covers uses $P + S$ pieces.
   - A better cover must have one piece that crosses the gap. Cutting that piece at the gap gives covers of both sides with one more piece in total, so the best count is $P + S$ or $P + S - 1$.
   - The smaller count needs a crossing piece that leaves $P - 1$ pieces on the left and $S - 1$ on the right. I test the shortest such piece. If it does not occur in `source`, no longer one does.
   - This is one substring check per position, and each check reads at most $2L$ characters. When $P$ or $S$ is 0, one side is empty and nothing can be saved.
3. **Smallest count:** The induction above proves it. The needed fact is that cutting characters off the front of a substring leaves a substring.
4. **Streaming target:** Greedy never looks back. I keep the automaton state and the length of the open piece. When the next character has no edge, I output the open piece and start a new one with that character. At the end of the stream, I output the last piece. The memory is $O(n)$ for the index and $O(1)$ for the state.
5. **Cost depends on length:** Greedy can fail. Suppose that a piece of length 3 costs 10 and shorter pieces cost 1. Then `abc` is cheaper as `ab` and `c`. I return to the dynamic program with `best[i] = min(cost(j - i) + best[j])`. The automaton lists every valid `j` for one `i` in a single walk, so this takes $O(n + mL')$ time, where $L'$ is the longest match from any position.
6. **At most `L` characters per piece:** Greedy still works. The end of a valid piece is still valid under the limit, so the proof does not change. I also stop a piece when it reaches `L` characters.
7. **Each source character used once:** Greedy no longer works, because one choice blocks others. When both strings hold the same characters with the same counts, this is the minimum common string partition problem, which is known to be NP-hard. For short strings, I would search over sets of used positions. For long strings, I would use a heuristic, such as taking the longest common unused block first, and say that it is not exact.

**Pitfalls:**

- Coding the reported example as given makes every run return `None`. Ask about the roles first.
- Trusting the reported output as the optimum leads you to look for a bug that does not exist.
- Mixing inclusive and exclusive ends is easy. A piece of length `size` that starts at `first` ends at `first + size - 1`.
- An empty piece means a missing character. Without that check, the loop never ends.
- In the automaton, a split state must keep the earlier first end. Using the current position gives a valid range that is not the leftmost.
- Storing every substring of `source` takes $O(n^2)$ entries and $O(n^3)$ characters in total. That is fine for 50 characters and far too much for 100,000.
- A negative deletion index silently counts from the end in Python, so the code rejects it.

**How to say it in the interview:**

1. "The example looks swapped, because `s` is not in the first string. I will treat `sabcd` as the source and use 0-based ranges that include both ends."
2. "The sample output has 3 pieces, but `abcd` plus `bcd` uses 2. Can we agree that the goal is the minimum?"
3. "A simple solution is dynamic programming over positions of the target. It tries every piece that occurs in the source."
4. "I can drop the table. Any part of a substring is a substring, so taking the longest piece never falls behind another answer."
5. "I will write that with `find`, and test a missing character, an empty target and repeated letters. For long strings, I replace `find` with a suffix automaton, and the total becomes linear."
6. "After a deletion in the target, I keep the index and rerun. For every deletion, I combine counts from the left and the right and make one check for a piece that crosses the gap."
