# j019: Linked merchant records by shared fields and weights

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** SWE, MLE. **Level:** not tagged. **Round:** phone screen, 45 minutes. An older trend guide says 60 minutes for this round. **Reported month:** Nov 2026 (last asked 6 Nov 2026), with an earlier candidate report from Aug 2026. **Mentions:** 3. The page labels the frequency low and lists two related discussions, from Dec 2025 and Nov 2026. **Difficulty:** medium.

**Source:** a reported Stripe interview (Nov 2026). The page gives the user-record version in three parts, its sample data and the version for machine learning engineers. The merchant version in Variant 1 comes from a short candidate summary of Aug 2026. All function names, the return shapes, the error rules and the other variants are ours.

## Problem

You get a list of user records, and you must find the records that belong with one target user.

- `rows` is a list of dictionaries with `id`, `name`, `email` and `company`.
- `weights` maps each field to its weight. The weights are decimals that sum to 1.
- `threshold` is a number.
- `target_user_id` is the id of one record.

Compare two records field by field. A field counts 1 when the two values are equal and 0 when they differ. The similarity of the two records is the sum of weight times count over all fields. Two records are **linked** when their similarity is at least `threshold`.

**Part 1: direct links:** `directly_linked(rows, weights, threshold, target_user_id)` returns the ids of all records that are linked to the target.

**Part 2: one record in between:** `linked_through_one(rows, weights, threshold, target_user_id)` returns the direct links and also the records that are linked to one of the direct links.

**Part 3: the whole group:** `connected_records(rows, weights, threshold, target_user_id)` returns the full connected component of the target. It holds every record that a chain of links of any length joins to the target.

Each function returns ids in input order. Parts 1 and 2 leave out the target. Part 3 includes it, because the target is part of its own component.

## Examples

**Example 1 (data from the source):**

| id | name | email | company |
|---|---|---|---|
| 1 | Alice | alice@gmail.com | Stripe |
| 2 | Alicia | alice@gmail.com | Stripe |
| 3 | Alice | alice@yahoo.com | Google |
| 4 | Bob | bob@gmail.com | Stripe |

The weights are name 0.2, email 0.5 and company 0.3. The threshold is 0.5, and the target is 1.

The source shows no expected output. The rule gives these similarities with record 1: record 2 has 0.8, record 3 has 0.2 and record 4 has 0.3. So Part 1 returns `[2]`. Record 2 shares only the company with record 4 and nothing with record 3, so Part 2 also returns `[2]`, and Part 3 returns `[1, 2]`.

**Example 2 (ours):** Add two records to Example 1.

| id | name | email | company |
|---|---|---|---|
| 5 | Alicia | alicia@yahoo.com | Stripe |
| 6 | Ali | alicia@yahoo.com | Google |

Record 5 shares name and company with record 2, which is exactly 0.5. Record 6 shares the email with record 5, which is also 0.5.

| Part | Result |
|---|---|
| 1 | `[2]` |
| 2 | `[2, 5]` |
| 3 | `[1, 2, 5, 6]` |

**Example 3 (ours):** In Example 1 with the threshold 0.3 and the target 1, Part 1 returns `[2, 4]`.

## Constraints

The source states no limits. We plan for these:

- There can be up to about $10^5$ records.
- `weights` compares 1 to 8 fields.
- Many records can share one value, such as a common company name.
- The input must not be changed.

## Variants

The source reports Variants 1 and 2, and we chose their interfaces. Variants 3 to 7 are this bank's own practice versions.

1. **Merchants in another order:** A candidate report from Aug 2026 describes merchant records and three parts that grow in a different way. Its weights were used as a confidence score. Our version uses whole-number weights, string ids and these functions:
   - `linked_by_any_field(records, target_id, fields=("email", "name"))` links two records that share the email or the merchant name. It returns ids.
   - `linked_by_score(records, target_id, weights, threshold)` uses the weighted score. It returns one `(id, score)` pair for each direct link.
   - `linked_within_two_hops(records, target_id, weights, threshold)` returns one `(id, hops, score)` triple for each record at one or two hops. A direct link keeps its own score. The score of a two-hop path is the lower of its two link scores, and the result keeps the best path.
2. **Accounts of the same person (MLE phone screen):** Each account carries metadata. In the first two parts you compare the metadata of every pair, and two accounts with a matching field, such as the name, belong to the same person. The third part adds transitivity: if A matches B and B matches C, then all three belong together, even when A and C share nothing. Interviewers were patient, gave hints and wrote some setup code to speed up the testing.
   - Accounts look like `{"id": ..., "metadata": {...}}` in our version.
   - `same_person_pairs(accounts, fields=("name",))` returns each pair of ids with an equal value in at least one listed field.
   - `same_person_groups(accounts, fields=("name",))` returns all accounts in groups under the third rule.
   - `linked_by_all_fields(records, target_id, fields)` is a stricter reading on flat records. It links a record to the target only when every listed field is equal.
