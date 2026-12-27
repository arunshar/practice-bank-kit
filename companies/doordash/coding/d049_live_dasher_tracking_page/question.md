# d049: Live dasher tracking page fed by a server event stream (AI-assisted)

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** full-stack SWE
- **Level:** E4
- **Round:** not stated
- **Reported month:** Nov 2026
- **Mentions:** 1
- **Source:** a reported DoorDash interview (Nov 2026)

**What was available:** The report gives the task and how it is judged. It gives no event fields and no exact milestones. The milestones, the endpoint, the event fields and the state rules below are a practice contract, so treat them as unconfirmed. The hint and solution of the source page were not available.

## Problem

**The reported task:** You receive an existing Node backend skeleton. You build a frontend that tracks a dasher (the courier) live. Location updates arrive through Server-Sent Events (SSE).

You must use a real AI coding tool, such as Claude Code, Cursor or Codex, and work through milestones one at a time. A chat web page alone does not count. You are expected to show the following:

- How you write prompts, and why you pick a model.
- How you review generated code and apply your own engineering judgment.
- How you verify the work with unit tests and with tools such as Playwright.
- How you organize the changes and review the pull request (PR).

**Practice milestones (not confirmed):**

1. Show the connection states: waiting, connected and reconnecting.
2. Consume location events, and update the coordinates and the delivery status.
3. Handle duplicate events, stale events, events for other orders and connection cleanup.
4. Add automated tests and prepare a PR.

**The stream (not confirmed):** The endpoint is `/api/orders/{order_id}/tracking`. One frame looks like this, followed by a blank line:

```text
id: 7
event: location
data: {"order_id":"o1","lat":37.7,"lng":-122.4,"status":"picked_up"}
```

Event ids are positive integers that increase within each order. After a reconnect, the server replays the missed events in order. The delivery status is `assigned`, `picked_up` or `delivered`.

**The state rule (not confirmed):** An event object merges the SSE `id` with the JSON data. The state starts as `{"order_id": <target>, "last_event_id": 0, "location": null, "status": "waiting"}`. Events are processed in the order given. An event for another order is ignored. An event whose id is not greater than `last_event_id` is ignored. Any other event replaces the location, the status and `last_event_id`.

**The practice version in Python:** The interview answer is JavaScript. For a drill that can be tested, write this logic in Python. Item 1 is the executable subtask of the source page. Items 2 to 4 are this bank's own model of the milestones.

1. The state.
   - `initial_state(order_id)` returns the starting state.
   - `apply_event(state, event)` returns the next state. It never changes its arguments. It returns the same `state` object when the event is ignored.
   - `reduce_events(order_id, events)` returns the final state.
   - `run(input_text)` takes the JSON text `{"order_id": ..., "events": [...]}` and returns the final state as compact JSON text.
2. The wire format.
   - `format_sse(event)` returns the frame text for one event object, with its blank line.
   - `SSEParser().feed(chunk)` takes the next piece of stream text and returns the messages that are now complete. A message is `{"event": str, "data": str, "id": str}`. A piece may end anywhere.
   - `to_event(message)` returns the event object for a `location` message and `None` for any other message.
3. The server side.
   - `parse_last_event_id(header)` takes the `Last-Event-ID` header value, or `None`, and returns an integer.
   - `replay_after(log, order_id, last_event_id)` returns the events that a returning client still needs.
4. The client, `TrackingClient(order_id, connect)`.
   - `connect(url, on_open, on_message, on_error)` opens a stream and returns an object with `close()`. The client calls `connect`. The caller of `connect` later calls `on_open()`, `on_message(message)` and `on_error(closed)`. The flag `closed` is true when the stream will not retry by itself.
   - The attributes `connection`, `state` and `rejected` give the connection state, the delivery state and the count of bad messages.
   - The methods are `start()`, `retry()`, `switch_order(order_id)` and `close()`.
   - `connection` is one of `waiting`, `connected`, `reconnecting`, `failed` or `closed`.

## Examples

The first two examples come from the source. The others are ours.

**Source, the frame:** the frame shown above.

**Source, the empty input:**

```text
input  {"order_id":"o1","events":[]}
output {"order_id":"o1","last_event_id":0,"location":null,"status":"waiting"}
```

**Ours, a mixed stream for order `o1`:**

