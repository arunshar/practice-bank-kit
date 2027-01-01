# f079: RPC abstraction over hand-written REST calls, model answer

**Summary:** Each service publishes a contract file. A generator turns it into a typed client stub and a server stub, and a shared runtime does the work that callers now repeat by hand. The runtime finds an endpoint through discovery, applies deadlines and retries, and hides the transport. Retries are safe only when the server filters duplicates, so the contract states which methods support that.

**Suggested use of 60 minutes:** Spend 7 on questions and scale, 8 on the contract and API, 10 on the diagram and call path, 20 on retries and duplicates, 10 on binding and versioning, and 5 on migration and failures.

**Clarify:**

| Question to ask | Answer assumed here | Effect on the design |
|---|---|---|
| Are the calls internal, public or both? | Internal only | We can ship a library to every caller |
| Which languages do callers use? | Two at launch | A contract with code generation beats one hand-written library |
| Can we change the servers? | Yes, but slowly | The first version must work with REST servers as they are |
| What are the traffic and latency targets? | 500,000 calls per second at peak, and under 1 ms added at p99 | No central proxy is needed in the call path |
| Do some calls change data? | About 10% do | We need idempotency keys and a duplicate filter |
| How long do old clients live? | Up to 12 months | Servers must accept old requests for that long |
| Do we need streaming? | Not at first | The first version handles one request and one reply |

**Out of scope:** Public API management, message queues and multi-region routing are separate systems.

**Scale:**

All inputs here are assumptions that I would confirm with the interviewer.

- **Calls per client:** 500,000 / 5,000 calling instances = 100 calls per second for each one. A library handles this easily.
- **Bandwidth:** 500,000 x (2 KB + 6 KB) = 4 GB per second, or 32 Gbit per second across the fleet. A central proxy would carry all of it, so calls should go directly to servers.
- **Serialization:** Each call has four steps, which are encode and decode for the request and for the reply. At an assumed 20 microseconds per step, 500,000 x 4 x 20 microseconds = 40 CPU cores across the fleet. JSON is affordable at first, so I choose the contract first and change the format later.
- **Writes that need a duplicate filter:** 10% of 500,000 = 50,000 per second at peak, and 25,000 on average.
- **Duplicate records:** I keep records for 25 hours, or 90,000 seconds. That gives 25,000 x 90,000 = 2.25 billion records. At 500 bytes each, the total is about 1.1 TB before replication. Over 50 services that write, it is about 22 GB for each service. This fits in each service's own database. The 500 bytes assume that writes return short replies, such as an ID and a status. Storing a full 6 KB reply each time would need about 15 TB, so large replies are stored as a reference.
- **Registry size:** 10,000 endpoints x 100 bytes = 1 MB. A client that uses 10 services with 33 instances each needs about 330 endpoints, or 33 KB. Every client can hold its part in memory.
- **Connections to one large service:** 5,000 clients x 1,000 servers = 5 million connections, or 5,000 per server. If each client uses a subset of 20 servers, the total is 100,000, or 100 per server.
- **Retry load:** With three attempts per call, a full outage can triple the traffic. A retry budget of 10% limits it to 1.1 times. Three layers that each try three times would send 3 x 3 x 3 = 27 calls to the lowest service.

**API:**

The contract is the source of truth. This sketch uses a syntax close to Protocol Buffers.

```
package example.v1;

service ExampleService {
  rpc ProcessSomething(ProcessSomethingRequest) returns (ProcessSomethingReply) {
    http            = { post: "/v1/somethings:process", body: "*" };
    repeat_safety   = KEYED;       // READ_ONLY | IDEMPOTENT | KEYED | UNSAFE
    default_timeout = 800ms;
  }
}

message ProcessSomethingRequest { repeated Item items = 1; }
message ProcessSomethingReply   { string result_id = 1; Status status = 2; }
```

Application code sees only the generated client:

```
reply = exampleService.processSomething([some, data])

reply = exampleService.processSomething(
    [some, data],
    options(timeout = 500ms,
            idempotency_key = key("order-8812-process", saved_created_at)))

future = exampleService.processSomethingAsync([some, data])
```

The server team writes one handler, and it never parses HTTP:

```
class ExampleServiceImpl implements ExampleServiceBase:
    processSomething(context, request) -> reply
```

**What the interface admits:** The call looks local, but it can be slow and it can fail without telling us whether it ran. The generated method therefore always has a deadline, documents that it is remote, and raises typed errors.

