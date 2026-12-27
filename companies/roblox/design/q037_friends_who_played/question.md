# q037: Friends who played a game, with live player counts

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** phone screen and onsite system design, 60 minutes | **Reported month:** Jun 2026 (last asked 19 Jun 2026) | **Mentions:** 1 (May to Oct 2026) | **Difficulty:** hard

**Source:** a reported Roblox interview (Jun 2026). The full text of the question page was available. A listing card and a trend guide repeat the short form.

## Problem

Roblox shows each player a dashboard of games. Design the backend that fills in the numbers and names on every game card.

The short form of the prompt is a lookup on one (user, game) pair. The service returns two near-real-time signals:

- The first signal is how many of the user's friends have played the game.
- The second signal is how many players are active in the game in total.

The longer form asks for a whole page of cards. The system must support five things:

1. A user opens a dashboard that lists games.
2. Each card shows a few friends by name or avatar, and the total number of friends who played.
3. Each card shows how popular the game is. The numbers can be likes, favorites, total plays or the players in it now.
4. The system receives an event when a user starts a game and another when the user stops.
5. The numbers on the dashboard follow those events with little delay.

One play event matters to every friend of the player. The hard part is to deliver that effect without flooding storage at the busiest hour.

The prompt leaves "total player count" open on purpose. You are expected to notice this, choose one meaning for the base design, and name the other meanings as extensions.

## Examples

The reported page gives these payloads.

**Dashboard read:** `GET /api/game-dashboard?cursor=...`

```json
{
  "games": [
    {
      "game_id": "game_123",
      "title": "Tower Challenge",
      "current_players": 42110,
      "total_play_count": 88219000,
      "like_count": 540000,
      "friend_activity": {
        "friend_count": 7,
        "sample_friends": [
          {"user_id": "u1", "display_name": "Ari"},
          {"user_id": "u2", "display_name": "Mina"}
        ]
      }
    }
  ],
  "next_cursor": "..."
}
```

**Batch enrichment:** `POST /api/games/enrich`

```json
{"game_ids": ["game_123", "game_456"], "fields": ["counts", "friend_activity"]}
```

**Play events:** `POST /api/games/{game_id}/play-events`

| Idempotency key | Body |
|---|---|
| `session_789_started` | `{"event_type": "started", "session_id": "session_789", "region": "us-west"}` |
| `session_789_ended` | `{"event_type": "ended", "session_id": "session_789"}` |

## Constraints

| Item | Target |
|---|---|
| Users and games | 10M users and 100K games |
| Dashboard latency | P95 under 150 ms |
| Active player count | Fresh within 1 to 10 seconds |
| Friend activity | Fresh within seconds to minutes |
| Traffic shape | Dashboard reads far exceed writes |
| Availability | The page stays up, and it hides social details when they cannot be served |
| Consistency | Counts may lag, but privacy and permissions must be correct |

The page also gives planning figures. They are assumptions, so confirm them before you use them.

| Quantity | Figure |
|---|---|
| Dashboard reads | 5M daily active users, 5 opens each, 25M a day |
| Read rate | About 290 per second on average, and 14.5K per second at a 50x peak |
| Cards per dashboard | 50, which is 725K cards per second at peak |
| Game starts | 10M users, 5 starts each, 50M a day |
| Start rate | About 580 per second on average, and 29K per second at a 50x peak |
| Friends per user | 100 on average |
| Naive friend checks | 50 games times 100 friends, or 5,000 per dashboard |

## Variants

- **Player count only:** Design only the near-real-time player count of each game.
- **Friends plus likes:** Design a dashboard that shows friend activity together with like counts.
- **Favorites and social recommendations:** Design favorites, and suggest games from what friends like.
- **Single signal:** Show one line that says a friend of yours played this game.
- **Single pair:** Answer the two counts for one (user, game) pair, as in the listing card.

## Follow-ups

1. How would you order the games by popularity, or by what friends play?
2. How would you show friends who are playing now apart from friends who played before?
3. How do you support unlike and unfavorite, and how do you correct a wrong count?
4. How can a user hide activity from friends, and how fast does it take effect?
5. A client crashes and never sends its end event. What happens to the current player count?
6. One game becomes extremely popular. Which parts of the system get hot?
7. A viewer has a very large friend list. What changes?
8. A friend line that used to appear on a card is now gone. How do you find the cause?
9. What does the page show when the count cache, the social graph or the event stream has trouble?

## Assumptions

- **Total player count:** It means the players in the game right now, because the short form asks for active players. Lifetime unique players, unique players in 24 hours and total sessions are extensions.
- **Friend signal:** It means friends who have ever started the game. "Playing now" is an extension.
- **Previews:** A card shows at most 3 friends, ordered by most recent play.
- **Candidate games:** A separate discovery service picks and orders the game IDs. This design only fills in the cards.
- **What counts as a play:** Every accepted start event counts. A minimum session length is a product change that the workers could apply.
- **Who sends events:** Game servers send them, because a client can be modified. A client-sent form would need stronger checks.
- **Approximation:** A displayed count may be late or rounded. It must return to the true value and never drift for good.
- **Privacy:** A user can hide play activity, and either side can block the other. Once the service confirms such a change, no later dashboard read may show the hidden activity.
- **Friendship:** It is mutual, and the product caps the list at 1,000. The cap is my assumption and needs a check with the interviewer.
- **Activity users:** The page counts 5M daily users for reads but lets all 10M users start 5 games a day. I keep the larger write figure as a safe upper bound.
- **Likes and favorites:** A reaction service owns them. This design reads their totals.
