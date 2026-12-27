# g109: Email checksum and verification string lookup

**Clarifying questions:**

- Do the letters start at 0 or at 1? I assume 0, so that the 29 values are all different.
- What should happen to uppercase letters, digits, spaces and other punctuation? I raise an error.
- What should happen when the length of the email is not a multiple of $k$? I keep the short chunk.
- Can the verification string be empty, and can $k$ be 0 or negative? I reject both.
- Is $k$ allowed to be longer than the email? I treat the email as one short chunk.

**Brute force:** Walk the email one character at a time. Find each value by searching the string `abcdefghijklmnopqrstuvwxyz:/.`, and add the output one character at a time to a string. This costs $O(29n)$ for the lookups, where $n$ is the email length. Repeated string appends can also cost more than linear time in some languages.

**Optimal approach:** Build the character-to-number table once. Step through the email in jumps of $k$, sum each slice, and take the sum modulo $m$, where $m$ is the length of the verification string. Collect the output characters in a list and join them at the end. The key point is that each character belongs to exactly one chunk, so one pass is enough.

**Why it is optimal:** Take the verification string `ab` and an email made only of `a`. Changing one letter to `b` adds 1 to that chunk's checksum, so one output character changes. A correct program that keeps the short chunk must therefore read every letter. It needs $\Omega(n)$ time in the worst case, and my solution takes $O(n)$.

**Complexity:** Time is $O(n)$. The output has $\lceil n/k \rceil$ characters. The code also stores the $n$ numbers so that all the rules share one path, which is $O(n)$ extra space. The streaming version needs only $O(1)$ space besides its input pieces and its output.

**Variants:**

- **Unknown characters:** `build_verification_with_rules` takes `"error"`, `"skip"` or `"zero"`. Skipping removes the character before the cut, so later characters move into earlier chunks. Counting it as 0 keeps the chunk boundaries.
- **Short final chunk:** Pass `keep_short=False` to leave it out. The loop then stops at $n - (n \bmod k)$.
- **Letters starting at 1:** Only the table changes. `z` and `:` would share the value 26. The code would still run, but two different characters would look the same to the check.

**Follow-ups:**

1. **Streaming:** Keep two numbers for the open chunk, which are its running sum modulo $m$ and its character count. Emit a character when the count reaches $k$, and reset both. Emit once more at the end if the count is not 0. `stream_verification` does this.
2. **A chunk at every position:** Summing each chunk again costs $O(nk)$. Instead, add the value that enters and subtract the value that leaves. This costs $O(n)$. `overlapping_verification` does this.
3. **Strength against spam:** It is very weak. Reordering the characters inside a chunk keeps the sum. Changing `ac` to `bb` also keeps it. Each output character carries at most $\log_2 m$ bits. Changing the text on purpose is also easy, because any edit that keeps every chunk sum is invisible. A keyed hash such as HMAC would prove that a message was not altered, but it would not catch spam, since any edit changes the hash. A spam filter needs fingerprints that survive small edits, or a trained classifier.
4. **Several machines:** Give each machine a range of the email that starts and ends on a multiple of $k$. Each machine returns its output string, and you join them in order. If the split points are arbitrary, each machine needs its global start offset. It can get that from a prefix sum of the range lengths. It then returns the partial sum for each chunk that crosses its boundary, and the combining step adds the parts. With the skip rule, the offsets must count only the characters that are kept.

**Pitfalls:**

- Starting the letters at 1 by mistake.
- Writing the slice loop so that the short last chunk is silently lost.
- Applying the modulo only sometimes. Applying it to every sum is correct and simpler.
- Computing `ord(c) - ord('a')` for every character. This gives negative values for `:`, `/` and `.`. Python's `%` hides the negative sum, and C++ or Java would produce a negative index.
- Forgetting that an empty verification string causes a division by zero.

**How to say it in the interview:**

1. "I will restate it: cut the email into chunks of $k$, sum fixed values per chunk, and use each sum modulo $m$ as an index."
2. "Three rules are open: the letter base, unknown characters and the short last chunk. Here are my defaults."
3. "I will build the table once from the lowercase alphabet followed by the three symbols."
4. "I will loop in steps of $k$, collect characters in a list and join them. This is $O(n)$."
5. "I will test by hand on `abc`, `xyz` and $k = 2$, which should give `yz`."
6. In the assessment, move on quickly after this check. The second problem is much larger.

**Time plan from the report:** The candidate aimed to finish this problem in 5 to 10 minutes. Only 2 test cases were visible, and no hidden tests ran during the session. Test your own edge cases by hand.