| Error type | Meaning for the caller | Did this attempt change anything? |
|---|---|---|
| `InvalidRequest`, `PermissionDenied`, `NotFound` | Fix the request or show the problem | No |
| Declared business error, such as `LimitReached` | Handle it in the program | No |
| `Overloaded` | The server refused the call early | No |
| `Unavailable` | No usable server was reached | No |
| `UnknownOutcome` | The connection broke or the deadline passed after sending | Perhaps |

`UnknownOutcome` is a separate type because the caller must act differently. The error object keeps the idempotency key, so the caller can ask again safely. The table describes one attempt. Every error also carries `earlier_attempt_may_have_run`, because an earlier attempt of the same call may have succeeded.

**Data model:**

The **contract registry** holds the published interfaces.

| Field | Example |
|---|---|
| `service`, `major_version` | `ExampleService`, `v1` |
| `revision` | 14, which never changes after publication |
| `schema`, `owner_team` | The contract file and its owner |
| `deprecated_items` | Methods and fields with an end date |

The **service registry** maps a service name to live servers. A record expires if the server stops renewing it.

| Field | Example |
|---|---|
| `service`, `major_version` | `ExampleService`, `v1` |
| `address`, `zone` | Host, port and zone |
| `transports` | `json-http`, `grpc` |
| `contract_revision` | 14 |
| `weight`, `lease_expires_at` | 100, and a time 30 seconds ahead |

The **duplicate table** lives in the database of each service that has keyed methods.

```sql
CREATE TABLE rpc_dedup (
  caller        TEXT      NOT NULL,   -- from the verified service identity
  method        TEXT      NOT NULL,
  idem_key      TEXT      NOT NULL,
  request_hash  BYTEA     NOT NULL,
  reply         BYTEA,                -- small replies, or a reference to the result
  created_at    TIMESTAMP NOT NULL,
  PRIMARY KEY (caller, method, idem_key)
);
```

The caller is part of the key, so one service can never read a reply that was stored for another.

**Architecture:**

```
   CONTROL PLANE (not in the call path)
   +-------------------+   checks    +--------------------+
   | contract registry |<------------| CI compatibility   |
   +---------+---------+             +--------------------+
             | generates
             v
   +-------------------+             +--------------------+
   | client and server |             | service registry   |<--- servers renew
   | stubs             |             | (name -> endpoints)|     30 s leases
   +-------------------+             +---------+----------+
                                               | watch, cached in memory
   DATA PLANE                                  v
 +------------------- caller process ----------------------+
 | app code -> client stub -> runtime -> transport adapter |
 |            (types,        (deadline,  (JSON over HTTP   |
 |             marshal)       key, pick   or gRPC)         |
 |                            server,          |           |
 |                            retry, trace)    |           |
 +---------------------------------------------|-----------+
                                               | mutual TLS, direct
 +------------------- server process ----------v-----------+
 | transport adapter -> runtime -> server stub -> handler  |
 |                     (identity,  (unmarshal,      |      |
 |                      deadline,   dispatch,       v      |
 |                      load limit, marshal)   service DB  |
 |                      duplicate filter) ---> + rpc_dedup |
 +---------------------------------------------------------+
```

**One call, step by step:**

1. The application calls `processSomething`.
2. The client stub checks types and marshals the arguments.
3. The runtime sets the deadline, creates one idempotency key and starts a trace span.
4. The runtime reads its local endpoint cache and picks a healthy server.
5. The transport adapter turns the method into a JSON `POST` or a gRPC call.
6. The server runtime checks the caller's identity, the remaining time and the current load.
7. The server stub unmarshals the request, and the duplicate filter runs the handler or returns the stored reply.
8. The reply travels back, and the client stub returns a typed object or raises a typed error.

A service that has not adopted the server stub still works. The client adapter follows the `http` mapping in the contract and calls its existing REST endpoint.

**Deep dives:**

**1. Retries depend on what we know:** The runtime puts each failure into one of three groups.

| Group | Examples | Retry? |
|---|---|---|
| Not executed | Connection refused, or an `Overloaded` reply that our server runtime sends before the handler | Yes, for every method |
| Unknown | Connection reset after sending, attempt timeout, a `502`, `503` or `504` that a proxy may have made, or `InProgress` from the duplicate filter | Only if the contract says a repeat is safe |
| Final | Bad request, permission denied, business error | No |

