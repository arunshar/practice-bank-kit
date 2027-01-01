# b023 solution: smallest string after duplicate letters are removed

Let $n$ be the length of `s`, and let $d$ be the number of different characters in it.

**Clarifying questions:**

- Must the kept characters stay in their original order? The second example says yes, because the answer is `acdb` and sorting would give `abcd`.
- Which characters can appear, and how are they compared? I assume any characters, compared by code point.
- What should an empty string return? I return an empty string.
- Can I read the input twice? The method needs the last index of each character before it starts.

**Brute force:** Try every set of $d$ positions, keep the sets that hold each character once, and return the smallest string. There are $\binom{n}{d}$ sets, and each costs $O(d)$ to check, so the time is $O\left(\binom{n}{d} \cdot d\right)$.

A better first step picks one output character at a time. Find the last index of each remaining character, and let $p$ be the smallest of these indices. The next output character must sit at index $p$ or earlier, or else the character whose last copy is at $p$ is lost. Take the smallest character in that range, use its first copy, delete its other copies, and repeat on the rest. This costs $O(n)$ per output character and $O(nd)$ in total.

**Optimal approach:** Use a stack that stays as small as possible in dictionary order while no character is lost.

1. Record the last index of each character.
2. Read `s` from left to right. Skip a character that is already in the stack.
3. Before adding a new character, look at the top of the stack. Remove the top while it is larger than the new character and has another copy later.
4. Add the new character. The stack holds the answer at the end.

The key insight is that a larger character should give up its place to a smaller one exactly when it can come back later. The last index answers that question in constant time.

Here is the trace for `cbacdcbc`. The last indices are `a` 2, `d` 4, `b` 6 and `c` 7.

| Index | Character | Action | Stack |
|---|---|---|---|
| 0 | c | Add it. | c |
| 1 | b | Remove c, because c comes again. Add b. | b |
| 2 | a | Remove b, because b comes again. Add a. | a |
| 3 | c | Add it. | a c |
| 4 | d | Add it. | a c d |
| 5 | c | Skip it, because c is in the stack. | a c d |
| 6 | b | Keep d, because index 4 was its last copy. Add b. | a c d b |
| 7 | c | Skip it. | a c d b |

**Why it is optimal:** The proof shows that the stack makes the same choice as the slower method above.

- Let $p$ be the earliest last index, let $m$ be the smallest character in `s[0..p]`, and let $q$ be the first index of $m$. The first output character must come from `s[0..p]`, so $m$ is the best one. Its first copy leaves the most text to choose from.
- Every character before index $q$ is larger than $m$. Each one also has its last copy after $q$. No last copy comes before $p$, and $q$ is at most $p$. If $q = p$, the character at $p$ is $m$ itself, so the last copy of any other character comes later. The stack therefore removes all of them when it reads $m$, and $m$ goes to the bottom.
- No character up to index $p$ is smaller than $m$, so nothing removes $m$ before index $p$. After index $p$, the character with its last copy there is in the stack, at $m$ or above it, and it cannot be removed any more. It protects everything below it, so $m$ stays.
- Later copies of $m$ are skipped. The rest of the run is the same algorithm on the text after $q$ without $m$, so the argument repeats for each output character.

The time also has a matching lower bound when at least two characters are possible. Take a string of $n$ copies of `a`. If a correct method leaves some index unread, that index could hold `b`, and the answer would change. The method must read all $n$ characters of this input.

**Complexity:** The time is $O(n)$, because each index is added at most once and removed at most once. The extra space is $O(d)$ for the last indices, the stack and the set. The output itself has $d$ characters. The hash table bounds are expected costs. The code uses no recursion, so long inputs do not reach Python's recursion limit.

**Variants:**

1. **Largest result:** Reverse the comparison, so a smaller top gives way to a larger character. `bcabc` gives `cab`. The code negates the code point and reuses the same stack.
2. **Custom order:** Compare ranks from a dictionary built from `order`. The code checks first that `order` has no repeats and covers every character of `s`. The time is $O(n + |\text{order}|)$.
3. **Positions:** Store indices in the stack. The skip rule keeps the earlier copy, so this gives the smallest index list for the best string. The tests check this against all choices for every string over `abcd` with up to 6 characters.
4. **Up to k copies:** Let the target for $c$ be $\min(k, \text{count}(c))$. Keep two counts for each character, which are the copies in the stack and the copies still to come. The top may be removed when the copies in the stack, minus one, plus the copies to come still reach the target. A new character is skipped when its target is already met. The time is $O(n)$, and the space is $O(\min(n, kd))$ for the stack plus $O(d)$ for the counts.

**Follow-ups:**

1. **Why is a loop inside a loop linear?** Each index enters the stack at most once, and each removal takes out one earlier entry. The inner loop therefore runs at most $n$ times over the whole input. One step can remove many entries, but the total stays linear.
2. **Why is it safe to ignore a kept character?** Suppose `c` is in the stack and another `c` arrives. Moving to the later copy would delete the old one and shift the next stack entry into its place. That helps only if the next entry is smaller than `c`. The stack would already have removed `c` when that smaller entry arrived, because a later copy existed. So the next entry is larger, or `c` is on top and the move changes nothing.
3. **What changes for lowercase English letters?** Use an array of 26 last indices and a 26-bit mask for the kept set. The time stays $O(n)$. The extra space becomes constant, because the stack holds at most 26 letters.
4. **What if the text is too large for memory?** Read the file twice in chunks. The first pass records the last indices, and the second pass runs the stack. Memory is $O(d)$ beyond one chunk. If the text is a stream that arrives once, I would write it to disk first, because the removal rule needs to know whether a later copy exists.
5. **How is this different from deleting exactly `m` characters?** That problem has one shared budget. The top is removed while it is larger and the budget is not used up, equal characters may repeat, and any leftover budget is cut from the end. Here each character has its own rule, and the answer must keep all $d$ of them.
6. **How would you test it?** I compare against the brute force on every short string over three letters, and then on random strings. For longer strings I compare against the $O(nd)$ method, which uses a different idea. I also check that the result has each character once and is a subsequence.

**Pitfalls:**

- Removing the top without checking for a later copy loses characters. `cb` would give `b`.
- Processing a character that is already in the stack is wrong. On `abacb`, the second `a` would remove `b` and leave `a` twice.
- Forgetting to take a removed character out of the kept set means that it can never be added again. `bab` would give `a`.
- Sorting the set of characters ignores the order rule. It gives `abcd` for the second example.
- A tempting shortcut scans from the right and keeps the smaller of the old answer and the new character plus the old answer without that character. It is wrong. It gives `acb` for `abacb`, and the right answer is `abc`.

**How to say it in the interview:**

1. "The result must be a subsequence with each character once, and the second example confirms that I cannot reorder. Let me confirm the alphabet and the empty input."
2. "The brute force tries all sets of positions. I can do better by thinking about when a larger character should give way to a smaller one."
3. "I keep a stack. When a smaller character arrives, I remove the top if it is larger and appears again later. I record last indices first, so this check is constant time."
4. "If a character is already in the stack, I skip it. Its earlier copy is followed by something larger, or it is on top, so moving it does not help."
5. "Let me trace `cbacdcbc`. The `d` stays when `b` arrives, because it was the last `d`, and the result is `acdb`."
6. "Each index is added and removed at most once, so the time is linear, and the space is the number of different characters."
