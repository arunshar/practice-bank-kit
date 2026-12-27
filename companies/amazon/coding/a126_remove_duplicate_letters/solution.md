# Solution: Remove Duplicate Letters

Only the title was available, so this solves the standard form of the problem.

**Clarifying questions:**

- Does every distinct letter have to appear exactly once in the result? I assume yes.
- Must the kept letters stay in their original order? I assume yes, because sorting the set would otherwise solve it.
- Is the input only lowercase English letters? I assume yes, and I raise `ValueError` for anything else.
- Can the string be empty? I assume yes, and the answer is then empty.

**Brute force:** Let $n$ be the length and $\sigma$ the number of distinct letters. Try every choice of $\sigma$ positions, keep the choices that use each letter once, and return the smallest string. This takes $O(\binom{n}{\sigma} \cdot \sigma)$ time.

A better first answer picks one letter at a time. The first letter must sit at a position whose suffix still holds every distinct letter. Take the smallest such letter at its leftmost position, delete its other copies, and repeat on the rest. This takes $O(\sigma n)$ time.

**Optimal approach:** Read the string from left to right and keep the best result so far on a stack. A letter on the stack is a choice that we can still undo if a later copy of that letter exists.

1. Record the last index of each letter.
2. If the current letter is already on the stack, skip it.
3. Otherwise, look at the top of the stack. Pop it while it is larger than the current letter and its last index is after the current position.
4. Push the current letter.
5. Join the stack at the end.

The key insight is the pop rule. Moving a smaller letter earlier improves the string, and the larger letter is not lost because it comes again later.

The table traces `"cbacdcbc"`, where the last indices are a = 2, d = 4, b = 6 and c = 7.

| Index | Letter | Action | Stack |
|---|---|---|---|
| 0 | c | push | c |
| 1 | b | pop c, push | b |
| 2 | a | pop b, push | a |
| 3 | c | push | ac |
| 4 | d | push | acd |
| 5 | c | skip | acd |
| 6 | b | d has no later copy, so push | acdb |
| 7 | c | skip | acdb |

**Why it is optimal:** The proof is by induction on the number of distinct letters.

- **The best first letter:** Let $m$ be the smallest last index over all letters. A result can start at position $p$ only if the suffix from $p$ holds every letter, which means $p \le m$. So the best first letter is $c$, the smallest letter in positions $0$ to $m$. Let $i$ be its leftmost position. Starting at $i$ leaves the longest suffix, so it allows every continuation that a later copy of $c$ allows.
- **The stack puts $c$ at the bottom:** Every letter before $i$ is larger than $c$, and its last index is at least $m \ge i$. That index is not $i$ itself, because position $i$ holds $c$. So the loop pops everything when it reaches $i$.
- **Nothing removes $c$ later:** A smaller letter can appear only at some $j > m$. Let $d$ be the letter whose last index is $m$. It is on the stack after step $m$, and it has no copy after $m$, so it is never popped after that. It is $c$ itself or it sits above $c$, so the loop cannot remove $c$.
- **The rest is the same problem:** Later copies of $c$ are skipped, so the stack above $c$ behaves as a fresh run on the remaining string without $c$. By induction that part is the smallest possible.

The time also matches a lower bound. Take a string of $n$ copies of `a`. If an algorithm leaves one position unread, that position could hold a `b`, and the answer would change. So any correct algorithm reads all $n$ characters of that input.

**Complexity:** The time is $O(n)$, because each position is pushed at most once and popped at most once. The extra space is $O(\sigma)$ for the last indices, the stack and the set. With lowercase letters, $\sigma \le 26$. The dictionary operations are $O(1)$ on average.

**Variants:**

- **Any characters:** The code uses a dictionary and a set, so the same loop works. Python compares characters by code point. The result can hold thousands of characters, and the loop has no recursion, so depth is not a concern.
- **Largest result:** Flip one comparison, so a smaller top is popped when it comes again later. The same proof holds with the order reversed.
- **Up to `limit` copies:** Replace the last index with counts. Let `need` be $\min(\text{limit}, \text{count})$. Skip a character when the stack already holds `need` copies. Pop the top only if the held copies minus one, plus the copies still to come, reach `need`. The proof carries over when $m$ is the last position whose suffix still holds `need` copies of every character. After $m$, some character $d$ has fewer than `need` copies left, so at least one $d$ stays on the stack and protects the bottom. The time is still $O(n)$, and the space is $O(\sigma + r)$ for a result of length $r$.

**Follow-ups:**

1. **Can you prove it?** Use the argument above. In short form, the best first letter is the smallest one that still has every other letter after it. The stack ends with that letter at the bottom, and the rest is a smaller copy of the problem.
2. **The file does not fit in memory:** Read it twice in blocks. The first pass stores the last index of each letter. The second pass runs the stack. Both passes need only $O(\sigma)$ memory, plus one block.
3. **A stream that can be read once:** We cannot print letters early in general. After reading `ba`, the answer is `ba` if the stream ends, but it is `ab` if one more `b` arrives. So even the first letter is unknown until later input. If the stream can be saved, save it and make the second pass. Without saving it, one correct method keeps the smallest string for each subset of letters seen. It needs up to $2^\sigma$ entries, so it suits only a small alphabet.
4. **Testing without an answer key:** Compare with the brute force on many short random strings from a small alphabet, because a small alphabet creates many repeats. On long strings, check that the result uses each letter once and is a subsequence of the input. Also check that running the function on its own result changes nothing.

**Pitfalls:**

- Skipping the check for letters already on the stack gives duplicates. The skip must also come before the pop loop. For `"abacb"`, the second `a` would otherwise pop the `b` and lead to `"acb"`.
- A popped letter must also leave the set. Otherwise its later copy is skipped and the letter is lost.
- Popping without checking for a later copy loses letters, as in `"ba"`.
- Sorting the distinct letters ignores the order rule. It gives `"ab"` for `"ba"`, which is not a subsequence.
- Keeping only the first copy of each letter gives `"bca"` for `"bcabc"`, and the right answer is `"abc"`.

**How to say it in the interview:**

1. "I will confirm the rules first. Each distinct letter stays once, the order is fixed, and I want the smallest string."
2. "A direct method tries every choice of positions, which is far too slow. Picking the best first letter again and again takes 26 passes."
3. "I can do it in one scan. I keep my best result on a stack, and I undo a larger letter when the same letter comes again later."
4. "To know that, I record the last index of each letter first. A set tells me which letters are already kept."
5. "Let me trace `cbacdcbc`. The `d` stays when `b` arrives because there is no later `d`, so the answer is `acdb`."
6. "Each character is pushed and popped at most once, so the time is linear, and the extra space is at most 26 letters. I would test the empty string, one repeated letter and a string in falling order."
