# b106: Top ten songs for each country in near real time

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design | **Reported month:** Aug 2026 | **Difficulty:** hard | **Mentions:** 1

**Source:** a reported ByteDance interview (Aug 2026). A second, shorter summary of the same question was cut off, so the open points are settled in the Assumptions section.

## Problem

A music product wants a chart of the ten most played songs in every country or region. Design the service behind it, from the play event to the chart that a user sees.

The service has two jobs:

1. It accepts an event each time a user plays a song.
2. It answers a query for one region with that region's ten most played songs, in rank order.

Each region has a separate chart, and each chart is updated about once every ten minutes. The service decides which region a play belongs to. It can use a trusted account profile, the IP address or the device context, and a region that the client claims is not enough evidence by itself.

Your design should keep four concerns apart: taking in events, updating the ranking step by step, storing counts durably, and serving reads quickly. Explain what happens when one song suddenly becomes very popular, and show how you shard or aggregate its counter.

## Examples

The source gives the shape of two calls. The values are placeholders.

A read of one chart:

```text
GET /songs/top?region=US

{"region": "US", "songs": [{"songId": "123", "rank": 1}]}
```

A report of one play:

```text
POST /songs/{songId}/listen

{"region": "US", "timestamp": "..."}
```

The second call carries a region in its body. Compare that with the rule about trusting the client before you accept the call as it stands.

## Constraints

- There are about 500 million users.
- Each user reads a chart about ten times a day and plays about ten songs a day.
- The source rounds this load to 50K chart reads per second and 50K play events per second.
- A chart query returns in under one second.
- Charts refresh about every ten minutes, and data that is a few minutes old is acceptable.
- The service favors availability. Eventual consistency is acceptable, and a single play does not need strong consistency.

## Variants

The source reports no variant. Both descriptions call the event a listen or a click, and the longer one adds that it is sent whenever a user plays a song.

These practice variants are mine, and no report mentions them:

- The chart covers all time, the last hour or the last week.
- The refresh interval drops from ten minutes to ten seconds.
- The product adds one worldwide chart, or a chart for each city.
- The chart ranks songs by growth, so it shows trending songs.
- The chart ranks songs by the number of distinct listeners.

## Follow-ups

The source lists no separate follow-up question. It does name the points that a candidate is expected to defend:

- Derive the read rate and the write rate by hand, and then name the partitions that become hot first.
- Explain why a synchronous database increment for each play fails when a song goes viral.
- Draw the write path and the read path separately. Cover delivery guarantees, late events, replay and cache refresh.
- A cache lifetime of ten minutes matches the refresh interval. Explain what still goes wrong with failures and late events.
- Compare a periodic batch recomputation with incremental stream aggregation, and say when each one is the better choice.

These extra follow-ups are mine:

- How do you stop bots from pushing a song into the chart?
- How do you remove a song from every chart within a minute?
- How do you run the service in several data centers?
- How do you prove that the published chart is correct?

## Assumptions

1. **Window:** The source does not state the ranking window. The chart covers the trailing 24 hours and moves forward in steps of ten minutes.
2. **Tie rule:** The source does not state it. The higher count wins, and the smaller song ID wins a tie, so the order is always the same.
3. **Load:** 500 million users with ten events a day give about 58K events per second on average, and the source rounds this to 50K. No peak is given, so the design uses 200K per second for reads and for writes, which is about 3.5 times the average.
4. **What counts:** Every accepted play event counts once. A click alone does not count. A rule such as a minimum listening time can be added at validation.
5. **Region of a play:** The verified account country comes first, and the country from the IP address comes second. Device context is only a hint. A play without a usable country goes to an unknown region that has no chart.
6. **Region of a read:** The caller may choose any region in the query, because the charts are public.
7. **Number of regions:** The design uses 250 country and region codes.
8. **Late plays:** A play that arrives up to 30 minutes after it happened still enters the live chart. An older one enters only the daily audited counts.
9. **Accuracy:** Live counts are exact for accepted, on-time events. They are not legal or royalty counts.
10. **Freshness:** A play appears in the chart within about 13 minutes in normal operation. The answer shows this budget.
11. **Small regions:** A region with fewer than ten played songs returns a shorter list.