A plain `503` belongs in the second group for older REST servers, because the client cannot tell who sent it or when.

```
def invoke(method, request, options):
    deadline = now() + min(options.timeout or method.default_timeout,
                           inherited_time_left())
    key  = options.idempotency_key
    if key is None and method.repeat_safety == KEYED:
        key = new_key()                      # once per call, not per attempt
    body = method.encode(request)            # the same bytes on every attempt
    attempt = 0
    may_have_run = False

    while True:
        time_left = deadline - now()
        if time_left <= 0:
            raise UnknownOutcome(key) if may_have_run else Unavailable()
        server = balancer.pick(method.service, avoid=servers_already_tried)
        result = transport.send(server, method, body, key,
                                timeout=min(time_left, method.attempt_timeout),
                                time_left=time_left)
        if result.ok:
            return method.decode(result.body)
        if result.group == FINAL:
            raise typed_error(result, earlier_attempt_may_have_run=may_have_run)
        if result.group == UNKNOWN:
            may_have_run = True

        attempt += 1
        safe = (result.group == NOT_EXECUTED
                or method.repeat_safety in (READ_ONLY, IDEMPOTENT, KEYED))
        wait = max(result.retry_after or 0,
                   random(0, min(200ms, 20ms * 2 ** (attempt - 1))))
        if (not safe or attempt == 3 or now() + wait >= deadline
                or not retry_budget.take()):
            raise UnknownOutcome(key) if may_have_run else typed_error(result)
        sleep(wait)
```

The flag `may_have_run` matters. If the first attempt has an unknown result and the second is refused, the call as a whole still has an unknown result. A final error after an unknown attempt has the same problem. Suppose the first attempt updates a row and its reply is lost. The retry then fails its version check, although the update worked. The error therefore carries the flag, and the caller reads the state before it decides.

**2. The duplicate filter belongs on the server:** A client library cannot make a retry safe alone, because only the server knows what it has already done. The filter saves the key and the business change in one database transaction.

```
def handle_keyed(caller, method, key, request):
    if key.created_at < now() - 24 hours:
        raise KeyExpired
    if key.created_at > now() + 5 minutes:   # a wrong clock would stretch the window
        raise InvalidRequest
    with db.transaction() as tx:             # read committed isolation
        inserted = tx.insert_ignore_conflict(
            rpc_dedup, (caller, method, key, hash(request), created_at=now()))
        if not inserted:
            row = tx.select(rpc_dedup, (caller, method, key))
            if row.request_hash != hash(request):
                raise KeyReusedWithDifferentRequest
            return row.reply
        reply = handler(tx, request)         # business writes use the same tx
        tx.update(rpc_dedup, (caller, method, key), reply=reply)
        return reply                         # commit happens first
```

This handles four cases:

- **The reply is lost:** The retry finds the committed row and returns the same reply.
- **The server crashes before the commit:** The key and the business change both roll back, so the retry runs normally.
- **Two copies arrive together:** The primary key makes the second insert wait for the first transaction in a database such as PostgreSQL. A short lock timeout returns `InProgress`, and the client tries again later with the same key.
- **The handler raises a business error:** The transaction rolls back and nothing changed, so a repeat is checked again from the start.

**The time window:** The key travels with its creation time. The runtime sets this time for an automatic key, and the caller saves it beside a business key. The server refuses a key older than 24 hours and deletes rows after 25 hours. The extra hour covers clock differences, so a late retry cannot arrive just after its row was deleted and run a second time.

**What the filter does not cover:**

- **Outside effects:** An email or a call to another company is not part of the database transaction. The handler passes a derived key to the next service, or it writes an outbox row that a worker sends later. If the outside system has no duplicate filter, the effect can still happen twice.
- **A caller that crashes:** An automatic key lives in memory, and a restarted process would make a new one. A caller that must survive a restart supplies a stable business key, such as an order number, and saves it with its creation time before the call.
- **A changed request under a business key:** A newer client may add a field, so the raw bytes can differ for the same business action. For these keys, the contract names the fields that go into the hash.

**`IDEMPOTENT` has a trap:** Setting a value twice gives the same value, but a late retry can overwrite another caller's newer write. Methods of this kind should carry an expected version number.

**3. Binding and discovery:** The stub knows only the name `ExampleService v1`. A server registers after its health check passes and renews a 30-second lease. During shutdown, it first removes its record, waits for clients to notice, finishes active calls and then stops.

