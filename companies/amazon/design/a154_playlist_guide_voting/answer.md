# a154: Playlist and guide voting system, design answer

**Short version:** A `Playlist` owns a set of `PlaylistEntry` objects, and each entry holds the creator, the add time and one vote per user. The entry updates its counts by the difference between the old and the new vote, so repeat votes are safe. `getPlaylist` copies the entries under a lock and sorts the copy with a `SortStrategy`. A new sort order is a new strategy class, and no existing class changes. For a service, the same model becomes three tables with a vote transaction that locks the entry row first.

The source gives the three methods and the sort rule but no sizes, so all numbers below are my assumptions. The Python in the Architecture section was run against the example in `question.md`. The SQL is a sketch that has not been run against a database.

**Time plan:** The report places this in an onsite coding round. Those rounds run about 55 minutes, and I expect 25 to 40 minutes after the behavioral questions. I would spend 3 minutes on questions, 12 on the classes and code, 5 on a dry run, and the rest on the Strategy follow-up and scale. The report advises writing the class skeleton fast.

## **Clarify:**

| Question | Default |
|---|---|
| Does "votes" mean net votes or only upvotes? | It means upvotes minus downvotes. |
| Can one user vote twice on a guide? | No. The same vote changes nothing, and the opposite vote replaces it. |
| Is a vote global to the guide or local to the playlist? | It is local to the playlist. |
| Which timestamp breaks ties, and in which direction? | The add time breaks ties, and newer comes first. |
| Is adding the same guide twice an error? | No. The call returns the existing entry. |
| Is this one process or a service? | I start with one process and then extend it. |

**Rules that must always hold:**

1. A user has at most one active vote for a guide in a playlist.
2. The stored counts equal the counts that you get by adding up the vote records.
3. The same data always gives the same order.

## **Scale:**

The class exercise needs only the size of one playlist. The service version needs an estimate of traffic.

**One playlist:**

- I cap a playlist at 1,000 guides. A sort needs about 1,000 x log2(1,000), or about 10,000 comparisons.
- That is on the order of a millisecond in Python, so sorting on each read is a sound first version.

**Traffic:**

- I assume 10 million daily users, and each opens 5 playlists. That is 50 million reads per day.
- 50,000,000 / 86,400 is about 580 reads per second. A peak of 5 times the average is about 2,900 per second.
- One vote per user per day is 10 million votes. That is about 116 per second on average and 580 at peak.

**Storage:**

- 20 million playlists x 50 guides is 1 billion entries. At 100 bytes each, they need about 100 GB.
- 10 million votes per day x 365 is 3.65 billion vote records per year. At 64 bytes each, they need about 234 GB per year before indexes.

**Conclusion:** Average traffic is modest, and reads exceed votes by 5 to 1. The vote table grows the fastest. The hard cases are correct counts and one very popular playlist.

## **API:**

**Class interface:**

| Method | Result | Cost |
|---|---|---|
| `create_playlist(playlist_id)` | Creates an empty playlist (my addition) | O(1) |
| `add_guide(guide_id, user_id, playlist_id)` | Nothing | O(1) |
| `vote(guide_id, user_id, playlist_id, vote)` | Nothing, and it sets UP, DOWN or NONE | O(1) |
| `get_playlist(playlist_id, strategy=None, limit=None)` | Returns entries in ranked order | O(n log n), or O(n log k) for the first k |

The method names and argument order of the last three follow the report. The optional arguments are mine, so `getPlaylist(playlistId)` still works as reported.

I use one `vote` method that sets a state. A "set" operation is safe to retry, but an "add one" operation is not.

**Service interface:**

| Call | Purpose | Result |
|---|---|---|
| `POST /playlists` | Create a playlist | 201 |
| `PUT /playlists/{pid}/guides/{gid}` | Add a guide | 201 when new, 200 when it exists |
| `PUT /playlists/{pid}/guides/{gid}/vote` `{"value": "UP"}` | Set my vote | 200 with my vote |
| `DELETE /playlists/{pid}/guides/{gid}/vote` | Clear my vote | 204 |
| `GET /playlists/{pid}?sort=top&limit=20&cursor=` | Read in ranked order | A page of guides and a cursor |

