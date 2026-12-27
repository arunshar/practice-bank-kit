# j032: Stale response race in a React data component

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles frontend developer (FDE style loop) | level untagged | round 1, React debugging with trivia and motivation questions | reported Aug 2026 | mentions 1

**Source:** a reported Stripe interview (Aug 2026). The full statement and the component code were available. The hint and test case panels were closed, so their content is not here. The report dates the interview itself to the period from April to June 2026.

## Problem

A page lets a user jump quickly between resources. A React component named `ResourcePanel` receives a `resourceId` prop, loads that resource and shows it. The shipped version works like this:

1. It holds two state values, `data` (starts as `null`) and `loading` (starts as `false`).
2. An effect runs each time `resourceId` changes. It sets `loading` to true and calls `fetch` on `/api/resources/<resourceId>`.
3. The effect parses the response as JSON, stores it in `data`, and sets `loading` to false.
4. The component renders `Loading...` while `loading` is true. Otherwise it renders the JSON with an indent of 2 inside a `pre` element, or `No data` when `data` is falsy.

A user picks A and then quickly picks B. The answer for A can arrive after the answer for B, and then the panel shows A while B is selected.

Repair the component so that it meets these rules:

- The panel ends on the result for the current `resourceId` only.
- When `resourceId` changes or the component unmounts, a request that no longer matters is cancelled, or its result is ignored.
- HTTP failures and network errors are handled.
- A request that no longer matters does not turn off the loading state of the current request.
- You explain why the race happens and why your repair stops it.

**Python practice version:** The source asks for React code. This bank also asks for a small Python model, so that tests can control the order of the responses. The names below are mine.

```python
class Response:                       # status: int, body: parsed JSON
class OriginalPanel:                  # the shipped component, bugs included
class ResourcePanel:                  # the repaired component
    def __init__(self, send): ...
    def select(self, resource_id): ...  # the prop gets this value
    def unmount(self): ...
    def render(self): ...               # the visible text
    # public attributes: loading, data, error

def replay(events, panel_class=ResourcePanel): ...
```

`send(resource_id, on_response, on_error)` starts a request. Later it calls `on_response(Response)` or `on_error(message)`. It returns a function that cancels the request, or `None` when it cannot cancel.

`replay` runs a scripted timeline and returns the rendered text after each event. The events are tuples:

| Event | Meaning |
|---|---|
| `("select", time, resource_id)` | The prop gets this id. |
| `("respond", time, request, status, body)` | Request number `request` gets an HTTP response. |
| `("fail", time, request, message)` | Request number `request` hits a network error. |
| `("unmount", time)` | The component leaves the page. |

Requests are numbered from 1 in the order they are sent.

## Examples

**Example 1 (from the source):** The page shows this timeline. The status and the bodies are mine.

| Time | Event |
|---|---|
| 0 ms | `resourceId` is `"A"`, and request A is sent |
| 10 ms | `resourceId` becomes `"B"`, and request B is sent |
| 50 ms | request B succeeds |
| 100 ms | request A succeeds |

```python
events = [
    ("select", 0, "A"),
    ("select", 10, "B"),
    ("respond", 50, 2, 200, {"id": "B"}),
    ("respond", 100, 1, 200, {"id": "A"}),
]
replay(events)[-1]                 # '{\n  "id": "B"\n}'
replay(events, OriginalPanel)[-1]  # '{\n  "id": "A"\n}', which is the bug
```

**Example 2 (mine):** The old request finishes first, while the current one is still open.

```python
replay([("select", 0, "A"), ("select", 10, "B"), ("respond", 20, 1, 200, {"id": "A"})])
# ["Loading...", "Loading...", "Loading..."]
```

**Example 3 (mine):** The current request fails.

```python
replay([("select", 0, "A"), ("respond", 5, 1, 404, None)])
# ["Loading...", "Error: HTTP 404"]
replay([("select", 0, "A"), ("fail", 5, 1, "offline")])
# ["Loading...", "Error: offline"]
```

## Constraints

- The React answer uses Hooks.
- The browser's own `fetch` and `AbortController` are allowed.
- The id can change many times in a short period.
- The API returns JSON, and every status outside 200 to 299 is an error.
- The source gives no time limit for the round and no size limits.

## Variants

The source lists no variants. These two are mine.

1. **No cancellation:** The transport offers no way to cancel a request. Write `UncancellablePanel(send)` with the same methods and the same visible behavior as `ResourcePanel`.
2. **SDK version:** The same report names a later onsite round where the interviewer plays a customer, and the two of you debug an async race in an SDK. It gives no code or rules. As practice, write `latest_only(function)`. It wraps an async function, and only the newest call gets an answer. An older call that has not finished is cancelled and raises `Superseded`.

## Follow-ups

The source lists no separate follow-ups. The first one is part of its task, and the others are likely questions that I added.

1. Why does the race happen, and how does your repair stop it?
2. Is cancelling the request enough on its own, or do you still need a check before you write state?
3. The user goes from A to B and back to A. Is it enough to compare the response's id with the current id?
4. What does cancelling save, and what does it not save on the server?
5. Would a debounce fix this bug?
6. How would you test the repair without waiting for real time?
7. How does the answer change when the request is a write, such as a payment?
8. How would you add a cache so that going back to A feels instant?
9. How would you run the customer role play when the customer says that the SDK shows the wrong record "sometimes"?

## Assumptions

- **Same id again:** Selecting the current id again sends nothing, because the effect does not run when its dependency is unchanged.
- **Return to an earlier id:** A, then B, then A sends three requests. Only the third may write state, even though the first one has the same id.
- **New selection:** It clears the old data and the old error at once and shows `Loading...`.
- **Null body:** Only a JSON `null` reads as `No data` in the repaired panels. The bodies `0`, `false`, `""`, `[]` and `{}` are shown as JSON. The shipped version shows `No data` for the four falsy JavaScript values, and `OriginalPanel` keeps that.
- **Error text:** An HTTP failure shows `Error: HTTP <status>`. A network error shows `Error: <message>`, and an empty message becomes `Unable to load resource`. The source asks only that errors are handled.
- **Original on errors:** `OriginalPanel` shows the body of a failed response as data, and it stays on `Loading...` after a network error.
- **Unreadable body:** The transport reports a body that is not valid JSON through `on_error`.
- **Before the first selection:** The panel shows `No data`.
- **After unmount:** `render` returns an empty string, and later completions change no attribute of a repaired panel. A second unmount does nothing. A later `select` raises `RuntimeError`.
- **Order of steps:** The old request is cancelled before the new one is sent. An unfinished request is cancelled at most once, and a finished one is not cancelled.
- **Cancel inside `replay`:** Cancelling has no effect there. A cancelled request still delivers its scripted result, because a result can arrive just before the cancel.
- **Equal times:** Events with the same time run in list order.
- **Two completions:** A panel ignores a second completion of the same request. `replay` rejects such a timeline.
- **Bad input:** These cases raise `ValueError`: an empty or non-string id, a status outside 100 to 599, a request number that was not sent, a time that is negative or goes backward, an unknown event, and a `select` event after `unmount` in `replay`.
- **SDK calls:** An error from an older call also becomes `Superseded`. When the caller itself is cancelled during the call, the call ends as cancelled, even if the wrapped function ignores the cancel. A cancel that the caller handled before the call does not count.
