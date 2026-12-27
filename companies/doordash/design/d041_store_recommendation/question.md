# d041: Restaurant and store recommendation

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, RS, applied scientist, and SWE on an ML track | level not stated | round onsite system design, 60 minutes | difficulty medium | reported Nov 2026, also Jul 2026 | mentions 7 | reported frequency medium, although the source calls it the leading design prompt for MLE and applied scientist loops | source: a reported DoorDash interview (Nov 2026)

## Problem

A customer opens the DoorDash home page or looks through the stores nearby. Design the system that decides which restaurants, or which store items, this customer sees and in what order.

1. **Input:** The system receives the user, the context and sometimes a search query. The context includes place, time and the user's history.
2. **Two modes:** With a query, the results must match what the user asked for. Without one, the system helps the user discover something to order.
3. **Personal results:** Two users in the same place can get different lists.
4. **Several goals:** The list should lead to more orders and keep the expected delivery time low. It must also obey business rules, such as reserved ad slots and freshness.

The July version names the areas that the discussion should cover:

- **Requirements:** Decide what to optimize. The options are CTR, conversion, GMV, retention or a mix. Then name the hard limits, such as distance, opening hours, inventory, ETA and marketplace fairness.
- **Architecture:** Explain offline training, features that are nearly real time, online retrieval and online ranking. Show how the path handles high QPS at low latency.
- **Candidate generation:** Find hundreds of stores in a large set. Consider location filters, popularity, collaborative filtering, vector search and past preferences.
- **Ranking:** Choose features of the user, store and context, plus features that cross them. Compare GBDT, DNN, Wide and Deep, two-tower and learning-to-rank models.
- **Cold start:** Serve new users, new stores and users with little history. Balance exploring with exploiting.
- **Evaluation:** Choose offline metrics and A/B test metrics. Monitor quality, latency, bias and data drift.
- **Reliability:** Cover the feature store, model serving, caches, fallbacks, logging and the loop back into training.

## Examples

The source gives no examples. The cases below were written for this bank to make the rules concrete.

| Case | Situation | Expected behavior |
|---|---|---|
| Discovery | A returning user opens the home page at 7 pm with no query | The list mixes familiar stores with a few new ones that can deliver now |
| Query | The user searches for "pho" | Every organic result is relevant to pho, and personal taste only orders those results |
| Closed store | The user's favorite store closed ten minutes ago | The store is not offered as available, whatever its score |
| Two goals | Store A has p(order) 0.120 and ETA 45 min. Store B has 0.110 and 25 min | Either order can be right. You must state the rule that decides and explain how the business can change it |
| New store | A store joined yesterday and has no orders | It can still be retrieved, and it gets a limited share of exploration |
| Ranker outage | The ranking service times out | The user sees popular open stores nearby, and the page still loads |

## Constraints

- The full online path has a p99 budget of 100 to 200 ms.
- The catalog holds millions of items.
- Retrieval leaves hundreds to a few thousand candidates for each user.
- The ranker is retrained daily. The retrieval embeddings are retrained less often.
- The source gives no QPS figure.

## Variants

1. **Store list or item list:** The prompt may ask for restaurants, stores or individual store items. The number of items is far larger, and this changes the retrieval design.
2. **Home page version (Jul 2026):** This version ranks stores for the home page or for nearby browsing. It mentions no query and supplies the list of areas above.
3. **Paired rounds:** Recent MLE onsites may place this prompt beside a separate ML knowledge talk (d043) and an AI Code Craft round (d003). The July loop used a refund decision tree (d012) as its AI coding round.

## Follow-ups

1. How do you raise conversion and lower delivery time together?
2. Why not train one model with a joint loss?
3. How do you treat the long tail of new restaurants?
4. How does the delivery time stay current?
5. How do you test a new ranker without harming the marketplace?
6. How do you debug a drop in quality?

Interviewers tend to move toward infrastructure, such as the feature store, retrieval and online serving. Expect fewer questions about the inside of the model.

## Assumptions

The source leaves these points open. This bank makes the following choices.

1. **Main surface:** The answer ranks stores on the home page. Item ranking and search reuse the same pipeline, and the answer states what changes.
2. **Goal:** The primary metric is completed orders per user. Delivery time, cancellations and marketplace health are guardrails.
3. **Latency:** The target is 150 ms p99 at the server, which is the middle of the given range.
4. **Traffic:** 10 million daily users make 4 list requests each, and the peak is 10 times the average. These are invented planning numbers and not DoorDash figures.
5. **Catalog:** There are 1 million stores and 20 million items. About 2,000 stores can deliver to a dense urban address. These are also planning numbers.
6. **ETA source:** A separate ETA service or model exists. The ranker reads its estimate.
7. **Ads:** A separate auction fills the reserved slots. The recommender supplies calibrated predictions and enforces the page rules.
8. **Freshness:** Two meanings are possible. Operational state, such as open status and ETA, is at most about one minute old. Showing new stores is handled by the exploration budget.
9. **Label:** A positive is an order placed with a store within 24 hours of the impression. A later cancellation is predicted separately.
10. **Level:** No level is stated, so the answer describes several.