| Step | id | order_id | lat | lng | status | Result |
|---|---|---|---|---|---|---|
| 1 | 7 | o1 | 37.7 | -122.4 | picked_up | applied |
| 2 | 7 | o1 | 37.7 | -122.4 | picked_up | ignored, duplicate |
| 3 | 5 | o1 | 37.0 | -122.0 | assigned | ignored, stale |
| 4 | 9 | o2 | 40.0 | -74.0 | delivered | ignored, other order |
| 5 | 8 | o1 | 37.8 | -122.5 | picked_up | applied |

The final state is `{"order_id":"o1","last_event_id":8,"location":{"lat":37.8,"lng":-122.5},"status":"picked_up"}`.

**Ours, a reconnect:** The server holds events 1, 2 and 3 for `o1`. A client that sends `Last-Event-ID: 1` receives events 2 and 3.

## Constraints

From the practice contract of the source page:

- There are 0 to 100000 events.
- Ids are integers from 1 to 1000000000.
- An order id has 1 to 100 characters.
- Latitude is in [-90, 90] and longitude is in [-180, 180].
- Event shapes are valid, and the status never moves backward as ids increase within one order.

Added by this bank:

- The Python functions raise `ValueError` for an invalid event, order id or header.

## Variants

The source shows no variants. These are ours:

1. The stream ids are opaque strings and do not increase. Write `OpaqueIdTracker(order_id, capacity)`. Its `apply(event)` returns the current state, and its attribute `state` holds it. It drops an id that is among the last `capacity` applied ids, and the status never moves backward.
2. One page tracks several orders at once. Write `reduce_many(order_ids, events)`, which returns a dictionary from each tracked order id to its final state.
3. The server cannot replay old events. It can only return the current snapshot, which carries the latest id. What changes?
4. The same page is built with polling or with WebSockets. What changes?

## Follow-ups

The source shows no follow-ups. These are ours:

1. What do you write in your first prompt, and which model do you pick?
2. What do you check in the generated code before you accept it?
3. What does the browser's `EventSource` do on its own after the network drops?
4. The server's log lives in a database. How can an event be lost between the replay and the live feed?
5. How do you test the page in a real browser with Playwright?
6. The dasher stops sending updates, but the connection stays open. What does the page show?
7. What changes when ten thousand customers watch at the same time?
8. How do you keep one customer from watching another customer's order?

## Assumptions

- **Scope of the Python model:** Only the state rule comes from the source page. The parser, the server helpers and the client are our own model, so their names are ours.
- **Location shape:** A set location is `{"lat": number, "lng": number}`. The source shows only the empty case.
- **Ties:** An id equal to `last_event_id` is ignored, even if its other fields differ. The first copy wins.
- **Other orders:** They never change `last_event_id`. Order ids match exactly, including case.
- **Gaps:** A jump in ids is accepted. The client does not wait for the missing ids.
- **Status:** The client trusts the server's promise and does not check for a backward move. `waiting` is only the starting value, so an event with status `waiting` is invalid.
- **Numbers:** A boolean is not an id or a coordinate. A coordinate that is not a number, including NaN, is invalid. Extra event fields are ignored.
- **Parser:** It follows the SSE rules of the HTML standard. Lines end with CR LF, LF or CR. A line that starts with a colon is a comment. A message needs at least one `data` line. An `id` stays in force for later messages. An unfinished message at the end of the stream is never returned.
- **Header:** A missing or empty `Last-Event-ID` means 0. Otherwise it must be the ASCII digits of a number from 0 to 1000000000.
- **Replay:** The result holds only the events of that order with an id greater than `last_event_id`, sorted by id.
- **URL:** The order id is percent encoded. `retry()` opens a new stream and adds `?last_event_id=N` when N is above 0, because a new `EventSource` does not send the header.
- **Connection states:** `waiting` lasts until the first open. An error before the first open shows `reconnecting`. A stream that will not retry shows `failed`, and `retry()` works only then. `failed` and `closed` are our additions.
- **Delivered:** After a `delivered` event, the client closes the stream and shows `closed`.
- **Cleanup:** After `close()` or `switch_order()`, callbacks from the old stream change nothing. `start()` does nothing while a stream is open. Switching to the current order does nothing. Switching starts the new stream only if a stream was open.
- **Variant 1:** An id is a string of 1 to 100 characters. `capacity` is an integer of at least 1. An event for another order, or with an earlier status than the current one, is ignored and its id is not remembered. An ignored event returns the same state object. The state holds the string in `last_event_id`, and it starts as 0.
- **Variant 2:** An order with no events keeps the starting state. A repeated id in `order_ids` counts once. Events for untracked orders are ignored, but they must still be valid.
- **Bad messages:** The client drops a bad location message, counts it in `rejected` and keeps the stream open.
