# d051: Event stream app with REST endpoints and an AI chat component

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles untagged | level untagged | round coding, about 60 minutes, Cursor and Claude allowed | reported month untagged | mentions 1

**Source:** This is a reported DoorDash interview (month not given). The page separates what the report said from practice assumptions that it added. The report gave no event schema, endpoint contract or chat model.

## Problem

Build a small Next.js app in about 60 minutes. You may use Cursor and Claude.

The report asked for four things:

1. REST endpoints.
2. An endpoint that streams events to the browser with Server-Sent Events (SSE).
3. A page that shows the streamed events.
4. An AI chat component.

SSE and the way you work with AI tools are the main focus. Finishing the chat component matters less. You should be able to explain how the tools helped you and how you checked their output yourself.

**Practice assumptions from the page (not confirmed):**

- An event is `{id, type, message}`. Ids increase while one server process runs.
- `POST /api/events` creates an event.
- `GET /api/events` returns the history.
- `GET /api/events/stream` opens the stream.
- The page loads the history, keeps showing new events and shows the connection status.
- The app supports reconnection. The server keeps the history in memory and sends the events after the last id that the client received. The client never shows one id twice.
- The chat component has a message list, an input, a sending state and error feedback. A clearly labeled mock service is fine when you have no model credentials.
- You check behavior with a few events, and continuous display with 1,000 events.

**Interface for this drill:** The real task is a web app. This drill practices its logic in Python, so that tests can run it. All of these names and shapes are my choice.

- `EventStore(retention=None)` holds the events on the server. `retention` is the largest number of events that it keeps.
- `store.create(event_type, message)` returns the new event as a dict.
- `store.history()` returns the kept events, oldest first.
- `store.connect(last_event_id=None)` returns a `Connection`.
- `store.connection_count` is the number of open connections.
- `connection.frames()` returns the SSE text blocks that the server should write now. Each block is returned once.
- `connection.close()` ends the connection.
- `format_frame(event)` returns one event as SSE text. `RELOAD_FRAME` is the block that tells a client to drop what it shows.
- `parse_last_event_id(value)` reads the `Last-Event-ID` header text.
- `handle_request(store, method, path, body=None)` returns `{"status": ..., "body": ...}`.
- `Feed()` holds what the page shows. It has `add(event)`, `events()`, `clear()`, `last_id`, `status`, `opened()` and `failed(permanent=False)`.
- `ChatState()` holds what the chat component shows. It has `messages`, `sending`, `error`, `submit(text)`, `retry()`, `resolve(request_id, reply)` and `reject(request_id, reason)`.
- `mock_reply(messages)` is the labeled stand-in for a model.

The exact rules for each name are in the docstrings of your practice file and in the Assumptions section.

## Examples

**From the source:** The page connects. You then create `Order accepted` through REST, and it appears in the stream. After a reconnect, no shown event appears twice, and no new event that is still retained is lost.

**From the source:** The request and reply for one create are these.

```text
Input:  {"initialEvents":[],"request":{"method":"POST","path":"/api/events","body":{"type":"order","message":"Order accepted"}}}
Output: {"status":201,"body":{"id":1,"type":"order","message":"Order accepted"}}
```

**Mine:** A client received id 1 and then lost its connection. Two more events were created. It reconnects with `Last-Event-ID: 1` and gets these two blocks.

```text
id: 2
data: {"id":2,"type":"order","message":"Order picked up"}

id: 3
data: {"id":3,"type":"order","message":"Order delivered"}

```

**Mine:** The store keeps 2 events and has created 5. A client that reconnects with last id 1 gets the reload block, and then events 4 and 5.

```text
event: reload
data: {}

```

## Constraints

- The round lasts about 60 minutes.
- The source uses Next.js.
- The source gives no concurrency or capacity target.
- The page suggests 1,000 events as the test for continuous display.
- The history lives in memory in one server process.

## Variants

The source reports no variants.

## Follow-ups

The first follow-up comes from the source. I added the others for practice.

1. How did the AI tools help your implementation, and how did you check their output by hand?
2. The server restarts and ids start at 1 again. What does a connected page show?
3. An event is created after the page loads the history and before the stream opens. Does the page show it?
4. The app now runs on several server instances. What changes?
5. One client reads very slowly. What happens to the server's memory?
6. A proxy closes idle connections or buffers the response. What do you do?
7. Why SSE here, and when would you choose WebSockets or polling?
8. The page must stay smooth with 100,000 events. What changes?
9. How would you stream the chat reply token by token?

## Assumptions

The page's practice assumptions are listed under Problem. Every rule below is my own choice for an open point.

1. **Ids:** The first id is 1 and each new event adds 1. A client cannot choose an id, so an `id` in a request body is ignored.
2. **Fields:** `type` and `message` must be strings that hold at least one non-space character. They are stored as given. Anything else raises `ValueError`, and the REST endpoint answers 400.
3. **Routes:** An unknown path answers 404. A known path with another method answers 405. The stream path is not handled by `handle_request`, because its reply does not end.
4. **Retention:** `None` keeps everything. A number keeps the newest events up to that number. It must be at least 1.
5. **First connection:** A connection without a last id receives every retained event, and then new events.
6. **Reconnection:** A connection with last id `k` receives the retained events with ids greater than `k`, and then new events. Event `k` is not sent again. Last id 0 means that the client has nothing.
7. **Reload:** The first block is `RELOAD_FRAME` in two cases. The first case is that an event after `k` was already dropped. The second case is that `k` is greater than the newest id, which happens after a restart. In both cases all retained events follow. A `k` that equals the oldest retained id minus 1 is not a gap.
8. **Bad header:** `parse_last_event_id` accepts only the ten ASCII digits, at most 18 of them. Anything else, including an empty value, counts as no last id.
9. **Bad argument:** `store.connect` raises `ValueError` for a negative id.
10. **Closed connection:** `frames()` returns an empty list after `close()`. Closing twice is allowed.
11. **Feed order:** The page shows events by id, smallest first, even when history and stream replies arrive in any order. `add` returns `False` for an id that is already shown, and it raises `ValueError` for an id that is not a positive integer.
12. **Status:** The status starts as `connecting`. `opened()` sets `live`. `failed()` sets `reconnecting`, and `failed(permanent=True)` sets `closed`.
13. **Chat input:** The text is trimmed. Empty text is refused. A second send is refused while one is in progress.
14. **Chat failure:** The user's message stays in the list and `error` is set. `retry()` asks again and does not add the message twice. A new message clears the error.
15. **Late replies:** A reply or failure for a request that is no longer current is ignored.