The user id comes from the login token and never from the request body. An unknown `sort` value returns 400.

## **Data model:**

**Classes and responsibilities:**

| Class | It owns | It does not know |
|---|---|---|
| `PlaylistEntry` | the guide id, the creator, the add time, votes by user, up and down counts | sort order |
| `Playlist` | entries by guide id, one lock | how a strategy ranks |
| `SortStrategy` | the sort key for one entry | storage and locks |
| `PlaylistService` | playlists by id, the clock, the default strategy | vote arithmetic |

The report describes a `Guide` object inside each playlist that holds the tally. My `PlaylistEntry` is that object, under a name that shows it is local to one playlist. If all playlists shared one guide object, they would also share one score. The entry stores up and down counts separately, because some strategies need both.

**Tables for the service version:**

```sql
CREATE TABLE playlists (
  playlist_id  bigint PRIMARY KEY,
  owner_id     bigint NOT NULL,
  default_sort text   NOT NULL DEFAULT 'top'
);

CREATE TABLE playlist_entries (
  playlist_id bigint NOT NULL REFERENCES playlists,
  guide_id    bigint NOT NULL,
  creator_id  bigint NOT NULL,
  added_at    timestamptz NOT NULL DEFAULT now(),
  up_count    int NOT NULL DEFAULT 0,
  down_count  int NOT NULL DEFAULT 0,
  net_votes   int GENERATED ALWAYS AS (up_count - down_count) STORED,
  PRIMARY KEY (playlist_id, guide_id)
);
CREATE INDEX entries_top ON playlist_entries
  (playlist_id, net_votes DESC, added_at DESC, guide_id ASC);

CREATE TABLE votes (
  playlist_id bigint   NOT NULL,
  guide_id    bigint   NOT NULL,
  user_id     bigint   NOT NULL,
  value       smallint NOT NULL CHECK (value IN (-1, 1)),
  updated_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (playlist_id, guide_id, user_id),
  FOREIGN KEY (playlist_id, guide_id) REFERENCES playlist_entries
);
```

The primary key on `votes` enforces rule 1 in the database. The index `entries_top` returns the default order without a sort. Guide content lives in a separate guide table or service.

## **Architecture:**

**Class view:**

```text
PlaylistService ----- default ----> SortStrategy (interface)
      |                                  ^           ^          ^
      | 1..*                             |           |          |
      v                          ByVotesThenTime  ByRecency  WilsonScore
   Playlist  (one lock)
      |
      | 0..*   (guide_id -> entry)
      v
 PlaylistEntry
 guide_id, creator_id, added_at, votes by user, up, down
```

**Core code:**

