# a117: Streaming music player that favors frequent songs, solution

The source gives the methods `ingest` and `next`, the reset rule and one example. The tie rule and the exact reset time come from the Assumptions in `question.md`. The source compares the task to LeetCode 347 (top K frequent elements) joined with a play history, and it suggests LeetCode 295 as a second warm-up. It also says that the class design counts as much as the algorithm, so sketch the two methods and the state before you write code.

**Two slips in the source:**

- A comment inside its example gives song `a` a count of 2. The two batches hold `a` three times, and the source's own count line says 3. The expected outputs are correct, so the code follows the count of 3.
- It contrasts $O(\log n)$ per operation for a heap with $O(n)$ per call for buckets, but it also calls buckets $O(1)$ per operation. Both figures can be right for different designs. Rebuilding buckets from all counts on every call costs $O(n)$. Buckets that are updated on each listen can reach $O(1)$, as in variant 2.

**Clarifying questions:**

- Does a song listed twice in one batch count twice? I assume that it does.
- Do all users share one ranking, or does each user get a separate player? I assume one shared ranking.
- Which song plays when frequencies are tied? I use the song that appeared first in the stream. Lexicographic order is the other common choice.
- Can batches arrive concurrently, and can the caller change the played history? I assume neither in the base problem.
- Does the round reset right after its last song, or at the next call? I reset right away. The choice matters only when a batch arrives between those two moments, as in Example 4.
- Does a new song join the current round? I assume that it does.
- Do plays by this player count as listens? I assume that they do not.

**Brute force:** Keep a count for each song and a set of played songs. Each `next` call scans all $n$ known songs for the best unplayed one. A batch of $k$ entries costs $O(k)$ and a play costs $O(n)$. One full round costs $O(n^2)$, which is about $10^{10}$ steps for $10^5$ songs.

**Optimal approach:** Use a max-heap of unplayed songs with lazy updates. Python has a min-heap, so each entry is `(-count, first_seen, song)`.

The key insight is that we do not need to find and fix an old heap entry when a count rises. We push a new entry with the new count and leave the old one in place. Counts only grow, so an entry is current exactly when its count equals the count in the map. `play_next` pops entries and skips the outdated ones.

1. `ingest` updates the counts. It then pushes one entry for each changed song that is still unplayed.
2. `play_next` pops until it finds a current entry, then marks that song as played.
3. When the played set covers every known song, the player clears the set and builds a new heap from all the counts.
4. If outdated entries make the heap larger than twice the number of unplayed songs plus a small constant, `ingest` rebuilds it. This keeps memory at $O(n)$ on an endless stream.

**Why it is optimal:** Reading a batch needs $\Omega(k)$ time, because an entry that is never read could be the one that changes the next song. A play needs at least constant time. The heap is therefore within a $\log n$ factor of these simple bounds.

The $\log n$ factor is not a proven limit. Counts rise by one at a time, so the usual sorting lower bound does not apply. Variant 2 removes the factor when any tied song is allowed. I have not proved whether the factor is needed for the first-appearance tie rule. The heap is still my first choice in the interview, because it is short and supports any fixed order among tied songs.

**Complexity:** Let $n$ be the number of distinct songs, $k$ the batch size and $d \le k$ the number of distinct songs in the batch. Times assume constant-time hashing on average.

| Operation | Time | Reason |
|---|---|---|
| `ingest` | $O(k + d \log n)$ amortized | There is one push per changed song. |
| `next` | $O(\log n)$ amortized | Each pushed entry is popped at most once. |
| Round reset | $O(n)$, or $O(1)$ amortized per play | At least $n$ plays come before it. |
| Memory | $O(n)$ | The cleanup rule limits the heap. |

The cleanup is also cheap on average. Suppose a rebuild leaves $u$ entries, followed by $p$ pushes and $q$ plays. The heap then has at most $u + p - q$ entries, and at least $u - q$ songs are unplayed. Another cleanup needs $u + p - q > 2(u - q)$, so $p + q > u$. Those operations pay for the rebuild.

Rebuilding the heap after every batch is also correct and is shorter to write. It costs $O(n)$ for each `ingest`, so it fits only when batches are rare.

A single call can still be slow. The play that ends a round costs $O(n)$, and one play can skip many outdated entries.

**Variants:**

1. **Distinct listeners:** Store each `(user, song)` pair in a set and count only new pairs. The rest is unchanged. The extra memory is $O(P)$ for $P$ distinct pairs. A HyperLogLog sketch for each song would save memory, but the counts would be estimates.
2. **Any tied song is fine:** `AnyTieMusicPlayer` runs in $O(k)$ for a batch and $O(1)$ amortized for a play, on average over hashing.
   - Songs with the same count share one level, and the levels form a doubly linked list in count order. One more listen moves a song to the next level, which is created when it is missing.
   - A cursor marks the highest level that may hold an unplayed song. A play walks down from the cursor. One listen raises the cursor position by at most a constant number of levels. A reset raises it by at most $n$ levels, and the $n$ plays of the round pay for that. The total walk down cannot exceed the total rise.
   - Each level holds a played group and an unplayed group. A reset swaps the meaning of the two groups, so no song moves.
