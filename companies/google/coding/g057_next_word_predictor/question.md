# g057: Next-word predictor with O(1) prediction

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (useful for Research Scientist / Engineer prep), level L4, round onsite coding round 2 of 2, reported Sep 2026 (asked between Jul and Sep 2026), mentions 1. Source: a reported Google interview (Sep 2026).

## Problem

You are building a tiny language model that only looks one word back. The class has two operations.

The first operation, `process(words)`, receives one training sequence of words. For every adjacent pair `(word, next_word)` in that sequence, it adds one to the count of `next_word` following `word`.

The second operation, `predict(word)`, returns the follower that has appeared most often right after `word`. If `word` never appeared as a predecessor, it returns the empty string. When several followers share the top count, it returns the lexicographically smallest one.

The key requirement is speed at query time. Prediction must run in $O(1)$, so the class must keep the current best follower for each word up to date while it processes training data. The interviewer wanted all bookkeeping to happen inside `process`, and none of it inside `predict`.

## Input format (practice version)

The first line holds `q`, the number of commands. Each of the next `q` lines is either `process k w1 w2 ... wk` with `k >= 1`, or `predict word`. The program prints one line for each `predict` command, and that line is empty when there is no prediction.

## Examples

Example 1 input:

```
6
process 4 i love coding daily
process 3 i love music
predict i
predict love
predict coding
predict unknown
```

Example 1 output (the last line is empty):

```
love
coding
daily

```

The pair i to love occurs twice. The pairs love to coding and love to music each occur once, so coding wins the tie by lexicographic order. The word coding is followed once by daily. The word unknown was never seen, so the answer is empty.

## Variants

1. **Tie rule "keep the leader":** One practice convention keeps the current leader on a tie and replaces it only when another follower gets a strictly larger count. The answer is then the follower that first reached the top count.
2. **Cross-boundary pairs:** The interviewer may say that consecutive `process` calls form one continuous stream, so the last word of one sequence pairs with the first word of the next.
3. **Raw text input:** The training data may arrive as raw sentences, which raises tokenization questions such as case, punctuation and sentence breaks.

## Follow-ups

1. Why can a single comparison per update keep the leader correct?
2. Return the top `k` followers instead of only the best one.
3. Support removing a training sequence (counts can go down).
4. Handle a corpus too large for one machine's memory.
5. What should `predict` return for an unseen word in a real product?
6. How do you explain the design without confusing the interviewer? (The candidate called the stored leader a "cache", and the interviewer first thought the update happened during prediction.)

## Assumptions

**Assumptions:**

- Words are already tokenized, compared exactly as given, and case-sensitive. Raw text is handled only in the tokenization variant.
- Each `process` call is a separate sequence, so no pair spans two calls. Variant 2 turns this off with a flag.
- A sequence of length 1 adds no pairs, but it is still valid input.
- Ties break to the lexicographically smallest follower in the base problem, using Python string order.
- An unseen word, or a word that appeared only as the last word of sequences, returns the empty string.
- Hash operations count as expected $O(1)$. Hashing a word of length $L$ costs $O(L)$, which we treat as constant for bounded word length.
