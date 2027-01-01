# d004: Bootstrap API over three downstream services

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round phone screen and onsite coding (Code Craft, 60 minutes) | reported Nov 2026 (latest) and Feb 2026 | mentions 16

**Source:** This is a reported DoorDash interview (Nov 2026). The source gives the full rules but no data for the examples.

## Problem

An app needs one request at startup that returns everything about a user. Write that bootstrap endpoint. It takes a `user_id`, calls three existing services, and combines their replies into one response.

The starter file supplies the three services as mock classes. Their method names are fixed.

| Service method | Data on success |
|---|---|
| `ConsumerService.getUserById(user_id, shouldFail)` | `first_name`, `last_name`, `consumer_id`, `email`, `roles` |
| `PaymentsService.getPaymentMethodsByConsumerId(consumer_id, shouldFail)` | `default_card`, `gift_cards` |
| `AddressService.getAddressByConsumerId(consumer_id, shouldFail)` | `lat`, `lng`, `address`, `address_id` |

The rules are these:

1. The `shouldFail` flag makes a call fail. A failed call returns a status other than 200, and it does not raise an exception.
2. A failed service must not fail the whole request. The endpoint still returns 200 with the data that did arrive, and the failed parts are null or left out.
3. The payments and address services need the `consumer_id`, which differs from the `user_id`.
4. The response fields are open. You agree on them with the interviewer.
5. The retry policy is open. You propose one.

**Interface for this drill:** These names are my choice, so that the tests can run.

- `ServiceResponse(status, data)` is the reply type of every service and of the endpoint.
- `BootstrapService(consumers, payments, addresses, ...)` receives the three service objects.
- `bootstrap(user_id, fail_consumer, fail_payments, fail_address)` returns a `ServiceResponse`. Each flag is passed on as `shouldFail`.
- `safe_call(supplier, policy, sleep, draw)` runs one service call. It returns the data, or `None` when the service stays unavailable.

## Examples

The source names these three cases and asks for the status and the remaining fields. The data values and the exact response layout are mine.

The services hold this data for user `u-1`:

```text
consumer: {"consumer_id": "c-9", "first_name": "Ada", "last_name": "Park",
           "email": "ada@example.com", "roles": ["consumer"]}
payments: {"default_card": "visa-1111", "gift_cards": [
             {"id": "g1", "balance_cents": 1500, "active": true},
             {"id": "g2", "balance_cents": 700,  "active": false},
             {"id": "g3", "balance_cents": 250,  "active": true}]}
address:  {"address_id": "a-3", "address": "12 Oak St,\n  Springfield", "lat": 44.97, "lng": -93.23}
```

| Case | Status | `consumer` | `payments` | `address` | `partial` | `errors` |
|---|---|---|---|---|---|---|
| All three succeed | 200 | full | full | full | false | `{}` |
| Only address fails | 200 | full | full | null | true | `{"address": "unavailable"}` |
| Payments and address fail | 200 | full | null | null | true | `{"payments": "unavailable", "address": "unavailable"}` |

The word "full" means that the block holds every field listed for that service. The body also carries `user_id`.

I added a fourth case. When the consumer service fails, the status is 200, all three blocks are null, and `errors` is `{"consumer": "unavailable", "payments": "skipped", "address": "skipped"}`.

## Constraints

- The source gives no size limits. One request reads one user.
- The `user_id` is a string with at least one character that is not whitespace. Any other value raises `ValueError`.
- Only status 200 counts as success.
- Every service call is a read, so repeating it is safe.
- Propose your retry rule first. Then read Assumptions 5 to 7, because the tests use that exact rule.

## Variants

1. **Consumer failure is fatal:** In a minority of reports, a consumer failure may return 500, because the other two calls need its result. A payments or address failure still keeps the other data. Set `consumer_failure_is_fatal=True` for this version.
2. **Different response fields:** Payments supplies the default card and the gift card credit that is available. The address part holds a formatted address, the first name and the last name. The starter interfaces differ between rounds, so check them. The drill method is `bootstrap_summary`, with the helper `available_gift_credit(gift_cards)`.
3. **Two stages (Feb 2026):** The candidate first wrote the working feature. The interviewer then asked for error handling, and that was enough to pass.

## Follow-ups

1. When should this API return what it has, and when should it refuse the request?
2. A call timed out. Do you retry it or drop it?
3. One service's p99 latency jumps. How do you protect the endpoint?
4. The endpoint is called 1000 times per second. What changes?
5. One service stays unhealthy for a long time. What do you do? The drill class is `ServiceGate(failure_threshold, cooldown, clock)`.
6. How do you test the endpoint?
7. Can any of the calls overlap in time? The drill method is `bootstrap_within(user_id, timeout_seconds, ...)`.
8. What do you measure, how do you version the response, and how does the caller learn that it is partial?
9. You found a bug in the failure handling. Does the same bug exist in other places? (Reported for a Sep 2026 screen, where the interviewer also checked the real status codes.)

## Assumptions

1. **Layout:** The body has `user_id`, one block per service, `partial` and `errors`. A failed block is null and is not left out, so the caller sees the same keys each time.
2. **Consumer failure:** The base version returns 200 with three null blocks, because the main rule says that no single failure fails the request. Variant 1 returns status 500 with no body.
3. **Skipped calls:** Without a `consumer_id`, payments and address are not called and are marked `skipped`. A 200 consumer reply whose `consumer_id` is missing, null or an empty string counts as a consumer failure. The number 0 is a valid id.
4. **Extra and missing fields:** Only the listed fields are copied. A listed field that is missing from a 200 reply becomes null inside its block, and the block does not count as failed. A 200 reply with no data object counts as a failure and is not retried.
5. **Which failures are retried:** Statuses 408, 429 and 500 to 599 are retried. Any other status that is not 200 ends the call at once.
6. **Retry count and delay:** The default is 3 attempts in total. The wait after attempt $n$ is `draw() * min(max_delay, first_delay * 2 ** (n - 1))`, where `draw()` lies in $[0, 1)$ in real use. The defaults are 0.05 and 0.5 seconds. Nothing sleeps after the last attempt.
7. **Retry near a time limit:** A retry is dropped when its wait is equal to or longer than the time left.
8. **Exceptions:** The mocks do not raise, so an exception is a bug and it reaches the caller.
9. **Gift cards:** Each card has an integer `balance_cents` of 0 or more and a boolean `active`. The credit is the sum over active cards. For bad card data, `available_gift_credit` raises `ValueError`. `bootstrap_summary` then gives a null credit and the error `invalid_data`, and it keeps the default card.
10. **Formatted address:** Runs of whitespace become one space. The names come from the consumer, so they remain when the address fails.
11. **Time limit:** `timeout_seconds` must be positive and finite, or the call raises `ValueError`. It covers the whole request. A late part is null with the error `timeout`.
12. **Unhealthy service:** Access stops when the count of failures in a row reaches the threshold. The statuses in Assumption 5 count as failures here, and so does an exception that a service raises. Any other status resets the count. One trial call is allowed when the elapsed time is equal to or longer than the cooldown. A failed trial starts a new cooldown, and any other result restores access. A threshold below 1 or a negative cooldown raises `ValueError`.
13. **Mentions:** The Feb 2026 report is taken to be inside the count of 16.
