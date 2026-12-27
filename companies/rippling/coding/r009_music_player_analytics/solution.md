# r009: Music player analytics with unique listeners, solution

The source gives only a two-line summary. The method names, the tie rule and the print format come from the Assumptions in `question.md`. The source tags the question with object-oriented design, hash map, set and heap, and it hides four more tags.

**Clarifying questions:**

- Does `add_song` create the id, or does the caller pass one? I let the class create ids from 1.
- Can two songs share a title? I assume that they can, so the id identifies a song.
- What happens for an unknown song id? I raise `ValueError` and change nothing.
- Who wins a tie in the top K? I choose the smaller id, which is the song added first.
- Do songs with no listeners appear in the ranking? I include them with a count of 0.
- How often is the ranking requested compared with plays? This decides between the base design and Variant 2.
- Is the number 3 in Part 2 fixed? The base design uses the fact that it is small, and Variant 1 removes that limit.

**Brute force:** Append every play to one list. Each query then reads the whole list. With $P$ plays, `unique_listeners` and `last_three_songs` cost $O(P)$. A ranking builds one set of users per song and sorts $S$ songs, which costs $O(P + S \log S)$. A play costs $O(1)$. The memory is $O(P)$ and grows with every replay. The randomized tests use a version of this as the reference.

**Optimal approach:** Do a little work on each play, so that each question already has its answer stored.

The key insight is that a play changes only two small facts. The user may join the listener set of one song, and one song moves to the front of one user's recent list.

1. A map goes from song id to a set of user ids. The size of the set is the unique listener count, and adding a user twice has no effect.
2. A map goes from user id to a list of at most 3 song ids, newest first. A play removes the song from the list if it is there, inserts it at the front, and cuts the list to 3 entries.
3. `top_songs` keeps the best $k$ songs with a heap of size $k$. The key is `(-count, song_id)`, so one comparison handles both the count and the tie rule.
4. `print_top_songs` only formats the result of `top_songs`. This keeps the ranking logic easy to test.

Dropping the fourth song is safe in the base problem. A dropped song can return only through a new play, and that play puts it at the front. Nothing else brings back an old song, because the base problem has no removal.

**Why it is optimal:**

- **Play and simple queries:** They take $O(1)$ time on average, and no method can beat constant time by more than a constant factor.
- **Listener memory:** Exact counts need the listener set. Suppose two different sets of users could leave a song in the same stored state. Some user is in one set and not in the other. If that user plays the song next, the count must rise in one case and stay the same in the other. The same state cannot do both. With $U$ possible users there are $2^U$ sets, so one song can need $U$ bits.
- **Ranking:** When counts are not kept in any order, a ranking with $1 \le k < S$ must look at all $S$ counts, because an unread count could be the largest. That gives $\Omega(S)$. The heap takes $O(S \log k)$, which is close to this bound but does not meet it for every $k$. Quickselect followed by a sort of the $k$ winners takes $O(S + k \log k)$ on average. I choose the heap because it is short and $\log k$ is small. Variant 2 avoids the full read by doing more work on each play.

**Complexity:** Let $S$ be the number of songs, $U$ the number of users with a play, and $D$ the number of different (song, user) pairs. Times assume constant-time hashing on average.

| Operation | Time |
|---|---|
| `add_song`, `play_song`, `unique_listeners`, `last_three_songs` | $O(1)$ |
| `top_songs(k)` | $O(S \log k)$, plus $O(S)$ extra memory for the counts |
| Stored state | $O(S + U + D)$ |

**Variants:**

1. **Any number of recent songs, and removal:** `HistoryMusicAnalytics` keeps an `OrderedDict` of all different songs for each user. A replay moves the key to the end in $O(1)$. A query reads $n$ keys from the end, so it costs $O(\min(n, h))$ for a user with $h$ different songs. The 3-entry list fails here, because after a removal it no longer knows the fourth song. `remove_song` visits only the listeners of that song, so it costs $O(\text{listeners})$. The memory stays $O(S + U + D)$.
2. **Constant ranking requests:** `LiveTopAnalytics` keeps a sorted list of `(-count, song_id)`. `top_songs(k)` is a slice and costs $O(k)$. A play by a new listener finds the old and new positions by binary search in $O(\log S)$ comparisons. Moving the entry shifts up to $O(S)$ list slots in the worst case, though this is a fast memory move. A replay by an old listener changes nothing in the ranking. A balanced tree or a skip list lowers the update to $O(\log S)$, but Python's standard library has neither.
3. **Trending songs:** `TrendingAnalytics` stores the latest play time of each (song, user) pair in an `OrderedDict`, with the oldest time first. A replay moves the pair to the end, which is the replay rule of Part 2 applied to the whole service. Every call first removes pairs from the front that are too old and lowers their song counts. Each play adds at most one pair, and each pair is removed at most once per addition. The cleanup therefore costs $O(1)$ amortized per play. A ranking still costs $O(S \log k)$ after the cleanup.

