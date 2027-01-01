# g057 solution: Next-word predictor with O(1) prediction

**Clarifying questions:**

1. Are words already tokenized, and is matching case-sensitive? I assume yes to both.
2. Do separate `process` calls create a pair across their boundary? I assume they do not.
3. How should ties break? The practice version picks the lexicographically smallest follower, and another convention keeps the current leader.
4. What does `predict` return for a word never seen as a predecessor? I return the empty string.
5. Can counts ever go down, for example by deleting training data? I assume they cannot in the base problem.
6. Should the leader update happen during `process` or during `predict`? The interviewer wanted it during `process`, so say this out loud early.

**Brute force:** Store `counts[word][follower]` and scan all followers of `word` inside `predict`. Processing costs $O(n)$ for $n$ words. Each prediction costs $O(d)$, where $d$ is the number of distinct followers of that word, and $d$ can grow to the vocabulary size $V$.

**Optimal approach:** Keep two hash maps. The map `counts[word][follower]` holds pair counts, and the map `best[word] = (follower, count)` holds the current leader. For each adjacent pair in a sequence, add one to its count and then compare only that pair with the stored leader. Replace the leader when the new count is larger, or when it ties and the follower is lexicographically smaller. `predict` then reads `best[word]` in one lookup.

The key insight is that counts only increase. One `process` step changes exactly one count, so every other follower keeps the count it had when the leader was last confirmed. Only the follower that just changed can overtake the leader, so one comparison per pair keeps `best` correct.

**Why it is optimal:** Every training word must be read at least once, so processing needs $\Omega(n)$ time, and this solution uses $O(n)$ expected time. Prediction needs at least one lookup, so $O(1)$ expected time is the best possible. Space must hold every distinct pair to stay correct under future updates, because any pair with a lower count today can become the leader later. That gives a lower bound of $\Omega(P)$, and this solution uses $O(P + V)$.

**Complexity:** `process` runs in $O(k)$ expected time for a sequence of $k$ words, which is $O(1)$ per pair. `predict` runs in $O(1)$ expected time. Space is $O(P + V)$ for $P$ distinct pairs and $V$ distinct predecessor words. Hashing a word of length $L$ costs $O(L)$, which we treat as a constant.

**Variants:**

- **Tie rule "keep the leader":** Replace the leader only when the new count is strictly larger. The answer is then the follower that first reached the top count. The code exposes this as `WordPredictor(tie_rule="keep_leader")`. On the reference example this rule returns coding for love only because coding appeared before music, so the two rules happen to agree there. They differ when the later follower is lexicographically smaller.
- **Cross-boundary pairs:** Remember the last word of the previous call and pair it with the first word of the next call. The code exposes this as `WordPredictor(join_sequences=True)`. Complexity does not change.
- **Raw text input:** Lowercase the text, split sentences on `.`, `!` and `?`, and pull word tokens with a regular expression. Each sentence becomes one `process` call, so no pair spans a sentence break. The code provides `tokenize(text)`. Tokenization costs $O(\text{characters})$, and it is outside the $O(1)$ claim.

**Follow-ups:**

1. **Why one comparison suffices:** A step changes one count by plus one. Before the step, the leader had a count at least as large as every other follower. After the step, every follower except the changed one keeps its old count, so the only possible new leader is the changed follower. One comparison against the stored leader settles it.
2. **Top `k` followers:** The simplest correct answer scans the follower map with a heap in $O(d \log k)$, which `top_k` implements. To answer in $O(k)$, keep a sorted list of the top `k` followers for each word and update it on every increment. Counts only rise, so the follower that just changed is the only one that can enter the list or move inside it. If it is already in the list, move it up past neighbors that now rank below it. If it is not, and the list holds fewer than `k` entries, append it. If the list is full, compare it with the last entry and put it in that slot when it now ranks higher. After either insertion, move it up past neighbors that rank below it. Each update costs $O(k)$, and the list stays exact without tracking followers below the cut. With decrements this breaks, because a follower can fall out and the next one below the cut is unknown, so use the count buckets from follow-up 3.
3. **Removing training data:** With decrements, the leader can lose its lead, so one comparison no longer works. Use count buckets for each predecessor word. `buckets[c]` holds the followers with count exactly `c`, and `max_count` points at the top bucket. Counts move by one, so an emptied top bucket moves the maximum down by exactly one. Updates are $O(1)$ expected. The lexicographic tie needs the smallest word in the top bucket, which costs $O(\log d)$ with a sorted set. `RemovableWordPredictor` implements this with a plain set and `min`.
4. **Corpus too large for one machine:** Shard by predecessor word, so all pairs for a word land on the same shard. A MapReduce job counts pairs, then a reduce step per predecessor emits its best follower. Serve `best` from a key-value store keyed by word. For streams, approximate counts with a Count-Min Sketch plus a heavy-hitters list per word, and prune rare pairs to save memory.
5. **Unseen words in a product:** Return the globally most common word, or back off to a unigram model. A real system would smooth counts (for example Kneser-Ney) and use longer context. That moves toward n-gram and neural language models.
6. **Explaining the design:** Avoid the word "cache", because it suggests lazy computation at read time. Say "I maintain the argmax eagerly during `process`, so `predict` is a read of a precomputed field." Draw the two maps and walk one update.

**Pitfalls:**

- A word that appears only at the end of sequences has no followers, so `predict` must return the empty string and must not crash.
- A sequence of length 1 adds no pairs. An empty sequence must not fail either.
- A self pair such as `ha ha` is valid, and `ha` can predict itself.
- A tie must compare the follower string only when the counts are equal. Comparing strings first gives wrong answers.
- Pairs must not cross `process` calls unless the interviewer asks for it.
- Updating the leader inside `predict` breaks the $O(1)$ requirement, and it was the specific misunderstanding in the reported round.
- In the input format, a `predict` with no answer must still print an empty line, or the output lines shift.

The reference example is consistent with the code. The pair i to love occurs twice, love has two followers with one count each, and coding wins the tie.

**How to say it in the interview:**

1. Restate the two operations, then confirm tokenization, sequence boundaries, the tie rule and the unseen-word answer before coding.
2. Give the brute force: store pair counts and scan followers at query time, which costs $O(d)$ per prediction.
3. State the insight: counts only go up, so after each increment only the changed follower can become the new leader.
4. Describe the two maps, `counts` and `best`, and stress that `best` is updated eagerly inside `process`.
5. Code it, then trace the example: i to love twice, the tie between coding and music, and the unseen word.
6. Give the complexity, then offer the follow-ups: decrements with count buckets, top `k`, and sharding by predecessor word.
