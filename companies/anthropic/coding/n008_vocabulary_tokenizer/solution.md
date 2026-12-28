# Solution for n008: Longest-match tokenizer with unknown-token handling

**Clarifying questions:**

- Can the letters `UNK` in the text match the special key? I assume that they never do.
- Does one unknown id cover one character or a whole run? The base version uses one per character, and a later step merges the runs.
- Is the `UNK` key always present? I raise an error only when I need it and it is missing.
- Are the ids unique? I assume so, because decoding needs it.
- Is the vocabulary used once or for many texts? The answer decides whether preparing it is worth the time.

Let $n$ be the text length, $V$ the number of tokens, $L$ the length of the longest token and $S$ the total number of characters in all tokens.

**Brute force:** At each position, try every end from the end of the text down to the next character, and look up the slice. This makes $O(n^2)$ lookups. Each slice must be copied and hashed, so the character work is $O(n^3)$ when nothing matches. The tests use another simple reference. It checks every token with `startswith` and keeps the longest one.

**Optimal approach:** I improve the method in three steps. The first step is the expected interview answer.

1. **Bound the inner loop:** No match is longer than $L$, so only $L$ candidate ends matter. Try them from longest to shortest, and the first hit is the answer. Leave `UNK` out of the lookup table before computing $L$. The sentinel then cannot match, and it cannot raise the bound.
2. **Walk a trie:** A trie is a tree in which each path from the root spells a prefix of some token. Read the text one character at a time, move down the tree, and remember the last node that ends a token. Stop when the next character has no child. This reads each character at most once per start position, and it often stops long before $L$.
3. **Never go back:** The trie walk can still read a character again after a near miss. The key insight is that the characters on the current path are already known. So the result of leaving the trie at each node can be computed in advance. Each node $v$ stores two things. `emit[v]` holds the ids that are settled when the walk fails there. `fall[v]` is the node for the characters that remain. `StreamTokenizer` uses this method, and it is the same idea as the failure links of Aho and Corasick.

The core of step 1 is short.

```python
tokens = {t: i for t, i in vocab.items() if t != "UNK"}
max_len = max(map(len, tokens), default=0)
start = 0
while start < len(text):
    for end in range(min(len(text), start + max_len), start, -1):
        token_id = tokens.get(text[start:end])
        if token_id is not None:
            ids.append(token_id)
            start = end
            break
    else:
        ids.append(vocab["UNK"])
        start += 1
```

**How the links are built:** Visit the nodes level by level, so each parent is ready before its children.

- If the path to $v$ is a token, that token is the longest match. So `emit[v]` holds its id, and `fall[v]` is the root.
- If $v$ is one character that is not a token, `emit[v]` holds one unknown, and `fall[v]` is the root.
- Otherwise, let $u$ be the parent and $c$ the last character. Start with `emit[u]` and the node `fall[u]`. While that node has no child for $c$ and is not the root, add its `emit` list and fall again. If $c$ now has a child, `fall[v]` is that child. If it has none, add one unknown, and `fall[v]` is the root.

**Trace:** Take the vocabulary `{"ab": 1, "abcde": 2, "cdx": 3}` and the text `abcdx`. The walk reaches the node `abcd` and finds no child for `x`. That node stores `emit = [1]` and `fall = cd`. The walk emits 1, moves to `cd`, and then reads `x` to reach `cdx`. It never reads `c` or `d` again.

**Why it is optimal:** Take the vocabulary `{"a": 1, "UNK": -1}` and a text of $n$ letters `a`. Suppose an algorithm skips one character. Changing that character to `b` changes the correct output, but the algorithm returns the same result. So a correct algorithm must read all $n$ characters in the worst case, which gives a lower bound of $\Omega(n)$. The linked trie meets this bound. Each fall emits at least one id, each id covers at least one character, and so there are at most $n$ falls. The other steps each consume one character.

**Complexity:**

| Method | Preparation | Time for one text | Extra space |
|---|---|---|---|
| Try every end | $O(V)$ | $O(n^2)$ lookups | $O(V)$ |
| Bounded loop | $O(V)$ | $O(nL)$ lookups, $O(nL^2)$ character work | $O(V)$ |
| Trie walk | $O(S)$ | $O(nL)$ | $O(S)$ |
| Linked trie | $O(SL)$ | $O(n)$ | $O(SL)$ |

- These are expected times, because dictionaries use hashing. The output list is not counted as extra space.
- The $O(SL)$ entries for the linked trie are a worst case. One `emit` list can hold as many ids as the node is deep. A single token of many thousand distinct characters would therefore be expensive, but normal vocabularies have short tokens.
- `check_vocab` reads each key and id once. It adds $O(V)$ expected time to each call of `tokenize`. A program that encodes many texts should build one `Tokenizer`.

**Variants:**

1. **Bug hunt, phase 1:** With `{"a": 1, "ab": 2}` and `ab`, the shipped code emits 1 as soon as the key is `a`. The key then restarts and holds only `b`, which is not in the vocabulary. My reconstruction then raises `KeyError` on `vocab["UNK"]`. The source does not show the exact failure. The root cause is that a first hit is the shortest match, so `ab` can never be chosen while `a` is a token.
2. **Two more faults in the same code:** An unknown character is never dropped from the key. So `bappapp` becomes one unknown id, and both `app` tokens are lost. The code also looks up `UNK` like a normal token. I found both faults in my reconstruction, so the real files may differ.
3. **Bug hunt, phase 2:** Replace the growing key with the bounded loop. The result for `ab` is `[2]`.
4. **Bug hunt, phase 3:** Continue with merging and the trie.
5. **`detokenize`:** Invert the dictionary and join the strings. A round trip restores the text only when no unknown id was emitted.
6. **Stream:** Follow-up 2 explains the design.
7. **Many texts:** Follow-up 3 explains the design.

