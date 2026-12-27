# s007: Solution

**Clarifying questions:**

1. Does the stream carry decoded text, token ids or raw bytes?
2. Is the stop sequence shown to the user or left out?
3. When two stop sequences could match, does the one that ends first win? What happens when two end together?
4. What happens to an unfinished stop when the stream ends?
5. How many stop sequences are there, and how long are they?
6. Must I also report which stop matched, so that the server can return a finish reason?

**Brute force:** Keep all the text so far. After each new character, test every stop with `endswith`. Then look for the longest ending of the text that begins some stop, and hold that ending back. Let the stops have $k$ strings with total length $M$ and longest length $L$. The tests cost up to $O(kL^2)$ character comparisons per character, and the full text uses $O(N)$ memory for $N$ characters. The memory is easy to fix, because only the last $L - 1$ characters matter.

A common shortcut holds back the last $L - 1$ characters at all times. It gives the right final text, but it delays every character, including those that cannot belong to a stop. That breaks the second rule of the problem.

**Optimal approach:** Put the stops into a trie and add failure links. This is the Aho-Corasick automaton.

The key insight is that one trie position answers both questions. After each character, the position stands for the longest ending of the text that is also the beginning of a stop.

- The depth of the position is the number of characters to hold back. Everything before them is safe to show.
- When the position completes a stop, the held characters are the stop itself. They are dropped, and the stream ends.

When the next character does not extend the current position, the failure link moves to the next shorter ending that is still the beginning of a stop. For stop `aab` and text `aaab`, the third `a` moves the position from `aa` back to `aa`. One `a` is released and two stay held.

One detail makes the early output exact. Take the stops `abcd` and `bc`. `abcd` can never win, because `bc` ends inside it and stops the stream first. If `abcd` stayed in the trie, the character `a` would wait for no reason. So `_build_automaton` first removes every stop that has another stop ending before its last character. It finds them by running each stop through an automaton of all the stops.

**Why it is optimal:**

- **Correct text:** The trie position is the longest ending of the text that begins a remaining stop. When a remaining stop $P$ is complete, the position is at least as deep as $P$. If it were deeper, it would be the beginning of a longer stop $R$ with $P$ as its ending. If that beginning is all of $R$, then $R$ ends at the same character and is the longer winner, as the rules ask. If it is only a part of $R$, then $P$ ends inside $R$, and $R$ would have been removed. So the held text is exactly the winning stop.
- **No removed stop matters:** When a removed stop would be complete, a stop inside it was already complete at an earlier character.
- **Earliest output:** Let the held text be $s$, the beginning of a remaining stop $P$. Suppose that the stream continues with the rest of $P$. No stop can end earlier. A stop that starts inside $P$ would have caused the removal of $P$. A stop that starts before $s$ would give a longer held text than $s$. So the stream ends at the end of $P$, and all of $s$ is removed from the output. Every held character therefore has to wait, and no correct program can show it sooner.
- **Time:** On a stream without a stop, every character must be read and shown, so $\Omega(N)$ time is needed. The scan takes $O(N)$.

**Complexity:** Dictionary lookups count as $O(1)$ on average.

| Part | Time | Extra memory |
| --- | --- | --- |
| Build | $O(M)$ | $O(M)$ |
| Whole stream | $O(N)$ | at most $L - 1$ held characters between calls |

A single character can follow up to $L - 1$ failure links. The total stays linear, because each link reduces the depth by at least 1 and each character raises it by at most 1. The text returned by one `feed` call also needs memory in proportion to that chunk.

**Variants:**

1. **Show the stop:** No character up to the end of the stop is ever removed, so `feed` returns the chunk at once. The automaton only decides where to cut.
2. **Token ids:** The automaton works on any hashable symbols, so ids need no change. Never join ids into a string of digits, because id 79 would then look like id 7 followed by id 9.
3. **Raw bytes:** Decode with an incremental UTF-8 decoder first. It keeps at most 3 bytes of an unfinished character. The text filter then runs unchanged.