- **Choosing a server:** The client prefers its own zone, picks two servers from its subset at random, and uses the one with fewer active calls. It moves to other zones when the local servers are short of capacity.
- **Why the client balances load:** HTTP/2 keeps a connection open for many calls. A connection-level load balancer would pin all of a client's calls to one server.
- **Bad servers:** The client stops using a server after repeated failures and tests it again later. It never removes more than half of its set, because a fault that affects every server is not a routing problem.
- **Registry failure:** Clients keep their last known list. An out-of-date list is better than an empty one, since the runtime can skip a dead address. A new process starts from a snapshot that is stored on local disk or shipped with the deployment.

**4. Versioning:** The rule is that old clients work with new servers and new clients work with old servers during any rollout.

| Change | Allowed inside `v1`? | Rule |
|---|---|---|
| Add an optional field | Yes | The reader uses a default when it is missing, and the reader ignores fields that it does not know |
| Add a method | Yes | Deploy servers first. The client raises `NotSupported` if the server's revision is too old. |
| Add an enum value | With care | Readers map unknown values to `UNKNOWN`, and servers do not send new values to old clients that cannot handle them |
| Rename a field | No | Protocol Buffers send numbers, so binary clients survive. JSON sends names, so JSON clients break. |
| Change a type or a meaning | No | Add a new field and fill both for a while |
| Remove a field or method | Only at the end | Deprecate it, confirm that use is zero, then reserve its number and name forever |
| Make a field required | No | Create `v2`, or give the missing value a safe default |

**A JSON detail:** Standard Protocol Buffers JSON parsers reject unknown fields unless an option tells them to ignore the fields. The runtime must set that option in every language, or the first added field breaks old JSON clients.

**How we enforce it:** CI compares each contract change with every published revision that is still supported, and it blocks a change that breaks a rule. A test for meaning is also needed, because a tool cannot see that "amount" changed from dollars to cents.

**Negotiation:** Servers publish their transports and contract revision in the registry. The client picks the best transport that both sides support. A new major version runs beside the old one, and the `v1` handler translates to the `v2` logic, so there is one copy of the business rules.

**Knowing when to delete:** The server runtime counts calls by caller, client revision, method and deprecated field. The owner then knows exactly which teams must move.

**5. Deadlines and overload:** The caller sends the time that remains, and it does not send a clock time, because machine clocks differ. Each service passes a smaller remaining time to the next service. A server drops a request whose time has run out, since nobody is waiting for the answer. It also limits active calls and rejects the extra ones before the handler with `Overloaded`.

**6. Migration from hand-written calls:**

1. Collect the busiest services, and write their contracts from existing API descriptions and real traffic.
2. Generate clients that use the JSON adapter. The servers do not change, and every method that changes data starts as `UNSAFE`.
3. Move read-only calls first. Send a small share through both paths and compare the replies. Never copy write traffic in this way, because it would run twice.
4. Move writes behind a flag, one caller at a time, from 1% to 100%. The flag gives a quick way back.
5. Add the server runtime with the duplicate filter, and change the methods to `KEYED`. Deploy the filter before the clients begin to retry.
6. Switch busy services to gRPC through the registry. Application code does not change.
7. Add a lint rule that blocks new hand-written calls to services that have a contract.

**Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Where the logic runs | Library in the process | Sidecar proxy | With many languages or slow library upgrades. A sidecar cannot give typed methods or create business keys, so stubs are still needed. |
| Client code | Generated from a contract | Hand-written wrapper | With one language and fewer than about ten services |
| First wire format | JSON over HTTP | gRPC from the first day | When both sides are new and no REST server must be kept |
| Finding servers | Registry with client-side choice | DNS and a load balancer | In a small fleet that accepts slower updates and an extra hop |
| Duplicate table | In each service's database | One shared store | When handlers have no database. A shared store cannot commit together with the business change, so a gap remains. |
| Default for writes | No retry after an unknown result | Always retry | Never, unless the server filters duplicates |
| Call style | Direct and synchronous | Message queue | For work that takes longer than a few seconds or must survive a long outage |

**Build or adopt:** I would not write a new wire protocol. I would use Protocol Buffers and gRPC, or a similar project, for the format, code generation and connections. Our own work is the REST adapter, the retry policy, the duplicate filter, the compatibility gate and the migration.

