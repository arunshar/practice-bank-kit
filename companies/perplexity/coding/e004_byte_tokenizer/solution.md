# Solution for e004: byte tokenizer and token count estimator

The source gives only a short summary, so the reference code and all examples are my reconstruction. Its tags name code reading, string processing, a heap and a linked list, and the solution below fits those tags. In the real assessment, read the given code first and check each rule here against it.

**Clarifying questions:**

- Does a smaller new id mean an earlier merge, or is there a separate rank?
- Does the reference join one position per round, or all positions of the chosen pair?
- Is there a split into words before the merges, or are there special tokens?
- Does the sampling budget count characters, bytes or calls?
- What error is acceptable, and is an estimate that is too low worse than one that is too high?

**Stage 1, what the reference does:**

1. It encodes the text as UTF-8, so the first list holds one id from 0 to 255 per byte.
2. In each round it scans every adjacent pair of ids from left to right and looks it up in the table.
3. It keeps the pair with the smallest new id. The comparison is strict, so the leftmost position wins a tie.
4. It replaces that one occurrence with the new id. The new id can take part in later merges.
5. It stops when no adjacent pair is in the table. An empty text gives an empty list.

This is byte pair encoding at inference time. It is not a longest-match rule.

**Brute force:** The reference is the brute force. A text of $n$ bytes needs at most $n - 1$ rounds, because each round shortens the list by one. Each round scans and shifts up to $n$ items, so the time is $O(n^2)$ and the memory is $O(n)$.

**Optimal approach:** One merge changes only the two pairs next to it, but the reference scans everything again. Keep all known candidates and repair only those two places.

1. Keep the ids in an array with `previous` and `following` links. A merged token stays in the slot of its left part, and the slot of the right part becomes dead. Slot order therefore stays text order.
2. Put `(new_id, left_slot)` in a heap for every adjacent pair in the table. The smallest entry has the smallest new id, and the leftmost slot breaks ties. This is the choice that the reference makes.
3. Pop an entry. An older merge may have changed that place, so look at the pair that lives there now. Skip the entry when that pair no longer gives the same new id.
4. Join the pair, repair the links, and push the new left pair and the new right pair when the table holds them.

The skip test is enough. Each pair has its own new id, so an entry that passes the test describes a pair that really stands there. An entry that appears twice does no harm, because the second copy fails the test or describes a valid pair.

**Stage 3 approach:** The estimator treats `tokenize` as a black box.

1. When the text fits in the budget, call `tokenize` once and return the exact count.
2. Otherwise cut the text into blocks of $b = \min(\text{piece size}, \text{budget})$ characters. The budget pays for $m = \lfloor \text{budget} / b \rfloor$ blocks. The minimum matters when the budget is smaller than one piece, because $m$ would be 0 without it.
3. Group the blocks into $m$ consecutive runs of nearly equal size and draw one random block from each run.
4. Scale each block's tokens per character by the number of characters in its run, and add the results.

One block per run spreads the sample over the whole text. A text that is half prose and half code then gets both halves in the right shares. A plain prefix would miss the second half.

**Why it is optimal:** Any correct tokenizer must read all $n$ bytes. With an empty merge list the output is the bytes themselves, so an unread byte could be wrong. This proves a lower bound of $\Omega(n)$. The heap version takes $O(n \log n)$, so a gap of one log factor remains, and I do not claim that the heap is the best possible. The estimator cannot be exact in general, because characters outside the budget are never seen by the tokenizer.

**Complexity:** There are $n - 1$ starting pairs at most. Each of the at most $n - 1$ merges pushes at most two entries, so the heap sees $O(n)$ entries.

| Function | Time | Extra memory |
|---|---|---|
| Constructor with $M$ merges | $O(M)$ | $O(M)$ |
| `tokenize` | $O(n \log n)$ | $O(n)$ |
| `decode` with $B$ output bytes | $O(B)$ plus the number of ids | $O(B)$ |
| `safe_cuts` | $O(n)$ | $O(n)$ |
| Estimators | tokenizer time on at most `budget` characters | $O(m)$ plus one slice of the text and the memory of one `tokenize` call |

The table lookups are hash lookups, so these times are expected times. Two runs were measured on one laptop with a small word vocabulary, so the numbers are only a guide. A text of 3,667 characters took about 0.3 s with the reference and 0.0014 s with the heap. A text of 981,653 characters took 0.8 to 1.0 s with the heap.

**Variants:**