**Follow-ups:**

1. **How long can a character wait?** At most $L - 1$ characters can be held at any moment. The proof above shows that this wait cannot be shorter under the stated rules. A stop with one character never causes a wait. The caller can shorten the wait by choosing short stops with a rare first character.
2. **What is the simplest version?** For a few short stops, I would keep a small string and use `endswith` and `startswith`. It is easy to review, and the cost is small. This sketch keeps the useless wait for stops such as `abcd` next to `bc`. I did not put it in the test file.

   ```python
   def simple_stream(chunks, stops):
       held = ""
       for chunk in chunks:
           out = []
           for char in chunk:
               held += char
               hits = [len(s) for s in stops if held.endswith(s)]
               if hits:
                   out.append(held[: len(held) - max(hits)])
                   yield "".join(out)
                   return
               keep = max((n for s in stops for n in range(1, len(s))
                           if held.endswith(s[:n])), default=0)
               out.append(held[: len(held) - keep])
               held = held[len(held) - keep :]
           yield "".join(out)
       yield held
   ```

3. **Token ids or text?** Text is the safer default for stops that users write. The same text can be split into tokens in several ways, so an id sequence can miss it. A stop can also begin in the middle of one token, and then ids cannot express the cut. Ids are the right choice for special tokens such as the end-of-sequence id, because these have no reliable text form.
4. **What do many streams share?** The automaton is read-only after it is built, so all streams with the same stop list can share one copy. Each stream needs only its position and its held text. I would cache automatons by the tuple of stops. The current class builds one per filter, and passing in a prebuilt one is a small change.
5. **What happens on the model side?** The generator stops reading, but that alone may not stop the model. The server must cancel the request, so that the sequence leaves the batch and its key-value cache is freed. Tokens that were already generated past the stop are thrown away. The server also returns the finish reason and the stop that matched.
6. **What if the stop that starts first must win?** Take the stops `abcd` and `bc` again. After `abc`, the code must wait for the next character, because `abcd` starts first. If `d` follows, the output ends before `a`. If not, it ends before `b`. The code has to remember the best finished match while an earlier start is still open. Output then ends later, which goes against stopping at once, so I would ask before I choose this rule.
7. **What about case and regular expressions?** For case, fold both the stops and the text for matching, and release the original characters. Some characters change length when they are folded, so keep a map from folded positions to original ones. For regular expressions, compile to an automaton that reads one character at a time. A pattern with no length limit, such as `a.*b`, can hold back an unlimited amount of text, so I would restrict the patterns.
8. **How do you test it?** Use a slow oracle on random short strings over two or three letters, because small alphabets create many overlaps. Check three things: the final text, the same result for every way to split the chunks, and the exact amount of text shown after each chunk.

**Pitfalls:**

- Searching each chunk alone misses a stop that crosses a boundary.
- Clearing the held text after a mismatch loses a stop that began later. The text `aaab` with stop `aab` shows this.
- Forgetting `finish()` cuts the end of the answer when the stream ends inside a partial stop.
- Python's `str.find` over a list of stops returns the first stop in the list order. That one may not be the first to end.
- Reading one more chunk after the stop wastes model time, and it can block.
- An empty stop string matches everywhere, so reject it.

**How to say it in the interview:**

1. "I will first fix the rules. The stop is left out, the first one to end wins, and leftover text is shown when the stream ends."
2. "A character may be shown once it cannot belong to a stop. So I hold back only the longest ending of the text that begins some stop."
3. "With one stop this is the KMP failure function. With several stops it is a trie with failure links, and the depth tells me how much to hold."
4. "On a mismatch I follow failure links and release the characters that fall off the front. On a match I drop the held text and stop reading."
5. "Each character raises the depth by at most one, so the whole stream takes linear time. The held text is shorter than the longest stop."
6. "I would test it against a slow oracle with random chunk splits, and I would check that text appears as early as it can."