**Failure modes and monitoring:**

| Failure | What happens | Protection |
|---|---|---|
| One server dies | Its open calls get an unknown result | Safe methods retry on another server, and the lease removes the record |
| A service is overloaded | Calls get `Overloaded` | Retry budget, random waits and only one layer that retries |
| Service registry is down | Running clients continue with cached lists | Local snapshot for new processes, and an alert on list age |
| Contract registry is down | Builds and releases stop, and calls continue | It is used only at build time |
| Service database is down | Keyed methods fail | They fail closed. Running without the filter could apply a change twice. |
| A bad runtime release | Every caller could break | Staged release, version pinning and a remote switch for each new feature |
| A breaking contract passes CI | Decode errors rise for some callers | Canary by caller revision, then roll back the server |
| Cleanup of old keys stops | The duplicate table grows | Delete old rows in small batches, and alert on table size |

**What the runtime records without extra work by callers:** It records call count, errors by type, latency, attempts per call and message size. Each metric has labels for caller, method, contract revision and transport. It passes one trace ID through every service, and each attempt has its own span. It never logs request bodies by default, because they may hold customer data.

**Alerts:** I would page on error rate and p99 latency for each method against its target. I would also page on the retry share above 5% of calls, `UnknownOutcome` errors on writes and endpoint lists older than five minutes. A rise in `KeyReusedWithDifferentRequest` points to a bug in a caller, so it opens a ticket.

**Security:** Both sides use mutual TLS, and the server takes the caller's name from the certificate. A caller name inside the request body is never trusted. The service checks permission for each method. The end user's identity travels in a separate signed token.

**Follow-ups:**

**A call timed out. Did the server run it?** The client cannot know. It retries with the same key if the method is safe to repeat. Otherwise, it raises `UnknownOutcome` and the caller checks the state.

**Can you promise exactly once?** I cannot promise it for delivery. I can promise that a keyed method applies its database change at most once inside the 24-hour window, and that retries with the same key get the same reply.

**Two copies arrive at the same moment. What happens?** The unique key lets one transaction proceed. The other waits and then returns the stored reply, or it gets `InProgress` after a short time.

**The calling process restarts. Does the filter still work?** It works only if the caller saved a business key. An automatic key is lost with the process.

**The registry goes down. Which calls fail?** Running clients keep working. New servers do not receive traffic, and dead ones are skipped by the client. A new process uses its snapshot.

**How do you rename a field?** Add the new field, write both, move all readers, watch the usage count reach zero, and then retire the old one. JSON makes the name part of the contract.

**Why not use only a gateway?** A gateway hides addresses and can check identity, but callers would still write requests by hand. It would also carry 32 Gbit per second and add a hop to every call.

**Why not adopt gRPC and stop there?** It provides stubs, a format, deadlines and a retry policy. It does not know which of our writes are safe to repeat, it does not filter duplicate business changes, and it does not call existing REST servers from the client.

**Where does the local-method picture break down?** Remote calls cost far more time, they can fail with an unknown result, and arguments are copied. A loop with 1,000 calls at 2 ms each takes 2 seconds, so the contract should offer a batch method. A batch must also say whether it succeeds as a whole or item by item.

**How would you support large or long work?** Send large data through object storage and pass a reference. For long work, return an operation ID at once and offer methods to read or cancel it.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate splits the client stub from the server stub, picks a wire format and draws one full call. The candidate names timeouts, retries and idempotency keys, and includes service discovery.
- **Senior:** The candidate also separates "not executed" from "unknown", writes the duplicate filter in one transaction with the business change, and gives clear compatibility rules. The answer has a migration that leaves old servers unchanged.
- **Staff:** The candidate also explains the limits of the abstraction. Those limits include outside effects, crashed callers, retries at several layers and the difference between JSON names and Protocol Buffers numbers. The answer covers ownership, adoption, safe releases of the runtime itself and a clear reason to build or adopt each part.

**Common mistakes:**

- Drawing only a client wrapper leaves out the server stub and the duplicate filter.
- Creating a new idempotency key for each attempt defeats the filter.
- Saving the key in a cache, separately from the business change, leaves a gap when a crash falls between the two writes.
- Putting server addresses in the stub leaks the binding into application code.
- Hiding every failure behind one generic exception removes what the caller needs to decide the next step.
- Leaving versioning until the last minute misses a part that this question tests directly.
