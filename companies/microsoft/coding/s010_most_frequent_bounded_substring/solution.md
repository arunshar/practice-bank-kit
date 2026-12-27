# s010 solution: Maximum occurrences of a substring under length and distinct-character limits

**Clarifying questions:**

- May occurrences overlap? The public problem says yes, and I assume the same here.
- What do I return when nothing qualifies? I return 0.
- Are all limits inclusive? I assume that they are.
- Which characters can appear? The public problem uses lowercase letters. My code accepts any character.
- Do you want only the count, or the piece as well? The source asks for the count.

**Brute force:** Let $n$ be the length of `s`, let $m$ be `min_length` and let $M$ be `max_length`. For every length from $m$ to $M$ and every start, take the piece, count its different characters, and add 1 to its entry in a map. There are at most $n(M-m+1)$ pieces and each one costs up to $O(M)$, so the expected time is $O(n(M-m+1)M)$. With $n = 10^5$, $m = 1$ and $M = 26$, this is about $3.5 \times 10^7$ character steps. It is a good oracle for tests.

**Optimal approach:** Only pieces of length exactly $m$ matter. Take any longer piece that qualifies and keep its first $m$ characters. This prefix has a legal length, and it cannot have more different characters than the whole piece. Every place where the long piece starts is also a place where the prefix starts. The prefix therefore qualifies and occurs at least as often.

The rest is one scan with a window of fixed length $m$:

1. Add the new character on the right to a map of character counts.
2. When the window is full, the size of this map is the number of different characters.
3. If that number is at most `max_unique`, add 1 to the count of the window string in a second map.
4. Remove the leftmost character, and delete its entry when the count reaches zero.
5. Return the largest count in the second map, or 0 when the map is empty.

This is a trace of `abcabxab` with $m = 2$ and `max_unique = 2`. The windows are `ab`, `bc`, `ca`, `ab`, `bx`, `xa` and `ab`. All of them qualify, and `ab` occurs 3 times, so the answer is 3.

**Why it is optimal:**

- **The answer is correct:** The prefix argument shows that the best count at length $m$ is at least the best count at any longer allowed length. Length $m$ is itself allowed, so its best count is the answer.
- **Reading the whole input is needed in the worst case:** Take $n \ge 2$, `min_length = max_length = 1`, `max_unique = 1`, and a string of $n$ copies of `a`. The answer is $n$. Suppose that a deterministic algorithm skips one position. Change that position to `b`, and the algorithm still returns $n$ while the correct answer is $n-1$. The worst case is therefore $\Omega(n)$. The scan takes $O(nm)$ expected time, which is $O(n)$ under the source limit $m \le 26$.

I do not claim that $O(nm)$ is the best bound when $m$ is large. Follow-up 2 gives a faster method for that case.

**Complexity:** The scan makes at most $n$ window strings, and copying and hashing each one costs $O(m)$. The expected time is $O(nm)$. The space is $O(Dm)$ for $D$ distinct qualifying windows, plus at most $m + 1$ entries for the character counts.

**Variants:**

- **Public parameter names:** `max_freq` calls the same function with the arguments in the public order. The order is easy to mix up, because the character limit comes first there.
- **Return the piece too:** The map keeps its keys in the order of first occurrence. Python's `max` returns the first of several equal entries, so the leftmost piece wins. The shortest piece wins automatically, because length $m$ already reaches the highest count.
- **Prefer the longest piece:** Let $f(L)$ be the best count at length $L$. The prefix argument also gives $f(L+1) \le f(L)$ for $L \ge m$. The lengths that still reach the highest count therefore form one block that starts at $m$, and binary search finds its end. With $M' = \min(M, n)$, this takes $O(n M' \log M')$ expected time.
- **Occurrences may not overlap:** The prefix argument still holds, because cutting disjoint occurrences short keeps them disjoint. For one fixed piece, I count an occurrence whenever it starts at or after the end of the last counted copy. This choice is best, because the earliest possible copy leaves the most room for the later ones. The time stays $O(nm)$.
- **Exactly this many different characters:** The prefix argument fails, because a prefix may have fewer different characters. In `ab` with lengths 1 to 2 and exactly 2 characters, no piece of length 1 qualifies, but `ab` does. The code checks every length with a new map each time, which costs $O(n(M'-m+1)M')$ expected time.

**Follow-ups:** The source shows none, so I wrote these questions and answers.

1. **Proof for every length:** Let $P$ be a qualifying piece of length $L \ge m$, and let $Q$ be its first $m$ characters. $Q$ uses a subset of the characters of $P$, so it respects the limit. If $P$ starts at index $i$, then $Q$ also starts at $i$. Different starts of $P$ give different starts of $Q$, so $Q$ occurs at least as often.
2. **Very long pieces:** Copying each window then costs too much. I give every block of length 1, 2, 4 and so on an integer label. A block of double length is a pair of labels, and a map turns each different pair into a new label. The last round uses two overlapping blocks to reach exactly $m$. Labels are equal exactly when the blocks are equal, so there are no false matches. The expected time is $O(n \log m)$ and the space is $O(n)$. A suffix array with common-prefix lengths is another exact method.
3. **Changes that break the method:** The method needs every prefix of length $m$ of a qualifying piece to qualify too. "At least $k$ different characters" and "exactly $k$" break this. A rule about the last character also breaks it. A different goal, such as count times length, breaks it too, because a longer piece can then win with a smaller count.
4. **A stream:** The count of a piece never goes down, so I keep the current best and update it after each new window. I need the last $m$ characters, their counts and the map of windows. The map can grow without a limit. If memory is fixed, I would offer an approximate heavy-hitter summary and say clearly that its counts have an error bound.
5. **Many machines:** Each machine owns a block of start indices and also reads the next $m-1$ characters. Every window then belongs to exactly one machine. Each machine sends its counts to a reducer chosen by the hash of the window string. The reducers add the counts and report their maximum. A maximum of the local maxima would be wrong, because one piece can be spread over many machines.
6. **A numeric hash:** A rolling hash gives an $O(1)$ update per window and small keys. Two different windows can share a hash value, and their counts would then merge. I would keep full strings while $m \le 26$. If I needed the hash, I would store one start index per hash value and compare the text on every match.

**Pitfalls:**

- Reusing one map across several lengths without need wastes memory. The source advises clearing the map when the length changes.
- Leaving characters with a zero count in the map makes the number of different characters too high.
- Using `str.count` to count occurrences gives a wrong answer, because it skips overlaps. It returns 2 for `aba` in `abababa`, and the correct count is 3.
- Calling `max` on an empty map raises an error. Pass `default=0`.
- Reading `n` from a global variable of the assessment template can use an old value. Compute it inside the function.
- `max_length` does not affect the answer of the base problem once the limits are valid. Say this aloud, so that the unused parameter does not look like a mistake.

**How to say it in the interview:**

1. "I will first confirm that overlaps count, that the limits are inclusive, and that I return 0 when nothing qualifies."
2. "The direct solution counts every piece of every allowed length in a map. I will use it as my test oracle."
3. "A longer qualifying piece has a prefix of the minimum length that also qualifies and occurs at least as often. I only need the minimum length."
4. "I slide a window of that length, keep character counts, and count the window string when it has few enough different characters."
5. "This takes $O(nm)$ expected time. With $m$ at most 26, it is linear in $n$."
6. "I will test `abcde`, a run of equal letters for overlaps, a string shorter than the window, and a limit of zero characters."
