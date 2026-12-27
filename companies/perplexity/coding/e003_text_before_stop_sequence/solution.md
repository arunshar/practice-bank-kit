# e003: Solution

The listing tags this question with streaming, iterator and trie. The solution below uses all three.

**Clarifying questions:**

1. Does "first" mean the stop sequence that begins earliest or the one that finishes earliest? They differ for `bc` and `abcd` on the text `xabcd`.
2. Is the stop sequence left out of the output?
3. What happens to an unfinished stop sequence when the stream ends?
4. Must text appear as early as possible, or is a short fixed delay fine?
5. How many stop sequences are there, and how long are they?
6. Are stop words matched as plain text, or only as whole words?

**Brute force:** Let the text have $N$ characters. Let the $k$ stop sequences have total length $M$ and longest length $L$. For each position from left to right, test whether any stop sequence begins there. The first position that matches is the cut. This takes $O(NM)$ time in the worst case. For the stream, joining all the chunks first would use $O(N)$ memory, which the question forbids.

**Optimal approach:**

**Part 1:** Call `str.find` once for each stop sequence and keep the smallest start. After a match at position $c$, only a start before $c$ can help. The next search therefore ends at $c + |s| - 1$ for a stop sequence $s$. This is the version I would write first, because it is short and hard to get wrong.

**Part 2:** Put the stop sequences into a trie and add failure links. This is the Aho-Corasick automaton. After each character, the trie position stands for the longest ending of the text that is also the beginning of a stop sequence. Call the place where this ending starts the open start. The code tracks two positions:

- The open start is the earliest place where a stop sequence may still be in progress.
- The cut is the earliest start of any complete stop sequence so far. It is empty at first.

The key insight is that comparing these two positions decides everything.

- When there is no cut, every character before the open start is safe, so it is released.
- When the cut is at or before the open start, no earlier stop sequence can appear any more. The code releases the text up to the cut and stops.
- When the open start is before the cut, an earlier stop sequence may still win. The code releases text only up to the open start and keeps reading.

Take the stops `bc` and `abcd` and the text `xabc`. The cut is at `b`, but `abcd` is still in progress from `a`. If `d` comes next, the cut moves to `a`. If `e` comes next, the attempt fails, `a` is released, and the output ends before `b`.

When the stream ends, nothing in progress can finish. The code cuts at the waiting cut, or it releases all the held text when there is none.

**Why it is optimal:**

- **Correct text:** A failure link moves to the longest shorter ending that still begins a stop sequence. No possible start is skipped, so the open start is exact. The code settles a cut only when no earlier start is open. Every earlier start has then already failed, and later characters can only create later starts.
- **Earliest output:** Suppose that the text from the open start $p$ is the beginning of a stop sequence $P$, and the output is not settled. The stream may continue with the rest of $P$. A match then begins at $p$, so every character from $p$ onward leaves the output. No correct program can show one of those characters yet.
- **Earliest stop:** While an earlier start is open, the final output still depends on the next characters, so no correct program can stop reading yet.
- **Time:** Without a stop sequence, all $N$ characters must be written out, so a stream needs $\Omega(N)$ time. The scan takes $O(N)$.

**Complexity:** Dictionary lookups count as $O(1)$ on average.

| Part | Time | Extra memory |
| --- | --- | --- |
| Part 1 with `find` | $k$ searches, about $O(kN)$ for ordinary text | the returned text |
| Building the automaton | $O(M)$ | $O(M)$ |
| Whole stream | $O(N)$ | at most $L - 1$ held characters between calls |

One character can follow several failure links. The total stays linear, because each link lowers the depth by at least 1 and each character raises it by at most 1. The worst case of `str.find` depends on the Python version. When a strict bound matters for Part 1, feed the whole text to the filter as one chunk. That takes $O(N + M)$ time. One `feed` call also needs memory in proportion to its own chunk.

**Variants:**