3. **Hop counts:** `linked_transitively(records, target_id, weights, threshold)` returns `(id, hops)` pairs for chains of any length, where `hops` is the smallest number of links.
4. **All groups:** `link_groups(records, weights, threshold)` splits all records into groups that are joined by chains of links.
5. **Exactly two hops:** `linked_at_exactly_two_hops(records, target_id, weights, threshold)` leaves out the direct links. A reader of the Aug 2026 report asked which reading is right, and nobody answered.
6. **Product confidence:** `linked_within_two_hops_product(records, target_id, weights, threshold)` divides each link score by the sum of all weights, and it multiplies the two values on a path. It returns exact fractions.
7. **Records arrive over time:** `MerchantDirectory(weights, threshold)` has `add(record)` and `direct_links(target_id)`. The second method answers `linked_by_score` for the records stored so far.

These merchant records serve as examples for Variants 1 and 3 to 7. The target is `M1`. The weights are email 50, name 30 and company 20, and the threshold is 50.

| id | name | email | company |
|---|---|---|---|
| M1 | Acme | a@x.test | North |
| M2 | Acme Shop | a@x.test | North |
| M3 | Acme | c@x.test | North |
| M4 | Acme | d@x.test | West |
| M5 | Acme Shop | e@x.test | North |
| M6 | Bolt | e@x.test | West |
| M7 | (empty) | (missing) | North |

| Call | Result |
|---|---|
| `linked_by_any_field` | `["M2", "M3", "M4"]` |
| `linked_by_score` | `[("M2", 70), ("M3", 50)]` |
| `linked_within_two_hops` | `[("M2", 1, 70), ("M3", 1, 50), ("M5", 2, 50)]` |
| `linked_by_all_fields` with name and company | `["M3"]` |
| `linked_transitively` | `[("M2", 1), ("M3", 1), ("M5", 2), ("M6", 3)]` |
| `link_groups` | `[["M1", "M2", "M3", "M5", "M6"], ["M4"], ["M7"]]` |
| `linked_at_exactly_two_hops` | `[("M5", 50)]` |
| `linked_within_two_hops_product` | 7/10 for M2, 1/2 for M3 and 7/20 for M5 |

For Variant 2, take the accounts A (Ann, ann@x.test), B (Ann, b@x.test), C (Cy, b@x.test), D (Dee, d@x.test) and E (no name, empty email). With the name alone, the only pair is A and B. With name and email, the pairs are `[("A", "B"), ("B", "C")]`, and the groups are `[["A", "B", "C"], ["D"], ["E"]]`.

## Follow-ups

The source says that interviewers check whether you model the links correctly and whether you avoid repeated similarity work. It also suggests that you explain when you would change your first simple version. We turned these points into Questions 1 and 2. A report from Aug 2026 gives Question 3, and the rest are ours.

1. Your first version compares pairs of records. Where does it repeat work, and when do you change it?
2. Which structure would you use for Part 3, and what are the trade-offs?
3. What would you optimize or improve if this were production code?
4. A very common value, such as a shared company name, links thousands of unrelated records. What do you do?
5. How would you choose the weights and the threshold?
6. How would you handle values that are almost equal, such as different letter case or a typing error?
7. The records do not fit on one machine. What changes?
8. How would you test this code in the interview?

## Assumptions

1. **Threshold tie:** A similarity equal to the threshold is a link. The source states this.
2. **Exact decimals:** A weight or threshold counts as the decimal number that Python prints for it, so 0.1 means exactly one tenth. Integers, floats, `Decimal` and `Fraction` values are accepted.
3. **Number ranges:** Each weight and the threshold must be above 0 and at most 1. The weights must sum to 1 within $10^{-9}$. Anything else raises `ValueError`, and so do booleans, text and values that are not finite. Rounded weights, such as three times 1/3, can add up to a little less than 1. They are then scaled up to a sum of exactly 1, so two fully equal records always reach a threshold of 1.
4. **Part 2 includes direct links:** The source says that it also includes the records behind one link. Every single link must meet the threshold on its own.
5. **User ids:** An id is an integer or a non-empty string, and ids are distinct. The ids `1` and `"1"` differ. This rule also holds for accounts in Variant 2.
6. **Missing values:** An absent key, `None` and the empty string all mean missing. A missing value equals nothing, including another missing value.
7. **Exact comparison:** Text is compared character by character, including case and spaces. A value in one field never matches a value in another field.
8. **Order:** Results follow input order. In functions that return groups, the groups are ordered by their first record.
9. **Target:** An unknown target raises `ValueError`. Only `connected_records` and the functions that return groups include the target.
10. **Bad rows:** A bad or repeated id raises `ValueError`. So does a compared field that holds something other than a string or `None`, and an account without a metadata dictionary. Fields that are not compared are ignored.
11. **Bad field lists:** Field names must be distinct non-empty strings, and `id` is not allowed. An empty list, a list of more than 8 names, or one bare string raises `ValueError`.
12. **Merchant functions:** They take string ids only. Their weights and threshold are integers of at least 1. Floats and booleans raise `ValueError`, and a caller with the weight 0.3 can pass 30.
13. **Path scores in Variants 1 and 6:** Each link must meet the threshold, and the path score is not checked again. A direct link keeps hops 1 and its own score, even when a two-hop path has a higher score.
14. **Directory:** A rejected record changes nothing. A repeated id raises `ValueError`.
