# l071: Machine learning search ranker

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE
- **Level:** Staff
- **Round:** Phone screen. The same call held two behavioral questions, one coding problem and this short design, and the report gives no minutes for each part.
- **Reported month:** Oct 2026
- **Difficulty:** The report gives no tag. The candidate said that the interview as a whole was not very hard.
- **Mentions:** 1. The trends report lists the same question with a count of 1.
- **Source:** a reported LinkedIn interview (Oct 2026)
- **Related entries:** l063 covers keyword search over posts, l068 covers learning or job recommendation, and l069 covers feed ranking. This entry covers ranking for a typed query.

## Problem

A user types a query, and an earlier step returns a set of candidate results. Design the machine learning system that gives each candidate a score and puts the candidates in order.

Your design must cover five areas:

1. **Features:** Name the signals you need about the query, the user, the candidate and the context. Explain where each signal comes from and how you prepare it.
2. **Model:** Choose a ranking model and the objective it optimizes. Decide whether one ranking stage is enough.
3. **Training:** Explain how you build training examples, what counts as a label, and how the training pipeline runs.
4. **Hosting:** Explain how you deploy the model and score live queries within limits on latency, throughput and reliability.
5. **Evaluation:** Explain how you test a model offline, and how you test it on live traffic.

## Examples

The source gives no worked example. These small cases were written for this bank with people search as the domain.

| Situation | Expected behavior |
|---|---|
| The query is a full name, and one match is a close connection of the searcher. | That person is ranked at or near the top. |
| The query is "data engineer chicago". | Results fit both the role and the place, and a popular profile that misses the role ranks lower. |
| A candidate at position 40 was never shown. | Training does not treat that candidate as a confirmed bad result. |
| The feature store is too slow to answer in time. | The user still gets a sensible order from a simpler ranker. |
| Three results have relevance grades 3, 0 and 2, in the order shown. | With gain 2^grade - 1, NDCG@3 is 8.5 / 8.893 = 0.956. |

## Constraints

- The source gives no search domain, traffic level or latency target. State your own business and scale assumptions before you design.
- Candidates arrive from retrieval, so this system owns only their order.
- The design must meet stated limits on latency, throughput and reliability.
- The design part shares the call with other questions, so give a complete outline early.

## Variants

- **Short form:** The interviewer's version, as the candidate reported it, is one line. It asks for a search ranker and names five parts to consider, which are the same five areas as in the Problem section.
- **Keyword form:** The trends report gives only a title and the keywords search and ML ranking.
- **Other variants:** The source reports none.

## Follow-ups

The candidate described the trade-off discussion in a reply to a reader:

1. What are the strengths and weaknesses of your baseline, seen as scalability against performance? The candidate said that the baseline mainly serves to gather data and check the hypothesis.
2. When you move to a more complex design, how do you trade latency against performance?

A reader then asked what gathering data with the baseline means, and the page shows no answer. The question is worth rehearsing:

3. Does the baseline's data collection address cold start, exposure bias, or a first analysis with a simple model?

The next questions were written for this bank as practice:

4. Clicks rise by 2% in the experiment, but successful searches stay flat. Do you launch?
5. Offline NDCG improves, but the online test shows no gain. What do you check?
6. A new member has no history, and a new profile has no engagement. How do you rank for them, and how do you rank them?
7. The latency budget is cut in half. What do you remove first?
8. How would you add a large language model to this system?
9. How do you find out whether the ranker treats groups of candidates unfairly?
10. What changes if the domain is job search or post search?

## Assumptions

Every number here is a choice made for this bank. None comes from the source or describes LinkedIn's real traffic.

1. **Domain:** The product is people search on a professional network. The answer lists what changes for jobs and posts.
2. **Traffic:** Users run 100 million searches a day, and peak traffic is 3 times the average.
3. **Candidates:** Retrieval returns up to 1,000 candidates for each query from an index of 1 billion profiles.
4. **Page size:** A page shows 10 results, and an average search shows 10 results.
5. **Latency:** The whole search returns within 200 ms at p95, measured at the server. Ranking gets 120 ms of that budget.
6. **Availability:** The search path is available 99.95% of the time. A simpler order is better than an error.
7. **Relevance:** A good result is one that satisfies the intent of the query. A click alone does not prove this.
8. **Goal metric:** A search succeeds when the user opens a profile and stays at least 15 seconds, or sends a message, a follow or a connection request, within 10 minutes.
9. **Personalization:** The ranker may use permitted profile fields, the connection graph and recent activity.
10. **Freshness:** A profile edit reaches the ranker within 10 minutes, and session signals within a few seconds.
11. **Privacy:** Blocked members and hidden profiles are hard filters. The model never decides them.
12. **Exploration:** The product allows small order changes on 1% of traffic to measure position bias.
13. **Out of scope:** Index building, spelling correction, typeahead and ads are left out. Retrieval recall is still measured, because the ranker cannot recover a missing candidate.