```python
from __future__ import annotations

import heapq
import threading
import time
from dataclasses import dataclass, field
from enum import IntEnum
from math import sqrt
from typing import Callable, Protocol

class Vote(IntEnum):
    DOWN = -1
    NONE = 0
    UP = 1

class NotFound(KeyError):
    pass

@dataclass(frozen=True)
class EntryView:
    """A read-only copy that is safe to sort and return without a lock."""
    guide_id: str
    creator_id: str
    added_at: int
    up: int
    down: int

    @property
    def net(self) -> int:
        return self.up - self.down

@dataclass
class PlaylistEntry:
    guide_id: str
    creator_id: str
    added_at: int
    up: int = 0
    down: int = 0
    votes: dict[str, Vote] = field(default_factory=dict)

    def set_vote(self, user_id: str, new: Vote) -> None:
        new = Vote(new)  # raises ValueError for anything but -1, 0 or 1
        old = self.votes.get(user_id, Vote.NONE)
        if old == new:
            return
        # Subtract the old vote and add the new one.
        self.up += (new == Vote.UP) - (old == Vote.UP)
        self.down += (new == Vote.DOWN) - (old == Vote.DOWN)
        if new == Vote.NONE:
            del self.votes[user_id]
        else:
            self.votes[user_id] = new

    def view(self) -> EntryView:
        return EntryView(self.guide_id, self.creator_id, self.added_at,
                         self.up, self.down)

class SortStrategy(Protocol):
    def key(self, entry: EntryView) -> tuple:
        """Entries with a smaller key come first."""
        ...

class ByVotesThenTime:
    def key(self, entry: EntryView) -> tuple:
        return (-entry.net, -entry.added_at, entry.guide_id)

class ByRecency:
    def key(self, entry: EntryView) -> tuple:
        return (-entry.added_at, entry.guide_id)

class WilsonScore:
    """Ranks by the lower bound of the upvote share (95% interval)."""
    def key(self, entry: EntryView) -> tuple:
        n = entry.up + entry.down
        if entry.up == 0:
            low = 0.0  # exact, so rounding cannot reorder these ties
        else:
            z, p = 1.96, entry.up / n
            centre = p + z * z / (2 * n)
            margin = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n)
            low = (centre - margin) / (1 + z * z / n)
        return (-low, -entry.added_at, entry.guide_id)

class Playlist:
    def __init__(self, playlist_id: str) -> None:
        self.playlist_id = playlist_id
        self._entries: dict[str, PlaylistEntry] = {}
        self._lock = threading.Lock()

    def add(self, guide_id: str, user_id: str, now: int) -> None:
        with self._lock:
            # A second add keeps the first creator, time and votes.
            self._entries.setdefault(
                guide_id, PlaylistEntry(guide_id, user_id, now))

    def vote(self, guide_id: str, user_id: str, vote: Vote) -> None:
        with self._lock:
            entry = self._entries.get(guide_id)
            if entry is None:
                raise NotFound(guide_id)
            entry.set_vote(user_id, vote)

    def ranked(self, strategy: SortStrategy,
               limit: int | None = None) -> list[EntryView]:
        with self._lock:
            views = [e.view() for e in self._entries.values()]
        # The sort runs on the copy, so it does not block votes.
        if limit is None:
            return sorted(views, key=strategy.key)
        return heapq.nsmallest(limit, views, key=strategy.key)

class PlaylistService:
    def __init__(self, default: SortStrategy | None = None,
                 clock: Callable[[], int] = time.time_ns) -> None:
        self._playlists: dict[str, Playlist] = {}
        self._default = default or ByVotesThenTime()
        self._clock = clock
        self._lock = threading.Lock()

    def create_playlist(self, playlist_id: str) -> None:
        with self._lock:
            self._playlists.setdefault(playlist_id, Playlist(playlist_id))

    def add_guide(self, guide_id: str, user_id: str,
                  playlist_id: str) -> None:
        self._get(playlist_id).add(guide_id, user_id, self._clock())

    def vote(self, guide_id: str, user_id: str,
             playlist_id: str, vote: Vote) -> None:
        self._get(playlist_id).vote(guide_id, user_id, vote)

    def get_playlist(self, playlist_id: str,
                     strategy: SortStrategy | None = None,
                     limit: int | None = None) -> list[EntryView]:
        return self._get(playlist_id).ranked(strategy or self._default, limit)

    def _get(self, playlist_id: str) -> Playlist:
        with self._lock:
            playlist = self._playlists.get(playlist_id)
        if playlist is None:
            raise NotFound(playlist_id)
        return playlist
```

**Dry run:** After steps 1 to 6 of the example, the keys are A (-1, -1, "A"), B (-1, -2, "B") and C (1, -3, "C"). The sorted order is B, A, C. When u1 changes the vote on A from UP to DOWN in step 10, `up` falls by 1 and `down` rises by 1, so the net value moves by 2.

**Service view:**

```text
client --> load balancer --> playlist service (stateless)
                               |          |
                        votes, adds     reads
                               |          |
                               |      page cache (2 s expiry)
                               |          | on a miss
                               v          v
                         primary DB --> read replica
```

## **Deep dives:**

**1. The Strategy pattern (a reported follow-up):**

- The varying part is the order, so only the order goes behind the interface. `Playlist` calls `strategy.key` and does not test which strategy it has.
- The body of `get_playlist` stays the same for every order, which is what the report asks for.
- A new order needs one new class and one line in a registry such as `{"top": ByVotesThenTime(), "new": ByRecency()}`. The API maps the `sort` parameter through this registry.
- The service takes a default strategy in its constructor, and a caller can pass another one per call. If the choice were stored as mutable state on `Playlist`, one user's choice would change the order for another user.
- Strategies hold no mutable state, so threads can share one instance. Each one is testable with a few `EntryView` values and no service.
- In Python, a plain key function can do the same job. I would use the class form when a strategy needs parameters or a name, and I would say this trade-off aloud.
- Voting rules can use the same idea. A `VotePolicy` could allow weighted votes, but I would not add it until a requirement asks for it.

