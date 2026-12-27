# g039: Highest-rated similar movie

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE, level L4, round tech screen (R1, 45 minutes), reported Oct 2026, mentions 1. Source: a reported Google interview (Oct 2026).

## Problem

You have k movies, and each movie has a numeric rating. You also get a list of similarity pairs, and each pair says two movies are similar. The report said n of the k movies appear in at least one pair, so the rest have no similar movie. Similarity carries through chains, so if A is similar to B and B is similar to C, then A and C are similar too. Given one query movie, return the highest-rated movie that is similar to it. The query movie itself does not count as an answer.

The interviewer left the input shape loose on purpose. The candidate was expected to ask about the query form, transitivity and whether the query movie may be returned. The round could start late, so the reporter advised getting a working baseline down early.

## Examples

The report gave no concrete data. The examples below are illustrative and match the tests.

```
ratings = [2.0, 3.5, 4.0, 1.0, 5.0]      # movie id -> rating
pairs   = [(0, 1), (1, 2), (3, 4)]

query 0 -> 2     (group {0, 1, 2}, and the best other movie is 2 with 4.0)
query 2 -> 1     (2 is excluded, so 1 with 3.5 wins)
query 3 -> 4
query 4 -> 3
```

```
ratings = [7.0], pairs = []
query 0 -> None  (no similar movie exists)
```

```
ratings = [5, 9, 9, 9], pairs = [(0, 3), (3, 2), (2, 1)]
query 0 -> 1     (three movies tie at 9, and the smaller id wins)
```

## Variants

1. **Baseline:** One query, solved with DFS or BFS over an adjacency list.
2. **Heap optimization:** Return the top k similar movies, best first, using a size-k min-heap.
3. **Union-find:** Answer many queries, and possibly accept new similarity pairs over time, by keeping each group's best movies at its root.
4. **Direct similarity only:** If similarity is not transitive, only direct neighbors of the query count.

## Follow-ups

1. The interviewer asked to optimize beyond DFS, and kept asking "can you optimize further?" after each answer.
2. The interviewer asked for another approach and phrased it as "how would you do it with DP?"
3. Explain when precomputing groups pays off for repeated queries.

## Assumptions

- Movies are ids 0 to k-1, and `ratings[i]` is the rating of movie i. A movie with no pairs forms a group of one.
- Similarity is symmetric and transitive, so the similar set is the connected component minus the query. Variant 4 drops transitivity.
- The query movie is never its own answer. If its group has no other movie, the answer is `None`.
- Ties on rating go to the smaller movie id, so every answer is unique.
- Self-pairs and duplicate pairs may appear, and they change nothing.
- Ratings may be any comparable number, including negative values and very large integers.
- For top k, the list is ordered best first and holds fewer than k movies when the group is small.