1. **Relaxed delay:** Keep a short string of undecided text. A position with $L$ characters in view can be decided for good by asking whether any stop sequence begins there. If none does, release that character. At most $L - 1$ characters stay behind after each chunk. This version needs no trie and fits easily into 45 minutes. It costs $O(NM)$ time in the worst case, and it delays every character even when no stop sequence is near.
2. **First to finish wins:** Settle the output as soon as any stop sequence is complete, whatever is still in progress. One detail keeps the output early. With the stops `abcd` and `bc`, `abcd` can never win, because `bc` finishes inside it. The code removes such stop sequences before it builds the trie, so `a` does not wait for them.
3. **Raw bytes:** Decode with an incremental UTF-8 decoder first. It keeps the few bytes of an unfinished character until the next chunk. The text filter then runs unchanged.
4. **Token ids:** The automaton works on any hashable symbols, so ids need no change. Never join ids into a string of digits, because id 79 would then look like id 7 followed by id 9.

**Follow-ups:**

1. **How much text is held back?** At most $L - 1$ characters are held between calls, and a stop sequence of one character never causes a wait. The argument above shows that these characters cannot be shown earlier. They could still take less memory. The held text always equals the trie path of the current position, so the shared trie could rebuild it. I keep the characters because the code is clearer.
2. **Which rule fits a language model server?** I would choose first to finish. The server can cancel generation as soon as one stop sequence is complete. The first-to-begin rule can need up to $L - 2$ more characters before it decides (for $L \ge 2$), and each one costs model time. First to begin has a different benefit, because it gives the same answer as a plain search of the full text. The two rules agree when no stop sequence contains another one strictly before its last character.
3. **Token ids or text?** Text is the safer default for stop sequences that users write. The same text can be split into tokens in several ways, so a fixed id sequence can miss it. A stop sequence can also begin in the middle of a token. Ids are right for special tokens such as the end-of-sequence id.
4. **What do many streams share?** The automaton is read-only after it is built, so all streams with the same stop list can share it. Each stream needs only its position, its cut and its held text. I would cache automatons by the tuple of stop sequences. The current class builds one per filter, and passing in a built one is a small change.
5. **What happens to the model?** The reader stops, but that alone may not stop the model. The server must cancel the request, so that the sequence leaves the batch and its key-value cache is freed. Tokens generated past the stop are thrown away. The server also returns a finish reason and the stop sequence that matched.
6. **What about case and regular expressions?** For case, fold the stop sequences and the text for matching, and release the original characters. Some characters change length when they are folded, so keep a map back to the original positions. For regular expressions, use an engine that reads one character at a time. A pattern with no length limit, such as `a.*b`, can hold back an unlimited amount of text, so I would restrict the patterns.
7. **How do you test it?** Compare it with a slow and obvious version on random strings over two or three letters, because small alphabets create many overlaps. Check the final text, the exact amount shown after each chunk, and the moment when the filter stops. Use random chunk splits, including empty chunks.

**Pitfalls:**

- Searching each chunk alone misses a stop sequence that crosses a boundary.
- Returning the first hit in list order is wrong, because a later entry in the list may begin earlier in the text.
- Stopping at the first complete stop sequence breaks the first-to-begin rule, so the stream would disagree with Part 1.
- Clearing all the held text after a mismatch loses a stop sequence that began later. The text `aaab` with the stop `aab` shows this.
- Forgetting `finish()` cuts off the end of the text when the stream ends inside a partial stop sequence.
- `find` returns $-1$ for no match. Using it in a plain `min` or a slice drops the last character of the text.
- An empty stop sequence matches everywhere, so reject it.

**How to say it in the interview:**

1. "I will fix the rules first. The stop sequence that begins earliest wins, it is left out, and an unfinished one at the end is plain text."
2. "For a full string, I take the smallest `find` result over the stop sequences, and I treat minus one as no match."
3. "For a stream, a match can cross chunks. The simple version keeps the last $L - 1$ characters and releases everything older that has been checked."
4. "To show text as early as possible, I use a trie with failure links. Its depth tells me how much of the ending could still become a stop sequence."
5. "If a short stop sequence is complete while an earlier one is still in progress, I remember the short one and wait. I would ask whether you prefer to stop at once."
6. "The stream takes linear time, and it holds fewer characters than the longest stop sequence. I would test it against the slow version with random chunk splits."
