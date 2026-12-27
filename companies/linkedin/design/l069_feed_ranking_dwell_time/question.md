# l069: Personalized feed ranking that raises dwell time

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE, AI Engineer
- **Level:** Staff AI Engineer in one report. The other report gives no level.
- **Round:** Onsite AI system design, one hour, in a loop of five one-hour rounds
- **Reported month:** Sep to Oct 2026
- **Difficulty:** untagged
- **Mentions:** 2
- **Source:** a reported LinkedIn interview (Sep to Oct 2026)
- **Related entry:** l061 covers the feed system around the model. This entry covers the ranking model and its data.

## Problem

A social product already has a home feed. A retrieval stage already picks a set of candidate posts for each member. The business wants members to spend more time in the feed, and you own the ranking stage.

Explain how you would change the ranking system to reach that goal. The time you add must be time that members find worthwhile.

Your design should answer these questions:

1. Which dwell-time metric do you optimize, and how do you turn raw client events into training labels?
2. What goes into the model, what does it predict, and how do you train it?
3. What happens online between the candidate set and the list on the screen?
4. How do you deal with exposure bias, with new members and new posts, and with feedback that arrives late?
5. How do you show, offline and online, that you raised useful time and did not add poor or regretted time?

## Examples

The source gives no worked example. This small event trace was written for this bank. Use it to test your label definition.

| Impression | What the client recorded |
|---|---|
| A | A 40-word post was half visible for 0.2 seconds during a fast scroll. |
| B | A 600-word post was on screen for 45 seconds with steady scrolling, and then the member moved on. |
| C | A 40-word post was on screen for 9 minutes with no touch or scroll. |
| D | A video had played for 20 seconds when the app crashed. |
| E | A post was on screen for 70 seconds, and then the member hid it. |
| F | A post was ranked at position 35, and the member stopped at position 12. |

Decide what label each row gets, and whether the row should be used at all.

## Constraints

- The feed product and basic candidate retrieval exist. Your work starts at ranking.
- The only requirement that comes from the interview report is the goal of raising dwell time through feed ranking.
- The five numbered questions were added by the source page to make the task complete. They are not confirmed interviewer questions.
- The source gives no traffic, latency, catalog or team-size figures. Ask for them, or state your own.
- The round lasts one hour, so choose two or three topics to cover in depth.

## Variants

- **Generic feed ranking:** The second report lists only a personalized feed ranking design for an MLE, with the keywords ML design, ranking and feed. It names no dwell goal. Open by asking for the objective, because it may be engagement, retention or a mix.
- **No other variant:** The sources show no further change to the task.

## Follow-ups

**From the report:**

1. What exactly is the modeling label? A reader asked this. The candidate had framed the task as classification, with a positive label when time on the item passes a threshold. The candidate said that the answer was not strong. The candidate was offered Senior instead of Staff, and the report does not say which round decided that.

**Added by this bank as likely probes:**

2. Why is long dwell sometimes a bad sign, and how does your score handle it?
3. Item dwell went up in the test, but time per member did not change. What happened?
4. How do you compare a video, a long article and a one-line post in the same list?
5. How do you remove position bias when the target is a duration?
6. The model learns from its own choices. How do you keep that loop from narrowing the feed?
7. The A/B test shows a gain in week one that shrinks by week three. Do you launch?

## Assumptions

Each open point is resolved here so that the answer can be specific. The numbers are assumptions for the arithmetic, and they are not LinkedIn figures.

1. **Business goal:** The target is active feed time per member that the member finds worthwhile. Raw session length is not the target.
2. **Primary metric:** It is qualified active feed minutes per eligible member over 14 days. Members who never open the feed count as zero.
3. **Qualified time:** It leaves out idle and background time. It also leaves out time on items that the member hid or reported.
4. **View rule:** An item counts as viewed when at least half of its area, or half of the screen, is covered for at least 300 ms.
5. **Idle rule:** The timer stops after 30 seconds with no input. A playing video in view keeps the timer running.
6. **Cap:** Item dwell is capped at 120 seconds in the ranking objective.
7. **Traffic:** There are 200 million daily members, 10 feed requests each a day, and peak traffic is 3 times the average.
8. **List sizes:** Retrieval returns 1,000 candidates. The light ranker keeps 200, and a page shows 20. A member views 10 items per request on average.
9. **Latency:** The ranking path must finish within 300 ms at p99 on the server.
10. **Catalog:** About 50 million posts are eligible at any time.
11. **Ads:** Ads run in a separate auction. This design ranks organic posts and keeps the ad slots fixed.
12. **Second report:** It is treated as the same task with an open objective, because the source shows only its title and keywords.