**Merging unknowns:** The separate step keeps an id unless it is unknown and the last kept id is also unknown. The version inside the loop keeps one flag, `in_unknown_run`. A real token clears the flag. Both take linear time. The separate step is easier to test, and the flag avoids a long temporary list when most of the text is unknown.

**Follow-ups:**

1. **Large vocabulary and short text, or small vocabulary and long text:**
   - The trie wins on a large vocabulary with long tokens when it is already built. It stops at the first missing child, while the bounded loop tries up to $L$ slices.
   - Building the trie costs $O(S)$. For one short text and a new vocabulary, that cost is larger than the whole bounded loop. So the trie pays off when many texts share it, or when one text is very long.
   - With a small vocabulary, $L$ is usually small. The bounded loop then does a few fast dictionary lookups per position, so it stays close to the trie.
   - I measured this code on one laptop with Python 3.14, taking the best of three runs on random letters. The numbers are only a rough guide.

   | Case | `tokenize` | `Tokenizer.encode` | Building `Tokenizer` |
   |---|---|---|---|
   | About 100,000 tokens of 3 to 20 letters, 200 characters of text | 16.6 ms | 0.05 ms | 361 ms |
   | At most 50 tokens of 1 to 3 letters, 500,000 characters of text | 174 ms | 103 ms | not measured |

   - Most of the 16.6 ms is spent checking the vocabulary and building the lookup table. With that table ready, a bare version of the loop took 0.19 ms.
   - A middle option keeps the dictionary and tries only the token lengths that exist. It helps when the lengths have large gaps.

2. **Stream of bytes:**
   - First decode the bytes step by step, because a chunk can end inside a UTF-8 character. An incremental decoder holds the unfinished bytes.
   - A match may be emitted only when no longer token is possible. After `app` the stream must wait for the next character or for the end.
   - A simple version keeps the pending characters in a buffer and scans the buffer again after a near miss. The buffer never needs more than $L$ characters.
   - The linked trie avoids that second scan. Its whole matching state is one node. `StreamTokenizer` builds its own tables in each instance, so a server with many streams should build them once and share them. The memory for each extra stream is then constant.
   - When the walk reaches a node with no children, the id is emitted at once. `finish` settles what is left.
   - With merging, one flag must survive between chunks. Otherwise a run that crosses a chunk border gives two unknown ids.
   - A byte-level trie also works. It then needs a rule that one unknown covers a full character.

3. **Many strings in parallel:**
   - The strings do not depend on each other, so each worker can encode its own batch. Results carry their input index, so the order is easy to restore.
   - Equal numbers of strings are not equal work. One very long string can keep a worker busy while the others wait. So I balance by total length. I sort the strings from long to short and give each one to the lightest batch. Graham proved that this method stays within $4/3$ of the best largest load.
   - In standard CPython, threads do not speed up this work, because the global interpreter lock lets one thread run Python code at a time. Use processes, or native code that releases the lock.
   - Ideally, send the vocabulary to each worker once and send strings in batches. `tokenize_many` is simpler than that. With a process pool it sends the vocabulary with every batch, and it builds a new `Tokenizer` for each batch, so keep the batch count small when the vocabulary is large. Many tiny tasks would spend their time on copying data between processes.
   - A pool that hands out many medium batches on demand is another good choice. It also handles workers with different speeds.
   - One huge string is harder, because a cut in the middle can split a token. The left-to-right rule means that a later part depends on where the earlier part ended.

   A process pool plugs in as shown below. I tested `tokenize_many` with the built-in `map` and with a thread pool. I did not run this process version, because the sandbox on my machine blocked process pools.

   ```python
   from concurrent.futures import ProcessPoolExecutor

   if __name__ == "__main__":
       with ProcessPoolExecutor(max_workers=8) as pool:
           ids = tokenize_many(texts, vocab, batch_count=32, run_map=pool.map)
   ```

**Preparation from the source:** Write the bounded version from memory in under 10 minutes, and keep a short trie version of about 30 lines ready. Practice both ways to merge unknown ids. Several candidates passed without writing a trie, but they named it as the faster method. Correct matching and merging count most, and the interviewer also watches how you write tests, run them and improve the code.

**Pitfalls:**

- Including `UNK` in the lookup makes the text `UNK` match as a token. It can also raise the length bound.
- Writing `if token_id:` treats an id of 0 as a miss. Compare with `None`.
- Calling `max` on an empty list fails when the vocabulary holds only `UNK`. Use `default=0`.
- An off-by-one error in the end of the range skips the longest token or the last character.
- Comparing with a fixed `-1` breaks when the unknown id has another value.
- Merging every repeated id is wrong. `appapp` must stay `[1, 1]`.
- Longest match is a local rule. It may give more tokens or more unknowns than another split, and it is not the merge order of byte pair encoding.
- Tokenizing each chunk of a stream on its own splits tokens at the chunk borders.

**How to say it in the interview:**

1. "I take the longest token that fits at each position. If nothing fits, I emit the unknown id and move one character. The `UNK` key itself never matches."
2. "I start with two loops. The inner loop goes from the longest possible end to the shortest, so the first hit is correct. I bound it by the longest token, without `UNK`."
3. "I run tests now: `apple`, `bbb`, `appbbbapp`, an empty text, a vocabulary with only `UNK`, and `appl`, which must fall back to `app`."
4. "To merge unknowns, I keep one flag inside the loop. I can also do it as a separate pass, which is easier to test."
5. "If many texts share the vocabulary, I build a trie. The walk stops when no longer token is possible. The bounded loop is still fine for short tokens."
6. "For a stream, I emit a token only when nothing longer can match. Stored fallback links let me continue after a near miss without reading old text again."
