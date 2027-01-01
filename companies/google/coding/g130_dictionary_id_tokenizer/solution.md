# g130: Tokenize text with dictionary ids, taking the longest matching key and keeping unmatched characters

I use $n$ for the text length, $V$ for the number of keys, $L$ for the longest key, $S$ for the total length of all keys and $T$ for the number of trie nodes, so $T \le S + 1$.

**Clarifying questions:**

- Should the output be a list or one string? I return a list, because a joined string is ambiguous.
- Are ids integers? Can two keys have the same id?
- Can a key be empty? I reject it.
- Will one dictionary serve many texts? This decides whether preparing it pays off.
- Is the longest key always the winner, or may this rule change later?

**Brute force:** At each position, test every key with `startswith` and keep the longest one that fits. This costs $O(nS)$ in the worst case. The tests use this version as the reference.

**Optimal approach:** I improve it in three steps. The first two are the ones that the source expects.

1. **Dictionary lookups:** No key is longer than $L$. So try the slices of length $L$, $L-1$, down to 1, and take the first one that is a key. This is `tokenize`. It is short and a good first answer.
2. **Trie:** Store all keys in a trie. From each position, go down the trie with one step for each character. Stop when no child fits. Every key that fits at this position ends on the walked path. This is `Tokenizer`.
3. **Trie with stored exits:** The trie walk can read characters again after a near miss. `StreamTokenizer` avoids this. Each node stores the tokens that are settled when the text leaves the trie there, and the node for the characters that remain.

**The winner at each node:** In step 2, each node stores the winning key on its path from the root. A child takes over the winner of its parent, unless a key ends at the child and beats it. The walk then needs only its last node, and it reads the winner there.

**Why it is correct:** The remaining text starts with a key exactly when the walk passes the end node of this key. The walk stops at the deepest node that the text can reach, so all fitting keys are on the path. The stored winner is the best of them. If there is none, the rule asks for one plain character.

**Why it is optimal:** Take the dictionary `{"a": 1}` and a text of $n$ letters `a`. If a method skips one character, that character could be a `b`, and then the output is different. So a correct method must read all $n$ characters here. `StreamTokenizer` needs $O(n)$ time for the whole text after the preparation, which matches this bound. The simple trie walk needs $O(nL)$ in the worst case. That is normally fine, because keys are short and the walk stops early.

**Complexity:**

| Method | Preparation | Time for one text | Space besides the output |
|---|---|---|---|
| `tokenize` | $O(V)$ | $O(nL)$ lookups, $O(nL^2)$ character work | $O(L)$ |
| `Tokenizer` | $O(S)$ | $O(nL)$ | $O(S)$ |
| `StreamTokenizer` | $O(TL)$ | $O(n)$ | $O(TL)$ |
| `CompactTokenizer` | $O(VL)$ | $O(nL)$ | $O(V)$ nodes, $O(S)$ characters |
| `best_total_score` | $O(V)$, plus sorting at most $L$ lengths | $O(nDL)$ for $D$ different key lengths | $O(n)$ |

- All times are expected times, because the code uses hash maps.
- The factor $L^2$ in the first row comes from copying and hashing each slice. A rolling hash lowers it to $O(nL)$ expected time. Each hash hit must then be checked against the real key.
- $O(TL)$ is a worst case, because one list of stored tokens can be as long as its node is deep.

**Variants:**

1. **Many texts:** Build one `Tokenizer` and call `encode` for each text. For a single short text, `tokenize` is the better choice, because building the trie costs $O(S)$.
2. **Text in pieces:** After `the`, the code must wait, because `theater` is still possible. If the next characters rule it out, the stored exits give the settled tokens, and the rest of the characters stay as a trie node.
   - Each exit outputs at least one token, and each token covers at least one character. So there are at most $n$ exits for the whole text.
   - The source suggests the Aho-Corasick automaton here. Its failure links report every key at the position where it ends. The greedy rule needs the winner at the position where it starts, so a plain automaton needs an extra selection step. The stored exits do that selection in advance.
