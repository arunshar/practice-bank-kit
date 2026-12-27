# f050: Virtual warehouse: maximum revenue in K minutes

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level not stated, round 45-minute coding round (the stage is not stated), reported month not stated, difficulty easy, 1 mention, reported frequency single report.

**Source:** a reported Snowflake interview (month not stated). Only a two-sentence summary was available. The examples, the limits and the function signatures are mine. A trend guide dated May 2026 has two one-line rows for this family, with 1 mention each, and it lists the revenue question among the new ones of January to April 2026.

## Problem

A virtual warehouse supports `n` types of query, numbered from 0. One run of type `i` earns `revenue[i]` and keeps the warehouse busy for `duration[i]` minutes. The warehouse runs one query at a time.

You have a window of `k` minutes. You must commit to one query type for the whole window, and you repeat it as many times as it fits. Return the type you choose and the total revenue it earns.

```python
def best_single_type(revenue: Sequence[int], duration: Sequence[int], k: int) -> tuple[int, int]: ...
```

## Examples

The source shows no examples. All of these are mine.

| `revenue` | `duration` | `k` | Result | Reason |
| --- | --- | --- | --- | --- |
| `[10, 7, 4]` | `[6, 4, 3]` | 12 | `(1, 21)` | The totals are 20, 21 and 16. |
| `[9, 10]` | `[4, 5]` | 5 | `(1, 10)` | Each type fits once, and type 1 earns more. |
| `[6, 3]` | `[4, 2]` | 8 | `(0, 12)` | Both types earn 12, and the lower number wins. |
| `[5]` | `[10]` | 10 | `(0, 5)` | The run ends exactly when the window ends. |
| `[5]` | `[10]` | 9 | `(-1, 0)` | No complete run fits. |

## Constraints

- The source gives no limits, so ask for them.
- This bank assumes `n` up to 100,000 and `k` up to $10^{9}$ for the base problem.
- Revenues are integers of at least 0. Durations are integers of at least 1. The window `k` is an integer of at least 0.
- For Variant 2, this bank assumes `n` up to 200 and `k` up to 10,000.

## Variants

**Variant 1: best revenue per minute:** One guide row only says to maximize the revenue per unit of time. There is no window. Return the type that earns the most per minute.

```python
def best_rate_type(revenue: Sequence[int], duration: Sequence[int]) -> int: ...
```

With `revenue = [10, 7, 4]` and `duration = [6, 4, 3]`, the answer is type 1. With `[9, 10]` and `[4, 5]`, the answer is type 0.

**Variant 2: each query at most once:** Only the title is known, so the rules here are the standard form. Each entry is now one query that can run at most once. Choose a set of queries whose total duration is at most `k`. Return the largest total revenue and the chosen positions.

```python
def best_each_once(revenue: Sequence[int], duration: Sequence[int], k: int) -> tuple[int, list[int]]: ...
```

With `revenue = [10, 7, 4]`, `duration = [6, 4, 3]` and `k = 11`, the answer is `(17, [0, 1])`.

The same list of titles also has a single-type profit question. I treat it as the base problem.

## Follow-ups

The source lists no follow-ups for this question. The guide says that Snowflake interviewers often add streaming input, several threads or constant space to any coding question. The list below is mine and covers those three.

1. The warehouse may now mix types freely and repeat any of them. What is the largest total revenue? Can `k` be very large?

   ```python
   def best_any_mix(revenue: Sequence[int], duration: Sequence[int], k: int) -> int: ...
   ```

   With `revenue = [10, 7, 4]`, `duration = [6, 4, 3]` and `k = 11`, the answer is 18.
2. Many users ask the base question about the same types with different windows. Answer every window from 0 to `max_k`.

   ```python
   def best_for_every_window(revenue: Sequence[int], duration: Sequence[int], max_k: int) -> list[tuple[int, int]]: ...
   ```
3. The query types arrive as a stream that is too long to store. What changes?
4. How would you split the work over several threads or machines?
5. The warehouse has `m` clusters that run at the same time. What changes in the base problem and in Variant 2?
6. What if a run that is cut off at the end of the window earns a share of its revenue?

## Assumptions

- Only complete runs earn revenue. A run that ends exactly at minute `k` is complete.
- Runs follow each other with no gap and no start-up time.
- If several types reach the same best total, the lowest number wins. The same rule holds for Variant 1 and for Follow-up 2.
- If no type fits, or if there are no types, the base result is `(-1, 0)`. A type with revenue 0 that fits is a real choice, so `([0], [1], 5)` gives `(0, 0)`.
- `best_rate_type` returns `-1` when there are no types.
- In Variant 2 the positions are returned in ascending order. If several sets reach the best total, any one of them is accepted. A set may include a query with revenue 0.
- A zero-minute query is rejected, because it could run without end.
- All inputs are integers. `ValueError` is raised for lists of different lengths, a negative revenue, a duration below 1, a negative window, or a value that is not an integer. A Boolean does not count as an integer here.
