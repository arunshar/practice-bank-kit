# d013: Two refund services with partial refunds

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round onsite AI coding round | reported month Jul 2026 | mentions 1, one report

**Source:** a reported DoorDash interview (Jul 2026). The candidate's own report is only a few sentences. It says that the task was two microservices for customer refunds, and that partial refunds came next. The detailed requirements come from the source's write-up. The class names, method names and exact rules below are mine, so that the work can be tested.

## Problem

Build customer refunds for a delivery platform as two services that work together.

- **Policy service:** It takes refund requests and decides whether to approve them.
- **Execution service:** It carries out approved refunds with an outside payment provider.

The first version refunds a whole order. The product team then adds these requirements:

- A refund may cover part of an order, either by item or by a plain amount.
- The refunds of one order never add up to more than the customer paid.
- One order may have several refunds.
- The system survives provider timeouts, repeated requests, late callbacks, failed refunds and retries.
- The system finds likely refund fraud and limits it.
- Callers can look up the status of a refund and its full history.

Be ready to explain the service boundary, the APIs, the data model, the states, the rules for repeated requests, the events and the recovery path. You must show why a repeated request cannot pay twice. You must also show why two partial refunds at the same moment cannot exceed the paid amount.

**Your deliverable:** Write the two services as Python classes with in-memory storage. They talk only through messages, which are plain dictionaries.

`RefundPolicyService(limits=None, reduce_to_fit=False, clock=time.time)` has these methods:

| Method | What it does |
|---|---|
| `register_payment(payment)` | Stores a captured `Payment`. |
| `create_refund(caller, request)` | Handles one request and returns a refund view. |
| `review_refund(refund_id, approve, reviewer)` | Records a person's decision on a refund in `RISK_REVIEW`. |
| `on_execution_event(event)` | Applies one message from the execution service. Returns whether anything changed. |
| `publish_pending(send)` | Passes each waiting command to `send` and returns the count. |
| `get_refund(refund_id)`, `get_history(refund_id)` | Return the view, and the tuple of `AuditEntry` rows. |
| `get_balance(payment_id)` | Returns `Balance(captured, refunded, available)`. `available` is what a new refund may still take. |

`RefundExecutionService(provider, max_attempts=3)` has these methods:

| Method | What it does |
|---|---|
| `on_command(command)` | Accepts one command from the policy service. Returns whether it is new. |
| `execute_due()` | Calls `provider.refund` once for each new or retryable refund, and returns the number of calls. |
| `reconcile()` | Calls `provider.lookup` for each refund in `SUBMITTED_TO_PROVIDER` or `UNKNOWN_PROVIDER_RESULT`, and returns their number. |
| `on_callback(event_id, refund_id, status, reference=None)` | Applies a provider callback. The status is `SUCCEEDED` or `DECLINED`. |
| `publish_pending(send)` | Passes each waiting event to `send` and returns the count. |
| `conflicts()` | Returns the refund ids whose final result the provider later contradicted. |

Two functions complete the API:

- `run_cycle(policy, execution)` delivers the commands, then calls `reconcile()`, then calls `execute_due()`, and then delivers the events.
- `handle_http(policy, caller, method, path, body=None)` returns a status code and a JSON body. It serves `POST /refunds`, `GET /refunds/{refund_id}` and `GET /refunds/{refund_id}/events`.

**Refund view:** This is a dictionary with `refund_id`, `payment_id`, `status`, `requested_amount`, `approved_amount`, `allocations` (item id to amount), `reason`, `decision` and `provider_ref`. Refund ids are `r_1`, `r_2` and so on.

**Messages:** A command holds `refund_id`, `payment_id`, `amount` and `currency`. An event holds `refund_id`, `seq`, `status`, `provider_ref` and `detail`. The first event of a refund has `seq` 1, and each later event adds 1.

**Statuses:** The main path is `REQUESTED`, `POLICY_CHECK`, `PENDING_EXECUTION`, `SUBMITTED_TO_PROVIDER` and `SUCCEEDED`. The other statuses are `REJECTED`, `RISK_REVIEW`, `FAILED_RETRYABLE`, `FAILED_FINAL` and `UNKNOWN_PROVIDER_RESULT`.

**Provider contract:** `refund(key, payment_id, amount, currency)` returns a `ProviderReply` or raises `ProviderTimeout`. Calls that share a `key` count as one refund. `lookup(key)` returns the provider's record, returns `None` when it has no record, or raises `ProviderTimeout`. The reply statuses mean the following:

- `SUCCEEDED` and `DECLINED` are final answers for the key.
- `PENDING` means that the answer comes later, through a callback or a lookup.
- `UNAVAILABLE` means that this call did nothing and will do nothing.

## Examples

**From the source:** This is the body of `POST /refunds`. Amounts are in the smallest currency unit.

```json
{"order_id": "o_123", "payment_id": "p_456", "items": [{"order_item_id": "i_1", "amount": 500}], "reason": "MISSING_ITEM", "idempotency_key": "client-request-uuid"}
```

The source says that the call returns a `refund_id` and the current status. It also says that `GET /refunds/{refund_id}` returns the status, plus the provider's reference when there is one.

**Mine:** The payment `p_456` captured 2000. Item `i_1` cost 500 and item `i_2` cost 1200. Each row starts from a fresh system with no risk limits.

