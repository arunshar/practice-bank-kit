# r009: Music player analytics with unique listeners

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not shown | **Round:** not shown | **Reported:** month not shown, with no report from May to October 2026 | **Mentions:** 2 | **Difficulty:** not tagged

**Source:** reported Rippling interviews (month not shown). Only a two-line summary was available, and it is cut off in Part 3. The summary gives the three parts, the replay rule and the ranking by unique listeners. The method names, examples, limits, print format, tie rule, variants and follow-ups are mine.

## Problem

You are building the analytics side of a music streaming service. The question arrives in three parts, and each part extends the same class. Write a class `MusicAnalytics`.

**Part 1: songs and plays:**

- `add_song(title)` registers a song and returns its id. The first song gets id 1, the next one gets id 2, and so on.
- `play_song(song_id, user_id)` records that a user played a song.
- `unique_listeners(song_id)` returns how many different users have played the song. Ten plays by one user count as one listener.

**Part 2: recent songs of one user:**

- `last_three_songs(user_id)` returns the ids of the last 3 different songs that the user played, with the most recent song first. When a user replays a song, that song moves to the front and does not appear twice.

**Part 3: the most popular songs:**

- `top_songs(k)` returns the `k` songs with the most unique listeners as `(song_id, listener_count)` pairs, with the best song first. A tie goes to the smaller song id.
- `print_top_songs(k)` prints the same ranking, one line per song, in the form `rank. title: count`.

## Examples

The source shows no examples, so all of these are mine.

**Example 1:** The calls run in this order on one object.

| Call | Returns | Reason |
|---|---|---|
| `add_song("Aurora")` | `1` | This is the first song. |
| `add_song("Breeze")` | `2` | |
| `add_song("Cobalt")` | `3` | |
| `add_song("Dune")` | `4` | |
| `play_song(1, "u1")` twice | nothing | |
| `play_song(1, "u2")` | nothing | |
| `unique_listeners(1)` | `2` | The second play by `u1` adds no listener. |
| `play_song(2, "u1")`, then `play_song(3, "u1")` | nothing | |
| `last_three_songs("u1")` | `[3, 2, 1]` | |
| `play_song(1, "u1")` | nothing | |
| `last_three_songs("u1")` | `[1, 3, 2]` | The replay moves song 1 to the front. |
| `unique_listeners(1)` | `2` | The replay adds no listener. |
| `play_song(4, "u2")`, then `play_song(4, "u1")` | nothing | |
| `last_three_songs("u1")` | `[4, 1, 3]` | Song 2 is now the fourth most recent song. |
| `top_songs(3)` | `[(1, 2), (4, 2), (2, 1)]` | Songs 1 and 4 tie, and so do songs 2 and 3. |

After these calls, `print_top_songs(3)` prints these three lines.

```text
1. Aurora: 2
2. Dune: 2
3. Breeze: 1
```

**Example 2:** Two songs exist, and nobody has played anything.

| Call | Returns |
|---|---|
| `last_three_songs("nobody")` | `[]` |
| `top_songs(5)` | `[(1, 0), (2, 0)]` |
| `top_songs(0)` | `[]` |
| `play_song(3, "u1")` | raises `ValueError`, because song 3 does not exist |

## Constraints

The source shows no limits. I use these.

- There are up to $10^5$ songs, $10^5$ users and $10^6$ plays.
- Song ids are integers, and user ids are strings.
- Plays are far more common than `top_songs` calls.
- Everything runs in memory on one thread.

## Variants

The source shows no variants, so all of these are mine.

1. **Any number of recent songs, and removal:** Write `HistoryMusicAnalytics`. It adds `recent_songs(user_id, n)`, which returns the last `n` different songs for an `n` chosen at query time. It also adds `remove_song(song_id)`, which deletes a song everywhere. After a removal, `last_three_songs` must still return 3 songs when the user has played at least 3 other songs that exist.
2. **Constant ranking requests:** Write `LiveTopAnalytics` with the same methods and the same answers as `MusicAnalytics`. Here a dashboard calls `top_songs` after almost every play, with a small `k` and many songs.
3. **Trending songs:** Write `TrendingAnalytics(window)`. `play_song(song_id, user_id, timestamp)` now has an integer time. `unique_listeners(song_id, now)` and `top_songs(k, now)` count only users who played the song in the last `window` time units.

## Follow-ups

The source shows no follow-ups. These are the ones I would expect.

1. One song has 100 million listeners. How do you keep the count without storing every user id?
2. Several threads call `play_song` and `top_songs` together. What do you protect?
3. The data must survive a restart. What tables and indexes would you use?
4. The plays no longer fit on one machine. How do you split them and still return a correct top K?
5. The client retries a play event after a timeout. Which answers can become wrong?
6. The product team wants a play to count only after 30 seconds of listening. What changes?

## Assumptions

- **Song ids:** The class assigns them from 1 upward and never reuses one, even after a removal.
- **Equal titles:** Two songs may share a title, so each `add_song` call creates a new song.
- **Bad input:** An empty title, an unknown song id (including 0 and negative ids), a negative `k` or `n`, and a `window` below 1 all raise `ValueError`. A rejected call changes nothing.
- **Unknown user:** A user with no plays gets an empty list, because the class has no user registration.
- **Fewer than 3 songs:** `last_three_songs` returns as many songs as the user has played.
- **Songs with no listeners:** They count as songs with 0 listeners and can appear at the end of the ranking.
- **Large `k`:** When `k` is larger than the number of songs, `top_songs` returns every song.
- **Tie rule:** The smaller song id comes first. Tied songs still get different rank numbers when printed.
- **Print format:** The form is `rank. title: count`, and ranks start at 1. Nothing is printed when the ranking is empty.
- **Cut-off text:** The visible summary of Part 3 stops after the word "unique". I read it as unique listeners, to match Part 1.
- **Variant 1, removal:** The song disappears from the ranking and from every user's history. Later calls that use its id raise `ValueError`.
- **Variant 3, edges of the window:** A play at time $t$ counts at time `now` when `now - window < t <= now`. A play that is exactly `window` old no longer counts.
- **Variant 3, clock:** Times never go backward across plays and queries together. An earlier time raises `ValueError`, and equal times are allowed.
