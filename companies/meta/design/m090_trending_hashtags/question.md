# m090: Trending hashtags backend

- **Kind:** system design
- **Topic:** ML system design
- **Roles:** software engineer
- **Level:** not stated
- **Round:** onsite system design, 45 minutes
- **Reported month:** Jun 2026. The candidate's own header places the interview in January to March 2026.
- **Mentions:** 1, marked as a single report
- **Difficulty:** medium
- **Source:** a reported Meta interview (Jun 2026)

## Problem

You own the backend that finds hashtags that are trending on Facebook and gives the ranked list to product surfaces. The input is the live flow of posts. The output is a short ordered list of tags that a surface can load quickly.

The system has six jobs:

1. It reads new posts all the time and pulls the hashtags out of them.
2. It shows a tag while the event behind it is still going on.
3. It scores the posts of the past 24 hours, and a newer post counts for more than an older one.
4. It rewards interest that is spread across the community. A few accounts that post the same tag many times should have little effect.
5. It requires novelty. The tag should point to a new event or topic, or it should rise sharply above its own earlier level. A tag that drew similar attention before does not qualify.
6. It returns the ranked list with low read latency.

## Examples

The report gives no example input or output. The cases below were written for this bank, and they only make the requirements concrete.

| Tag | What happens | Should it trend? |
|---|---|---|
| `#goodmorning` | Very many people post it every day at about the same level. | No, because it is not novel. |
| `#earthquake` | It is quiet most days, and then thousands of people in many communities post it within minutes. | Yes, and within about 1 minute. |
| `#buynow` | Forty accounts post it 2,000 times in an hour. | No, because the interest is narrow. |
| `#weeklyshow` | It reaches about the same peak every week. | No, unless this week is far above the earlier peaks. |

## Constraints

- The delay from a post to a visible trend should be about 1 minute.
- The scoring window is the last 24 hours, with more weight on recent posts.
- Reads must have low latency. The report gives no number.
- The report gives no post volume, number of regions, list length or availability target. Ask about them, or state your own values.

## Variants

The report shows no separate variant. The candidate's account asks for a trend that is new. The fuller source also accepts a sharp rise over the tag's earlier level. A design should cover both readings.

## Follow-ups

1. What does the system do with events that arrive late?
2. How do you keep hashtag extraction accurate?
3. How do you filter out bots and coordinated groups?
4. How do you compute trends for each region?
5. When and how do you invalidate the serving cache?

## Assumptions

Each number here is a choice made for this bank. None of them is a Meta figure.

- **Post volume:** There are 1 billion public posts per day. One in five has a hashtag, and a tagged post has two tags on average.
- **Peak:** The write path is sized for 5 times the average rate, because a major event raises the load at the worst time.
- **Read volume:** There are 10 billion list reads per day, and the peak is 3 times the average.
- **Read latency:** The target is 50 ms at p99 inside the serving region.
- **Freshness:** The clock starts when the post is committed and stops when a surface can read the new list. The target is 60 seconds at p99.
- **Regions:** Lists exist for the world and for about 250 countries or territories. City lists are an extension.
- **List length:** The system stores the top 50 tags per region, and a surface usually shows 10.
- **Eligible posts:** Only public posts count. A reshare counts only when the person adds text with the tag.
- **Popularity unit:** One author counts once per tag, at the time of the author's newest post with that tag.
- **Novelty memory:** The system compares a tag with its own last 28 days.
- **Accuracy:** The ranking may be slightly approximate. Safety removals must take effect within seconds.
- **Out of scope:** Personalized trends, trend summaries and the search page behind a tag are not part of the 45 minutes.
