# q046: Recommend games to a user

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE, also seen for SWE | **Level:** not tagged, and one report is a senior MLE onsite | **Round:** MLE onsite modeling round, also phone screen, video and virtual onsite, 60 minutes | **Reported month:** May and Oct 2026 (last asked 30 Oct 2026) | **Mentions:** 3 (May to Oct 2026) | **Difficulty:** hard

**Source:** a reported Roblox interview (Oct 2026). The full text of the question page was available. A listing card and a trend guide repeat the short form.

## Problem

Design the machine learning system that decides which games a Roblox user sees, and in what order. The prompt is open, and the interviewer may leave the exact screen up to you.

These inputs are available:

- the games that the user played before
- facts about each game
- signals from the user's friends
- what is popular right now
- how the user reacted to earlier recommendations

The interviewer cares more about a complete and well-ordered pipeline than about one screen design. Your answer should cover these parts:

1. the objective
2. candidate generation
3. feature choice and preprocessing
4. the model for each stage
5. training samples
6. the loss and its optimization
7. online serving
8. offline evaluation and A/B tests
9. feedback loops

Expect the interviewer to stop at each stage, from retrieval to ranking, and ask for detail. For every stage, be ready to name the target that it optimizes and the way you train it.

The prompt may start as a general recommendation system. The interviewer then narrows it to games, a home page, a search box or real-time ranking.

## Examples

The source gives no example.

The small data set below was made for this bank. It supports the playtime variant.

| Session | User | Game | Active minutes |
|---|---|---|---|
| s1 | U1 | G1 | 10 |
| s2 | U1 | G1 | 20 |
| s3 | U1 | G2 | 60 |
| s4 | U2 | G1 | 5 |
| s5 | U2 | G2 | 3 |

The average over sessions gives these values:

| Entity | Arithmetic | Average minutes per session |
|---|---|---|
| U1 | 90 / 3 | 30.0 |
| U2 | 8 / 2 | 4.0 |
| G1 | 35 / 3 | 11.7 |
| G2 | 63 / 2 | 31.5 |
| All sessions | 98 / 5 | 19.6 |

## Constraints

- **Time:** The round is a strict 60 minutes. Many candidates never reach deployment and monitoring.
- **Scale and latency:** The source states no traffic, catalog or latency numbers. Ask for them, and state your own if the interviewer has none.
- **Coverage:** Name serving and monitoring even when time is short. A complete but thin pass reads better than a missing stage.

## Variants

1. **Game recommendation system:** This is the base form.
2. **Real-time game recommendation:** The page must react to what the user and the platform are doing now.
3. **YouTube home page:** The same pipeline recommends videos on a home page.
4. **Search box recommendations:** The system suggests entries inside the search box.
5. **Recommendation system modeling:** The talk stays on models and training, with less infrastructure.
6. **Feature and objective focus:** You recommend games, and then cover features, preprocessing, the model, training samples, the loss, optimization, evaluation and A/B tests.
7. **Playtime focus:** You match users and games by lifetime average playtime. You also explain how play sessions become an average for each user and each game.
8. **ML fundamentals framing:** This form is a discussion and has no design drawing. You talk through a ranking pipeline, pick a model for every stage and describe the training of each model. The talk then moves to the parts of a Transformer, how each part is implemented and what it does. Question q048 covers that part in full.

## Follow-ups

The source reports these four:

1. Which model serves retrieval and which serves ranking, and how is each one trained?
2. What do you do for a brand new game, and for a user with very few interactions?
3. What exactly are the training objective and the loss?
4. What are the parts of a Transformer, and what is each one for?

These four were added for this bank. The source does not report them.

5. Friends play together, so how does that affect an A/B test?
6. How do you stop the system from rewarding idle time or very long sessions?
7. Offline metrics improved, but the online test is flat. What do you check?
8. You have 15 minutes left and have not reached serving. What do you say?

## Assumptions

The source leaves all of these points open, so every choice here is ours. None of the numbers is a published Roblox figure.

1. **Surface:** The surface is the home page, with rows of game cards. A "Continue" row holds games that the user already plays, and the other rows focus on discovery.
2. **Goal:** The business goal is long-term retention through games that users come back to. Click count is not the goal.
3. **Users:** There are 100 million daily active users.
4. **Requests:** Each user loads the home page 5 times a day. Each load returns 60 cards, and users see 40% of them.
5. **Peak load:** Peak traffic is 3 times the daily average.
6. **Catalog:** Creators have published 20 million games. About 500,000 are eligible, because they pass safety and quality checks and are either new or recently played.
7. **New games:** About 5,000 new games become eligible each day.
8. **Latency:** The server returns the page within 200 ms at p95.
9. **Freshness:** The user's own actions affect the next page load within seconds. Popularity counts are at most 1 minute old.
10. **Playtime:** It means active minutes. Idle time is removed, and minutes are capped at 60 for each game and day.
11. **Average playtime:** It means total active minutes divided by the number of finished sessions. Minutes per distinct player is a separate metric.
12. **Safety labels:** Another team supplies age ratings and policy decisions. This design must enforce them.
13. **Out of scope:** Ads, server matchmaking after the tap (q032) and the friend count service (q037) are out of scope.