**2. Correct votes in the database:**

A naive transaction reads the old vote and then writes the new one. Two parallel requests from the same user can both read "no vote", and both then add 1. A row lock on the vote does not help, because the first vote has no row yet. I lock the entry row first.

```sql
BEGIN;
SELECT 1 FROM playlist_entries
 WHERE playlist_id = :p AND guide_id = :g FOR UPDATE;   -- 404 if no row
SELECT value FROM votes
 WHERE playlist_id = :p AND guide_id = :g AND user_id = :u;
-- The service computes d_up and d_down from the old and new values.
INSERT INTO votes (playlist_id, guide_id, user_id, value)
VALUES (:p, :g, :u, :new)
ON CONFLICT (playlist_id, guide_id, user_id)
DO UPDATE SET value = EXCLUDED.value, updated_at = now();
UPDATE playlist_entries
   SET up_count = up_count + :d_up, down_count = down_count + :d_down
 WHERE playlist_id = :p AND guide_id = :g;
COMMIT;
```

If the old and new values match, the service skips both writes. Clearing a vote uses `DELETE` in place of the upsert.

**3. Reads without a full sort:**

- **In memory:** A balanced tree or skip list keyed by the sort key gives O(log n) per vote and O(k) for the first k guides. A vote removes the old key and inserts the new one. This pays off when playlists are large and reads far exceed votes. It also needs one index per strategy.
- **In the database:** The index `entries_top` plays the same role. Each vote also updates the index, and that is acceptable at 580 votes per second.
- **In Redis:** A sorted set can use net votes as the score. Redis orders equal scores by the member string. A member made of a zero-padded add time plus the guide id gives newest first in a reverse range read. The final tie on guide id is then descending, so I would document that difference.

**4. Pages while votes change:**

The cursor holds the last key, which is net votes, add time and guide id. The next page starts after that key. A guide can cross the cursor when it gets votes between two reads, so a user may miss it or see it twice. The client removes duplicates by guide id. With a cap of 1,000 guides, the service can also return all the ids in one response, which avoids the problem.

**5. One very popular playlist:**

- The entry row lock makes votes on one guide run one at a time. If a transaction holds the lock for 2 ms, the limit is about 1 / 0.002, or 500 votes per second for that guide.
- Above that rate, I stop updating the entry inside the vote transaction. The transaction locks only the user's vote row and adds a row to a `vote_deltas` table.
- To lock a first vote safely, the transaction inserts a row with value 0, ignores a conflict, and then selects that row with `FOR UPDATE`. The `CHECK` rule must then allow 0.
- A worker adds up the deltas about once per second and applies one update per guide. It applies the update and deletes the deltas in one transaction, so no delta counts twice.
- The displayed order is then about one second old. The user's own vote is still exact, because it comes from the `votes` table.

**6. Growth:**

One primary can take 580 small transactions per second. Storage is the reason to split later. The key is `playlist_id`, because every query names one playlist. A vote and its entry then stay on the same shard, and the transaction stays local. A list of all votes by one user would need a second index or table.

## **Trade-offs:**

| Decision | Benefit | Cost | When I would change it |
|---|---|---|---|
| Sort on each read | The code is short, and any strategy works | O(n log n) per read | Large playlists or heavy reads |
| Stored counts | Reads do not add up votes | Counts can drift from the votes after a bug | Never at this scale, but I add a repair job |
| Votes on the entry | Each playlist has its own ranking | There is no global score for a guide | The product wants one score everywhere |
| One lock per playlist | It is simple and clearly correct | Votes on one playlist wait for each other | Use a lock per entry if measurements show waiting |
| Strategy per request | Users can choose an order | Each popular order needs its own index or cache | Limit the choices to a fixed registry |
| Page cache with 2 s expiry | It absorbs reads of popular playlists | The order can be 2 s old | The product needs live order |

