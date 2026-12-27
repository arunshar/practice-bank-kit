# t008: Revenue tracker with referrals

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding (length not shown) | **Reported:** Sep 2026 (last asked 19 Sep 2026) | **Mentions:** 6

**Source:** a reported Databricks interview (Sep 2026). The full page was available. It gives the three base methods, three examples, a short test and four follow-ups. The two follow-up method names `get_referral_levels` and `get_revenue_n_levels` also come from it. The other names below are ours.

## Problem

Build an in-memory class `RevenueSystem` that keeps customers, the revenue of each one, and who referred whom.

- `insert(revenue) -> int` adds a customer and returns a new id. Ids start at 0 and go up by 1.
- `insert(revenue, referrer_id) -> int` adds a customer whom an existing customer referred. The new customer's revenue is also added to the referrer's total. The call returns the new id.
- `get_lowest_k_by_total_revenue(k, min_total_revenue) -> Set[int]` looks only at customers whose total is at least `min_total_revenue`. It returns the ids of the `k` customers with the lowest totals among them, or all of them when fewer than `k` qualify. When two totals are equal, the smaller id comes first.

A customer's total is their own revenue plus the own revenue of each customer that they referred directly. Suppose A refers B, and B refers C. Then A gets credit for B, and A gets no credit for C.

Write two small helpers as well. We added them so that the tests can check totals and order.

- `get_total_revenue(customer_id) -> int` returns one total.
- `lowest_k_in_order(k, min_total_revenue) -> List[int]` returns the same ids as the set query, sorted by total and then by id.

## Examples

Examples 1 to 4 come from the source.

1. Five inserts and one query:

   | Call | Returns | Totals afterward |
   |---|---|---|
   | `insert(300)` | 0 | 0: 300 |
   | `insert(200)` | 1 | 1: 200 |
   | `insert(100, 0)` | 2 | 2: 100, and 0 rises to 400 |
   | `insert(150, 0)` | 3 | 3: 150, and 0 rises to 550 |
   | `insert(50, 2)` | 4 | 4: 50, 2 rises to 150, and 0 stays at 550 |

   `get_lowest_k_by_total_revenue(3, 100)` returns `{2, 3, 1}`, with totals 150, 150 and 200. Customer 4 has only 50, so it does not qualify.
2. `insert(100)` returns 0 and `insert(200, 0)` returns 1, so the totals are 300 and 200. A query with `k=10` and minimum 150 returns `{1, 0}`. A query with `k=5` and minimum 500 returns the empty set.
3. `insert(100)` runs three times. A query with `k=2` and minimum 50 returns `{0, 1}`, because all totals tie.
4. The inserts are `insert(300)`, `insert(100, 0)`, `insert(150, 0)` and `insert(50, 1)`. A query with `k=3` and minimum 100 returns `{0, 1, 2}`. A query with `k=5` and minimum 1000 returns the empty set. In a separate system, `insert(300)` and then `insert(200, 0)` give the totals 500 and 200.

Example 5 is ours. After the calls in example 1, `lowest_k_in_order(3, 100)` returns `[2, 3, 1]`.

## Constraints

- The source gives no size limits. Aim for a design that handles many inserts mixed with many queries.
- Revenue is an integer of at least 0, and `k` is an integer of at least 0.
- A referrer must already exist when the new customer is inserted.
- An invalid argument raises `ValueError`, and a failed insert leaves the system unchanged.
- All data stays in memory, and one thread uses the system.

## Variants

1. **Account credits:** This wording is also reported as "bank reference" and "Referral Credit Tracker". Opening an account can name a referrer, and the referrer receives the same credit amount. A query asks for `k` accounts that meet a credit threshold. The extension also gives credit to indirect referrers. The report leaves the order of the results and the exact threshold comparison open, so ask about both. Write `ReferralCreditTracker(indirect=False, highest_first=False, inclusive=True)` with these methods:
   - `create_account(credit, referrer_id=None) -> int`
   - `get_credit(account_id) -> int`
   - `get_k_accounts(k, threshold) -> List[int]`, which returns ids in ranking order
2. **Many inserts, few queries:** The interviewer changes the load so that thousands of inserts arrive for each query. Write `WriteHeavyRevenueSystem` with the same methods and the same answers as `RevenueSystem`.
3. **Discussion-first phone screen:** The interviewer can spend about the first 30 minutes on ways to answer the lowest-k query and on their trade-offs. Code is allowed only after that, and the best version is expected directly. The multi-level follow-up may arrive as late as minute 45. You should then settle its meaning and trace an example aloud, even when no time is left to code. Some screens keep that follow-up as discussion only. They ask for its complexity and for tuning toward many reads or many writes.

## Follow-ups

1. **A live top-k list:** How do you keep a list of k customers correct right after each insert? Write `LiveKBoard(k, min_total_revenue=0, highest_first=False)` with `insert(revenue, referrer_id=None) -> int` and `current() -> List[int]`, best first. Totals count direct referrals only.
2. **Multi-level credit:** Now A also gets credit for C when A refers B and B refers C. Write `MultiLevelRevenueSystem(max_levels=None)` with the same methods as `RevenueSystem`. `None` gives credit to everyone above the new customer, and a number limits how many of them get it. Also write `subtree_totals(revenues, referrers) -> List[int]`. It computes every unlimited total at once from two lists, where `referrers[i]` is an id smaller than `i` or `None`.
3. **Referrals by generation:** Add `get_referral_levels(customer_id) -> List[List[int]]` to `RevenueSystem`. The first inner list holds the direct referrals, the second holds their referrals, and so on. The customer is not in the result.
4. **Revenue down to N levels:** Add `get_revenue_n_levels(customer_id, n) -> int` to `RevenueSystem`. It counts the customer's own revenue and the revenue of referrals at most `n` generations below.

## Assumptions

- **Set or sorted list:** The source asks for sorted results but declares a set, and a set has no order. The main method returns a set that holds the right ids, and `lowest_k_in_order` returns the order.
- **Threshold:** It is inclusive, so a total equal to the minimum qualifies. Any integer is allowed as a minimum, including a negative one.
- **Ties:** The smaller id wins, also when the highest totals come first.
- **Size of k:** `k` has no upper limit, `k = 0` gives an empty result, and a negative `k` raises `ValueError`.
- **Unknown ids:** Every method raises `ValueError`. The source's sample code instead returns an empty list from the generation query and 0 from the N-level query.
- **Revenue values:** Zero is allowed. A negative amount, a non-integer or a boolean raises `ValueError`. Revenue is set once, at insert time.
- **Referrer:** It is fixed at insert time and is always an earlier customer, so no cycles can form.
- **Levels:** Level 1 means direct referrals. `n = 0` counts only the customer, and `n = 1` equals the base total.
- **Order inside a generation:** Ids are in increasing order.
- **Meaning of "top k":** The source uses the phrase for the lowest totals. `LiveKBoard` shows the lowest totals by default and the highest ones on request.
- **Credits variant:** The defaults are lowest credit first and an inclusive threshold, which match the base problem.
