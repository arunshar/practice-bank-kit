# i009: Solution

**Clarifying questions:**

- Is each piece taken from the full `source` again, so that letters can be reused? The examples say yes.
- Do you want only yes or no, the count, or the pieces themselves? The report started with yes or no and then asked for the count.
- How long can the strings be? The two pages give 1,000 and 100,000, and the answer decides which method I write.
- Are the characters only lowercase letters? The pages say yes. My code uses a dictionary, so it accepts any character.
- What should an empty `target` return? I return 0 pieces.

Below, $n$ is the length of `source`, $m$ is the length of `target`, and $k$ is the number of pieces that the method opens. When `target` can be formed, $k$ is the answer.

**Part 1, can it be formed:** A single letter that occurs in `source` is a valid piece. So `target` can be formed exactly when each of its letters occurs somewhere in `source`. One set of letters answers this in $O(n + m)$ expected time.

**Brute force:** Try every way to cut `target` into pieces and check each piece with a scan of `source`. There are $2^{m-1}$ ways to cut, and one way has at most $m$ pieces, so this costs $O(2^{m-1} \cdot m \cdot n)$. Dynamic programming over prefixes of `target` cuts this to $O(m^2)$ pieces and $O(m^2 n)$ time. The tests use that version as the reference.

**Optimal approach:** The key insight is that a piece should take as many letters of `target` as it can. A longer piece leaves less work and never makes the remaining part harder.

1. Walk through `source` and match the next needed letter of `target` at the earliest place where it occurs.
2. When the needed letter does not occur in the rest of `source`, close the piece, add one to the count, and start again at the front of `source`.
3. For short inputs, do this with two pointers. A full scan that matches nothing means that the needed letter is missing, so return `-1`. This is `shortest_way_small`.
4. For long inputs, avoid scanning. Store the sorted indices of each letter in `source`. For each letter of `target`, use binary search to find the first index after the last one used. If there is none, open a new piece and use the first index of that letter.

For `source = "abc"` and `target = "abcbc"`, the letters use indices 0, 1 and 2. The next `b` has no index after 2, so a second piece opens at index 1, and `c` uses index 2. The count is 2.

**Why it is optimal:** Let $g_j$ be the number of letters of `target` that greedy has covered after $j$ pieces, and let $o_j$ be the same number for any other valid answer. I show by induction that $g_j \ge o_j$.

- Both start at 0.
- Assume $g_j \ge o_j$. The other answer's next piece ends at $o_{j+1}$. If $o_{j+1} \le g_j$, greedy is already past it.
- Otherwise, the letters from $g_j$ to $o_{j+1}$ are the end of that piece. The end of a subsequence is also a subsequence of `source`.
- Matching each letter at its earliest place leaves the most room for later letters, so greedy finds the longest possible piece from $g_j$. That piece reaches at least $o_{j+1}$, so $g_{j+1} \ge o_{j+1}$.

So greedy finishes in no more pieces than any other answer.

The running time is also close to the best possible. With `source = "a"`, every letter of a target such as `"aaa...a"` must be read, because an unread letter could be `b` and change the answer to `-1`. With `target = "b"`, every letter of a source such as `"aaa...a"` must be read, because an unread letter could be `b` and change the answer to 1. So the worst case needs $\Omega(n + m)$ time. Binary search adds a factor of at most $\log n$ on the $m$ part, and the table in follow-up 4 removes it for a fixed alphabet.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `can_form` | $O(n + m)$ | $O(n)$ at most, one entry per distinct letter |
| `shortest_way` | $O(n + m \log n)$ | $O(n + k)$ |
| `shortest_way_small` | $O(k \cdot n)$, at most $O(m \cdot n)$ | $O(1)$ |
| `shortest_pieces` | $O(n + m \log n)$ | $O(n + m)$ |
| `RepeatedSource` | $O(n)$ once, then $O(m \log n)$ per target | $O(n)$ stored, $O(k)$ per call |

The times count dictionary and set lookups as $O(1)$, which is their expected cost. The $O(k)$ part exists only because `shortest_way` shares a helper with `shortest_pieces` that records where each piece starts. A plain counter removes it.

**Variants:**

1. **Short inputs with little memory:** `shortest_way_small` is the two-pointer version. At 1,000 letters each, it does at most $10^6$ steps.
2. **Return the pieces:** Greedy already knows where each piece starts, so the code slices `target` at those points. Greedy takes the longest piece each time, which gives exactly the tie rule in the assumptions.
3. **One source and many targets:** `RepeatedSource` builds the index lists once. Each call then costs $O(m \log n)$ and changes no stored state.

**Follow-ups:**

1. **Loops instead of recursion:** A recursive version uses one call per piece or per letter. Python stops at a depth of about 1,000 by default, and here the depth can reach $m$. The recursion can pass the matched length and the count down as arguments, and then nothing happens after a call returns. So a `while` loop over the same two variables replaces it. The loop does not grow the call stack, and it is easier to trace in front of the interviewer.
2. **Proof of the smallest count:** After every number of pieces, greedy has covered at least as many letters as any other answer. The induction above shows this. The needed fact is that cutting letters off the front of a subsequence leaves a subsequence.
3. **Long strings:** The worst input for two pointers is `source = "aaa...ab"` with `target = "bbb...b"`. Each scan reads all of `source` and matches one letter, so 100,000 letters each means $10^{10}$ steps. Index lists with binary search need at most about 17 comparisons per target letter.
4. **Millions of targets:** I build the index lists once. If the alphabet has a fixed size $\sigma$, I can instead build a table `next_place[i][letter]`, which gives the first index at or after `i`. It is filled from right to left. Each target letter then costs $O(1)$, and the table takes $O(\sigma n)$ memory. For 26 letters and 100,000 characters, that is 2.6 million entries. I keep the lists when memory matters or the alphabet is large.
5. **Streaming target:** Greedy never looks ahead, so it already works one letter at a time. I keep the last used index and the count, and I update both for each new letter. A missing letter makes the answer `-1` for every longer target too.
6. **At most `L` letters per piece:** Greedy still works. The proof needs only that the end of a valid piece is valid, and a shorter piece also respects the limit. I add a letter counter and open a new piece when the counter reaches `L` or when the index search fails.

**Pitfalls:**

- Closing a piece early, for example at the first mismatch, gives a count that is too large. The scan must skip letters of `source` that do not match.
- The two-pointer loop never ends if it does not check for a scan without progress.
- The search must find an index strictly after the last one used. `bisect_left` with the last index would reuse the same letter, so `"a"` would seem to spell `"aa"` in one piece.
- In the inner loop, `target` can end before `source` does, so the pointer needs a bounds check.
- Starting the count at 1 returns 1 for an empty `target`.
- A list of 26 slots indexed by `ord(letter) - ord("a")` fails on other characters. Some of them give a negative index, which Python accepts silently.

**How to say it in the interview:**

1. "First I will confirm that each piece starts from the full source again, and I will ask about the lengths."
2. "For part 1, any single letter of source is a valid piece, so I only check that every target letter occurs in source."
3. "For part 2, I take the longest piece I can each time. Any other answer is never ahead of this after the same number of pieces, so the count is the smallest."
4. "I will write it with two pointers in a loop. If one full scan matches nothing, I return -1. Then I will trace `abc` and `abcbc`."
5. "This costs the number of pieces times the length of source. For long strings, I store the indices of each letter and use binary search for the next one."
6. "I will test a missing letter, a reversed target, repeated letters and a target equal to source."
