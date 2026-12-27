# b114: Dynamic candidate count between retrieval and ranking

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE, RS | **Level:** senior or staff | **Round:** onsite system design or onsite research, 60 min | **Reported month:** Jan 2026 | **Difficulty:** hard | **Mentions:** 1

**Source:** a reported ByteDance interview (Jan 2026)

## Problem

A recommendation system works in stages. Retrieval collects many candidate items cheaply, and a heavier ranking model then scores a smaller set of them. The number of candidates that retrieval passes to ranking is called K.

Many systems use one fixed value of K for all traffic. Design a model or a system that picks K separately for each request.

The prompt is open, and the interviewer expects you to lead the framing. Cover these topics:

1. **Goal metric:** Say how you would know that a chosen K is right. One example is how much of what retrieval sends survives into the top N of the ranker.
2. **Model output:** Decide whether a model predicts K itself, or predicts for each item the chance that ranking selects it and then derives K.
3. **Features:** Cover the query (how unclear the intent is, user state), the session (engagement so far), retrieval signals (candidate diversity, the margin of the top score) and the system (the current budget of the ranking stage).
4. **Trade-offs:** A dynamic K can save compute on confident requests and spend it on ambiguous ones. It also adds complexity and can cause metric regressions that spread through later stages.

A full answer should also cover these points, which are my additions:

5. State what the system optimizes, and what limits it.
6. Explain where the training labels come from, because each request is served with only one K.
7. Show how the decision is served, and what happens when the ranking service is under heavy load.
8. Show how you would prove that the dynamic policy beats a fixed K.

## Examples

The source shows no example. This small illustration is mine, and its numbers are invented.

| Request | Situation | Fixed policy | Possible dynamic policy |
|---|---|---|---|
| A | A regular user with narrow, stable interests | K = 1,000 | K = 500 |
| B | A user with broad interests and weak retrieval scores | K = 1,000 | K = 1,500 |

Both policies rank 2,000 candidates in total. The question is whether the second split gives better pages for the same compute.

## Constraints

The report gives a 60 minute slot. It gives no scale, no latency target, no compute budget and no allowed range for K. Ask about each of them. The Assumptions section holds the values that the answer uses.

## Variants

The report names three solution directions. Each one can be asked as its own version of the question:

- **Direct prediction of K:** A model regresses K for each request.
- **Survival probability and threshold:** A model predicts the chance that each candidate survives into the top N of the ranker. K is the number of candidates above a threshold, and online A/B tests tune the threshold.
- **Joint training:** Retrieval and ranking are trained together with a learned routing layer. The layer outputs the candidate set and a budget weighted by confidence.

These practice variants are mine:

- The goal is reversed, so the system must cut compute while quality stays the same.
- The system picks a separate count for each retrieval source, and the counts add up to K.
- The ranker scores candidates in chunks, and the system decides after each chunk whether to stop.
- The system has a light pre-ranking stage, so it must choose two cutoffs together.
- The surface is ads, where a missed candidate also changes the auction price.

## Follow-ups

answer.md covers each of these in the same order. Numbers 1 to 9 are likely follow-ups that I wrote. Numbers 10 to 16 come from points that the report raises.

1. Why is a simple score threshold not enough?
2. How do you get a label for a K that was never served?
3. The ranker's own scores say that a larger K is always better. Do you trust them?
4. What happens to K during a sudden traffic spike?
5. How do you run a fair A/B test when both arms share the same ranking cluster?
6. Does a smaller K hurt new items, new creators or less active users?
7. What must change when the ranking team ships a new model?
8. Would you use reinforcement learning here?
9. Can you save retrieval cost as well as ranking cost?
10. I do not believe that you can predict K directly. What is your fallback?
11. How do you know that the chosen K is right? Compare downstream recall@N, precision@K and the hit rate per session.
12. What happens to K if the probabilities are badly calibrated, and how do you fix them?
13. A dynamic K makes ranking latency variable. How do you protect the latency SLA?
14. What do you log, how often do you retrain, and how do you roll out a new policy?
15. Give your A/B plan in one paragraph.
16. In a stack of retrieval, ranking and re-ranking, which stage owns which trade-off?

## Assumptions

Each open point is resolved with a stated choice. All numbers are assumptions for the exercise.

- **Objective:** The system maximizes page value under a fixed compute budget. The reversed goal uses the same machinery with a different target.
- **Top N:** The ranker passes its best N = 100 candidates to re-ranking.
- **Recall@N:** This is the share of the ranker's full-depth top N that is among the K candidates. The report's wording can also be read as the share of the K candidates that survive, which is precision@K.
- **Meaning of K:** K is the number of candidates that the heavy ranker scores for one request.
- **Candidate pool:** Retrieval returns up to 2,400 merged candidates in one agreed order, and K keeps the first K of them.
- **Range of K:** K_min is 200 and K_max is 2,400. A policy that picks from fixed steps uses 200, 400, 600, 800, 1,200, 1,600 or 2,400. A policy that counts candidates rounds up to a multiple of 200, which is one ranker batch.
- **Current system:** The fixed policy uses K = 1,000 for every request.
- **Traffic:** The feed gets 100,000 requests per second at peak and 50,000 on average.
- **Page size:** One request returns 10 items.
- **Latency:** The whole request has a server p99 target of 200 ms, and ranking gets 70 ms of it.
- **Decision overhead:** Choosing K may add at most 3 ms.
- **Ranker speed:** One GPU scores 100,000 candidates per second, and the cluster runs at 60% utilization at peak.
- **Compute goal:** The dynamic policy targets a mean K of 700 at peak with no loss of quality. This is a goal to test, and it is not a measured result.
- **Retraining:** The models retrain weekly, as the report suggests. The calibration map is refit daily, and a new ranker forces a new model.
- **Safety filters:** Policy and eligibility filters always run, whatever K is.
