# f041: Top-K search terms counted once per user

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged. **Round:** 45 minutes, stage not stated. **Difficulty:** untagged. **Reported month:** not shown (a trend guide dated May 2026 counts it once). **Mentions:** 1.

**Source:** a reported Snowflake interview. Only a two-sentence summary was available. It gives the goal and the rule that one user counts once per term. The input form, the function names, the examples and the tie rule are mine.

## Problem

A search service keeps a log of who searched for what. Each entry is a pair `(user, term)`.

The popularity of a term is the number of different users who searched it. When one user searches the same term many times, that user still adds only 1 to the popularity of the term. The same user can add 1 to each of several terms.

Return the `k` most popular terms across all users.

Write `top_search_terms(searches, k)`:

- `searches` is a collection of `(user, term)` pairs in any order.
- The result is a list of terms. The most popular term comes first, and terms with equal popularity go in ascending string order.
- When there are fewer than `k` different terms, return all of them.

## Examples

The source shows no example. All of these are mine.

| # | `searches` | `k` | Result | Reason |
|---|---|---|---|---|
| 1 | `(u1, snow), (u2, snow), (u1, rain), (u3, snow), (u2, rain), (u3, wind)` | 2 | `["snow", "rain"]` | `snow` has three users, `rain` has two and `wind` has one. |
| 2 | `(u1, cats), (u1, cats), (u1, cats), (u2, dogs), (u3, dogs)` | 1 | `["dogs"]` | `cats` has three searches but one user. `dogs` has two users. |
| 3 | `(u1, pear), (u2, fig), (u3, kiwi)` | 2 | `["fig", "kiwi"]` | All three terms have one user, so string order decides. |
| 4 | the searches of row 1 | 10 | `["snow", "rain", "wind"]` | Only three terms exist. |
| 5 | no searches | 3 | `[]` | There is nothing to rank. |

## Constraints

- The source gives no limits.
- For practice, plan for about $10^6$ searches, and expect `k` to be much smaller than the number of different terms.
- `k` is an integer of at least 1. Any other `k` raises `ValueError`.
- In the base problem, all the searches fit in memory.

## Variants

The source shows no variant. I wrote these six for practice, and the tests cover them. They all use the ranking rule of the base problem.

1. **Messy text:** `top_search_terms_normalized(searches, k)` treats `"Snow  Day"` and `" snow day "` as one term. Case and extra white space do not matter, and blank terms are ignored. The result shows the case-folded form with single spaces. Two different Unicode spellings of the same accented letter stay different.
2. **Little memory:** `top_search_terms_sorted_input(sorted_searches, k)` reads `(term, user)` pairs that arrive in ascending order, and equal pairs may repeat. It must not store all the terms or all the users. An item that breaks the order raises `ValueError`.
3. **Live stream:** `TrendingTerms(k)` has `record(user, term)` and `top()`. `top()` is called very often, possibly after every search.
4. **Recent searches only:** `RecentSearchTerms(window)` has `record(time, user, term)` and `top(k, now)`. Only searches of the last `window` seconds count. With a window of 10, a search at time 0 counts at time 9 and no longer counts at time 10.
5. **Many threads:** `ConcurrentSearchTerms()` has `record(user, term)` and `top(k)`. Many threads call both methods at once, and no user may be counted twice for a term.
6. **SQL:** `top_search_terms_sql(connection, k)` answers the base problem for a table `searches(user_id, term)` with one query. Rows with a NULL in either column are ignored.

## Follow-ups

The source shows no follow-up for this question. The same trend guide says that Snowflake interviewers often extend a coding problem with streaming input, several threads or a tight space limit. Variants 2, 3 and 5 practice those three. I wrote the questions below:

1. Can you avoid sorting all the terms? What changes when `k` is close to the number of terms?
2. The log does not fit in memory. How do you still get the exact answer?
3. The log is spread over many servers. Can each server send only its own top `k`?
4. One term is so popular that the machine that owns it cannot keep up. What do you do?
5. An answer that is slightly wrong is fine. How much memory can you save?
6. One person runs a script that searches a term from many accounts. How do you protect the ranking?
7. How would you test this function?

## Assumptions

1. **Input form:** The searches come as `(user, term)` pairs in one collection. An iterator also works, because one pass is enough.
2. **Ties:** Terms with equal popularity go in ascending string order, which compares Unicode code points. This rule also decides which tied term gets the last place, so the result is never longer than `k`.
3. **Output order:** The most popular term comes first. The result holds terms without their counts.
4. **Comparing terms:** The base problem compares terms exactly, so `"Snow"` and `"snow"` differ. An empty string is an ordinary term there. Only Variant 1 cleans the text.
5. **Comparing users:** Two user ids are the same when they are equal in Python, so `1` and `"1"` are different users.
6. **Bad `k`:** Zero, a negative number, a boolean or a non-integer raises `ValueError`. A `window` follows the same rule.
7. **Large `k`:** When `k` exceeds the number of different terms, the result holds all of them.
8. **Window edge:** A search at time `s` counts at time `now` while `now - s < window`. When a user repeats a term, the latest search decides how long that user counts.
9. **Clock:** Times are integers that never decrease across `record` and `top` calls. A smaller time raises `ValueError`, and an equal time is fine.
10. **Reads during writes:** In Variant 5, `top(k)` is exact when no `record` call runs at the same moment. When some do, each of them may or may not be included.
