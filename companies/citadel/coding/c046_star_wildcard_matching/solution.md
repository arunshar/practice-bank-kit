# Solution for c046: Match a string against a pattern with a star

**Clarifying questions:**

1. Does the star stand for any run of characters, or does it repeat the character before it? This question matters most, because the two meanings need different algorithms. If it repeats, is a dot special too?
2. May the star cover nothing?
3. Must the pattern cover the whole text, or may it match a part of it?
4. Can the text contain a star, and does the pattern need a way to write a literal star?
5. How long are the strings, and is case important?

Below, $n$ is the length of the text, $m$ is the length of the pattern, and a **piece** is a stretch of the pattern between stars. $L$ is the length of the longest piece that comes after a star.

**Brute force:** Read the pattern from the left. For a normal character, compare it and move on. For a star, try every possible run length and recurse. With $k$ stars there can be about $\binom{n+k}{k}$ ways to split the text, so the worst case is exponential in $k$.

**First version (recursion with a memo):** The answer for the rest of the problem depends only on the two positions $(t, p)$. There are $(n+1)(m+1)$ such pairs, so saving each result gives $O(nm)$ time and space. The source advises writing this version first. The code is `matches_first` in `solution.py`, and its core is below.

```python
@lru_cache(maxsize=None)
def go(t: int, p: int) -> bool:
    if p == len(pattern):
        return t == len(text)
    if pattern[p] == "*":
        # The star covers nothing more, or it takes one more character.
        return go(t, p + 1) or (t < len(text) and go(t + 1, p))
    return t < len(text) and text[t] == pattern[p] and go(t + 1, p + 1)
```

Each call moves one position forward, so the calls can nest about $n + m$ deep. Python's default limit is 1,000, so long inputs raise `RecursionError`. For that reason `matches_first` refuses inputs with $n + m > 400$. The source then asks for the two-pointer loop, so expect that step.

**Optimal approach:** Walk both strings with one index each. Remember only the newest star and the text position where the text after its run begins.

1. If the pattern shows a star, record it with an empty run and move past it.
2. If the two characters are equal, move both indices.
3. On a mismatch, go back to the newest star. Let it cover one more character, and retry the pattern from just after it.
4. If there is a mismatch and no star was seen, the answer is `False`.
5. When the text is used up, the rest of the pattern must be only stars.

The key insight is that an older star never needs to change once a newer star is reached. The newer star can cover anything that the older one could have covered, so only one saved position is needed.

**Why it is correct:** Take a piece $S$ that sits between two stars, and let $i$ be the earliest place where it fits after the earlier pieces. Suppose some full match puts $S$ at a later place $j > i$. Move $S$ to $i$. The star before $S$ now covers less, and the star after $S$ covers the extra characters. The result is still a full match. So the earliest place is a safe choice for each such piece in turn. The last piece has no star after it, so it must end at the end of the text. The loop handles this, because leftover text after the last piece counts as a mismatch and moves that piece to the right. If the text runs out in the middle of a piece, a later start would leave even less text, so `False` is right.

**Why it is optimal:** Extra space is $O(1)$, and no algorithm uses less than a constant. Time is a separate matter. Any correct method needs $\Omega(n + m)$ time in the worst case. To see this, take a text and a pattern that are the same string without stars. If the method answers `True` without reading one of the characters, changing that character would make the answer wrong. The two-pointer method does not reach this bound on repetitive inputs, where it needs about $nL$ steps. `matches_fast` does reach it, at the cost of $O(m)$ extra memory.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `matches_first` | $O(nm + n + m)$ | $O(nm + n + m)$ |
| `matches` | $O(n(L + 1) + m)$, which is at most $O(nm + m)$ | $O(1)$ |
| `matches_fast` | $O(n + m)$ | $O(m)$ |
| `matches_repeat`, `matches_regex` | $O(nm + m)$ | $O(m)$ |
| `matches_extended` | $O(n(L + 1) + m)$ | $O(1)$ |

The bound for `matches` holds because the saved position moves right at most $n$ times, and each retry compares at most $L + 1$ characters before it fails or reaches a newer star.

**Measured on this code:** The text was 20,000 copies of `a`, and the pattern was a star, then $k$ copies of `a`, then `b*`. These are single runs on one laptop with Python 3.14.

| $k$ | `matches` | `matches_fast` |
|---|---|---|
| 500 | 0.6 s | under 0.01 s |
| 1,000 | 1.1 s | under 0.01 s |
| 2,000 | 2.1 s | under 0.01 s |

**Variants:**

