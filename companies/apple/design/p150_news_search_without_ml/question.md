# p150: First version of news article search with no trained model

**Kind:** system-design | **Topic:** ML system design | **Roles:** MLE | **Level:** not stated | **Round:** phone screen and onsite system design | **Difficulty:** not stated | **Reported frequency:** single report | **Reported month:** Dec 2025 | **Mentions:** 1

**Source:** a reported Apple interview (Dec 2025). The page gives the task, the requirements, target numbers and a long sample answer. It does not list any follow-up as asked by an interviewer.

## Problem

Apple News has no search yet, and you design its first release. People type free text, such as "tesla earnings" or "wildfires california". The service answers with articles in ranked order. The articles come from tens of thousands of different publishers.

There is one twist. You have no trained model of any kind. You may not use a learned ranker, embeddings or a model that interprets the query. You must still launch something useful, built from classical text search and signals that you design by hand. The design should make it easy to add machine learning later.

The source says that Apple gives this question to ML engineers to check two things. Can you ship a sensible system when no model is available? Do you understand the search basics that every later ranker depends on?

**The first version must do this:**

1. Take in articles from publisher feeds and from internal editors. Each article has a title, a body, a publisher, a timestamp and topic tags.
2. Answer a text query with the matching articles, best first.
3. Return 10 results per page, up to about 1,000 results.
4. Let people find a new article a few minutes after it is published.
5. Filter by time window (past 24 hours or past week), category, language and region.

**Left out on purpose:** Five features come later: semantic search, spelling correction, suggestions while typing, personal results and ranking from click feedback. Name them as the places where machine learning would enter.

## Examples

The source gives the two queries above and no expected results. This small example is mine. The query is "tesla earnings".

| Article | Age | Text match | Expected place |
|---|---|---|---|
| A: "Tesla earnings beat forecast" from a known business publisher | 3 hours | good | first |
| B: A long analysis of Tesla earnings | 2 years | slightly better than A | below A |
| C: The same agency text as A on another site | 2 hours | same as A | folded into the entry for A |
| D: "TESLA!!! YOU WON'T BELIEVE THIS" | 1 hour | only one query word | near the bottom, or not shown |

## Constraints

These targets come from the source.

| Requirement | Target |
|---|---|
| Search latency | P95 below 200 ms, end to end |
| Freshness | A search finds a new article after 1 to 5 minutes |
| Availability | 99.9% |
| Scale | More than 10 million active articles, and 1,000 to 5,000 queries per second at peak |
| Quality | A sensible top 10 without any trained model |

## Variants

The source shows no variant.

## Follow-ups

These prompts follow the points that the source stresses. The wording is mine.

1. Why is matching the text not enough for news?
2. How do you choose the weights of your signals without training data?
3. How do you balance freshness against cost?
4. How do you handle the peak load?
5. What do you do with articles older than two years?
6. Which parts would machine learning replace first, and what must the first version record for that?

These are my own additions.

7. How do you judge quality before launch, when there are no clicks?
8. The same agency story appears on 200 sites. What does the user see?
9. A publisher retracts an article. How fast does it disappear?
10. A publisher learns your rules and writes titles to match them. What do you do?
11. A user types "californa wildfire". What happens in the first version?
12. How do you keep pages stable while new articles arrive?
13. What do you log, given Apple's position on privacy?

## Assumptions

Items 1 to 4 are planning figures from the source. The others are my choices.

1. **Corpus:** Publishers send 5 million articles per year, and two years stay active.
2. **Article size:** A title has about 100 bytes, a body about 5 KB and the metadata about 1 KB.
3. **Traffic:** There are 50 million daily users with 2 searches each.
4. **Bursts:** Breaking news can raise the intake to about 50 articles per second for a short time.
5. **Publishers:** There are 30,000 publishers.
6. **Access:** Every user may see every article. Paid articles show the title and summary only.
7. **Languages:** Each article has one language, and a search covers one language at a time.
8. **Retraction:** A retracted article must disappear at once, even if the index lags.
9. **Engine:** A Lucene-based engine such as OpenSearch or Elasticsearch is allowed.
10. **No trained model:** Fixed rules, word lists and weights chosen by people are allowed. Standard tools such as a stemmer are allowed too.