| Requests in sequence | Result |
|---|---|
| The source body | `PENDING_EXECUTION`, approved 500, balance `(2000, 0, 1500)` |
| The source body, then `run_cycle` with a healthy provider | `SUCCEEDED`, balance `(2000, 500, 1500)` |
| Amount 1500, then amount 501 | The second is `REJECTED` with decision `EXCEEDS_BALANCE`. |
| Amount 1500, then amount 500 | Both are approved, and 0 is available. |
| Item `i_1` for 300, then item `i_1` for 201 | The second is `REJECTED`, because the item cost only 500. |
| Amount 300, then a full refund | The second is approved for 1700. |
| The same body and key twice | Both calls return `r_1`, and the provider is called once. |
| Twenty requests of 300 at the same moment | Exactly 6 are approved. |

## Constraints

The source gives no limits. These are my working limits.

- Amounts are integers. A request amount is 1 or more, and a captured amount is 0 or more.
- Several threads may call either service at the same time.
- Messages between the services may arrive twice or in the wrong sequence, and a failed delivery is tried again.
- A process may stop in the middle of a provider call.
- Use only the Python standard library.

## Variants

1. **Whole order only (the first version):** A request without `amount` and without `items` is a full refund.
2. **Partial by amount and by item (the product team's change):** A request has either `amount` or `items`.
3. **Reduce to fit:** The source says that the product team may prefer a smaller refund over a rejection. With `reduce_to_fit=True`, approve the largest amount that fits.
4. **Fraud limits:** With `limits=RiskLimits(review_amount, max_requests, window_seconds)`, send a suspicious refund to `RISK_REVIEW`. The source names the signals, and I chose the three rules in Assumptions.
5. **Live services:** The related question d003 also asks for cooperating refund services on separate local ports. Put real HTTP servers around the two classes. No real money moves.

## Follow-ups

The first one comes from the report. The others are mine, and they follow the source's requirements.

1. You are the product owner. Which features would you add next? Pick one and build it. The candidate named partial refunds and fraud detection, and then built partial refunds by prompting the AI assistant.
2. Where is the line between the two services, and why are there two?
3. How would you store this in a real database?
4. The provider timed out. When is it safe to try again, and when is it safe to give the money back to the balance?
5. How would you catch refund fraud without hurting honest customers?
6. What would you monitor, and what would you do before production?

## Assumptions

1. **Full refund:** It takes everything that is still available on the payment. It is rejected when nothing is available.
2. **Two caps:** Every refund must fit the payment's available amount. An item refund must also fit what is left of that item. A plain amount is not assigned to items, so it lowers only the payment's available amount.
3. **Exact fit:** A refund equal to the available amount is approved. One unit more is rejected.
4. **All or nothing:** Without `reduce_to_fit`, one item that does not fit rejects the whole request. A rejected refund has approved amount 0 and no allocations.
5. **Reduce to fit:** Items are filled in the sequence of the request. Items that get 0 are left out of `allocations`. If the total is 0, the refund is rejected.
6. **What lowers `available`:** Every approved refund lowers it at once, before the provider answers. A refund in `RISK_REVIEW` and a refund with an unknown result lower it too. A denied review and `FAILED_FINAL` give the amount back.
7. **Repeated request:** The caller and the `idempotency_key` together name a request. A repeat returns the same refund with its status now, even when that refund was rejected. The same key with a different body raises `IdempotencyConflict`. The sequence of the items does not make a body different.
8. **Bad input:** A malformed request, an unknown item, or a payment that belongs to another order raises `ValueError`. Booleans are not integers. An unknown payment or refund raises `UnknownResource`. These errors store nothing, so the key can be used again.
9. **HTTP codes:** A stored refund returns 201, even when it is rejected or repeated. The errors return 400, 404 and 409. An unknown route returns 404.
10. **Events:** The policy service ignores an event whose `seq` is not larger than the last one it applied. It ignores every event after a final status. An event for a refund that was never sent raises `ValueError`.
11. **Attempts:** Each `provider.refund` call is one attempt. `UNAVAILABLE` leads to `FAILED_RETRYABLE` while attempts are left. On the last attempt it leads to `FAILED_FINAL`, but only if no attempt of this refund was ever unclear.
12. **Unclear result:** A timeout leads to `UNKNOWN_PROVIDER_RESULT`, and there is no new attempt before a lookup. A lookup of `None` allows a retry with the same key while attempts are left. When none are left, the refund stays unknown and a person must look at it. A lookup that times out or answers `UNAVAILABLE` changes nothing.
13. **Callbacks:** A known `event_id` is ignored. A callback before the first attempt raises `ValueError`. A final result never changes. A different final result under a new event id adds the refund to `conflicts()`.
14. **Risk rules:** They run in this sequence, and the first match is the `decision`.
    - `RISK_HIGH_AMOUNT` applies when the approved amount is larger than `review_amount`. An equal amount passes.
    - `RISK_TOO_MANY_REQUESTS` applies when the customer already has `max_requests` earlier requests in the window. A request exactly `window_seconds` old no longer counts. Repeats and requests that did not fit the balance never count.
    - `RISK_REPEATED_ITEM` applies when an item in the new refund's `allocations` already has a refund that is paid or still open. A named item that gets 0 is not in `allocations`, so it does not count.
15. **Decisions:** Other values are `AUTO_APPROVED`, `EXCEEDS_BALANCE`, `APPROVED_BY <reviewer>` and `DENIED_BY <reviewer>`.
16. **Storage:** Memory stands in for each service's database. The clock does not run backward.
