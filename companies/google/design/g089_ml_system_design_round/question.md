# g089: ML system design round (recommendation, chatbot, image classifier and related prompts)

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, SWE, RS | level L4 to L5 AI/ML loops, also L6 ML-focused loops | round onsite ML system design or tech screen, about 60 minutes | reported Jan to Mar 2026, Jul to Sep 2026, last asked Oct 2026 | mentions 4 (frequency rising, 4 in Aug to Oct 2026 against 1 before)

## The problem

Every MLE and AI/ML loop at L4 and L5 contains one ML system design round. The interviewer gives an open product prompt and expects you to turn it into a complete ML system. You frame the problem, choose labels and features, pick a baseline and a stronger model, design training and serving, and say how you will evaluate and monitor it.

The most common prompt is a large-scale recommender. Each user should receive a personalized list of content items when they open the app. You must define what a request carries and what the response returns. You must also name the objectives, such as click-through rate, watch time, conversion and long-term retention.

The design has to cover the full lifecycle. It collects, stores and processes user interactions, item metadata and context signals. It runs candidate generation, then ranking, then re-ranking. It serves at low latency and scales horizontally as users and items grow. It handles cold start, popularity bias, diversity, freshness, delayed feedback, and regular updates to models and features. It closes with offline evaluation, online experiments and monitoring of data quality, model quality and system health.

Interviewers push on five points in particular. These are the pipeline shape, feature engineering, the split between training and serving, cold start, and the trade-off between latency and accuracy.

## Examples as data

These numbers are illustrative targets for practice. The reports did not give exact figures.

| Prompt | Target load | Latency budget | Corpus |
|---|---|---|---|
| Video feed recommender | 500M daily users, about 350K peak QPS | 200 ms p99 end to end | 100M items |
| Leaf species classifier (mobile) | 5K peak QPS | 500 ms p99 including upload | K = 10,000 species, 5M labeled photos |
| Grounded enterprise chatbot | 100,000 users, about 50 peak QPS | first token under 2 s | 10M documents plus SQL tables |
| Short-video dedup | 5M new uploads per day | 1 s per upload, asynchronous | billions of existing videos |

A feed request might look like `{user_id: 42, surface: "home", device: "android", locale: "en-US", ts: 1730000000}`. The response might be `{items: [{id: 901, score: 0.83, reason: "similar_to_watched"}, ...], request_id: "r-77"}` with 20 to 50 items.

## Variants (all reported as prompts for this round)

1. Build a real-time recommender for an e-commerce, social or video platform.
2. Build a mobile app where a user photographs a leaf and the system returns one of K species. The expected design is retrieval followed by ranking. A single very wide softmax is the weak answer.
3. Build a chatbot that answers from a mix of structured and unstructured data. It should use retrieval-augmented generation, show citations and fall back safely.
4. Detect near-duplicate short videos across a library of billions.
5. Build an NLP clustering and category-expansion pipeline. Explain data preparation, the labeling strategy, model choice, evaluation, how new categories get added, and serving. A reported Google interview (Aug 2026) framed this as "how does YouTube recommendation work" with a focus on clustering text, followed by questions on serving.
6. Design a search agent over internal company documents. Then cut its cost and latency, scale it to 100,000 users, and defend the choice of agent framework.
7. Design a music recommender, compare alternatives, and then extend it into an agent powered by a large language model.
8. Design a watch-next video recommender. The interviewer goes deep on modeling and may ask you to write the training loss and the optimizer update.

## Follow-ups the interviewer drives

1. What is the traffic profile, the latency SLO and the freshness requirement?
2. Where does training data come from, how are labels defined, and how do you handle cold start?
3. How do the feature store, offline training, online serving and near-line updates fit together?
4. What baseline do you start with (logistic regression or GBDT), and what neural model replaces it? For recommendation, explain two-tower retrieval plus a ranker.
5. How do you scale? Cover sharding, embedding compression and quantization, and approximate nearest neighbor (ANN) or LSH retrieval.
6. How do you run it online? Cover A/B tests, holdback groups, counterfactual evaluation, and monitoring for drift, fairness and fallback.
7. Give several cold-start strategies, such as content embeddings, collaborative filtering and contextual bandits, and say when each one wins. Offering only collaborative filtering was marked shallow.
8. What fails? Cover stale features, training-serving skew, prediction drift, and recalibration after human appeals.
9. How do you trade latency against accuracy? Cover caching, a distilled student model, and near-line versus online inference.
10. For watch-next: write the training loss and explain why you chose it, and write the optimizer update rule.
11. For the leaf classifier: why retrieval plus re-ranking instead of a K-way softmax?
12. For the chatbot: how do you route structured questions to SQL and others to vector search, and what is the fallback policy?
13. For dedup: what does ANN cost against accuracy, how do you handle hot keys, and how does embedding size affect latency?
14. For NLP clustering: how do labels and evaluation connect to deployment, and how do you add a new category without retraining everything?

## Hints from the reports

- Interviewers mark down designs that cover only the happy path, so name monitoring and iteration out loud.
- The NLP clustering round rewards a full lifecycle more than model trivia.
- A candidate who stayed at block-diagram depth on watch-next did not pass. Be ready for formulas.
- Practice one six-part template (requirements, data, features, model, serving, monitoring) and walk any prompt through it in about 50 minutes.

## Preparation advice from the record

- Redraw the standard video recommendation pipeline from memory at least twice: candidate generation, two-tower retrieval, a light ranker, a heavy ranker and re-ranking. Repeat the exercise for ad ranking and for image search, because watching a walkthrough alone does not stick.
- Read the data and serving chapters of "Designing Machine Learning Systems" by Chip Huyen.
- For each domain (recommendation, chatbot, vision), prepare one numeric example with a target QPS, a model size and a latency budget.
- Rehearse the cold-start answer as three approaches, the case where each one wins, and how you would combine them.
- For the leaf classifier, the expected shape is a vision encoder, then an embedding, then ANN retrieval, then a re-ranker.
- For the chatbot, retrieval-augmented generation with citations is the minimum. Extra credit comes from routing structured questions to SQL, others to vector search, and from clear fallback policies.

## Related entries

- g090 and g091 are other reported ML design prompts.
- g080 describes the ML-focused L6 loop that has two ML design rounds.

## Assumptions

**Assumptions:**

- The primary prompt is the video feed recommender (variants 1, 7 and 8). The answer covers the other variants as short adaptations.
- The platform has 500M daily active users, 20 feed loads per user per day, and a 100M-item corpus that grows by 1M items per day.
- The latency SLO is 200 ms at p99 for the whole feed request, measured at the server.
- Freshness means a new item can be recommended within 15 minutes of upload, and a user's last few actions affect the next request.
- The north-star metric is long-term retention (7-day return rate). The model optimizes a weighted mix of click, satisfied watch time, and negative signals as short-term proxies.
- A "satisfied watch" is a watch of at least 50 percent of the video or at least 30 seconds, whichever is shorter.
- Logged implicit feedback is the main label source. Human raters provide a small quality and safety label set.
- Policy-violating content is removed by a separate trust and safety system. The recommender still applies a safety filter at re-ranking.
- The team owns a standard feature store, a batch compute platform, a streaming system and an ANN index service.
- Personalization uses only first-party, consented signals, and minors receive a restricted feature set.
