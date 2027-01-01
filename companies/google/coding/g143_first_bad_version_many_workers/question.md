# g143: First bad version, then a working version that makes many checks at the same time

**Metadata:** kind coding, topic binary search on index and on answer, roles SWE, level not stated, round phone screen (Round 1), last asked Jun 2026, mentions 1, difficulty medium.

**Source:** a reported Google interview (Jun 2026). The page rates the frequency as a single report and tags the question with parallelism and concurrency. The base problem is LC 278. The page says that the interviewer graded the follow-up and treated the base problem as a warm-up.

## Problem

**Warm-up:** A product has versions numbered 1 to $n$. At some version a bug appeared, and every later version has the bug too. You can call `isBadVersion(v)`, which returns true when version $v$ is bad. Find the first bad version with as few calls as possible.

Write `first_bad_version(n, is_bad_version) -> int | None`.

**Graded part:** Each check is slow, and you have several workers that can run checks at the same time. Divide the versions into buckets and search with parallel processing. The source gives one example of such a design: check the edges of all buckets together to learn which bucket holds the change from good to bad, and then finish inside that bucket. You must write working code, and a sketch is not enough.

Write `first_bad_version_buckets(n, is_bad_version, workers) -> int | None` with real concurrency tools.

## Examples

The source gives no examples, so these are mine.

| n | First bad version (hidden) | Output |
|---|---|---|
| 5 | 4 | 4 |
| 1 | 1 | 1 |
| 10 | 1 | 1 |
| 10 | 10 | 10 |
| 10 | no bad version | `None` |

With $n = 800$ and 8 workers, the first round checks versions 100, 200, 300, 400, 500, 600, 700 and 800 at the same time.

## Constraints

- The source gives no limits. My tests go up to $n = 2^{31} - 1$ for the warm-up.
- A later version is never good once a version is bad.
- No function may check the same version twice in one search, and the tests count the checks. Never run more than `workers` checks at the same time.
- The source suggests practicing until you can write and run the parallel version in under 20 minutes. It says that a complete version with small bugs is better than an unfinished one.

## Variants

These are mine, for practice.

1. **One search in every bucket:** Each worker searches its own bucket from start to end, and you combine the results. Write `first_bad_version_all_buckets(n, is_bad_version, workers)`.
2. **All workers busy in every round:** Keep using all workers after the first round too. Write `first_bad_version_rounds(n, is_bad_version, workers)`.

## Follow-ups

The source asks for the first one. The others are mine.

1. What does your parallel design improve, and what does it make worse?
2. What is the smallest number of rounds that any design can reach with $k$ workers?
3. One check in a round takes ten times as long as the others. What would you do?
4. A check fails with a network error. What happens in your code?
5. Does a thread pool help in Python, given the global interpreter lock?

## Assumptions

- **No bad version:** The answer is `None`. The source does not say that a bad version must exist.
- **Arguments:** `n` and `workers` must be at least 1, or the call raises `ValueError`. When there are more workers than versions, the extra workers are not used.
- **The check:** `is_bad_version` is always right and is safe to call from several threads. The code does not look for answers that break the good-then-bad order.
- **A failed check:** An error raised inside `is_bad_version` reaches the caller.
- **A round:** It is a set of checks that run at the same time. It lasts as long as its slowest check.
