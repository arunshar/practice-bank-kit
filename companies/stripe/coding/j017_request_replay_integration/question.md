# j017: Request replay integration

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round onsite integration round, 60 minutes | reported Nov 2026 (last asked 13 Nov 2026) | difficulty medium | mentions 4 (the page shows four related discussions from Jan 2026 to Nov 2026, and it labels the frequency medium)

**Source:** a reported Stripe interview (Nov 2026). The source gives the setup and three parts in a few sentences, and some advice. It shows no request data, no function names and no expected output. The data, the function names and the error rules below are mine. The variants are this bank's own practice versions from the time when only a summary was available.

## Problem

You get five API requests in a file. You send them in order to an API. Requests 1 and 2 come back with 200 OK. Requests 3, 4 and 5 come back with an error status.

- **Part 1:** Find out why requests 3 to 5 fail.
- **Part 2:** The first request creates an object, and its response holds the id that the server made during this run. Take the id out of that response body.
- **Part 3:** The later requests need this id in two places: in the URL path and in the request body. Write the code that puts it there, so that the later requests succeed.

The page describes the round as a warm-up of the kind "open a file and read JSON". It warns against building too much. It also says that interviewers like to see tests that you add during the round.

**The interface of this bank:** All network calls go through a function `send(request)` that returns a response. The tests pass in a fake server.

```python
Request(method, path, body=None)     # path holds the url from the file
Response(status, body=None)          # body is JSON text or an already parsed value

def load_requests(file_name): ...                     # list of Request
def replay_unchanged(requests, send): ...             # Part 1: list of statuses
def requests_that_hold(requests, old_id): ...         # Part 1: 0-based indices
def response_id(response, id_field="id"): ...         # Part 2: the new id
def replace_in_url(url, old, new): ...                # Part 3: a new URL
def replace_in_body(body, old, new): ...              # Part 3: a changed copy
def replay_with_new_id(requests, send, old_id, id_field="id"): ...   # Part 3: list of statuses
```

`old_id` is the id that stands in requests 3 to 5. You find it by reading the file.

## Examples

The source shows no data. This file is mine, and it follows the source's description.

```json
[
 {"method": "POST", "url": "/v1/customers", "body": {"email": "a@example.com"}},
 {"method": "GET", "url": "/v1/prices/price_basic"},
 {"method": "GET", "url": "/v1/customers/cus_123"},
 {"method": "POST", "url": "/v1/invoices",
  "body": {"customer": "cus_123", "lines": [{"price": "price_basic", "quantity": 2}]}},
 {"method": "POST", "url": "/v1/customers/cus_123/notes",
  "body": {"author": {"customer": "cus_123"}, "text": "Ask cus_123 about cus_1234"}}
]
```

**Part 1:** `replay_unchanged` returns `[200, 200, 404, 404, 404]`. `requests_that_hold(requests, "cus_123")` returns `[2, 3, 4]`, which are exactly the failing requests. The server of this run made a customer with another id, and nobody ever created `cus_123` there.

**Part 2:** The first response is `{"id": "cus_900", "email": "a@example.com"}`, so `response_id` returns `"cus_900"`.

**Part 3:** `replay_with_new_id(requests, send, "cus_123")` returns `[200, 200, 200, 200, 200]`. These requests changed on the way out:

```text
3  GET  /v1/customers/cus_900
4  POST /v1/invoices                  {"customer": "cus_900", "lines": [{"price": "price_basic", "quantity": 2}]}
5  POST /v1/customers/cus_900/notes   {"author": {"customer": "cus_900"}, "text": "Ask cus_123 about cus_1234"}
```

The text of the note stays as it is, because the id is only a part of that value.

**Near matches:** `replace_in_url("/c/id10/id1?x=id1", "id1", "N")` returns `"/c/id10/N?x=id1"`.

## Constraints

The source states no limits except the 60 minute round. These are my choices:

- The requests fit in memory, and they go out one at a time in order.
- A body is any JSON value, and it can be nested deeply.
- Use the standard library only.
- The Q4 2026 guide says that some integration sessions at this company forbid AI help. Ask which rule applies to yours.

## Variants

