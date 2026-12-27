# b067: Smallest string generated from a T/F pattern, solution

The source hint only said to use a greedy method with two passes that handles the `T` windows first, and its text was cut off before the second pass. The second pass and the proofs below are my own work.

**Clarifying questions:**

1. Does letter `i` of the pattern describe the window that starts at index `i`? I assume so.
2. Which letters may the answer use? I assume lowercase English letters.
3. May `T` windows overlap? I assume so, and they must then agree on the shared letters.
4. What should I return when no answer exists? The summary says the empty string.
5. How large are `n` and `m`? With $n = 10^4$ and $m = 500$, a method with $n \cdot m = 5 \cdot 10^6$ letter comparisons is fine.

**Brute force:** Try every string of length $n + m - 1$ in alphabet order and return the first one that passes all $n$ window checks. With an alphabet of size $s$ this costs $O(s^{n+m-1} \cdot nm)$ time. The tests use this method on tiny inputs.

**Optimal approach:** Split the positions into two kinds. A position is fixed when some `T` window covers it, and it is free otherwise.

1. Write `word` at every `T` window. If two windows want different letters at one position, return the empty string.
2. Fill every free position with `a`.
3. Visit the `F` windows from left to right. When a window equals `word`, change its last free position to `b`. If it has no free position, return the empty string.

The key insight is about which position to change. A string stays smallest when a change happens as far to the right as possible. The last free position of the window is therefore the cheapest place to break the match. One `b` there is enough, and the proof below shows that this change never creates a match in a window that was already checked.

Here is a trace on `FFT` with `aaa`. A dot marks a free position.

| Step | Text | Note |
|---|---|---|
| Write the `T` window | `..aaa` | Positions 2 to 4 are fixed. |
| Fill with `a` | `aaaaa` | Positions 0 and 1 are free. |
| Check window 0 | `abaaa` | It reads `aaa`, and its last free position is 1. |
| Check window 1 | `abaaa` | It reads `baa`, so nothing changes. |

This is the version to write in the interview. `smallest_string` implements it.

**Why it is optimal:** There are three claims.

- **At most one letter is banned at each free position:** Look at a free position $p$ and suppose that the text before $p$ is final. Call a letter banned when it would complete a match in an `F` window whose last free position is $p$. Every other position of such a window is already known, so the window bans at most one letter.
  - If position $p + 1$ is free or does not exist, only the window that ends at $p$ has $p$ as its last free position. One window bans at most one letter.
  - If position $p + 1$ is fixed, a `T` window starts exactly there, because $p$ itself is not covered. The letters after $p$ then read as the start of `word`. Suppose that two windows both ban a letter, and that they start at $p - u$ and $p - v$ with $v < u$. They ban `word[u]` and `word[v]`. The rest of `word` after index $u$ is then a prefix of `word`, so `word` has period $u + 1$. In the same way it has period $v + 1$. The first $u$ letters of `word` also end with its first $v$ letters, so those $u$ letters have period $u - v$. Let $g = \gcd(v + 1, u - v)$. The Fine and Wilf theorem says that a string with periods $a$ and $b$ and length at least $a + b - \gcd(a, b)$ also has period $\gcd(a, b)$. Here $a + b - g = u + 1 - g \le u$, so the first $u$ letters have period $g$. The first $v + 1$ letters of `word` lie inside them and repeat through the whole word, and $g$ divides $v + 1$. So the whole word has period $g$. Since $g$ divides both $u + 1$ and $v + 1$, both `word[u]` and `word[v]` equal `word[g - 1]`. The two windows ban the same letter.
- **The result is the smallest string:** By the first claim, `a` or `b` is available at every free position, so the method never needs to undo a choice. The last free position of a window never moves left as the window slides, so step 3 handles the free positions in order. It puts the smallest letter that is not banned at each one. Let $B$ be any other valid string, and let $p$ be the first position where it differs from our text $A$. Position $p$ must be free. The text before $p$ is the same, so the same letter is banned for $B$. Our letter is the smallest one that is not banned, so $A[p] < B[p]$ and $A$ is smaller.
- **An empty result is correct:** The method gives up in two cases. Two `T` windows disagree, or an `F` window with no free position equals `word`. Both cases depend only on fixed letters, and every valid string has the same fixed letters.

