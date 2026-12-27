# m008: Friend recommendation on a user graph

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** SWE, MLE. **Level:** not stated. **Round:** onsite AI-enabled coding, 60 minutes. **Reported month:** Aug 2026, Sep 2026 and Oct 2026. **Mentions:** 5. **Difficulty:** medium.

**Source:** a reported Meta interview (Aug to Oct 2026). One source gives a summary of the three parts and shows no starter code. A second source gives a short candidate account plus a worked problem card with exact rules. The candidate did not confirm that the card's rules were the interview's rules.

## Problem

You receive a small codebase for a social network. A `User` object has an integer `id` and a set `friends` that holds other `User` objects. Friendship goes both ways.

**Part 1:** The helper `valid_recommend(user, candidate)` decides whether `candidate` may be suggested to `user`. It has a logic bug, so it approves people it should refuse. A person must never be suggested to themselves, and an existing friend must never be suggested again. Fix the helper.

**Part 2:** Write `random_recommend(user, users, k, rng)`. It returns `k` different valid people chosen at random from the list of all users. Also write `random_recommend_one(user, users, rng)`, which returns one person. An AI assistant may help here, and its code must fit the existing `User` interface.

**Part 3:** Write `top_k_mutual_friends(user, k)`. The score of a candidate is the number of friends that the candidate and `user` have in common. Return the `k` valid candidates with the highest scores, and state the running time.

## Examples

**Example 1 (from the source, for Part 3):** There are 6 users, the target is user 0, and `k` is 3.

```text
Friend pairs: 0-1, 0-2, 1-3, 2-3, 2-4
Answer: 3 4
```

User 3 shares friends 1 and 2 with user 0. User 4 shares only friend 2. User 5 shares nobody and is left out.

**Example 2 (mine, for Part 1):** The graph is the one in Example 1. The valid candidates for user 0 are 3, 4 and 5. Users 0, 1 and 2 are refused.

**Example 3 (mine, for Part 2):** The graph is the same. A call with `k = 2` returns two of the users 3, 4 and 5, and each pair is equally likely. A call with `k = 10` returns all three.

**Example 4 (mine, for ties):** The pairs are 0-1, 1-5, 1-3 and 1-4, the target is user 0, and `k` is 2. Users 3, 4 and 5 each share one friend with user 0, so the answer is 3 4.

## Constraints

- The number of users $n$ satisfies $1 \le n \le 100{,}000$.
- The number of friend pairs $m$ satisfies $0 \le m \le 1{,}500{,}000$.
- The target satisfies $0 \le target < n$, and the source card has $1 \le k \le n$.
- No user is their own friend. The same pair may appear more than once, and repeats have no effect.
- These limits come from the source card. They match the largest test suite in the September 2026 account, which had about 100,000 users and 1.5 million pairs.

## Variants

1. **Users and friend pairs as input (Sep 2026):** You receive the list of users and the list of friend pairs, and there are no linked objects. Three test suites run, and the largest makes running time a real limit. Write `build_users(n, pairs)` and `recommend_from_pairs(n, pairs, target, k)`. The source card also defines a text format. The first line is `n m target k`, and each of the next `m` lines is `u v`. The output is the chosen ids on one line with spaces between them, or an empty line when there are none. Write this as `answer_text_query(text)`, which returns the line.
2. **Your own strategy (Sep 2026):** The candidate chose how to recommend people. Friends of friends and popular users were the suggested ideas. Write `top_k_popular(user, users, k)`, which ranks valid candidates by their number of friends.
3. **Fill the list:** The source says to ask what happens when fewer than `k` people have a positive score. Write `top_k_with_fill(user, users, k)`, which adds valid people with a score of zero after the scored ones.

## Follow-ups

1. How would the score change if it also covered second-degree connections? The code form is `top_k_second_degree(user, k)`.
2. Compare mutual friends, Jaccard similarity and a lookup in graph embeddings. Give the rough cost of each one. The code form for Jaccard is `top_k_jaccard(user, k)`.
3. How would you check that the recommender is any good? The code form is `precision_recall_at_k(recommended, held_out, k)`.
4. One report says that the AI's code for Part 2 was too slow on several hundred thousand records, and the test kept failing. How would you make Part 2 fast?
5. (Mine) How would you serve recommendations for every user, when some users have a huge number of friends?

## Assumptions

- **Ties:** The smaller id comes first in every ranking. The source card states this for mutual friends, and I use it everywhere.
- **Zero scores:** `top_k_mutual_friends`, `recommend_from_pairs` and `top_k_jaccard` leave out candidates who share no friend. This follows the source card. `top_k_popular` may return a user who has no friends.
- **Short results:** Every function returns all the valid candidates it has when there are fewer than `k`.
- **Value of k:** The functions return an empty list for `k = 0` and raise `ValueError` for a negative `k`. A `k` above $n$ is allowed there. The text format accepts only $1 \le k \le n$.
- **Bad ids:** An id outside `0` to `n - 1` in a pair or as the target raises `ValueError`. A value of `n` below 1 also raises it.
- **Self-pairs:** The source says they do not occur. The code ignores a pair such as `2 2` if one appears.
- **Text input:** Tokens must be ASCII decimal digits, and there must be exactly `4 + 2m` of them. Any other input raises `ValueError`. The layout of line breaks is not checked.
- **Object identity:** Each person is exactly one `User` object. Friendship is stored on both sides. The list `users` holds each person once, and it includes the target.
- **Randomness:** The caller passes a `random.Random` object, so tests can fix the seed. Every valid set of `k` people is equally likely. The source gives two return shapes for Part 2, one user or `k` users, so both exist here. `random_recommend_one` returns `None` when nobody is valid.
- **Fill rule:** The zero-score people in Variant 3 are ranked by their number of friends, then by smaller id.
- **Second-degree rule:** The first key is the number of mutual friends. The second key counts the candidate's friends who are exactly two steps from the target. A candidate needs at least one of the two counts to be positive.
- **Jaccard rule:** The score is the number of shared friends divided by the number of people who are a friend of at least one of the two.
- **Evaluation rule:** Precision divides by `k`, even when the list is shorter. Recall is 0.0 when nothing was held out. A `k` below 1 or a repeated recommendation raises `ValueError`.