**Net votes or upvote share:** Net votes are what the question asks for, and they are easy to explain. They favor older guides, because older guides had more time to collect votes. `WilsonScore` uses the lower end of a confidence interval for the upvote share. It places 90 up and 10 down (about 0.83) above 1 up and 0 down (about 0.21).

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The client times out and retries a vote | A second request arrives | The vote sets a state, so the retry changes nothing |
| UP and DOWN arrive out of order from one user | The older choice may win | The client sends one vote at a time and shows the returned state |
| The counts drift from the votes | The order is wrong | A nightly job recounts a sample, repairs it and raises an alarm |
| The cache fails | Reads go to the database | Limit parallel reads per playlist and serve from replicas |
| A replica falls behind | A user does not see a new guide | Read from the primary for a few seconds after that user's write |
| The delta worker stops | Order freezes, but votes are safe | Alarm on the age of the oldest delta, and restart the worker |
| Fake accounts vote in bulk | The ranking is manipulated | Rate limits per user, minimum account age, and removal of flagged votes followed by a recount |

**Metrics:** I would track p50 and p99 latency for reads and votes, the error rate, lock wait time, cache hit rate, delta age and the number of repaired counts. My targets are a read p99 under 200 ms and a vote p99 under 150 ms.

**Tests I would name in the interview:**

1. The same vote twice changes the counts once.
2. A change from UP to DOWN moves the net value by 2.
3. Equal votes and equal times fall back to the guide id.
4. After random votes from many threads, the counts equal a recount of the vote records.
5. An empty playlist returns an empty list, and an unknown id raises `NotFound`.
6. A vote value such as 2 raises `ValueError` and changes nothing.

## **Follow-ups:**

**Reported:**

- **How do you support other sort orders without changing the body of `getPlaylist`?** I add a class that implements `SortStrategy` and register its name. `get_playlist`, `Playlist` and `PlaylistEntry` do not change. Deep dive 1 gives the details.
- **Can a user vote twice, or switch a vote?** A user has one active vote per guide per playlist. A repeat changes nothing, and a switch moves the net value by 2. If the interviewer wants a second click to cancel the vote, the caller sends `Vote.NONE`.

**Practice questions that I added:**

- **How does this become a service?** The three tables, the service interface and the service view above replace the in-memory maps. The rules for votes and order stay the same.
- **What if one playlist gets thousands of votes per second?** I move the count updates to a delta table that a worker applies about once per second, as deep dive 5 explains.
- **How do you stop one upvote from beating 90 up and 10 down?** I rank with `WilsonScore`, which penalizes small samples. The Trade-offs section gives the two scores.
- **How do parallel votes stay correct?** One lock per playlist protects the in-memory version. The database version locks the entry row before it reads the old vote.
- **How do you avoid the full sort?** I use a heap for the first k guides, and then a sorted index when reads dominate.
- **How do you rank by recent activity?** A score that shrinks with the current time would change every key all the time. A fixed form such as `sign(net) * log10(max(|net|, 1)) + added_at_seconds / 45000` changes only when a vote arrives, so it can be indexed. Here 45,000 seconds of age balance a factor of 10 in votes.
- **How do you remove a guide?** I delete the entry and its votes in one transaction. If the guide returns later, it starts with zero votes and a new add time.
- **How do you filter, for example by language?** Filtering is a separate step before ranking. I would keep it out of the strategy so that each filter works with each order.
- **How do you show live changes?** Clients viewing a playlist subscribe to it, and the service sends the new top ids at most once per second.

## **What a strong answer shows at each level:**

The report states no level, so this table is my own calibration.

| Level | What a strong answer shows |
|---|---|
| L4 | The candidate asks about repeat votes and tie direction. The classes are clear, the code works, and the sort key is correct. |
| L5 | The candidate reaches Strategy without a hint and passes it per call. Vote changes use old and new states, locks are correct, and the cost of each method is stated. |
| L6 | The candidate maps the model to a store, finds the first-vote race, and gives a rate at which the row lock fails. The candidate also explains why the simple version should ship first. |

**Common mistakes:**

- The design stores only a counter, so it cannot detect a repeat vote or reverse one.
- An `if sort == "new"` chain grows inside `getPlaylist`.
- The vote count sits on one shared guide object, so all playlists share it.
- The candidate starts with shards and queues when the interviewer asked for classes.