**Follow-ups:**

1. **A song with 100 million listeners:** I would first ask whether an estimate is acceptable. If it is, a HyperLogLog sketch per song replaces the set. With $2^{14}$ registers of 6 bits it uses about 12 KB, and its standard error is about $1.04 / \sqrt{2^{14}} \approx 0.8\%$. Small songs can keep an exact set and switch to a sketch at a threshold. Songs with close counts may then swap places in the ranking. If the count must be exact, map users to integers and use a compressed bitmap, which still needs memory that grows with the audience.
2. **Several threads:** `play_song` changes the listener set and the recent list, and both changes must appear together. One lock around each public method is correct and is my first version. Under load, I would use one lock per group of songs and one per group of users, and I would take them in a fixed order to avoid deadlock. The ranking can then read a snapshot that a background task refreshes every few seconds.
3. **Surviving a restart:** I would use a `songs` table and a `song_listeners` table with primary key `(song_id, user_id)` and a `last_played_at` column. A play is an insert that updates `last_played_at` when the row exists. An index on `(user_id, last_played_at DESC)` answers the last 3 songs. A `listener_count` column on `songs` goes up only when a new row was inserted, in the same transaction. An index on `(listener_count DESC, song_id)` answers the top K. A very popular song makes that counter a hot row, so I would then batch the updates.
4. **More than one machine:** Split the listener data by song id, so one machine owns the full listener set of each song. Each machine returns its own top $k$, and a coordinator merges the lists. This is exact. Any song in the global top $k$ has fewer than $k$ songs above it, so it is also in the top $k$ of its own machine. If plays are split by user id instead, the per-machine counts of one song can be added, because no user is on two machines. The local top $k$ lists are then not enough, because a song can be just below the cut on every machine and still win in total. The recent lists need a split by user id, so I would send each play event to both stores.
5. **Retried events:** The unique listener count stays correct, because adding the same user again has no effect. The recent list can become wrong when the retry arrives after a newer play, since it would move an old song to the front. I would store the event time from the client with each entry, keep the latest time per song, and sort the 3 entries by that time. A total play counter would also be wrong, so it would need a unique event id.
6. **A 30-second rule:** I would separate a play that has started from a play that counts. The player sends a second event after 30 seconds, and only that event calls the listener update. I would ask whether the recent list should still react to the first event, because users expect to see what they just opened. The rule belongs in one place in front of `play_song`, so the analytics class does not change.

**Pitfalls:**

- A plain play counter answers a different question. Two plays by one user must count once.
- Appending to the recent list without removing the old entry makes a song appear twice.
- Checking the length before removing the replayed song can drop a song that should stay.
- A list indexed by `song_id - 1` accepts id 0 without an error, because index -1 is the last element. The map lookup rejects it.
- Sorting pairs with `reverse=True` also reverses the tie rule. Negating only the count avoids this.
- Validate the song id before touching any state, or a rejected play leaves a user with an empty record.
- Returning the internal list lets a caller change it by accident, so return a copy.
- In Variant 3, a replay must refresh the time of the pair. If it does not, the user leaves the count too early.

**How to say it in the interview:**

1. "I will confirm the id scheme, the tie rule and the error behavior first, because Part 3 depends on them."
2. "Each song needs the set of its listeners, since a repeat play must not raise the count. I will write Part 1 and run a small test."
3. "Each user needs only 3 song ids. A replay removes the song and inserts it at the front, so the work per play is constant."
4. "For the top K, I read all counts and keep the best k, with the smaller id winning a tie. That is $O(S \log k)$ per request."
5. "I return the ranking from one method and print it from another, so I can test the ranking directly."
6. "If rankings are requested after every play, I would keep the songs ordered as counts change. I can also show a time window or a removal, and each one changes what we must store."
