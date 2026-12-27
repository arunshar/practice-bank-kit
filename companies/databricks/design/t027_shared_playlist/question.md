# t027: Collaborative shared playlist

**Metadata:** kind system-design | topic ML system design | roles SWE (frontend) | level untagged | round phone screen and onsite system design, length not shown | reported Jul 2026 (last on 30 Jul 2026) | difficulty medium | mentions 3 | frequency low

**Tags shown:** frontend, data modeling, API design

**Source:** a reported Databricks interview (Jul 2026). The answer was written from scratch for this bank.

## Problem

Design an application in which several people edit one playlist together. Three operations form the core:

1. `addSong` puts a song into the playlist.
2. `removeSong` takes a song out.
3. `reorderSong` moves a song to another place in the order.

When one person makes a change, the other people on that playlist must come to see it.

The interviewer grades two things. The first is how you store an ordered list of songs. The second is how your APIs and events carry an edit to the other users. Expect detailed questions about the tables, and about what each endpoint takes, returns and is for.

## Examples

The source gives no examples. The cases below were made for this bank, and they only fix the expected behavior. Each one starts from the order `A B C D` at version 7.

| Case | Event | Expected result |
|---|---|---|
| Simple add | Ana adds `E` after `B`. | Everyone sees `A B E C D` at version 8. |
| Moves of different songs | Ana moves `A` after `C`, and then Ben's move of `D` to the top commits. | Both moves survive, and the order is `D B C A` at version 9. |
| Moves of the same song | Ana moves `A` after `C`, and then Ben's move of `A` after `D` commits. | The later commit decides, so everyone ends with `B C D A` at version 9. |
| Lost reply | Ana's add times out, and her app sends it again with the same operation ID. | The playlist holds one new row, and both calls return the same event. |
| Move of a removed song | Ana removes `C`, and then Ben's move of `C` arrives. | Ben's move is refused, and his screen drops `C`. |
| Short disconnect | Ben has version 7 and reconnects when the playlist is at version 12. | His app receives events 8 to 12 in order. |

## Constraints

- Scale across a distributed system is explicitly out of scope.
- The source gives no numbers for users, playlist size or delay.
- The database and the APIs are examined more closely than in a usual frontend design round. Write real table definitions and endpoint signatures, because a box diagram alone is not enough.

## Variants

- **Frontend screen:** The same prompt appears in the phone screen that is called "front-end system programming". A coding part can be attached, so keep time for it even when the round stays verbal.
- **Onsite:** The same prompt appears in the onsite frontend system design round. The pool of frontend prompts appears small, so a candidate may meet it twice.

## Follow-ups

1. How does an edit by one user get to the other users?
2. Suppose the sync design uses events or webhooks. What exact payload does each mutating API emit?
3. Storing the playlist as one ordered list draws an objection, because each reorder rewrites the whole list. What do you store in its place?
4. A table with one row per song, where each row records its neighbors (a linked list), is reported as an accepted answer. It makes writes cheap and reads more expensive. Can you defend that trade-off?

## Assumptions

The source leaves these points open. Each one has a stated choice here.

1. **Two moves of the same song:** The server puts all edits of one playlist in a single order. The move that commits last decides the final place.
2. **Duplicate songs:** The same song may appear twice. Each entry has its own `itemId`, and every operation names the entry by that ID.
3. **Coding part:** The source does not describe it. The answer prepares the most likely piece, which is a client store that applies events and optimistic edits.
4. **Delay:** Other online users see an edit within about one second.
5. **Playlist size:** A playlist holds at most 2,000 entries, and a typical one holds 50.
6. **Access:** Members are owners, editors or viewers. Only owners and editors change songs.
7. **Song data:** A separate catalog service owns titles and artwork. Playback is out of scope.
8. **Offline use:** An app may queue edits while it is offline for up to 24 hours. Long offline editing is out of scope.
9. **Deployment:** One application server and one PostgreSQL database are enough. The answer shows the small change for a second server.
