# b111: Short-video recommendation system

**Metadata:** kind ml-system-design | topic ML system design | roles SWE | level untagged | round onsite system design | reported Aug 2026 | mentions 2 | difficulty hard

**Source:** a reported ByteDance interview (Aug 2026). One record gives the full question, and a second record gives only a short summary that is cut off at the end.

## Problem

A person opens a short-video app and starts to swipe. Design the system that decides which videos this person sees, and in which order. The feed must be personal, and it must react to what the person just did.

The system must meet these requirements:

1. **Find candidates from many places:** Several retrieval sources run at the same time. They cover behavior shared with similar users, content tags or embeddings, creators the person follows, popular videos as a fallback, and exploration for items with little data. The results are merged, and duplicates are removed.
2. **Reduce the pool cheaply:** A light first ranking stage cuts thousands of candidates to hundreds. A two-tower model is one accepted choice.
3. **Rank the rest carefully:** A heavier model estimates the chance that the person finishes the video, likes it, comments on it and follows its creator. You must explain how these estimates become one score.
4. **Shape the final list:** Rules outside the model prevent long runs from one creator, keep the topics varied, and hold back some traffic for exploration.
5. **Handle new videos:** A new video starts from its content features and gets a controlled amount of early exposure. The system corrects its estimate after the first few hundred impressions.
6. **Handle new users:** A new person has only rough profile signals. The first few dozen videos they watch must therefore count heavily.
7. **React to recent behavior:** Recent actions move through a streaming path, and the next results reflect the latest swipes.
8. **Build honest training data:** Every feature must hold the value it had when the prediction was made. No information from the future may leak into training.
9. **Evaluate the result:** Use ranking metrics offline and A/B tests online. Judge a change by viewing time and retention as well as click-through rate.

Be ready to draw the full path, give a candidate count and a latency budget for each stage, and go deep on any single stage.

## Examples

The source gives no example. The two cases below were written for this bank, so use them to test your own design.

**Case 1, one request:**

```text
user:            u1, 18 months on the app, follows creators c1 and c2
last actions:    finished v10 (cooking), liked v11 (cooking), skipped v12 (dance) after 1.2 s
already seen:    v10, v11, v12, v13
candidates:      co-watch source -> v13, v20, v21
                 content source  -> v20, v22, v23
                 followed source -> v30 (c1), v31 (c1), v32 (c1)
                 popular source  -> v40, v41
                 explore source  -> v50 (uploaded 20 minutes ago, 12 impressions)
page size:       8
```

A correct design can say which candidates are removed, which source gets the credit for v20, what happens to the three videos from c1, and what gives v50 a chance.

**Case 2, one training feature:**

```text
09:59:58.000   u1 likes video v11 on the phone (event time)
10:00:00.000   the ranker scores video v20 for user u1
10:00:03.000   v20 starts to play
10:00:07.000   the like of v11 reaches the online feature store
10:00:31.000   v20 is finished
```

A correct design can say what value the feature "likes by u1 in the last 5 minutes" must have in the training row for v20.

## Constraints

- Each retrieval source returns hundreds to thousands of candidates.
- The first ranking stage takes thousands of candidates in and passes hundreds on.
- The early estimate of a new video must be updated after a few hundred impressions.
- A new user is described mostly by their first few dozen videos.
- The source states no traffic, catalog size, latency target or hardware. The candidate must ask, or choose numbers and say them aloud.

## Variants

The source records no variant. The two records describe the same four-stage system with the same requirements.

## Follow-ups

The source lists no separate follow-up questions. It names four topics for deeper discussion, and it suggests several practice tasks. They are restated here as questions.

**Topics for deeper discussion:**

1. How do you treat cold start for new videos, new creators and new users?
2. How do you prove that a training feature matches what the model saw at prediction time?
3. How does an action reach the next request in real time?
4. How do you evaluate a change online?

**Practice questions built from the source's hints:**

5. How many candidates does each source supply, and where are duplicates removed?
6. Why do you need two ranking stages? What does each one cost, and how much quality does it add?
7. Where do the weights of the objectives come from? Are they a product decision, a result of experiments, or something the model learns?
8. How much traffic goes to exploration, and who pays for it?
9. Offline results look excellent and production results are poor. How can timestamps cause this?
10. What goes wrong when the system optimizes only clicks?
11. Draw the four stages with candidate counts, latency budgets and an owner for duplicate removal at each boundary. Then follow one swipe from the phone to the next request.
12. Plan the launch for one new user and one new creator. State the exploration share, the success metrics and the safety guardrails.
13. Write an A/B scorecard that covers viewing time, retention, diversity, creator health and latency. Mark each metric as an objective or a guardrail.

## Assumptions

The source leaves these points open. Each one is settled here with a stated choice, and all numbers are practice values that do not describe the real product.

- **Traffic:** The app has 100 million daily users and 300 million monthly users. One daily user views 120 videos, at about 30 seconds each.
- **Page size:** One request returns 8 videos. The client asks for the next page when 3 videos are left.
- **Peak:** The peak is 3 times the average, and the serving path is sized for 60,000 requests per second.
- **Catalog:** Creators upload 10 million videos per day. About 100 million videos are active in the retrieval index at one time.
- **Latency:** The server answers in 200 ms at p99. Prefetching hides most of this from the user.
- **Freshness:** An action is visible to the online features within 5 seconds at p95. The client also sends its newest actions inside the next feed request.
- **Click in a full-screen feed:** Videos play automatically, so there is no real click. This entry treats "played for at least 2 seconds" as the click-through signal.
- **Completion:** A video counts as finished when the person watches at least 95% of its length.
- **Scope:** The entry covers the recommendation path. Video encoding, the CDN, advertising, search and live streams are outside it.
- **Moderation:** A separate system decides whether a video breaks policy. This design must obey its decision at every stage.
- **Privacy:** User data stays in the user's home region. Accounts of minors use a stricter policy.
- **Level:** The reports carry no level tag, so the answer describes what each level should show.
- **Round length:** The reports give no length for this question. The plan assumes 60 minutes.
