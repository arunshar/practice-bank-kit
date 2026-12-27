# j019: Linked merchant records by shared fields and weights

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** SWE, MLE. **Level:** not tagged. **Round:** phone screen or technical screen. One listing says 45 minutes, and the trend guide says 60 minutes for this round. **Reported month:** Aug 2026, with a further sample report from Sep 2026. **Mentions:** 3. **Difficulty:** medium.

**Source:** a reported Stripe interview (Aug 2026). Only a short candidate summary, two listing summaries and some titles were available. The three parts, the field names and the weights come from them. The signatures, the score formula, the return shapes and all example data are ours.

## Problem

A payments platform wants to find merchants that may belong to the same owner. You get a list of merchant records and the id of one target merchant. Return the records that are linked to the target.

A record is a dictionary with an `id` and some text fields, such as `name`, `email` and `company`. A field may be missing. Ids are distinct. The parts build on each other, so finish and run each one before you start the next.

**Part 1: any field matches:** Two records are linked when they have the same email or the same merchant name. Write `linked_by_any_field(records, target_id, fields=("email", "name"))`. It returns the ids of the linked records.

**Part 2: confidence score:** Each field now has a weight. The score of two records is the total weight of the fields where they hold equal values. Two records are linked when their score is at least `threshold`. Write `linked_by_score(records, target_id, weights, threshold)`. It returns one `(id, score)` pair for each record that is linked directly to the target.

**Part 3: up to two hops:** A record can also reach the target through one record in between. Both links must meet the threshold. Write `linked_within_two_hops(records, target_id, weights, threshold)`. It returns one `(id, hops, score)` triple for each record at one or two hops.

- A direct link has `hops` 1 and keeps its Part 2 score.
- Any other result has `hops` 2. The score of a path is the lower of its two link scores, and the result keeps the best score over all of its paths.
- Each id appears once.

Every result is in input order and leaves out the target.

## Examples

The source shows no examples. All of these are ours.

| id | name | email | company |
|---|---|---|---|
| M1 | Acme | a@x.test | North |
| M2 | Acme Shop | a@x.test | North |
| M3 | Acme | c@x.test | North |
| M4 | Acme | d@x.test | West |
| M5 | Acme Shop | e@x.test | North |
| M6 | Bolt | e@x.test | West |
| M7 | (empty) | (missing) | North |

The target is `M1`. The weights are email 50, name 30 and company 20, and the threshold is 50.

**Example 1 (Part 1):** the result is `["M2", "M3", "M4"]`. M2 shares the email. M3 and M4 share the name.

**Example 2 (Part 2):** the result is `[("M2", 70), ("M3", 50)]`. M2 shares email and company. M3 shares name and company, and its score equals the threshold. M4 shares only the name, so its score of 30 is too low.

**Example 3 (Part 3):** the result is `[("M2", 1, 70), ("M3", 1, 50), ("M5", 2, 50)]`. M5 shares name and company with M2, so that link scores 50. The path M1, M2, M5 has the link scores 70 and 50, and the lower one is 50. M6 is three hops away, so it is left out.

## Constraints

The source states no limits. We plan for these:

- There can be up to about $10^5$ records.
- A call compares 1 to 8 fields.
- Many records can share one value, such as a common company name.
- Weights and the threshold are whole numbers of at least 1.
- The input must not be changed.

## Variants

Titles or summaries in the source name variants 1, 2 and 3. The exact rules in all of the variants are ours.

1. **Any number of hops:** `linked_transitively(records, target_id, weights, threshold)` follows chains of links of any length. It returns `(id, hops)` pairs, where `hops` is the smallest number of links. The example gives `[("M2", 1), ("M3", 1), ("M5", 2), ("M6", 3)]`.
2. **Exact metadata match:** An MLE phone screen used exact metadata matching in place of the weighted score. The summary was cut off after that point. `linked_by_all_fields(records, target_id, fields)` links a record only when every listed field is present and equal. With the fields name and company, the example gives `["M3"]`.
3. **All groups:** `link_groups(records, weights, threshold)` splits all records into groups that are joined by chains of links. The source only tags this idea. The example gives `[["M1", "M2", "M3", "M5", "M6"], ["M4"], ["M7"]]`.
4. **Exactly two hops:** `linked_at_exactly_two_hops(records, target_id, weights, threshold)` leaves out the direct links. The example gives `[("M5", 50)]`. A reader of the report asked which reading is right, and nobody answered.
5. **Product confidence:** `linked_within_two_hops_product(records, target_id, weights, threshold)` divides each link score by the sum of all weights, and it multiplies the two values on a path. It returns exact fractions. The example gives 7/10 for M2, 1/2 for M3 and 7/20 for M5.
6. **Records arrive over time:** `MerchantDirectory(weights, threshold)` has `add(record)` and `direct_links(target_id)`. The second method answers Part 2 for the records stored so far.

## Follow-ups

The first follow-up comes from the source. The others are ours.

1. What would you optimize or improve if this were production code?
2. A very common value, such as a shared company name, links thousands of unrelated merchants. What do you do?
3. How would you choose the weights and the threshold?
4. How would you handle values that are almost equal, such as different letter case or a typing error?
5. The records do not fit on one machine. What changes?
6. How would you test this code in the interview?

## Assumptions

1. **Score:** The score is the sum of the weights of the equal fields. The source says only that fields have weights and that a match has a confidence score.
2. **Threshold tie:** A score equal to the threshold is a link.
3. **Whole numbers:** Weights and the threshold are integers of at least 1, so sums are exact. Floats and booleans raise `ValueError`. A caller with weights such as 0.3 can pass 30.
4. **Two hops includes one hop:** Part 3 returns direct links and two-hop links. Variant 4 covers the other reading.
5. **Threshold per link:** In Part 3 and in every variant with chains, each single link must meet the threshold. The path score is not checked again. In Variant 5 the threshold still applies to link scores, not to the product.
6. **Direct wins:** A direct link keeps hops 1 and its own score, even when a two-hop path to the same record has a higher score.
7. **Missing values:** An absent key, `None` and the empty string all mean missing. A missing value equals nothing, including another missing value.
8. **Exact comparison:** Text is compared character by character, including case and spaces. A value in one field never matches a value in another field.
9. **Order:** Results follow input order. In `link_groups`, groups are ordered by their first record.
10. **Target:** The target is a record in the list, and it never appears in its own result. An unknown target raises `ValueError`.
11. **Bad records:** An id that is missing, empty, repeated or not a string raises `ValueError`. So does a compared field that holds something other than a string or `None`. Fields that are not compared are ignored.
12. **Bad field lists:** Field names must be distinct non-empty strings, and `id` is not allowed. An empty list, a list of more than 8 names, or one bare string raises `ValueError`.
13. **Directory:** A rejected record changes nothing. A repeated id raises `ValueError`.
