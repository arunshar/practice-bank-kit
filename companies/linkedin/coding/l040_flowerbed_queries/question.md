# l040: Can Place Flowers with many queries

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, first of two coding questions | **Reported month:** Sep 2026 | **Mentions:** 1 report, also listed in the trends report

**Source:** a reported LinkedIn interview (Sep 2026). The candidate wrote only one short summary: it was LeetCode 605 with many queries, and each query had to take $O(1)$ time. The full statement, the example and the limits below come from the source's own write-up. The candidate later said that they had forgotten the query format but that it was not hard, so the interviewer's exact version is not known. The second question of the same screen is l026.

## Problem

A flowerbed is a row of plots. The list `bed` describes it, where `1` marks a plot that already holds a flower and `0` marks an empty plot. Two flowers may never stand in neighboring plots, and the starting bed already obeys this rule.

You then receive many queries. Each query is one integer `n`. It asks whether at least `n` more flowers could be added to the starting bed without breaking the rule. A query is only a question, so it never changes the bed.

You may prepare something from the bed first. After that, each query must take $O(1)$ time.

Write these three pieces:

- `FlowerBed(bed)` prepares the object, and `FlowerBed.can_plant(n)` answers one query.
- `answer_queries(bed, queries)` returns a list with one boolean per query, in order.
- `solve_text(text)` reads the text format below and returns the output text.

The text input has three lines:

1. The first line holds `m` and `q`, which are the number of plots and the number of queries.
2. The second line holds the `m` plot values.
3. The third line holds the `q` query values.

The output has one line per query, and each line is `true` or `false`.

## Examples

This example comes from the source:

```text
input:
5 3
1 0 0 0 1
0 1 2

output:
true
true
false
```

These examples are mine:

```text
bed = [0],             queries = [0, 1, 2] -> [True, True, False]
bed = [0, 0, 0, 0, 0], queries = [3, 4]    -> [True, False]
bed = [1, 0, 0],       queries = [1, 2]    -> [True, False]
bed = [1, 0, 0, 1],    queries = [0, 1]    -> [True, False]
```

## Constraints

The source gives these limits:

- `m` and `q` are each between 1 and $2 \times 10^5$.
- Every plot value is 0 or 1, and the starting bed has no two neighboring ones.
- Every `n` is between 0 and $10^9$.

## Variants

1. **One query only:** Implement `can_place_flowers(bed, n)`, which is the original LeetCode 605. (The source names this problem as the starting point.)
2. **Queries on part of the bed:** Implement the class `RangeFlowerBed`. `RangeFlowerBed(bed)` prepares the object. `can_plant(start, end, n)` asks whether at least `n` flowers can be added when every new flower must stand in plots `start` to `end`, with both ends included. Each call must take $O(1)$ time. (This one is mine. The query format was forgotten, so this harder reading is possible.)

These are my examples for the second variant, with `bed = [1, 0, 0, 0, 0, 0, 1]`:

```text
can_plant(0, 6, 2) -> True
can_plant(0, 6, 3) -> False
can_plant(2, 4, 2) -> True
can_plant(3, 4, 2) -> False
can_plant(1, 1, 1) -> False     (the flower in plot 0 is a neighbor)
```

## Follow-ups

1. Can a query really take $O(1)$ time, or does the limit describe space? (A reader asked this under the source's report, and nobody answered.)
2. What changes when flowers are really planted and removed between queries? (mine)
3. How do you also return `n` plots to plant when the answer is true? (mine)
4. What changes when any two flowers need at least `k` empty plots between them? (mine)
5. The bed arrives as a stream that you can read only once. What do you store? (mine)

## Assumptions

- **Query format:** each query is a single integer `n` about the whole starting bed, as in the source's write-up. Variant 2 covers the harder reading.
- **Independent queries:** no query plants anything, so repeated queries give the same answer.
- **Meaning of at least:** the answer is true when exactly `n` flowers fit and no more. The query `n = 0` is true for every valid bed.
- **Ends of the bed:** plots 0 and `m - 1` have only one neighbor, and a missing neighbor never blocks a flower.
- **Touching rule:** two flowers with one empty plot between them are allowed.
- **Range variant:** existing flowers outside the range still count as neighbors, because they stay in the ground. A new flower at `start` is therefore blocked by a flower at `start - 1`. The range `start == end` holds one plot.
- **Invalid beds:** an empty bed, a value other than the integers 0 and 1 (a `bool` included), or two neighboring ones raises `ValueError`.
- **Invalid queries:** a negative `n`, or an `n` that is not an `int`, raises `ValueError`. So does a range index that is negative, too large or not an `int`, and so does `start > end`.
- **Size limits:** the code accepts larger beds and larger `n` than the source's limits. `answer_queries` returns an empty list when there are no queries.
- **Text format:** any whitespace may separate the numbers. Each number uses only the ASCII digits 0 to 9. `m` and `q` must be at least 1, and the number of values must match them exactly, or the function raises `ValueError`. The output has no newline at the end.
- **Caller's data:** no function changes the caller's list, and later edits to that list do not affect a prepared object.
