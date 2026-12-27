# d039: Customer review page for the engineering manager track

**Metadata:** kind system-design | topic ML system design | roles EM | level not stated | round phone screen and onsite system design, 60 minutes | reported Apr 2026 | difficulty medium | mentions 1 | reported frequency single report | source: a reported DoorDash interview (Apr 2026)

**Coverage note:** The source page gives the requirements, hints and four follow-up themes. It gives no examples, traffic figures or latency targets. The Assumptions section fills those gaps, and those choices were made for this bank.

## Problem

You are interviewing for an engineering manager role. Design the review page that DoorDash customers see for a restaurant or for one item.

1. **Display:** The page shows the reviews, the ratings and how the ratings are spread across the scores. A review combines text, a rating and media.
2. **Search and filters:** Customers can search the reviews. They can filter by date, rating, photo presence, helpfulness and language.
3. **Long lists:** The review list is split into pages or keeps loading as the customer scrolls.
4. **AI summary:** An optional section condenses the reviews into 2 to 3 sentences about the good and bad points. It is refreshed on a schedule. The report treats this as the newer part of the question.

The engineer version of this round goes deeper into infrastructure. This version gives more weight to product trade-offs and to team decisions. The interviewer looks at how you narrow the scope and which parts you hand to your team.

## Examples

The source gives no examples. The cases below were written for this bank to make the rules concrete.

| Case | Input | Expected behavior |
|---|---|---|
| Rating | Visible ratings are 5, 4 and 3 | The page shows a mean of 4.0 from 3 reviews |
| Spread | Visible ratings are 5, 5, 4 and 1 | The page shows two 5s, one 4, no 3s or 2s, one 1 and a mean of 3.75 |
| Filters | A customer picks rating 4, has photo and Spanish | Every listed review meets all three conditions |
| Next page | A new review arrives while a customer scrolls | The next page repeats no review that the customer has already seen |
| Opt out | An author removes a cited review from summarization | The old summary is hidden, and the review stays on the page |
| Search | A customer searches one store for "spicy noodles" | The page lists visible reviews of that store that match, with the best match first |
| Too few reviews | A store has 4 visible reviews | The page shows the reviews and no AI summary |
| Useful summary | Many reviews praise the noodles, and several report late or cold food | The summary states both points and links each one to supporting reviews |
| Removed review | A review that supports a summary point is taken down | The old summary is hidden until a new one passes its checks |

## Constraints

- The round lasts 60 minutes and is reported as both a phone screen and an onsite design round.
- A review must support text, a rating and media.
- The filters are date, rating, has photo, helpfulness and language.
- The summary is 2 to 3 sentences and is refreshed on a schedule.
- The source does not give traffic, storage size, latency targets or an exact refresh rule.
- The topic tags are search, ranking, LLM, caching and product design.

## Variants

1. **Engineer version (d029):** That question covers food reviews with likes and a credit for popular authors. It goes deeper into counters, repeated events and exact payment.
2. **Restaurant page or item page:** The prompt allows either subject. The source page shows no other variant.

## Follow-ups

**Reported themes:**

1. How large is the team that ships this? Name 3 to 5 roles, such as frontend, backend, search, ML platform and operations, and split the work between them.
2. What is the rollout plan? The source suggests internal use, then 1% of production, then a release by restaurant tier with a metric gate for each tier.
3. How do you measure success? The source names page engagement, conversion lift from the summary, complaint rate and the share of thumbs-up votes on summaries.
4. What does on-call look like? Cover an owner for each component, the escalation path and failed summary generation.

**Design hints on the source page:** These are suggestions to discuss. They are not requirements.

1. The page is read far more than it is written. Cache the rendered page in a CDN, include the newest review time in the cache key, and invalidate on a new or edited review.
2. Search with Elasticsearch or OpenSearch, sliced by restaurant and fed from Kafka topics for created and edited reviews.
3. Build summaries in an offline batch job over recent reviews. Store the restaurant, the text, the model version and the creation time. Refresh every N days or N new reviews.
4. Show the model version and the freshness of each summary.
5. Control model cost by tier. Refresh top restaurants daily, middle ones weekly and the long tail on demand. The source says that the interviewer in this round looks for this attention to cost.
6. Have people check summaries for top restaurants. Collect thumbs-up and thumbs-down votes on each summary, and use them to tune the model over time.
7. Do not let a summary quote a reviewer when the quote reveals personal information. Let each review opt out of summarization.

**Preparation tips on the source page:** Open with 2 to 3 questions about surfaces, languages and summary scope. Prepare a two-minute account of who builds what, the dependencies and a 90-day plan. Review cost-aware batching for language models.

**Practice questions written for this bank:**

1. Your team has one quarter. What do you ship first, and what do you cut?
2. When should a summary be regenerated, and what does that cost?
3. A restaurant says that its summary is false and is hurting sales. What happens next?
4. Would you buy or build the search engine, the moderation tool and the language model?
5. How should the page rank reviews, and how do you keep that fair to new restaurants?
6. Two senior engineers disagree about adding a separate search engine. How do you settle it?
7. How would the design change if customers could search reviews across all restaurants?

## Assumptions

Each item is a choice made for this bank. State your own version aloud in the interview and ask the interviewer to confirm it.

1. **Subject:** A review is about one store order. The author may tag items from that order. The item page is the store's review list filtered by an item tag, and it has no summary of its own in the first release.
2. **Who can write:** Only a customer with a completed order can write, and each order allows one review. The author can edit or delete it.
3. **Rating:** The rating is a whole number from 1 to 5. The text and media are optional.
4. **Media:** A review can hold up to 5 photos or one short video.
5. **Search scope:** Search covers the text and item tags of visible reviews within one store. Filters cover date, rating, has photo, helpfulness and language. Each customer can mark a review as helpful once, and the helpful filter keeps reviews with at least 3 such votes.
6. **Summary scope:** There is one shared summary per store and language, written as 2 to 3 sentences. It needs at least 20 visible reviews with text that have not opted out.
7. **Summary refresh:** A store becomes due after its reviews with text grow by 10 or by 10 percent, whichever is larger. The top 10,000 stores by views refresh at most once a day, the next 90,000 at most once a week, and the rest only after a customer views them. Removing or opting out a cited review hides the summary at once.
8. **Visibility:** Every review passes automatic checks before the public sees it. Unclear cases go to a person.
9. **Volume:** There are 7 million orders a day, and 5 percent of them get a review. The page gets 20 million views a day. These are round planning numbers and not DoorDash facts.
10. **Freshness:** Authors see their own review immediately. The public sees an approved review within about one minute.
11. **Latency:** The server answers the first page within 300 ms at p95. The page never waits for a language model.
12. **Team:** The team has 6 engineers, a product manager and a designer, and it has one quarter for the first release. A trust team owns moderation policy.
13. **Out of scope:** Credits for authors, driver reviews, personal summaries and item summaries are left out of the first release.
14. **Surfaces and languages:** The page serves the mobile apps and the web. The data model supports many languages, and the summary launches in English only.
15. **Stores:** There are 500,000 stores with a review page. This is a planning number.
16. **Search engine and cache:** The first release searches in the relational database and caches in Redis, with a CDN for media. A search engine fed by Kafka and a CDN page cache are the growth options.