3. **Largest total score:** This is dynamic programming and not a greedy problem. Let `best[i]` be the best total for the text from position `i`. It is the larger of `best[i + 1]`, which leaves one character plain, and the best `score + best[i + length]` over all keys that fit at `i`. With the scores `ab` 2, `abc` 3 and `cd` 2, the text `abcd` gives 4. The greedy choice `abc` gives only 3.

**Follow-ups:**

1. **Another rule for the winning key:** The trie finds all keys that fit, and the rule only chooses among them.
   - A change of the rule recomputes the stored winners in one pass over the nodes. This costs $O(V + T)$ and one call of the rule for each key. The trie stays as it is.
   - The time of `encode` does not change, because the walk does not depend on the rule.
   - In the version with slices, the first hit is no longer the answer. You must check all lengths and keep the best key.
   - A higher priority for a short key can leave characters that no key covers. This is part of the rule and not an error.
2. **Very large dictionary:** A plain trie has up to one node for each character of each key, and each node costs far more memory than one character.
   - **Merge chains:** `CompactTokenizer` stores a run of nodes with a single child as one node with a longer label. Every node besides the root then ends a key or has at least two children. So there are at most $2V$ nodes in total for $V \ge 1$ keys, and `stored_pieces` returns the number of nodes. Ten million keys with 20 characters need up to $2 \cdot 10^8$ plain nodes, but at most $2 \cdot 10^7$ merged nodes.
   - **Smaller labels:** A label can be a reference into one big string of all keys.
   - **Several machines:** All keys that fit at one position start with the same character. So I split the keys by their first characters, and one machine can answer a position. A hash of the whole key would need one request for each length. Popular first letters need a finer split, and then very short keys must be copied to every part where they can match.
   - **Fixed dictionary:** A read-only file that is mapped into memory can be shared by all processes on a machine.
3. **Recover the text:** Yes, if every id belongs to one key and the output is a list. Replace each id by its key and keep the characters. The joined string is not enough. The string `12` can come from the id 12, from the ids 1 and 2, or from the plain characters `1` and `2`.
4. **Several machines for one text:** A cut in the middle can split a key, and the tokens after the cut depend on where the last token before it ends. If some character occurs in no key, it is a safe place to cut, because one token always ends just before it and the next one starts just after it. Otherwise a machine can start at a guessed position, and the results are repaired from the cut until both versions reach the same token boundary.

**Pitfalls:**

- Writing `if key_id:` treats the id 0 as a miss. Compare with `None`.
- Taking the first key that fits while the slice grows. This gives the shortest key.
- Falling back to a plain character after a near miss. For `theatre`, the walk reaches `theat` and fails, but `the` was a match on the way.
- Calling `max` for the longest key of an empty dictionary. Use a default of 0.
- Stopping the walk at the first key end under a priority rule, or keeping only the deepest key end.
- Changing the greedy code for the total-score question. Say that it is a different problem, and use dynamic programming.

**How to say it in the interview:**

1. "At each position I take the longest key that fits. If none fits, I keep the character and move by one."
2. "The simple version tries slices from the longest key length down to 1. I can write that first and test it on `theater`."
3. "A trie finds all fitting keys in one walk. At each node I store the winner so far, so a near miss costs nothing extra to resolve."
4. "If you change the winning rule, I recompute the stored winners. The walk and its cost stay the same."
5. "For a very large dictionary, I merge chains of single children. Then the number of nodes depends on the number of keys and not on their length."
6. "My edge cases are keys `ab` and `abc`, a key at the end of the text, an empty dictionary, and a key with one character."

**Time plan:** The page advises practicing both the slice version and the trie version until each takes less than 15 minutes. It also advises checking that both give the same result on `theater`.

**Related entries:** g115 covers prefix search in a trie. g114 covers counting keys in large logs.