1. **Go back to bytes:** `decode` opens each token with an explicit stack. A recursive version would hit Python's limit of 1000 calls on a token with thousands of nested merges.
2. **Find safe cuts:** The constructor collects every byte pair that stands inside some token. A merge adds one inner pair, which is the last byte of its left part and the first byte of its right part. The code keeps only the first and last byte of each token, because 200 doubling merges would make a token of $2^{200}$ bytes. The pieces give the same ids for this reason: a token that crosses a safe cut would hold those two bytes side by side, and no token does. So no merge ever crosses the cut. The merges on each side also keep their order, so each side ends as if it were alone.
3. **Remove the cutting error:** A slice breaks tokens at its ends, so slices usually produce too many tokens. For each block $p$ with halves $a$ and $b$, the cost of one cut is about $T(a) + T(b) - T(p)$. Cutting the text into blocks adds about one cut per block, so subtract that cost once per block. Each character is tokenized twice, so the budget pays for half as many blocks. The method ignores that $N$ blocks have only $N - 1$ cuts between them. On a word text of 48,935 characters with a budget of 8,000, I ran 200 seeds. The plain estimate was 2.8% too high on average, and the corrected one was 0.3% too high.
4. **Report the uncertainty:** `estimate_with_error` draws blocks with equal chances and without replacement. The spread of the block counts around the common rate gives the standard error. The error describes only the random choice of blocks. It does not include the cutting error, so combine it with the correction when the slices are short.

**Follow-ups:**

1. **Matching the reference:** The argument is an invariant. Before each merge, the heap holds an entry for every live pair that is in the table. The first valid entry is therefore the smallest `(new_id, position)`, which is the reference's choice. I also run a seeded random test on tiny alphabets, because these create many ties and overlaps such as `aaaa`.
2. **Longest match:** It gives a different answer. With Table A, `"ababc"` starts with the token `abab`, so longest match returns `[258, 99]`. The reference makes `ab`, `ab` and then `abc`, and it returns `[256, 257]`.
3. **Several cores:** Cut the bytes only at safe cuts, tokenize the pieces in separate processes, and join the lists in order. Python threads would not speed up this pure Python loop on a standard build with the global interpreter lock. A text without a safe cut has to stay in one piece. A cut can fall inside a multibyte character, so the workers need an entry point that takes bytes.
4. **Repeated words:** Cache the ids of each piece between safe cuts, with a size limit such as least recently used. A cache on spaces is correct only when no token crosses a word start, or when the tokenizer's definition splits the text there first.
5. **Slice length:** Long slices have a smaller cutting error, but the budget then pays for fewer of them and the random error grows. I would test a few lengths on real traffic. The corrected version allows shorter slices.
6. **Hard texts:** A short stretch with a very different rate, such as a base64 blob, can fall between the sampled blocks. A long run of one character is also hard, because slices break its very long tokens. Report the standard error, raise the budget when it is large, or use the exact count.
7. **Streaming:** Text before the last safe cut that you have received is final, because later bytes cannot change it. Send those tokens and keep the rest in a buffer. The buffer can grow without a limit when no safe cut arrives.
8. **Hard limits:** An estimate cannot guarantee a limit. This tokenizer never returns more ids than bytes, so the byte count is a safe upper bound. Accept when that bound fits, and count exactly when the estimate is near the limit.

**Pitfalls:**

- Taking the pair with the most occurrences is the training rule. At inference the earliest merge wins.
- Tokenizing by characters breaks on `é`, which has two bytes.
- A heap entry can be stale. Skipping the check joins pairs that no longer exist.
- The tie rule matters for runs of one byte. `aaa` must give `[256, 97]` and not `[97, 256]`.
- A negative id in the merge list would index the first-byte and last-byte lists from their ends, so the constructor rejects it.
- Sampling only the start of the text gives a biased estimate when the text changes.
- Calling `tokenize` on the whole text inside the estimator breaks the budget.

**How to say it in the interview:**

1. "I will first write down what the reference does, with the tie rule, and check it on `aaa` and `ababc`."
2. "I keep the reference as the oracle for a random test, so I can change the fast version safely."
3. "One merge touches only two neighboring pairs, so a full rescan wastes time. I use a linked list for the live tokens and a heap ordered by merge id and then position."
4. "Old heap entries can be out of date, so I check each one against the live pair when I pop it. The total is $O(n \log n)$."
5. "For the estimate, I treat the tokenizer as a black box. I spread random slices over the text, scale by length, and return the exact count when the text fits."
6. "Slices break tokens at their ends, so the estimate runs a little high. I can measure that cost by splitting a slice in half, and I can report a standard error."
