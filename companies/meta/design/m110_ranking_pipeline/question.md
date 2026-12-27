# m110: Ranking and recommendation pipeline

**Metadata:** kind ml-system-design | topic ML system design | roles not tagged (a machine learning engineer guide describes it) | level not stated | round ML system design in the onsite loop | reported Sep 2026 | mentions 1 | difficulty medium

**Source:** a reported Meta interview (Sep 2026). One table lists only the title and three keywords, which are ML system design, ranking and recommendation. A separate machine learning engineer guide from the same month supplies the stages and the deep-dive topics. Its author calls this round mandatory and the most important one in the loop.

## Problem

Design the machine learning system that chooses and orders the items a user sees on a recommendation surface. Many Meta design prompts are special cases of this one, so the interviewer may name a product or leave the choice to you.

Your design must cover three stages from start to finish:

1. **Candidate generation:** The system narrows a very large catalog to a few thousand items that could suit this user.
2. **Ranking:** A learned model scores the remaining items for this user in this context.
3. **Re-ranking:** A final step turns scored items into one good page. It handles the list as a whole, including variety and policy rules.

Explain how the models are trained, how they are served, and how you would prove that a new version is better.

## Examples

The source gives no example.

The small case below was made for this bank. It shows what each stage is allowed to change.

| Stage | Input | Output |
|---|---|---|
| Candidate generation | user U and a catalog of 6 posts, A1 A2 B1 C1 D1 E1 | A1 A2 B1 C1, because D1 and E1 do not match U's interests |
| Eligibility filter | A1 A2 B1 C1 | A1 A2 B1, because U blocked the author of C1 |
| Ranking | A1 A2 B1 | scores A1 = 1.00, A2 = 0.95, B1 = 0.80 |
| Re-ranking | the three scores, and a rule that multiplies a score by 0.7 for each earlier post by the same author | A1, B1, A2, because A2 falls to 0.95 x 0.7 = 0.665 |

## Constraints

The source states no traffic, latency or catalog numbers. Ask for them, and state your own if the interviewer has none. The Assumptions section holds the numbers that this bank uses.

## Variants

The source reports no variants. These related entries in the bank apply the same pipeline to a named product:

- m084 covers a personalized news feed.
- m102 covers nearby places.
- m104 covers short video.
- m105 covers ads.
- m107 covers events.
- m108 covers notifications.

## Follow-ups

The guide names three areas where interviewers often go deeper:

1. **Feature engineering:** Which features do you build, how are they computed, and how fresh must each one be?
2. **Training and serving skew:** How can the model see different inputs online than it saw in training, and how do you prevent and detect that?
3. **A/B test design:** How do you design the experiment that decides whether the new ranker ships?

The next five are likely follow-ups that were added for this bank. The source does not report them.

4. How do you handle a new user and a new item?
5. How do you correct for the fact that users look at the top position more often?
6. Offline metrics improved, but the online test is flat. What do you check?
7. How do you combine several predicted actions into one score?
8. How would you cut the serving cost in half?

## Assumptions

Every choice below is ours, because the source leaves all of these points open.

1. **Product:** The surface shows recommended photo and video posts from accounts that the user does not follow.
2. **Goal:** The business goal is long-term retention through sessions that users value. Raw click count is not the goal.
3. **Users:** There are 500 million daily active users on this surface.
4. **Requests:** Each user makes 10 page requests per day, and each page has 20 posts. Users actually view 60% of the served posts.
5. **Peak load:** Peak traffic is 3 times the daily average.
6. **Catalog:** Users create 300 million public posts per day. About 20% pass the eligibility and quality checks, and a post stays eligible for 7 days.
7. **Latency:** The server returns a page within 250 ms at p95.
8. **Freshness:** A new eligible post can be retrieved within 5 minutes. User actions from this session affect the next page.
9. **Actions:** The logs hold views, watch or dwell time, likes, comments, shares, hides and reports.
10. **Ads:** Ads are out of scope. A separate system inserts them after this pipeline.
11. **Policy models:** Another team supplies integrity labels. This design must consume and enforce them.
12. **Time:** The round lasts 45 minutes.
