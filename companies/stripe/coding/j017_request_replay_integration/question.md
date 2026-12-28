# j017: Request replay integration

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round onsite integration round, 60 minutes | reported month untagged, counted in Q1 2026 | difficulty medium | mentions 4 on the listing, 3 in the Q1 2026 report

**Source:** a reported Stripe interview (Q1 2026). Only a short summary was available. It gives the task in two sentences and the keywords HTTP request, JSON parsing and dynamic id. It gives no log format, no example, no signature and no follow-up. The practice version below fills those gaps, and every filled gap is marked as mine.

## Problem

**What the source says:** You get a sequence of API requests. Later requests use ids that earlier requests returned. Find the requests that fail. Then take the new ids from the first response and put them into the URLs and bodies of the later requests.

**The practice version (mine):** A test run against a payment API was saved as a JSON log. Each entry holds one request and the response it got that day:

```text
{"request":  {"method": "POST", "path": "/v1/charges", "body": {"customer": "cus_1", "amount": 500}},
 "response": {"status": 201, "body": {"id": "ch_1", "customer": "cus_1", "amount": 500}}}
```

You replay the log against a fresh server. The server makes its own ids, so an id such as `cus_1` from the log does not exist there. All network calls go through a function `send(request)` that returns a response. The tests pass in a fake server.

- **Part 1:** Send every request exactly as it was recorded. Return the indices of the requests that fail.
- **Part 2:** Learn the new ids from the first response only, and use them in all later URLs and bodies.
- **Part 3:** Learn the new ids from every response. When a request fails, do not send the later requests that need its id. Report them as blocked, so that the reader can tell a cause from its effects.
- **Part 4:** Write a `send` function that talks to a real HTTP server.

Write these names. The data classes and the constants `OK`, `FAILED` and `BLOCKED` are part of the interface:

```python
Request(method, path, body=None)
Response(status, body=None)
Recorded(request, response)                   # one log entry
Step(index, request, response, outcome)       # one replayed request
ReplayResult(steps, id_map)                   # .indices(outcome) -> list of indices

def parse_log(text): ...                      # list of Recorded, ValueError when malformed
def find_failures(log, send): ...             # Part 1: list of indices
def replay(log, send, learn_from=None, id_fields=("id",)): ...   # Parts 2 and 3: ReplayResult
def http_transport(base_url, headers=None, timeout=10.0, opener=None): ...  # Part 4
def replay_template(steps, send): ...         # variant, see below: list of Step
```

`learn_from` is the number of leading responses that may supply ids. Part 2 uses `learn_from=1`, and `None` means every response.

## Examples

The source shows no examples. All of the examples here are mine.

The log has four entries:

| index | request | recorded status | recorded response body |
|---|---|---|---|
| 0 | `POST /v1/customers` with `{"email": "a@example.com"}` | 201 | `{"id": "cus_1", "email": "a@example.com"}` |
| 1 | `POST /v1/charges` with `{"customer": "cus_1", "amount": 500}` | 201 | `{"id": "ch_1", "customer": "cus_1", "amount": 500}` |
| 2 | `GET /v1/customers/cus_1` | 200 | `{"id": "cus_1", "email": "a@example.com"}` |
| 3 | `POST /v1/charges/ch_1/refund` with `{"reason": "duplicate"}` | 201 | `{"id": "re_1", "charge": "ch_1"}` |

The fresh server hands out `cus_7`, `ch_8` and `re_9`, in that order.

**Part 1:** The answer is `[1, 2, 3]`. Request 0 works, and the other three name an object that the fresh server does not have.

**Part 2:** The outcomes are `ok, ok, ok, failed`. The id map is `{"cus_1": "cus_7"}`. Request 3 still asks for `ch_1`.

**Part 3:** All four outcomes are `ok`. The id map is `{"cus_1": "cus_7", "ch_1": "ch_8", "re_1": "re_9"}`. These requests changed on the way out:

```text
1  POST /v1/charges               {"customer": "cus_7", "amount": 500}
2  GET  /v1/customers/cus_7
3  POST /v1/charges/ch_8/refund   {"reason": "duplicate"}
```

**Part 3 with a broken charge:** The server answers request 1 with status 500. The outcomes are `ok, failed, ok, blocked`, and only three requests are sent.

**Near matches:** With `cus_1` mapped to `cus_7`, the path `/v1/customers/cus_10` does not change.

## Constraints

The source states no limits except the 60 minute round. These are my choices:

- The log fits in memory, and requests go out one at a time in log order.
- A body is any JSON value, and it can be nested deeply.
- Paths start with `/` and may have a query string.
- Use the standard library only.
- The Q4 2026 guide says that some integration sessions at this company forbid AI help. Ask which rule applies to yours.

## Variants

The source shows no variants. It leaves open how an id is marked in the log, so this one covers the other likely format, and it is mine.

**Placeholders:** The requests come with names and with marked ids, and there are no recorded responses:

```text
{"name": "customer", "method": "POST", "path": "/v1/customers", "body": {"email": "a@example.com"}}
{"name": "charge",   "method": "POST", "path": "/v1/charges",   "body": {"customer": "{{customer.id}}", "amount": 500}}
{"name": "refund",   "method": "POST", "path": "/v1/charges/{{charge.id}}/refund"}
```

`{{customer.id}}` means the field `id` in the response of the step named `customer`. Dots go deeper, and a number picks a list position, as in `{{search.data.0.id}}`. Write `replay_template(steps, send)`, which returns one `Step` per request.

## Follow-ups

The source shows no follow-ups. These are the ones I would expect, and they are mine.

1. A request times out. When is it safe to send it again?
2. The ids are integers. What breaks, and how would you fix it?
3. The log has 100,000 requests and each one takes 100 ms. How do you make the replay faster?
4. The status matches but the response body is wrong. How would you detect that?
5. The log comes from production. What do you check before you replay it anywhere?
6. The create call returns before the object can be read, so the next request sometimes gets a 404. What do you do?

## Assumptions

1. **Log format:** The log is a JSON array of entries with `request` and `response`. The request needs a non-empty `method` and a `path` that starts with `/`. A status is an integer from 100 to 599. Anything else raises `ValueError`. An empty array is valid. Python's `json` module limits how deeply the log text can be nested, and a log beyond that limit also raises `ValueError`.
2. **Failing request:** A request fails when its live status is not equal to its recorded status. A recorded 404 that is again 404 is fine. A 200 in place of a recorded 201 is a failure. A broken connection or a timeout, which `send` raises as `OSError`, is a failure with response `None`.
3. **What an id is:** An id is the value of a response field named `id`, at any depth. `id_fields` can name other fields. The value must be a string of ASCII letters, digits, `_` and `-`. Any other value is not an id.
4. **Matching old to new:** The recorded and live bodies are compared field by field. Objects match by key, and lists match by position.
5. **Where ids are replaced:** The path, the query string and every string value in the body are searched. An id is replaced when it stands as a whole word, so `cus_1` does not match inside `cus_10` or `cus_1-b`. It does match inside a sentence. A path word that happens to equal a recorded id is replaced too. In a path, a percent escape such as `%20` separates words. Object keys and non-string values never change.
6. **No double replacement:** A new id is never replaced again, even when it equals another recorded id.
7. **Repeated ids:** The first new value for a recorded id stays. Later responses do not change it.
8. **Failed steps:** The body of a failed step supplies no ids. When a recorded error repeats with the same status, its body does supply ids.
9. **Blocked steps:** A recorded id is lost when its response was supposed to supply it and did not. That covers a failed step, a blocked step and a live body without a usable id. A request that needs a lost id is not sent. A later response can still supply the id, and then the block ends. A request that is blocked keeps its recorded form in the result.
10. **Limited learning:** Responses after the first `learn_from` neither supply ids nor lose them. `learn_from` must be `None` or an integer of at least 0, and `id_fields` must be a non-empty sequence that is not a plain string. Otherwise `ValueError` is raised.
11. **Unknown ids:** An id that no earlier response held, such as a fixed price name, is sent as recorded.
12. **Inputs stay unchanged:** The replay never modifies the log.
13. **Placeholders:** A step is `ok` for a status from 200 to 299. Names must be new and use the id characters. A placeholder must name an earlier step. These rules are checked before anything is sent, and a violation raises `ValueError`. A step is blocked when a value cannot be filled in. A body string that is only a placeholder keeps the JSON type of its value. Inside a path or a longer string, only strings and integers can be filled in, and path values are percent-encoded. Text without the exact form `{{name.field}}`, such as `{{customer}}`, is ordinary text.
14. **HTTP:** Bodies are sent as JSON. A 4xx or 5xx reply is a normal `Response`. Redirects are not followed, so a 302 comes back as status 302 and can be compared with the log. An empty reply body becomes `None`, and a reply that Python's `json` module cannot read stays text. Spaces and non-ASCII characters in a path are percent-encoded. `opener` replaces the network call in a test, and `None` means the real network. Python's `json` module limits how deeply a request body can be nested here.
