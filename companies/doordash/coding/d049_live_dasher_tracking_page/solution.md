# d049 solution: live dasher tracking page

The source page tests only the state rule in Python. The interview itself is a JavaScript build with an AI coding tool, so this file covers both.

**Clarifying questions:**

- What does the backend skeleton already provide? Does it have the stream endpoint, a simulator for the dasher and an event log?
- What fields does an event carry, and are the ids ordered? Are they ordered per order or globally?
- Does the server replay missed events after a reconnect, or does it only send the latest position?
- Should the page draw a map, or is a text readout of the coordinates enough?
- What should the page do after `delivered`?
- Which AI tool may I use, and do you want to see my prompts as I go?

**Brute force:** Keep every event received. On each new event, filter the list to this order, find the highest id and take the first copy of it. Each update takes $O(n)$ time, so $n$ updates take $O(n^2)$ time, and the memory grows with $n$. It is correct, and the random test uses it as the reference.

**Optimal approach:** Keep one small state and the highest id applied so far. An event changes the state only when it belongs to this order and its id is larger. The key insight is that this one comparison handles duplicates, stale events and replay overlap together. The applied ids increase strictly, so the stored id is always the largest own id seen. The state therefore equals the first copy of the event with the highest own id.

The page then has three separate parts. A pure function computes the next state. A small client owns the stream and the connection state. The view only draws what the client reports.

**Why it is optimal:** Suppose that an algorithm never reads one event of the input. We can make that event belong to this order and give it an id above all the others. The correct answer changes, and the algorithm cannot notice. So any correct method reads all $n$ events in the worst case. The state rule reads each event once and stores a fixed amount of data.

**Complexity:**

- One `apply_event` takes $O(1)$ time, because order ids are at most 100 characters.
- `reduce_events` takes $O(n)$ time and $O(1)$ extra space beyond its input. `run` also holds the parsed input, which is $O(n)$ space.
- `replay_after` takes $O(n + k \log k)$ time for a log of $n$ events with $k$ missed ones. A real server keeps a sorted log per order and binary searches it.
- `SSEParser` rejoins the unfinished line on every piece. One very long line that arrives in many tiny pieces therefore costs quadratic time. Normal frames are short, and a production parser would also cap the line length.

**Variants:**

1. **Opaque ids:** Ids can no longer be compared, so remember the last `capacity` applied ids and drop repeats. The status may only move forward, which blocks some old events. This is weaker than ordered ids. An old position with the same status can still be applied after its id is forgotten. Ask the server for a sequence number or a server timestamp.
2. **Several orders:** Keep a map from order id to state and apply the same rule to the matching entry. It takes $O(n + m)$ expected time for $n$ events and $m$ tracked orders. In a browser, also prefer one stream for all orders, because browsers allow about six HTTP/1.1 connections per origin.
3. **Snapshot only:** The state rule needs no change, because it already accepts a gap in ids. The server sends the current position with its id as the first message after each connect. The page loses the path between the two points.
4. **Polling or WebSockets:** Polling asks for the snapshot every few seconds, so it is simple and late. A WebSocket carries data both ways, but you write the reconnect and resume logic yourself. SSE fits one-way updates, because `EventSource` reconnects by itself and resends the last id.

## How to run the AI-assisted round

**Model choice:** Say what each step needs. I would use a stronger reasoning model for the plan, the event contract and the review. I would use a faster model for mechanical work, such as styles and test boilerplate. Then say that the tool's output is a draft that you verify.

**First prompt:**

```text
Read the repo and tell me how the backend serves /api/orders/{order_id}/tracking.
Do not edit any file yet. List the event fields, how ids are assigned, and whether
a reconnect with Last-Event-ID replays missed events. List what you could not verify.
Then propose a plan in four small commits, one per milestone, with the tests for each.
```

**Prompt for one milestone:**

```text
Milestone 3. Write a pure function applyEvent(state, event) in reducer.mjs.
Ignore events for other orders and events whose id is not greater than lastEventId.
Return the same object when you ignore an event. No framework imports.
Write the tests first: duplicate, stale, other order, gap, bad coordinates.
Stop after the tests pass and show me the diff.
```

**Review checklist for the generated code:**

- A named event needs `addEventListener("location", ...)`. `onmessage` receives only unnamed messages.
- The effect closes the stream in its cleanup, and it depends on the order id.
- A callback from an old stream cannot change the new page.
- The id is converted to a number. Comparing the strings `"10"` and `"9"` gives the wrong result.
- The code does not open its own retry loop on top of the automatic one.
- The server removes its subscription and timer when the response closes.
- The server checks that this user may see this order.

**PR description:**

```text
What: live tracking page for one order, fed by SSE.
Commits: connection states, location updates, dedupe and cleanup, tests.
Contract assumed: integer ids per order, ordered replay after Last-Event-ID.
Verified: list only the test runs and the manual checks that you really did.
Not done: map drawing, staleness warning, load test.
```