The running time of the simple version is $O(nm)$. Follow-up 2 lowers it to $O(n + m)$. That is the best possible order when an answer exists, because writing its $n + m - 1$ letters already takes that many steps.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `smallest_string`, `smallest_string_wildcard` | $O(nm)$ | $O(n + m)$ |
| `smallest_string_linear` | $O(n + m)$ | $O(n + m)$ |
| `follows_pattern` | $O(n + m)$ | $O(m)$ |

These bounds treat the alphabet size as a constant. Every function is iterative, so Python's recursion limit does not matter.

**Variants:**

1. **Free windows:** Skip every `?` window in both passes. The proof still holds. It uses only the fact that a covered position after a free one starts a `T` window, and it speaks only about `F` windows. `smallest_string_wildcard` implements this.
2. **Other alphabets:** Use the first letter of the alphabet as the filler and the second one as the replacement. With two letters the proof still works, because at most one letter is banned. With one letter only one string exists, so a match in an `F` window means that no answer exists.

**Follow-ups:**

1. **Proof:** Give the three claims above. In a short interview, start with the exchange argument in the second claim. Say that the first claim needs the periods of `word`, and offer the details if the interviewer wants them.
2. **Linear time:** Use the KMP prefix function, which gives every border of `word`. A border is a string that is both a prefix and a suffix.
   - Two neighboring `T` windows that share $k$ letters agree exactly when `word` has a border of length $k$. Checking neighbors is enough, because the overlap of two distant windows lies inside every `T` window between them. Each `T` window then writes only its new letters.
   - Build the text from left to right and keep the KMP state, which is the length of the longest prefix of `word` that ends at the current position. At a free position, let $k$ be that length, or the longest proper border of `word` after a full match. Only the window that starts $k$ positions back needs a check. It bans `word[k]` when no letters remain after this position. It also bans it when a `T` window starts at the next position and the remaining $m - k - 1$ letters form a border.
   - A shorter prefix of length $v$ needs no check of its own. The argument in the first claim uses only the condition on $v$ and the fact that both prefixes end here. It shows that `word` has a period $g$ that divides $k + 1$, so the window for $k$ also bans its letter, and that letter is the same.
   - If the state reaches $m$ at an `F` window, that window has no free position, so return the empty string.
   - The `?` variant breaks the shortcut, because the longest prefix may belong to a `?` window while a shorter one belongs to an `F` window. The $O(nm)$ version handles that variant.
3. **Check a proposed answer:** Compare the length first, and check that every letter is in the alphabet. Then run KMP over the text and require a match at index $i$ exactly when `pattern[i]` is `T`. This takes $O(n + m)$ time. It proves that the text is valid, but it does not prove that the text is the smallest.
4. **Number of letters:** The two smallest letters are enough at the free positions, by the first claim. The word itself may use any letters at the fixed positions.
5. **Largest string:** Pass the alphabet in reverse order. The filler becomes `z` and the replacement becomes `y`. The proof never uses anything about the order except which letter comes first.

**Pitfalls:**

- Changing the first free position of a window gives a larger string. On `FFT` with `aaa` it leads to `bbaaa`, and the right answer is `abaaa`.
- Checking the `F` windows before all `T` windows are written gives wrong matches, because later fixed letters are still missing.
- A window with no free position can still be fine. Return the empty string only when it equals `word`.
- The last free position must be inside the window. Compare it with the window start, because the nearest free position may lie further left, or it may not exist. A stored value of -1 would silently index the end of a Python list.
- The answer has $n + m - 1$ letters. Using $n + m$ adds a letter that no window covers.
- An empty result and a real answer cannot be confused, because a real answer has at least one letter.

**How to say it in the interview:**

1. "The answer has `n` windows. A `T` forces a window to equal the word, and an `F` forbids that. Let me confirm the alphabet and what to return when no answer exists."
2. "The `T` windows leave no choice, so I write them first. If two of them disagree on a letter, no answer exists."
3. "I fill the rest with `a`, because that is the smallest possible string. Now I only have to repair `F` windows that match by accident."
4. "I repair from left to right at the last free position of the window, because a change further right costs the least. If the window has no free position, I return the empty string."
5. "Any valid string that shares our prefix must avoid the same banned letter, so ours is smaller at the first difference. One letter is banned at most, so `b` always works as the replacement."
6. "This takes $O(nm)$ time, which is about five million steps at the usual limits. I can bring it down to $O(n + m)$ with the KMP prefix function if you want."
