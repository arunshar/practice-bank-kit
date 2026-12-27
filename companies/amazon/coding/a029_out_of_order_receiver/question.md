# a029: Receiver for package ids that arrive out of order

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** untagged | **Round:** phone screen | **Reported month:** Aug 2026 | **Difficulty:** medium | **Frequency:** low, marked as new | **Mentions:** 2

**Source:** a reported Amazon interview (Aug 2026). The full question page was available.

## Problem

Packages carry integer ids that count up from 0. They can reach the receiver in any order. Build a class that supports two calls:

1. `receive_package(package_id)` records one arrival.
2. `query()` describes the state so far. It returns a pair `(prefix_end, missing)`.
   - `prefix_end` is the last id of the unbroken run of received ids that starts at 0.
   - `missing` lists every id that has not arrived, lies after that run, and is smaller than the largest id received so far.

Calls to the two methods can be mixed in any order. Write the class `PackageReceiver`.

## Examples

**Example 1 (from the source):**

```
receive_package(0)
receive_package(1)
receive_package(2)
receive_package(3)
receive_package(100)
query() -> (3, [4, 5, ..., 99])
```

The dots stand for every id in between, so the list holds 96 ids.

**Example 2 (added for this bank):**

```
receive_package(2)
query() -> (-1, [0, 1])
receive_package(0)
query() -> (0, [1])
receive_package(5)
query() -> (0, [1, 3, 4])
receive_package(1)
query() -> (2, [3, 4])
```

**Example 3 (added for this bank):** A new receiver answers `query() -> (-1, [])`.

## Constraints

The source gives no size limits. Work with these limits, which were chosen for this bank:

- There are up to $2 \times 10^5$ calls to `receive_package`.
- For `PackageReceiver`, ids are below $10^6$.
- An invalid id raises `ValueError`.

## Variants

1. **Largest id version (from the source):** One report describes the first returned value as the largest package id. The example contradicts that wording, because it returns 3 and not 100. Clarify the meaning first. To practice the other reading, add `query_with_largest()` to `PackageReceiver`. It returns `(largest_received, missing)`. Example 1 gives `(100, [4, 5, ..., 99])`.
2. **Sparse ids (built for this bank from the source follow-up):** Ids can now be as large as $10^{18}$, and most of the range may never arrive. Write `SparsePackageReceiver`.
   - It has the same `receive_package` and `query` calls.
   - It also has `missing_ranges()`, which returns the missing ids as inclusive pairs `(first, last)`. Each pair is as long as it can be, and the pairs are in increasing order. Example 1 gives `[(4, 99)]`.
   - Its memory must not grow when packages arrive in perfect order. The time of `query()` must depend on how many ids are missing, and not on how many have arrived.

## Follow-ups

The first follow-up comes from the source. The others were added for this bank as likely next questions.

1. How does storing intervals change the cost of an update and of a query when the id range is sparse?
2. What if one package never arrives and the stream never ends?
3. The missing list is too long for one response. What would you change?
4. Several threads call the receiver at once. What must be protected?
5. How would the receiver recover its state after a crash?

## Assumptions

The source tells the candidate to clarify the empty state, the order of the missing list, and whether ids after the first gap belong in it. It also suggests that duplicates have no effect.

- **First value:** It is the end of the run from 0, as in the source example.
- **Empty state:** `query()` returns `(-1, [])`, and `query_with_largest()` also returns `(-1, [])`. The source only suggests a starting prefix end of -1.
- **Id 0 has not arrived:** `prefix_end` is -1, and the missing list starts at 0.
- **Order of the missing list:** It is in increasing order.
- **Which ids are missing:** All gaps below the largest received id count, and not only the first gap. The largest id itself has arrived, so it is never in the list.
- **No gaps:** When the run from 0 reaches the largest id, the missing list is empty.
- **Touching ids:** Ids 4 and 5 are part of one run, because no integer lies between them. A single missing id `m` is reported as the range `(m, m)`.
- **Duplicates:** A repeated id has no effect and raises no error.
- **Valid ids:** An id is an integer that is 0 or larger. A negative id, a boolean or any other type raises `ValueError`, and the state does not change.
- **Returned lists:** Each call returns a new list, so a caller can change it without harming the receiver.
- **Total count:** The receiver does not know how many packages exist. It can only report gaps below the largest id that it has seen.
- **Threads:** The base class serves one thread.
