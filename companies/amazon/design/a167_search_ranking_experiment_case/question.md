# a167: Search, ranking and experimentation case study

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Research Scientist (RS), MLE | **Level:** Applied Scientist L5 | **Round:** ML system design in the full loop (onsite), 60 minutes | **Reported:** Apr 2026 | **Mentions:** 1 | **Difficulty:** hard | **Frequency:** single report

**Source:** a reported Amazon interview (Apr 2026). It describes the round, the areas to cover and two recent prompts. It does not fix a business case, so the concrete product search version below is a practice version that I wrote.

## Problem

**What the source reports:** You design one ML system in a domain that the interviewer often picks. The two usual domains are search ranking and image generation for brand ads. The round is open, and depth counts for more than breadth. You are expected to cover:

- the ML stack: retrieval and candidate generation, ranking, re-ranking, business rules on top, and online evaluation
- offline metrics such as NDCG and mean reciprocal rank (MRR)
- online metrics such as click-through rate (CTR), conversion and the share of results that pass brand-safety checks
- an A/B test that network effects do not contaminate, which means that one group cannot change what the other group experiences
- for a generative system, how to score output quality against the prompt and how to check that a brand name is correct

**Practice version (mine):** You own ranking for the product search page of a large online store. A shopper types a query and sees a page of products. The current ranker mixes a keyword match score with product popularity. Shoppers with vague or unusual queries often leave without buying.

Design a better search ranking system, and then prove that it is better. Your answer should cover these areas:

1. Turn the business goal into an ML problem and choose what to optimize.
2. Find candidates in a catalog that is too large to score in full.
3. Rank the candidates. Explain the labels, the features, the baseline and the model.
4. Evaluate the ranker offline, and explain when offline results mislead.
5. Design the live A/B test, including the unit, metrics, sample size, duration and launch rule.
6. Serve the system within a latency limit, monitor it and retrain it safely.

## Examples

The source shows no examples. All three examples below are mine.

**Example 1, one ranked page:** The query is "waterproof hiking boots women". Grades run from 0 (irrelevant) to 3 (exact match).

| Position | Product | Grade |
|---|---|---|
| 1 | Waterproofing spray for boots | 1 |
| 2 | Women's waterproof hiking boot | 3 |
| 3 | Women's hiking boot, water resistant | 2 |

With gain 2^grade - 1 and a log2 discount, DCG@3 is 6.92. The ideal order gives 9.39, so NDCG@3 is 0.74.

**Example 2, position bias:** Shoppers look at position 1 every time and at position 5 in 30% of searches.

| Product | Position shown | Click rate |
|---|---|---|
| A | 1 | 0.12 |
| B | 5 | 0.06 |

The raw click rate favors A. Given that the shopper looked, B is clicked 0.06 / 0.30 = 0.20 of the time, so B is the more attractive product.

**Example 3, a broken experiment:** A test plans a 50/50 split. It records 5,010,000 users in control and 4,990,000 in treatment. The gap looks tiny, but the chi-square statistic is 40, so the split is almost certainly broken. Nobody should read the results yet.

**Example 4, a generated brand ad (mine, with an invented brand):** The advertiser is "Illumo". The brief asks for a desk lamp on a wooden table with the brand name at the top.

| Candidate image | Name as drawn | Text check |
|---|---|---|
| 1 | "Illumo" | pass |
| 2 | "Ilumo" | fail, one letter is missing |
| 3 | "IIIumo", with capital I in place of each lowercase l | may look right to a person, and must still fail |

## Constraints

The source gives a 60-minute round. One of its practice drills also uses a 250 ms latency budget. All other limits below are mine.

- The searchable catalog holds 200 million products.
- The store gets 300 million searches per day from 60 million daily searchers. Peak traffic is three times the average.
- About 150 million different people search in a two-week period.
- The search backend must answer within 250 ms at p99.
- Price and stock change all day, and a shopper must never be shown a wrong final price.
- The round lasts 60 minutes, and Leadership Principles questions may use part of it.

## Variants