The source reports none of these. They are extensions for practice, and they go beyond what the reported round asks. Variants 1 to 3 use a log that also holds the response that each request got on the day of the recording:

```text
{"request":  {"method": "POST", "path": "/v1/charges", "body": {"customer": "cus_1", "amount": 500}},
 "response": {"status": 201, "body": {"id": "ch_1", "customer": "cus_1", "amount": 500}}}
```

```python
Recorded(request, response)                   # one log entry
Step(index, request, response, outcome)       # one replayed request
ReplayResult(steps, id_map)                   # .indices(outcome) -> list of indices

def parse_log(text): ...                      # list of Recorded, ValueError when malformed
def find_failures(log, send): ...             # indices whose status differs from the recorded one
def replay(log, send, learn_from=None, id_fields=("id",)): ...   # ReplayResult
def http_transport(base_url, headers=None, timeout=10.0, opener=None): ...
def replay_template(steps, send): ...         # list of Step
```

The constants `OK`, `FAILED` and `BLOCKED` are the outcomes of a step.

1. **Learn ids from every response:** Nobody tells you the old ids. Compare the recorded responses with the live ones, learn every new id, and use it in all later URLs and bodies. `learn_from` is the number of leading responses that may supply ids. `learn_from=1` learns from the first response only, as in the reported task, and `None` means every response.
2. **Blocked requests:** When a request fails, `replay` does not send the later requests that need its id. It reports them as blocked, so that the reader can tell a cause from its effects.
3. **Real HTTP:** `http_transport` returns a `send` function that talks to a real HTTP server.
4. **Placeholders:** The requests come with names and with marked ids, and there are no recorded responses:

```text
{"name": "customer", "method": "POST", "path": "/v1/customers", "body": {"email": "a@example.com"}}
{"name": "charge",   "method": "POST", "path": "/v1/charges",   "body": {"customer": "{{customer.id}}", "amount": 500}}
{"name": "refund",   "method": "POST", "path": "/v1/charges/{{charge.id}}/refund"}
```

   `{{customer.id}}` means the field `id` in the response of the step named `customer`. Dots go deeper, and a number picks a list position, as in `{{search.data.0.id}}`. `replay_template(steps, send)` returns one `Step` per request.

**Example for Variants 1 and 2:** The log has four entries:

| index | request | recorded status | recorded response body |
|---|---|---|---|
| 0 | `POST /v1/customers` with `{"email": "a@example.com"}` | 201 | `{"id": "cus_1", "email": "a@example.com"}` |
| 1 | `POST /v1/charges` with `{"customer": "cus_1", "amount": 500}` | 201 | `{"id": "ch_1", "customer": "cus_1", "amount": 500}` |
| 2 | `GET /v1/customers/cus_1` | 200 | `{"id": "cus_1", "email": "a@example.com"}` |
| 3 | `POST /v1/charges/ch_1/refund` with `{"reason": "duplicate"}` | 201 | `{"id": "re_1", "charge": "ch_1"}` |

The fresh server hands out `cus_7`, `ch_8` and `re_9`, in that order.

- `find_failures` returns `[1, 2, 3]`.
- `replay` with `learn_from=1` gives the outcomes `ok, ok, ok, failed`, because request 3 still asks for `ch_1`.
- `replay` with the default gives four times `ok`. The id map is `{"cus_1": "cus_7", "ch_1": "ch_8", "re_1": "re_9"}`.
- When the server answers request 1 with status 500, the outcomes are `ok, failed, ok, blocked`, and only three requests are sent.

## Follow-ups

The source shows no follow-ups. These are the ones I would expect, and they are mine.

1. Which tests would you add during the round?
2. A request times out. When is it safe to send it again?
3. The ids are integers. What breaks, and how would you fix it?
4. Request 5 needs an id that request 4 returned. What changes?
5. The file has 100,000 requests and each one takes 100 ms. How do you make the replay faster?
6. The status is right but the response body is wrong. How would you detect that?
7. The requests come from production. What do you check before you replay them anywhere?
8. The create call returns before the object can be read, so the next request sometimes gets a 404. What do you do?

## Assumptions

