# a148: Product search with filters at Amazon scale

**Kind:** system-design | **Topic:** ML system design | **Roles:** SDE | **Level:** L6 | **Round:** Bar Raiser round with a principal engineer, in a virtual onsite of five rounds | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** not tagged

**Source:** a reported Amazon interview (Aug 2026). The trend guide lists the same question with one mention, and its sample report is also from Aug 2026.

## Problem

Design the search system for a store with a catalog the size of Amazon's. A shopper types words, picks filters and gets a page of matching products. The shopper must be able to narrow the results by:

- keywords
- a price range
- a category
- a subcategory
- other filters that can be added later, such as brand, rating, fulfillment method and stock status

Your design should explain these areas:

1. Explain how you model a product and how you index it.
2. Explain the query API, including filters, sorting, paging and the counts shown next to each filter (facet counts).
3. Explain how price, stock and category changes reach the index when they happen all the time.
4. Explain how the system serves heavy traffic with low latency.
5. Explain ranking, caching, sharding, disaster recovery and monitoring.
6. Explain how the index stays consistent with the system that owns the product data.

## Examples

**Example 1 (from the source), one indexed document:**

| Field | Value |
|---|---|
| productId | P123 |
| skuId | S456 |
| title | wireless noise cancelling headphones |
| description | (left out in the source) |
| categoryPath | Electronics, Audio, Headphones |
| brand | ExampleBrand |
| price | 99.99 |
| currency | USD |
| rating | 4.6 |
| reviewCount | 1203 |
| inStock | true |
| fulfillment | FBA, Prime |
| popularityScore | 0.87 |
| updatedAt | 1730000000 |

**Example 2 (from the source), one query:** The request is `GET /search` with these parameters.

| Parameter | Value |
|---|---|
| q | headphones |
| category | Electronics |
| minPrice | 50 |
| maxPrice | 200 |
| brand | (left out in the source) |
| sort | (incomplete in the source, and it starts with "pr") |

The document in Example 1 matches the keyword, category and price parts of this query.

**Example 3 (mine), a facet count:** Four headphone products match the query. Two are from brand A, one is from B and one is from C. The shopper ticks brand A. The page now shows two products, but the brand list still shows A (2), B (1) and C (1), so the shopper can add another brand.

## Constraints

- **Scale:** The prompt says "Amazon scale" and gives no number of products, queries or updates.
- **Latency:** The prompt asks for low latency and gives no target.
- **Freshness:** The prompt says that price, stock and category change often. It gives no limit on delay.
- **Filters:** The set of filters must be easy to extend.
- **Time:** The same round also held several behavioral questions, a hand-written priority queue and a top-K question. Plan for a short discussion.

## Variants

- **Full system design:** This is the version in the Problem section. The source page expands the candidate's short description into this form.
- **Criteria search, as the candidate remembered it:** The interviewer asked how to implement search by criteria such as price, category and subcategory at Amazon scale. The candidate could not tell whether code was wanted. After a long talk the candidate wrote a few class outlines and no working code. The loop ended in a rejection, and no feedback was given.
- **Trend guide title:** The guide names only product search with price and category filters at Amazon scale.

## Follow-ups

No follow-up was recorded. I wrote these for practice:

1. A shopper filters for items under $50 and sees one at $55. How did that happen, and what do you do about it?
2. A dangerous product must disappear from search within seconds. How do you do that?
3. The catalog team moves a subcategory with 5 million products under a new parent. What happens?
4. A merchant team wants a new filter for "screen size" next week. What has to change?
5. Traffic is five times normal on a sale day. What do you turn off first?
6. A shopper goes to page 200. What does the system do?
7. An indexer bug wrote wrong prices for two hours. How do you recover?
8. How would you add semantic search?
9. Can you write the classes for the filters?

## Assumptions

- **Code or design:** The report leaves this open. I ask in the first minute. My default is a system design, with a small class sketch for the filters ready if the interviewer wants code.
- **Catalog size:** I assume 500 million SKU documents in the largest marketplace. Each marketplace has its own index.
- **Traffic:** I assume 1 billion search requests per day, with a peak of five times the average.
- **Updates:** I assume 160 million changes per day, with a peak of ten times the average.
- **Latency:** I assume a p99 of 200 ms at the service edge for the first page.
- **Freshness:** I assume that 99% of price and stock changes reach search within 60 seconds, and that urgent removals take effect within 5 seconds.
- **Document unit:** The sample holds both a product ID and a SKU ID. I index one document per SKU and show one result per product.
- **Price meaning:** I use the price of the featured offer, in the currency of the marketplace. Personal discounts, tax and shipping are outside the filter.
- **Filter logic:** Values inside one filter are combined with OR. Different filters are combined with AND.
- **Price limits:** Both ends of the price range are included.
- **Sort options:** I support relevance, price up, price down, rating and newest. The cut-off value in Example 2 is probably a price sort.
- **Out of scope:** Ads, autocomplete, checkout and image search are separate systems.