### Named variant from the source: image generation for brand ads

The interviewer picks this domain in place of search. An advertiser gives a product and a short brief, and the system produces ad images. The source reports two recent prompts, restated here:

- A model produces images or text. How do you decide whether its output is good?
- An ad image must show a brand. How do you make sure that the brand's name is correct inside the picture?

The source also expects a 90-second answer to the brand question, with two rehearsed failures. In the first, a look-alike character replaces a letter of the brand name. In the second, retrieval finds nothing for a rare brand.

### Depth choices from the source

The interviewer wants one area taken about five levels deep. The source names offline evaluation, online experimentation and quality estimation as choices.

### Practice variants (mine)

1. **Search first:** The interviewer cares most about query understanding and retrieval for long or misspelled queries.
2. **Ranking first:** The candidates are given, and the whole round is about labels, bias, loss and features.
3. **Experimentation first:** A new ranker already exists. You must decide whether to launch it, using a live test.
4. **Conflicting results:** Offline NDCG went up, but the A/B test shows no change in purchases. You must explain why.

## Follow-ups

### From the source

These come from the report's follow-ups and preparation advice.

1. Why can a single-tower model, which reads the query and the item together, not do retrieval?
2. You compute some features ad hoc in the serving path. What goes wrong between training and serving, and how do you prevent it?
3. Draw the three-tier funnel from memory. Then derive the training loss of the two-tower retrieval model.
4. Why should the heavy ranker predict several outcomes and not only clicks?
5. Split a 250 ms latency budget across the funnel.
6. How do you remove position bias from click data?
7. Name your north star metric, your proxy metrics and your guardrails.
8. How do you use variance reduction (CUPED), holdout groups and a staged ramp?
9. Give one fix for each pitfall: interference between groups, novelty effect, primacy effect, differences between segments and sample ratio mismatch.
10. Define NDCG@k.
11. Give a five-minute pitch of a ranking system that you built or studied, in this order: framing, data and labels, retrieval, features, model, training, offline evaluation, online evaluation, serving.
12. How do you judge the quality of generated images or text?
13. How do you keep the brand name in a generated ad correct?
14. What do you do about a look-alike character in the name, and about a rare brand that retrieval misses?

### Practice follow-ups (mine)

1. How do you choose between purchases, revenue and clicks as the primary metric?
2. How many users do you need, and how long do you run the test?
3. The manager looks at the dashboard every day and wants to stop early. What do you do?
4. The treatment is better on purchases but 40 ms slower. Do you launch it?
5. How do you test a change that affects only 5% of queries?
6. How do two groups interfere when they compete for the same stock?
7. How do you rank a new product with no clicks?
8. How do you use a large language model in this system?
9. How do you know that the gain lasts after the test ends?

## Assumptions

The source leaves the business case and its numbers open. I resolve each point as follows.

1. **Which case:** I use product search as the main case, because it covers search, ranking and experimentation in one story. I treat brand-ad images as a separate variant.
2. **Scope:** I design organic results. Ads come from another system, and I only protect against harm to them.
3. **Goal:** The goal is that more shoppers find and buy something that they keep.
4. **Primary metric:** I use the share of searching users who buy through search within the test, net of cancellations. Returns arrive late, so I track them as a guardrail.
5. **Existing data:** Search logs with impressions, positions, clicks, carts and purchases exist. A small team can also grade query and product pairs.
6. **Identity:** Signed-in shoppers have a stable ID. Other shoppers have a device cookie.
7. **Language and region:** I start with one country and one language.
8. **Freshness:** Price and stock are checked again when the page is built, so the ranker may use slightly old values.
9. **Traffic, rates and costs:** All numbers in this file and in the answer are planning assumptions. They are not Amazon figures.
10. **North star:** The source suggests revenue or session length. Session length fits a store badly, so I use long-term revenue as the north star and purchase share to decide the test.
11. **Ad images:** They are generated before serving, an advertiser approves them, and no shopper waits for a model to draw.
12. **Brand material:** Each advertiser has a vetted record with the exact name, logo files and style rules.