## Front-end code

When this bank was built, `reducer.mjs`, `tracker.mjs` and `server.mjs` ran in Node with a fake `EventSource`, a fake request and a fake response. They have not run in a browser or behind a real HTTP server. The React component and the Playwright test have not been run. The function names `readAfter` and `subscribe` are placeholders for the skeleton's own log.

`reducer.mjs`:

```js
const STATUSES = ['assigned', 'picked_up', 'delivered'];

export const initialState = (orderId) =>
  ({ order_id: orderId, last_event_id: 0, location: null, status: 'waiting' });

export function isEvent(e) {
  return e !== null && typeof e === 'object'
    && Number.isInteger(e.id) && e.id >= 1 && e.id <= 1e9
    && typeof e.order_id === 'string'
    && Number.isFinite(e.lat) && Math.abs(e.lat) <= 90
    && Number.isFinite(e.lng) && Math.abs(e.lng) <= 180
    && STATUSES.includes(e.status);
}

export function applyEvent(state, e) {
  if (e.order_id !== state.order_id || e.id <= state.last_event_id) return state;
  return { order_id: state.order_id, last_event_id: e.id,
           location: { lat: e.lat, lng: e.lng }, status: e.status };
}
```

`tracker.mjs`:

```js
import { applyEvent, initialState, isEvent } from './reducer.mjs';

export function createTracker({ orderId, onChange, EventSourceImpl = globalThis.EventSource }) {
  let view = { connection: 'waiting', state: initialState(orderId), rejected: 0 };
  let source = null;

  const emit = (patch) => { view = { ...view, ...patch }; onChange(view); };

  function close(connection = 'closed') {
    const old = source;
    source = null;
    old?.close();
    emit({ connection });
  }

  function open() {
    const resume = view.state.last_event_id;
    const url = `/api/orders/${encodeURIComponent(orderId)}/tracking`
      + (resume ? `?last_event_id=${resume}` : '');
    const es = new EventSourceImpl(url);
    source = es;
    es.onopen = () => { if (es === source) emit({ connection: 'connected' }); };
    es.onerror = () => {
      if (es !== source) return;
      // readyState 2 is CLOSED: the browser will not retry this stream.
      if (es.readyState === 2) close('failed');
      else emit({ connection: 'reconnecting' });
    };
    es.addEventListener('location', (message) => {
      if (es !== source) return;
      let event = null;
      try {
        event = { ...JSON.parse(message.data), id: Number(message.lastEventId) };
      } catch { /* counted below */ }
      if (!isEvent(event)) return emit({ rejected: view.rejected + 1 });
      const state = applyEvent(view.state, event);
      if (state === view.state) return;
      emit({ state });
      if (state.status === 'delivered') close();
    });
  }

  return {
    start() {
      if (source || view.state.status === 'delivered') return;
      emit({ connection: 'waiting' });
      open();
    },
    retry() { if (view.connection === 'failed') { emit({ connection: 'reconnecting' }); open(); } },
    close: () => close(),
  };
}
```

`Tracking.jsx`:

```jsx
import { useEffect, useRef, useState } from 'react';
import { createTracker } from './tracker.mjs';

export function Tracking({ orderId }) {
  const [view, setView] = useState(null);
  const tracker = useRef(null);

  useEffect(() => {
    let live = true;
    const t = createTracker({ orderId, onChange: (v) => live && setView(v) });
    tracker.current = t;
    setView(null);
    t.start();
    return () => { live = false; t.close(); };
  }, [orderId]);

  // The first render after an order change still holds the old view.
  const v = view?.state.order_id === orderId ? view : null;
  const location = v?.state.location;
  return (
    <main>
      <p role="status" data-testid="connection">{v?.connection ?? 'waiting'}</p>
      <p data-testid="status">{v?.state.status ?? 'waiting'}</p>
      <p data-testid="location">
        {location ? `${location.lat}, ${location.lng}` : 'No location yet'}
      </p>
      {v?.connection === 'failed' && (
        <button onClick={() => tracker.current.retry()}>Try again</button>
      )}
    </main>
  );
}
```

`server.mjs`:

```js
export async function trackingHandler(req, res, { orderId, readAfter, subscribe, heartbeatMs = 15000 }) {
  // The route must authorize the user for orderId before it calls this handler.
  const url = new URL(req.url, 'http://localhost');
  // The header is newer than the query when the browser reconnects by itself.
  const raw = req.headers['last-event-id'] || url.searchParams.get('last_event_id') || '0';
  if (!/^[0-9]{1,10}$/.test(raw) || Number(raw) > 1e9) {
    res.writeHead(400);
    return res.end();
  }
  res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache' });
  res.write('retry: 2000\n\n');

  let lastSent = Number(raw);
  let pending = [];
  const send = ({ id, ...data }) => {
    if (id <= lastSent) return;
    lastSent = id;
    res.write(`id: ${id}\nevent: location\ndata: ${JSON.stringify(data)}\n\n`);
  };
  // Subscribe before the replay, so that no event falls between the two.
  const unsubscribe = subscribe(orderId, (e) => (pending ? pending.push(e) : send(e)));
  const heartbeat = setInterval(() => res.write(': ping\n\n'), heartbeatMs);
  const stop = () => { clearInterval(heartbeat); unsubscribe(); };
  res.on('close', stop);

  try {
    const missed = await readAfter(orderId, lastSent);
    if (res.destroyed) return;
    missed.forEach(send);
    pending.sort((a, b) => a.id - b.id).forEach(send);
    pending = null;
  } catch {
    res.end(); // the browser reconnects and asks again
  }
}
```

A Playwright test, not run. A fulfilled route ends the response, so the browser reconnects and receives the same frames again. That exercises the duplicate rule. A browser may still report `connected` briefly on each attempt, and the assertion waits for `reconnecting`.

```js
import { test, expect } from '@playwright/test';

test('shows the newest location and survives a replay', async ({ page }) => {
  const frame = (id, lat) => `id: ${id}\nevent: location\ndata: `
    + JSON.stringify({ order_id: 'o1', lat, lng: -122.4, status: 'picked_up' }) + '\n\n';
  await page.route('**/api/orders/o1/tracking*', (route) => route.fulfill({
    contentType: 'text/event-stream',
    body: 'retry: 500\n\n' + frame(7, 37.7) + frame(5, 1),
  }));
  await page.goto('/orders/o1');
  await expect(page.getByTestId('location')).toHaveText('37.7, -122.4');
  await expect(page.getByTestId('connection')).toHaveText('reconnecting');
});
```

**Follow-ups:**

1. **First prompt and model:** Ask the tool to read and plan before it edits, as in the first prompt above. Choose the model by the risk of the step, and say why aloud.
2. **Review of generated code:** Walk the checklist above against the diff. Run the tests, then break the rule on purpose and watch a test fail. Reject changes that you did not ask for.
3. **What `EventSource` does alone:** After a dropped connection it waits and reconnects. It sends `Last-Event-ID` with the last id it saw. The server can set the delay with a `retry:` line. It does not retry after a failed response, such as a wrong status or content type, and then `readyState` is `CLOSED`. A 204 response also tells it to stop.
4. **Replay gap:** An event can arrive after the log query and before the subscription. Subscribe first, hold the live events, replay the log, then send the held ones. Drop ids that were already sent. This relies on the live feed delivering each order's events in id order.
5. **Playwright:** Route the stream to fixed frames for the view tests. Add one test against the real server that drops the connection and checks the replay. A fulfilled route cannot keep a stream open, so it cannot test a long live session.
6. **Silent dasher:** The connection state says nothing about the data. Show the age of the last location and warn after a limit. A comment heartbeat does not reach JavaScript, so it cannot drive that timer. Send a named heartbeat event if the page must detect a dead stream.
7. **Ten thousand watchers:** Each one holds an open connection, so use an event-driven server. Publish location updates through a pub/sub layer, so that any server can serve any order. Send at most one position per interval, and drop older positions for slow clients. Add jitter to the retry delay, so that a restart does not bring everyone back at once.
8. **Access control:** Check on every connect that the signed-in user owns the order. `EventSource` cannot set custom headers, so use a session cookie or a short-lived signed token. Do not treat the order id as a secret.

**Pitfalls:**

- The last id is per order. If a stream leaks another order's event with a larger id, the browser stores that id. The next reconnect can then skip your own events, although the page ignored the foreign one.
- A new `EventSource` does not send `Last-Event-ID`, so a manual retry must pass the id in the URL.
- In Node, the request can emit `close` after its body is read. Watch the response for the end of the stream.
- A proxy may buffer or compress the response, and then updates arrive late in groups.
- React strict mode mounts an effect twice in development. Without cleanup, two streams stay open.
- In Python, `bool` is a kind of `int`, and `str.isdigit` accepts digits from other scripts. The code checks for both.

**How to say it in the interview:**

1. "Before I prompt, I will confirm the event fields, the id rule and whether the server replays."
2. "I will ask the tool to read the skeleton and plan four small commits. I review the plan first."
3. "The state is a pure function, so I can test it without a browser. One id comparison covers duplicates, stale events and replay overlap."
4. "The stream lives in one client with explicit connection states. I close it on unmount and ignore callbacks from old streams."
5. "I read each diff, run the unit tests and drive the page with Playwright. I will tell you what I rejected and why."
6. "For the PR, I will state the assumed contract, what I verified and what is still missing."
