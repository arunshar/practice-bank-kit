# s058: Idempotent API endpoint with an Idempotency-Key header

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (Software Engineer), level untagged, round Hiring Event coding round opener (45 min), reported month untagged, mentions 1, difficulty medium, frequency single report.

**Source:** a reported Microsoft interview (month untagged). Only a short listing summary was available. It names the header and three things that the interviewer checks: how replays behave, what happens to retries while the first call still runs, and how old keys leave the store. The interviewer also hands over a spec sheet, and that sheet was not shown. The signatures, status codes and examples below are mine.

## Problem

A client sends a request that changes something, such as creating a payment. The network drops the answer, so the client sends the same request again. The server must not create a second payment.

The client marks every attempt of one operation with the same `Idempotency-Key` header value. Build the server side of this contract.

Write a class `IdempotentEndpoint(handler, ttl_seconds, wait_timeout, clock)`. The `handler` is the business logic that turns a `Request` into a `Response`. The class offers these operations.

- `handle(request)` returns a `Response`. Many threads may call it at the same time.
- `evict_expired()` removes every expired key and returns how many it removed.
- `len(endpoint)` returns how many keys are held now, including calls that still run.

`handle` must follow these rules.

1. The first request with a key runs the handler once and returns its response.
2. A later request with the same key and the same content returns the stored response without running the handler. It also carries the header `Idempotency-Replayed: true`.
3. A retry that arrives while the first call still runs must not start a second run. It waits up to `wait_timeout` seconds for the first outcome. After that it gets status 409 with a `Retry-After` header.
4. A finished key expires `ttl_seconds` after it finished. The next request with that key counts as new. Expired keys must not pile up in memory.
5. A missing or malformed key gets status 400. A key reused with different content gets status 422.

A `Request` has `client_id`, `method`, `path`, `body` (bytes) and `headers`. A `Response` has `status`, `body` (bytes) and `headers`.

## Examples

The source shows no examples. All of these are mine.

**Example 1 (one client, TTL 10 seconds, each run is instant):**

| Time | Key | Body | Status | Body returned | Replayed |
| --- | --- | --- | --- | --- | --- |
| 0 | k1 | 100 | 201 | payment-1 | no |
| 3 | k1 | 100 | 201 | payment-1 | yes |
| 4 | k1 | 250 | 422 | error text | no |
| 5 | k2 | 100 | 201 | payment-2 | no |
| 9 | k1 | 100 | 201 | payment-1 | yes |
| 10 | k1 | 100 | 201 | payment-3 | no |

The handler runs three times.

**Example 2 (retries during the first call):** One call with key `k1` is still running when eight retries arrive. All nine callers get the same status and body, and the handler runs once. The eight retries carry the replay header.

**Example 3 (a slow first call):** The TTL is 10 seconds, and the first call runs from time 0 to time 25. A retry at 34 gets the stored response. The key is gone at 35.

## Constraints

The source states none. I use these.

- A key has 1 to 255 visible ASCII characters after outer spaces and tabs are trimmed.
- `ttl_seconds` is positive and finite. `wait_timeout` is at least 0 and at most `threading.TIMEOUT_MAX`. Other values raise `ValueError` in the constructor.
- An empty `client_id` raises `ValueError`.
- A handler that raises an `Exception`, or returns something other than a `Response` with an integer status and a `bytes` body, gives status 500. A `KeyboardInterrupt` passes through, and the key is freed.
- Changing a returned response must not change the stored one.
- The clock never goes backward.
- Slow handlers for different keys must not block each other.

## Variants

The source shows none. I added two.

- **Variant A (do not wait):** A retry that finds the first call still running gets 409 at once. This is `wait_timeout = 0`.
- **Variant B (many servers and crashes):** Several server processes share one SQL database. Write `create_payment_once(conn, client_id, key, amount_cents, now, ttl_seconds)`. It must create at most one payment per live key, even when a process stops halfway through the call. The tables are in `PAYMENT_SCHEMA`. Return `(status, payment_id, replayed)`: `(201, id, False)` for a new payment, `(201, id, True)` for a retry, and `(422, None, False)` for a live key with another amount. An error leaves both tables unchanged. Raise `ValueError` for an empty client or key, an amount or TTL that is not positive, or a connection with an open transaction.

## Follow-ups

The source shows none. These are likely ones that I added.

1. What changes when the service runs on many servers?
2. The process crashes after the payment but before the key is saved. What does the client see?
3. The handler calls an outside payment provider, so one database transaction cannot cover it. What do you do?
4. Which outcomes should be stored: 2xx, 4xx, 5xx?
5. How do you choose the TTL?
6. Two JSON bodies differ only in spacing or field order. Are they the same request?
7. How do you limit memory when a client sends millions of new keys?
8. How would you test the concurrent cases?

## Assumptions

1. **Key scope:** A key belongs to one `client_id`, so two clients may use the same key text. An empty `client_id` raises `ValueError`, because authentication must fill it in.
2. **Same content:** Two requests match when method, path and raw body bytes are all equal. Other headers do not count.
3. **Different content:** The result is 422, also while the first call still runs. The stored outcome does not change.
4. **Stored outcomes:** Every status below 500 is stored and replayed. The source does not say what a failure does.
5. **Failures:** A status of 500 or more is not stored, and neither is an exception. An exception becomes status 500. I assume that a failed handler changed nothing, so a later retry may run it again.
6. **Waiters on a failure:** Retries that were already waiting get the same failed outcome with the replay header. They do not each run the handler again.
7. **TTL start and boundary:** Life starts when the first call finishes. A key that finished at time `f` is live while `now < f + ttl`, and it is expired at exactly `f + ttl`. A replay does not extend its life.
8. **Running calls:** They never expire, however long they take.
9. **Header rules:** The header name ignores case, and the value keeps case. Two copies of the header give 400.
10. **Storage:** The base problem keeps state in the memory of one process. Variant B covers shared storage.
11. **Nested calls:** A handler does not call the same endpoint again with its own key.
