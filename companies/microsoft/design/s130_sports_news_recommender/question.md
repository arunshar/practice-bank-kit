# s130: Local sports news recommendations with question answering

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Machine Learning (AI Engineer) | **Level:** untagged | **Round:** round 3 of 3 | **Reported month:** Aug 2026, for an interview held between Apr and Jun 2026 | **Mentions:** 1 | **Frequency:** trend count 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Aug 2026). The candidate called this round the center of the loop. The title sounds like a recommender question, but the report says that the interviewer mostly tested practical use of large language models and retrieval.

## Problem

Design a service that gives sports fans news about the teams and places they care about. New sports articles arrive all day from publishers that the company trusts. The service has two user-facing features:

1. **Personal feed:** Each user gets a ranked list of articles. The ranking uses the user's location, the teams and athletes they follow, and what they have clicked and read.
2. **Question answering:** A user asks a question about the news in plain language, and a language model answers it from the articles.

Your design should cover five areas:

- **Content pipeline and indexes:** Explain how articles are collected, cleaned, deduplicated, split into chunks and updated. Explain how the keyword index, the metadata filters and the vector index are organized. Azure AI Search and Milvus are the two example products.
- **Recommendation and retrieval:** Explain how candidates are found, ranked and reranked. The signals are location, freshness, interests, behavior and article quality. Also explain how the answer feature gathers evidence and cites it.
- **Model strategy:** Say when prompting, retrieval or fine-tuning is the right tool. Choose models and serving by latency, throughput, cost and quality. Discuss quantization, distillation, caching, batching and streaming.
- **False answers and safety:** Reduce wrong facts, old facts and claims with no support. The report names six tools for this: source citations, a minimum confidence, refusing to answer, checking claims, red-team tests and moderating what the model writes.
- **Evaluation and operations:** Give offline and online metrics for retrieval, recommendation and answers. Monitor latency and cost. Handle traffic spikes in big games, index lag, corrected articles and service failures.

## Examples

The source gives no example. The two small cases below were made for this bank, and all names in them are invented.

**Feed case:** A user lives in Duluth, follows the Harbor Hawks and often reads hockey articles.

| Article | Age | Relation to the user | Expected treatment |
|---|---|---|---|
| Hawks win the final, from publisher P | 1 hour | followed team | It is shown near the top. |
| The same win, from publisher Q | 50 minutes | followed team, same event | It is grouped under the first article. |
| Duluth high school hockey result | 3 hours | local, liked sport | It is shown in the feed. |
| Hawks season preview | 8 months | followed team | It is not shown, because it is old. |

**Question case:**

| Question | Evidence in the index | Expected answer |
|---|---|---|
| "Who scored the winner for the Hawks last night?" | two articles name the same player | It names the player, cites both articles and shows their times. |
| "Is Lee injured?" | an article at 10:00 says yes, and its correction at 11:00 says no | It uses the corrected version only. |
| "Will the Hawks trade Lee?" | one article reports a rumor | It says that this is an unconfirmed report and cites it. |
| "Who won the 1931 city cup?" | nothing relevant | It says that the available articles do not answer this. |

## Constraints

- The source states no traffic, corpus, latency or cost numbers. It allows any reasonable scale, so state yours early.
- Content comes from trusted publishers only.
- Answers must be grounded in retrieved text and must carry citations.
- You must explain the main trade-offs.

## Variants

The source describes no variant. One listing names the task "Recommendation system for local sports teams" with the keywords recommendation and ranking, and it shows no problem text. It has the same month, so this bank treats it as the same question. If an interviewer asks for teams to follow, the item becomes a team. The answer covers that case briefly.

## Follow-ups

The first four come from the report:

1. Would you use a managed service such as Azure AI Search for vector retrieval, or run your own Milvus?
2. Would you fine-tune the model or use prompting?
3. How do you reduce latency and keep the quality? The report names quantization and distillation.
4. How do you reduce false model output? The report names retrieval, a verification layer and red-team style checks of the output.

These extra follow-ups come from the operations part of the problem:

5. What happens to traffic during a championship game?
6. What happens when the index falls behind?
7. A publisher corrects an article. How does every feature stop using the old text?
8. The model service is down. What does the user see?

## Assumptions

- **Scale:** The design assumes 5 million daily users, 60 million feed requests per day, 1 million questions per day and 50,000 new articles per day.
- **Latency:** The feed answers within 200 ms at p95. The first checked sentence of an answer appears within 2 seconds at p95.
- **Freshness:** A new article is searchable within 2 minutes at p95. A retracted article disappears within 10 seconds.
- **Rights:** Publisher contracts allow indexing, short excerpts and generated answers. Each article stores its own rights flags.
- **Local:** Local means the user's metro area. The article's place comes from its teams and venue, and the publisher's office does not count.
- **Location data:** The service uses a coarse location that the user allows or types in. It does not store a precise track.
- **Languages:** The first version is English only. The language is still stored on every chunk.
- **Live scores:** Articles are a poor source for a score that changes each minute. The design adds a licensed score feed if one exists. Without it, the service declines live-score questions and links to the newest article.
- **Out of scope:** Ads, betting tips, video and user comments are out of scope.
- **Time split:** Most of the interview time goes to retrieval, model choice and false answers, because the report says that these topics decided the round.
