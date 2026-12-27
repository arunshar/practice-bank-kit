# s058 solution: Idempotent API endpoint with an Idempotency-Key header

**Clarifying questions:**

1. What does the spec sheet say about a reused key with a different body? I assume 422.
2. Should a retry wait for a running first call, or fail fast with 409? I support both through one timeout.
3. Are failures stored? I store every status below 500, and I free the key after a 5xx or an exception.
4. Does the TTL start at arrival or at completion, and does a replay extend it? I start at completion and never extend.
5. Is a key global or per client? I scope it per client, so one client can never read the stored response of another.
6. Is there one process or many? I start with one process and then move the state to a database.

**Brute force:**

Append every finished call to a list. For each request, scan the list for a live entry with the same client and key. Hold one global lock during the scan and the handler. A request costs $O(n)$ for $n$ stored calls. The large lock also makes a slow payment block every other client.

**Optimal approach:**

Each key is a small state machine with three states: absent, running and finished. The key insight is that the running state must be saved before the handler starts. If the code only saves finished results, two retries can both find nothing and both run.

1. Validate the header and hash the method, path and body into a fingerprint.
2. Take a lock. Drop expired keys, look up `(client_id, key)`, and insert a running record if nothing is there. The lookup and the insert share one critical section, so exactly one thread becomes the owner.
3. Release the lock. The owner runs the handler outside the lock, so other keys are free to proceed.
4. The owner takes the lock again, saves the outcome, and sets the event of the record. A 5xx removes the key.
5. Any other thread compares the fingerprint first. It then waits on the event and returns a copy of the outcome.

Eviction uses a queue of `(expiry, identity)` pairs. The TTL is constant and the clock never goes backward, so keys expire in the order in which they finish. The oldest key is therefore at the front, and no heap is needed. A running call is not in the queue, so it cannot be evicted.

**Why it is optimal:**

Any solution must read the whole key and body at least once, because a change in one unread byte could change the answer. That gives a lower bound of $\Omega(L)$ for a request of $L$ bytes. The lookup adds expected $O(1)$ time. Each finished key enters the queue once and leaves it once, so eviction adds amortized $O(1)$ per request.

**Complexity:**

- **Time:** `handle` takes expected $O(L)$ time plus the handler or the wait. Eviction is amortized $O(1)$, although one request can pay for $k$ expired keys at once.
- **Space:** The store takes $O(m + R)$ space, where $m$ is the number of live and running keys and $R$ is the total size of their stored responses. The fingerprint is 32 bytes for any body size.

**Variants:**

- **Variant A (do not wait):** Set `wait_timeout = 0`. The event wait returns at once, and the retry gets 409 with a `Retry-After` header. This keeps server threads free, but the client must retry again.
- **Variant B (many servers and crashes):** `create_payment_once` writes the payment and the key in one transaction. A crash before the commit leaves neither row. A crash after the commit leaves both, and the retry gets the stored payment. In SQLite, `BEGIN IMMEDIATE` lets one writer in at a time, so the check and the insert cannot interleave.
- **Cleanup in Variant B:** The function deletes an expired row only when the same key returns. A scheduled job must delete the other expired rows, and it needs an index on `expires_at`.
- **PostgreSQL version of Variant B:** Rely on the primary key on `(client_id, idem_key)`. Insert the key row first with `INSERT ... ON CONFLICT DO NOTHING`. A concurrent insert of the same key waits until the first transaction ends. If no row was inserted, read the existing row and replay it. If one was inserted, create the payment, update the key row, and commit. The `payment_id` column must allow NULL for that order of writes, although it does not in `PAYMENT_SCHEMA`. An expired row needs a delete or a conditional update first. I did not run this version.

A thin web layer calls the class like this. I did not run this snippet.

```python
class PaymentHTTP(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        client_id = authenticate(self.headers)          # never taken from the body
        response = endpoint.handle(
            Request(client_id, "POST", self.path, body, dict(self.headers.items())))
        self.send_response(response.status)
        for name, value in response.headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(response.body)))
        self.end_headers()
        self.wfile.write(response.body)
```

One endpoint object must serve all threads, so use `ThreadingHTTPServer`. Converting headers to a dict merges exact duplicates, so a real layer should check for a repeated key header first.

**Follow-ups:**

1. **Many servers:** Memory in one process is no longer enough, because a retry can reach another server. Move the record to shared storage with an atomic "insert if absent". A SQL unique key does this. A Redis `SET key value NX` with an expiry also does this, but it cannot share a transaction with the payment row. Waiters then poll or return 409.
2. **Crash after the payment:** With separate writes, the retry finds no key and pays twice. The fix is one transaction for both rows, as in Variant B. Without that, a stuck running record also needs a lease time, so another server can take over.
3. **Outside provider:** Save the key as running first, with a stable operation id. Pass that id to the provider as its own idempotency key. After a crash, a recovery job asks the provider about the id, or repeats the call with the same id. The provider then removes the duplicate. If the provider has no such support, the outcome can stay unknown, and the record needs reconciliation.
4. **Which outcomes to store:** A 2xx must be stored. A 4xx from the handler is a real decision about this request, so I store it too. My own 400, 409 and 422 answers are not stored. A 5xx is the hard case. Freeing the key is right only when the failure changed nothing. If the effect may have happened, store the failure or keep the key locked until recovery decides.
5. **TTL choice:** The TTL must be longer than the longest period in which a client may retry, including offline queues. After it ends, a late retry creates a duplicate. A day is a common starting point, and the cost is the storage for one day of keys. A unique business id, such as an order id, protects against later duplicates.
6. **JSON differences:** Raw bytes are the safe default, because a real client resends the same bytes. If clients rebuild the body, parse it and hash a canonical form with sorted fields. Numbers such as `1` and `1.0` then need a rule.
7. **Memory limit:** Add a quota of live keys per client and return 429 above it. Do not evict live keys early, because that silently breaks the promise. Large responses can move to blob storage, or the record can keep only the resource id.
8. **Testing:** Inject the clock and a handler that blocks on an event. Start the owner, wait until it signals that it runs, and send the retries. Release the handler and check that it ran once. A barrier test with many threads covers the race at the start.

**Pitfalls:**

- Checking for the key and inserting it in two separate critical sections lets two callers run.
- Holding the global lock while the handler runs makes one slow call block every key.
- Forgetting to set the event after an exception leaves the waiters stuck until they time out.
- A malformed handler result must become a 500 before the outcome is saved. If saving it raises an error, the key stays in the running state forever.
- Expiring a running call allows a second run of a slow operation.
- Replaying a response without checking the content hides a client bug, because the client believes that a new request worked.
- Returning the stored header dictionary itself lets one caller change what later callers see.
- Checking expiry only when the same key returns leaks memory, since most keys never return.
- Wall-clock time can jump, so the in-memory version uses `time.monotonic`. The shared database needs wall time, and using the database server's clock avoids differences between servers.
- This design gives at most one stored success per live key. It does not give exactly-once effects when the handler changes something and then fails.

**How to say it in the interview:**

1. "The first request with a key runs, and every retry gets the same answer. Let me confirm the spec for mismatched bodies, failures and the TTL."
2. "Each key is absent, running or finished. I save the running state before I call the handler, and that closes the race."
3. "I claim the key under a lock and run the handler outside it. Retries wait on an event for that key, with a timeout that returns 409."
4. "I store a fingerprint of the request, so a reused key with new content gets 422."
5. "The TTL is constant, so keys expire in completion order. A queue gives amortized constant eviction, and running calls are never in it."
6. "For many servers, I put the key and the payment in one database transaction with a unique constraint. For an outside provider, I pass the key along."
