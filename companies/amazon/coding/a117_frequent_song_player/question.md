# a117: Streaming music player that favors frequent songs

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported month:** Feb 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Feb 2026). It is a single report. The source gives the two methods, the reset rule and one example. It leaves the tie rule to be confirmed. The limits, the other examples and most variant details are mine.

## Problem

You are building the "play next" feature of a music service. Listening data arrives as a stream of batches. Each batch names one user and lists the songs that user listened to.

Write a class `MusicPlayer` with two methods.

- `ingest(user, songs)` adds one batch to the listening data. Every entry in `songs` raises the frequency of that song by one, whichever user it came from.
- `next()` picks the most frequent song that has not been played yet in the current round, marks it as played and returns it. It returns `None` when no song has ever arrived. The code also accepts the name `play_next()`, and Examples 2 to 4 use it.

When every known song has been played, the player forgets which songs were played and a new round starts. The frequencies stay as they are. Batches can arrive between any two plays.

When two songs have the same frequency, play the one that first appeared in the stream.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine.

**Example 1 (source):** Play counts add up across two batches.

| Call | Returns |
|---|---|
| `ingest("u1", ["a", "b", "a"])` | nothing |
| `ingest("u2", ["a", "c"])` | nothing, and the counts are now a=3, b=1, c=1 |
| `next()` | `"a"` |
| `next()` | `"b"` |
| `next()` | `"c"` (this play completes the round) |
| `next()` | `"a"` |

**Example 2:** A batch arrives in the middle of a round.

| Call | Returns | Frequencies after the call | Played in this round |
|---|---|---|---|
| `ingest("u1", ["A", "B", "A"])` | nothing | A=2, B=1 | none |
| `ingest("u2", ["B", "C", "B"])` | nothing | A=2, B=3, C=1 | none |
| `play_next()` | `"B"` | unchanged | B |
| `play_next()` | `"A"` | unchanged | B, A |
| `ingest("u3", ["C", "C", "C"])` | nothing | A=2, B=3, C=4 | B, A |
| `play_next()` | `"C"` | unchanged | none, because the round is complete |
| `play_next()` | `"C"` | unchanged | C |
| `play_next()` | `"B"` | unchanged | C, B |

**Example 3:** Songs are tied, and a played song gains more listens.

| Call | Returns |
|---|---|
| `ingest("u1", ["p", "q"])` | nothing |
| `play_next()` | `"p"` (the tie goes to the song that appeared first) |
| `ingest("u1", ["p", "p"])` | nothing |
| `play_next()` | `"q"` (`p` was already played in this round) |
| `play_next()` | `"p"` |

**Example 4:** A new song arrives just after a round ends.

| Call | Returns |
|---|---|
| `ingest("u1", ["p", "p", "q"])` | nothing |
| `play_next()` | `"p"` |
| `play_next()` | `"q"` (this play completes the round) |
| `ingest("u2", ["r"])` | nothing |
| `play_next()` | `"p"` (a new round has already started) |

## Constraints

The source gives no limits. I use these.

- Up to $10^5$ distinct songs and $10^6$ song entries can arrive in total.
- The stream may run for a long time, so memory should depend on the number of distinct songs and not on the number of batches.
- Users and songs are non-empty strings.
- Calls arrive one at a time from a single thread.

## Variants

The source says to confirm the tie rule and names lexicographic order and insertion order. Variant 4 comes from that note. Variants 1 to 3 are mine.

1. **Distinct listeners:** The frequency of a song is the number of different users who listened to it. Repeats by the same user add nothing. The code form is `MusicPlayer(distinct_users=True)`.
2. **Any tied song is fine:** The caller does not care which of the tied songs plays. Write `AnyTieMusicPlayer` with the same methods, and make them as fast as you can.
3. **One player per user:** Each user has separate frequencies and separate rounds. Write `PerUserMusicPlayer` with `ingest(user, songs)` and `play_next(user)`.
4. **Ties by name:** Among tied songs, the smallest name in Python string order plays first. The code form is `MusicPlayer(tie_by_name=True)`.

## Follow-ups

The source names three topics to raise: batches that arrive concurrently, whether the played history can change, and what a reset means. Follow-ups 4, 7 and 8 cover them. The others are mine.

1. The same song can play twice in a row across a round boundary, as in Example 2. How would you prevent that?
2. Recent listens should matter more than old ones. How does the design change?
3. A song is taken down from the catalog. How do you remove it?
4. Several threads ingest and play at the same time. What do you protect?
5. The stream no longer fits on one machine. How do you scale it?
6. A client retries a batch after a timeout. How do you avoid counting it twice?
7. The caller may change the played history, for example after a listener picks a song by hand or asks to hear one again. Write `EditableMusicPlayer`, a `MusicPlayer` with one more method, `set_played(song, played)`.
8. What exactly does a reset clear, when does it happen, and what does it cost?

## Assumptions

1. **Frequency:** It is the total number of entries over all users and batches. A song listed twice in one batch counts twice.
2. **Playing:** A play by this player does not change any frequency.
3. **Tie rule:** The song that first appeared in the stream wins (insertion order). Position inside a batch decides between songs from the same batch. Variant 4 uses lexicographic order.
4. **Reset time:** The round resets inside the `next` call that plays the last unplayed song. A song that arrives later joins the new round with every other song.
5. **New song in the middle of a round:** It is unplayed, so it can play in the current round and the round now needs it to finish.
6. **More listens for a played song:** The frequency rises, but the song stays played until the round resets.
7. **Repeat at the boundary:** The last song of one round may also be the first song of the next one. With a single known song, that song plays every time.
8. **Empty cases:** A batch with no songs changes nothing. `next` returns `None` before the first song arrives, and for a user with no songs in variant 3.
9. **Bad input:** A user or song that is not a non-empty string raises `ValueError`. A plain string passed as the whole `songs` argument also raises `ValueError`. A rejected batch changes nothing.
10. **Song names:** Names are compared exactly, so `"a"` and `"A"` are different songs.
11. **Changing the history:** `set_played` takes a known song and `True` or `False`. Marking the last unplayed song starts a new round at once, so every song is unplayed again. Setting a state that the song already has changes nothing, unless it ends the round as just described. An unknown song or a flag that is not a `bool` raises `ValueError`.
12. **Reset scope:** A reset clears only the played history. Frequencies and first appearances stay.