These rules belong to the reported task:

1. **File format:** The file is a JSON array of objects. `method` and `url` must be non-empty strings, and `body` is optional. Anything else raises `ValueError`. A file that cannot be opened raises `OSError`.
2. **Where the id is replaced:** In a URL, a whole segment of the path must equal the old id after percent-decoding. In a body, a whole string value must equal it, at any depth. The host, the query string, object keys, numbers and longer strings stay as they are. Ask whether your version has ids in the query string.
3. **New id in a path:** It is percent-encoded, so an id with a slash cannot change the route.
4. **First response:** `response_id` needs a status from 200 to 299 and a non-empty string in the top-level field. Otherwise it raises `ValueError`, and `replay_with_new_id` then stops after the first request.
5. **One source:** Only the first response supplies an id. Later responses that hold an `id` field change nothing.
6. **Other failures:** A later error status goes into the result list, and the replay continues. An exception from `send` is not caught.
7. **Old id:** It must be a non-empty string. Otherwise `ValueError` is raised.
8. **Inputs stay unchanged:** No function modifies the given requests, so the same list can be replayed again.

These rules belong to the variants:

9. **Log format:** The log is a JSON array of entries with `request` and `response`. The request needs a non-empty `method` and a `path` that starts with `/`. A status is an integer from 100 to 599. Anything else raises `ValueError`. An empty array is valid. Python's `json` module limits how deeply the log text can be nested, and a log beyond that limit also raises `ValueError`.
10. **Failing request:** A request fails when its live status is not equal to its recorded status. A recorded 404 that is again 404 is fine. A 200 in place of a recorded 201 is a failure. A broken connection or a timeout, which `send` raises as `OSError`, is a failure with response `None`.
11. **What an id is:** An id is the value of a response field named `id`, at any depth. `id_fields` can name other fields. The value must be a string of ASCII letters, digits, `_` and `-`. Any other value is not an id.
12. **Matching old to new:** The recorded and live bodies are compared field by field. Objects match by key, and lists match by position.
13. **Whole words:** `replay` searches the path, the query string and every string value in the body. An id is replaced when it stands as a whole word, so `cus_1` does not match inside `cus_10` or `cus_1-b`. It does match inside a sentence, which differs from rule 2. In a path, a percent escape such as `%20` separates words. Object keys and non-string values never change.
14. **No double replacement:** A new id is never replaced again, even when it equals another recorded id.
15. **Repeated ids:** The first new value for a recorded id stays. Later responses do not change it.
16. **Failed steps:** The body of a failed step supplies no ids. When a recorded error repeats with the same status, its body does supply ids.
17. **Blocked steps:** A recorded id is lost when its response was supposed to supply it and did not. That covers a failed step, a blocked step and a live body without a usable id. A request that needs a lost id is not sent. A later response can still supply the id, and then the block ends. A request that is blocked keeps its recorded form in the result.
18. **Limited learning:** Responses after the first `learn_from` neither supply ids nor lose them. `learn_from` must be `None` or an integer of at least 0, and `id_fields` must be a non-empty sequence that is not a plain string. Otherwise `ValueError` is raised.
19. **Unknown ids:** An id that no earlier response held, such as a fixed price name, is sent as recorded.
20. **Placeholders:** A step is `ok` for a status from 200 to 299. Names must be new and use the id characters. A placeholder must name an earlier step. These rules are checked before anything is sent, and a violation raises `ValueError`. A step is blocked when a value cannot be filled in. A body string that is only a placeholder keeps the JSON type of its value. Inside a path or a longer string, only strings and integers can be filled in, and path values are percent-encoded. Text without the exact form `{{name.field}}`, such as `{{customer}}`, is ordinary text.
21. **HTTP:** Bodies are sent as JSON. A 4xx or 5xx reply is a normal `Response`. Redirects are not followed, so a 302 comes back as status 302 and can be compared with the log. An empty reply body becomes `None`, and a reply that Python's `json` module cannot read stays text. Spaces and non-ASCII characters in a path are percent-encoded. `opener` replaces the network call in a test, and `None` means the real network. Python's `json` module limits how deeply a request body can be nested here.
