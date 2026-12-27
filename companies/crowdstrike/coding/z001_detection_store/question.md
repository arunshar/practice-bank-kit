# z001: Detection store that hands out records by risk score

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Roles:** Senior Backend Engineer
- **Level:** Senior (taken from the role title)
- **Round:** phone screen
- **Reported month:** Oct 2026
- **Mentions:** 1

Source: a reported CrowdStrike interview (Oct 2026).

## Problem

Write a class `DetectionStore` that keeps detection records until a caller takes them out.

A `Detection` record has three fields:

- `unique_id` is a string that identifies the record.
- `risk_score` is an unsigned integer. The reported type is `unsigned long`.
- `data` is a string payload.

The store has two operations:

- `put(detection)` saves one record.
- `get_next()` picks the next record according to risk score, removes it from the store and returns it.

The reported interface is in C++. It names the operations `Put` and `GetNext`, and `GetNext` returns `std::unique_ptr<Detection>`. The Python practice code uses `put` and `get_next`.

The report leaves open the priority direction, the repeated ID rule, the tie rule and the empty store behavior. Ask about them before you code. The tests use the choices under Assumptions.

**Practice harness (from the source, not confirmed as part of the interview):** `run_operations(payload)` takes a JSON string with an `operations` array and returns a JSON array string. The array holds the result of every `get`, in order. A `put` adds nothing to it, and an empty store gives `null`.

The Python practice code also has `waiting_count()`, which returns how many records are waiting. This method is my addition.

## Examples

Examples 1 and 2 come from the source. Example 3 is mine. Its results depend on assumptions 2 and 3, so ask about those rules first.

**Example 1 (source):**

    input:  {"operations":[{"op":"put","detection":{"unique_id":"a","risk_score":3,"data":"low"}},{"op":"put","detection":{"unique_id":"b","risk_score":9,"data":"high"}},{"op":"get"},{"op":"get"},{"op":"get"}]}
    output: [{"unique_id":"b","risk_score":9,"data":"high"},{"unique_id":"a","risk_score":3,"data":"low"},null]

**Example 2 (source):**

    input:  {"operations":[{"op":"get"},{"op":"get"}]}
    output: [null,null]

**Example 3 (mine, repeated ID and tie):**

    put("a", 5, "old"), put("b", 5, "x"), put("a", 5, "new")
    get_next() -> ("b", 5, "x")
    get_next() -> ("a", 5, "new")
    get_next() -> None

## Constraints

The source calls these testing limits. They are not confirmed as part of the interview.

- $0 \le Q \le 200000$ operations.
- $0 \le$ `risk_score` $\le 2^{64} - 1$.
- `unique_id` is not empty and has at most 100 characters.
- `data` has at most 1000 characters.
- All input strings together have at most $10^7$ characters.

**Practice goal (mine):** Memory use should depend on the largest number of records that waited at one time. It should not keep growing when records are replaced or cancelled again and again.

## Variants

The source shows no variants. These two are my practice additions.

1. **Cancel by ID:** `CancellableDetectionStore` also has `cancel(unique_id)`. It removes the waiting record with that ID and returns `True`. It returns `False` when no such record is waiting.
2. **Several threads:** `BlockingDetectionStore` may be shared by many threads. It has `put`, `waiting_count` and `get_next(timeout=None)`. A call to `get_next` on an empty store waits for a record. With `timeout` in seconds, it returns `None` if no record arrives in time. A `timeout` of 0 does not wait. A negative or NaN `timeout` raises `ValueError`. An infinite `timeout` waits like `None`.

## Follow-ups

The source shows no follow-ups. These are likely questions that I wrote.

1. What changes if the lowest score must come out first?
2. What changes if a repeated ID must be rejected, or if both copies must be kept?
3. How do you keep memory under control when one record is replaced many times?
4. How would you make the store safe for many producers and consumers?
5. The store may hold at most `k` records and must drop the least urgent one. How do you do it?
6. How would you write this in C++, and why does `GetNext` return a `unique_ptr`?
7. What changes if risk scores are only integers from 0 to 100?
8. How would you keep the records if the process restarts?

## Assumptions

The first five come from the source as practice rules. They are not confirmed interview requirements. The others are mine.

1. A higher risk score comes out first.
2. A `put` with a `unique_id` that is still waiting replaces the waiting record, including its score and data.
3. Records with equal scores come out in the order their current versions were put. Every replacement counts as a new insertion, even when nothing changed.
4. `get_next` on an empty store returns `None`, which stands for a null smart pointer.
5. The base store serves a single thread.
6. After a record is taken out, a later `put` with the same ID is a new record.
7. `put` raises `ValueError` for an empty ID, a non-string ID or data, or a score that is not an integer in range. A `bool` does not count as an integer. A rejected `put` changes nothing.
8. The store does not check the length limits, because they are only testing limits.
9. A `Detection` cannot be changed after it is created, so a caller cannot change the score of a stored record.
10. `run_operations` raises `ValueError` for an unknown operation name.