- **The star repeats the character before it:** First turn the pattern into items, where each item is a character and a flag that says whether it may repeat. Keep a row `reach`, where `reach[j]` says whether the text read so far matches the first $j$ items. For a repeating item, either use zero copies (`nxt[j]`) or add one more copy of the same character (`reach[j + 1]`). For a plain item, the character must match and `reach[j]` must hold. Only the previous row is needed, so the space is $O(m)$.
- **A dot and a repeating star:** This is the repeating-star method with one change. A dot item accepts every character, so only the comparison changes. It serves `.*` with no special case.
- **More pattern symbols:** A `?` changes only the comparison. An escaped character takes two places in the pattern, so the pattern index moves by two. The star test looks at an unescaped star only. The code checks the pattern for an unfinished escape before it starts, so the error does not depend on the text.

**Follow-ups:**

1. **First version:** This is `matches_first`, shown above. State the two positions, the base case and the two star choices. Then say that the call depth and the saved table are its weak points.
2. **No recursion and constant memory:** This is `matches`. It keeps four integers.
3. **Fast on repetitive inputs:** Split the pattern at the stars. The first piece must be at the start of the text and the last piece at the end, and they may not overlap. Each middle piece takes its earliest copy after the one before it. Finding that copy with Knuth-Morris-Pratt search never moves backward in the text, so the total is $O(n + m)$. Known constant-space linear searches, such as the two-way algorithm, could replace it to get $O(1)$ extra space too. This bank does not implement that version.
4. **A wrong `False`:** It cannot happen, by the exchange argument above. The short spoken form is: "Moving a piece to its earliest place only hands characters to the next star, and that star accepts anything."
5. **The repeating star:** The idea fails there, because `x*` accepts only copies of `x`. Take the text `"aa"` and the pattern `"a*b*a"`. If you go back only to the newest star, `b*` cannot absorb an `a`, so the match is missed. The older `a*` would have to change. The row method keeps every possible position, so it does not have this problem.
6. **Text in chunks:** `matches` steps back in the text, so it needs the characters since its last retry point. The search in `matches_fast` never steps back. Check the first piece as characters arrive, then search for the middle pieces one by one. Keep a buffer with the newest characters after the last middle piece, up to the length of the last piece. At the end of the stream, compare that buffer with the last piece. The memory is $O(m)$, whatever the text length.
7. **Match anywhere:** Put a star at both ends of the pattern and call the same function.
8. **Many patterns:** Put patterns without a star in a hash set. Put the first piece of every other pattern in a trie. Walking the symbol down the trie gives the patterns whose start fits, and only those need a full check. Patterns that begin with a star all sit at the root, so index those by their reversed last piece. If symbols repeat, cache the result for each symbol and clear the cache when the patterns change.
9. **Little time left:** Say the meaning of the star that you assume, then write the two-pointer loop directly. Skip the recursive version and describe it in one sentence. Trace one case with a retry. The source advises keeping 15 minutes for coding, so try to stop the verbal answers in time.

**Pitfalls:**

- Comparing characters before testing for a star is a bug. With the text `"*ab"` and the pattern `"*b"`, the star in the text would match the star in the pattern as a plain character.
- The retry must start from the saved text position plus one. Starting from the current text index skips places where the piece could fit. `"aab"` against `"*ab"` shows this.
- Stopping when the pattern ends is wrong if text is left. In `"abab"` against `"*ab"`, the first `ab` uses up the pattern, but the star can still grow to reach the second one.
- Forgetting the stars at the end of the pattern makes `"AAPL"` fail against `"AAPL*"`.
- In `matches_fast`, the first and last pieces can overlap in a short text. `"aba"` against `"ab*ba"` must be `False`.
- In the repeating version, a repeating item can use zero copies even before any text is read, so the first row is not just one `True`.

**How to say it in the interview:**

This task closed a long verbal round in the report. The round was planned for 45 minutes and ran 75, and the candidate was rejected. Practice this code in advance so that it takes little time.

1. "I want to settle the star first. Is it any run of characters, or does it repeat the previous character? I will assume any run, possibly empty, and a full match."
2. "The recursive version branches only at a star. The state is two positions, so a memo gives $O(nm)$ time and space." Write it and run two small cases.
3. "The recursion depth and the table are the weak points. I can drop both, because only the newest star ever needs to change." Give the one-sentence exchange argument.
4. Write the loop with the star test first. Trace `"abcbd"` against `"a*bd"`, and point at the moment when the star grows.
5. "The space is constant. The time is still $O(nm)$ in the worst case, on inputs such as many copies of `a`. A linear-time substring search for each piece fixes that."
6. "If the star repeats the previous character, this shortcut is not valid, and I would keep one row of reachable positions."
