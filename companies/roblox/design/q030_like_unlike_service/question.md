# q030: Like and unlike service with counts

- **Kind:** system-design
- **Topic:** ML system design
- **Roles:** SWE, Infra Eng
- **Level:** untagged
- **Round:** phone screen, online assessment and onsite system design, 60 minutes
- **Difficulty:** hard
- **Reported month:** Jul 2026 in the trend guide, last asked 4 Nov 2026
- **Mentions:** 6 (1 from May to Oct 2026, and 5 in the six months before)
- **Source:** a reported Roblox interview (Nov 2026)

## Problem

Roblox shows a like button on marketplace items, games and experiences. Design the backend service behind that button. It must support five actions:

1. A user likes (or favorites) an item.
2. A user removes that like.
3. A user checks whether they currently like an item.
4. A user pages through the items they like.
5. Anyone sees the total number of likes on an item.

The platform has hundreds of millions of users. The most popular experiences can draw billions of likes per day, so one item can receive a large share of all traffic.

The interviewer will spend most of the hour on four subjects. They are the schema, safe retries, hot shards, and the balance between read cost and write cost for the counter. Be ready to give exact table keys, Redis keys and queries.

## Examples

The API shapes below are sample data for the discussion.

**Set a reaction:** The client sends the state it wants, along with a key that identifies the attempt.

```
PUT /v1/items/item_123/reaction
Idempotency-Key: <unique per tap>
{"state": "LIKE"}

200
{"item_id": "item_123", "state": "LIKE", "previous_state": "NONE",
 "count_status": "queued", "client_like_delta": 1}
```

**Read my state:**

```
GET /v1/items/item_123/reaction
200 {"item_id": "item_123", "state": "LIKE", "updated_at": "2026-04-13T18:20:00Z"}
```

**Read a count:**

```
GET /v1/items/item_123/like-count
200 {"item_id": "item_123", "like_count": 1872394,
     "updated_at": "2026-04-13T18:20:03Z", "freshness": "eventual"}
```

**Page through my likes:**

```
GET /v1/users/me/liked-items?limit=50&cursor=...
200 {"items": [{"item_id": "item_123", "liked_at": "2026-04-13T18:20:00Z"},
               {"item_id": "item_456", "liked_at": "2026-04-12T09:10:00Z"}],
     "next_cursor": "..."}
```

**Read many counts at once:** A browse page with 40 items should make one call for all of them.

```
POST /v1/items/like-counts:batchGet
{"item_ids": ["item_1", "item_2", "item_3"]}
200 {"counts": {"item_1": 100, "item_2": 28391, "item_3": 42}}
```

**A counter event:** This record describes one state change inside the system.

```
{"event_id": "evt_1", "item_id": "item_123", "user_id": "user_456",
 "old_state": "NONE", "new_state": "LIKE", "like_delta": 1, "source_version": 983}
```

**Capacity inputs:** Assume 500M users, 100M items and 200 active likes per user. One active like row takes about 80 to 150 bytes before indexes.

## Constraints

| Property | Target |
|---|---|
| Reads | Up to 1M per second across state, count and list reads |
| Writes | Up to 100K per second in bursts |
| Own state latency | P95 under 100 ms |
| Count latency | P95 under 50 ms from cache |
| Own state consistency | A user sees their own change at once |
| Count consistency | The count may lag by seconds, but it must reach the exact value and never drift for good |
| Availability | 99.9% or better, with a useful degraded mode |
| Idempotency | A double tap or a retry never changes the count twice |

## Variants

- **Favorite wording:** The prompt may say favorite and unfavorite. The design is the same.
- **Dislike included:** The state becomes LIKE, DISLIKE or NONE, and an item has two counts.
- **Exact or approximate total:** The short form of the prompt lets you choose either one. State your choice and defend it.

## Follow-ups

1. How would you show a leaderboard of the most liked items?
2. How does the design change when users can also dislike an item? What happens on a direct switch from like to dislike?
3. How would you push new counts to clients soon after a click?
4. How would you support several item types, such as marketplace assets, games and avatars?
5. What happens when the same like, or the same unlike, arrives twice?
6. What happens if the API server times out after it has committed the write?
7. What happens if a counter worker restarts and reads the same events again?
8. Which Redis keys do you use, and what does each one hold?
9. How would you run the service in several regions?
10. How do you find and repair a count that has drifted?

## Assumptions

- **Dislike:** The core design supports LIKE and NONE. DISLIKE is a follow-up, and the schema leaves room for it.
- **Exactness:** The stored count is exact once the pipeline catches up. The interface may round it for display.
- **Freshness:** I aim for a count that is under 5 seconds old at P95 and under 10 seconds at P99. The prompt says only "seconds".
- **Own state:** Read-after-write applies to the user's state and to their liked list.
- **Who liked this item:** The service does not list the users behind a count. That feature would need another table.
- **Read mix:** The prompt gives only the total. I assume 70% counts, 25% own state and 5% lists.
- **Average writes:** I assume a daily average of 30K writes per second against the 100K peak.
- **Billions per day:** One item cannot gain more net likes than there are users. I read this figure as total like and unlike actions, or as the sum over the hot items. The design still allows the full 100K per second to hit one item.
- **Regions:** The first version runs in one region across several zones.
- **Item data:** An existing catalog service owns names, images and item status.
- **Sign-in:** An existing gateway authenticates users, so the service trusts the user id it receives.