3. **One player per user:** Keep a map from user to `MusicPlayer`. The cost of each call uses the number of songs of that user. A song that is popular with others has no effect here.
4. **Ties by name:** The heap entry becomes `(-count, 0, song)`, so the name decides among equal counts. The costs do not change, apart from the time to compare long names.

The count levels of variant 2 are the bucket design that the source mentions, in the style of an LFU (least frequently used) cache. The source advises describing it aloud and not coding it in a 45-minute round. A fixed tie order inside a level needs an ordered structure in each level, and then the plain heap is simpler.

**Follow-ups:**

1. **No repeat across the boundary:** Remember the last song played. If the first current entry of the new round is that song and another song exists, pop the second entry, play it, and push the first one back. This adds one pop and one push. It also breaks the strict frequency rule for one play, so I would confirm the product wants it.
2. **Recent listens matter more:** I would use exponential decay. A listen at time $t$ adds $2^{t/h}$ for a half-life $h$. Scores only grow, and all songs share the same decay factor, so the order is correct and the lazy heap still works. I would store the logarithm of the score to avoid overflow. A strict sliding window is harder, because counts can fall. It needs a queue of old listens and a new heap entry on every decrease. The validity test then needs a version number for each song, since a count can return to an older value.
3. **Song removal:** Delete the song from the counts, the first-appearance map and the played set, and leave its heap entries behind. The validity test must then use `counts.get(song)`, because the song may be missing. If the song can return, a version number stops an old entry from matching. The removal can also complete the round, so I check the reset condition again. The code numbers a new song with `len(self._first_seen)`, which can repeat a number after a deletion. I would replace it with a counter that only goes up, so the tie rule still holds.
4. **Several threads:** One lock around each method is correct and simple. The count update, the push and the played set must change together. If ingestion is heavy, writers can add to separate count buffers, and one owner thread merges them every few hundred milliseconds. Plays then use slightly old counts.
5. **More than one machine:** Partition the stream by song, so one worker owns the full count of each song. Each worker keeps its own heap of unplayed songs. A coordinator holds the best candidate from each worker and pops the largest. The coordinator tells every worker when a round ends. A new song that arrives at that moment needs a clear rule, so I would give each round a number. If a slightly old ranking is acceptable, a stream job can publish a ranked list on a schedule, and the player only tracks what was played.
6. **Retried batches:** Give each batch an identifier that the client reuses on a retry. Store recent identifiers with an expiry time and drop repeats. The identifier and the count update must be saved together, or a crash between them loses or repeats a batch. The distinct-listener variant already ignores repeats.
7. **Changing the played history:** `EditableMusicPlayer` handles both directions. Marking a song as played adds it to the played set and leaves its heap entry behind. `next` therefore skips an entry whose song is in the played set. Marking a song as unplayed removes it from the set and pushes a new entry. A song can then have two entries with the same count, and the played-set test stops the second one from playing it again. The same cleanup rule bounds memory. Each change costs $O(\log n)$ amortized.
8. **Reset meaning and cost:** A reset clears only the played set and keeps every count. It happens inside the call that plays or marks the last unplayed song. The rebuild costs $O(n)$. In the base problem a round with $n$ songs needs at least $n$ plays, so the cost is $O(1)$ amortized per play. The source suggests saying that the reset cost can dominate a tight loop of `next` calls. That is true of the slowest single call, but not of the average. With `set_played`, the marks of a round pay for the rebuild in the same way.

**Pitfalls:**

- Sorting the songs once per round is wrong, because batches can change the order in the middle of a round.
- A heap entry must not be edited in place. The heap order would break without any error.
- A listen for a played song must not make that song available again before the reset.
- With an editable history, a count check alone can play a song twice. The pop loop must also check the played set.
- Clearing the played set without refilling the heap leaves the player silent after the first round.
- Pushing without a cleanup rule makes memory grow with the number of batches.
- Passing `"abc"` as the songs would add three one-letter songs, so the code rejects a bare string.
- In variant 2, taking the first key of a Python dict after many deletions scans the deleted slots. The code uses `popitem`, which takes from the end.

**How to say it in the interview:**

1. "I will sketch `ingest`, `next` and the state they share. I will confirm the counting rule, the tie rule and exactly when a round resets, because the statement leaves them open."
2. "The simple version scans all counts on every play. That costs $O(n)$ per play and $O(n^2)$ per round."
3. "I only need the maximum, so I keep unplayed songs in a max-heap. When a count rises, I push a new entry and ignore the old one when it comes out."
4. "When every song has been played, I clear the played set and rebuild the heap. The $n$ plays of that round pay for the rebuild."
5. "Let me trace a batch that arrives in the middle of a round, and then the call that ends the round."
6. "A play costs $O(\log n)$ amortized. If any tied song is acceptable, linked count levels bring that down to $O(1)$ amortized, and I can sketch that next."
