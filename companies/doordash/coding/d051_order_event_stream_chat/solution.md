# d051: Solution

## Clarifying questions

**Clarifying questions:**

1. What fields does an event have, and who assigns the id?
2. Does a reconnecting client need the events that it missed, or only new ones?
3. How long does the server keep history, and may it live in memory?
4. Does the app run in one process or on several instances?
5. Is a mock reply acceptable for the chat, or is there a model key?
6. Which part do you care about most, so that I spend the hour there?

## Brute force

**Brute force:** The server keeps a list. The page polls `GET /api/events` every second and draws the whole reply. Each poll costs $O(n)$ for $n$ stored events, for every client, even when nothing changed. New events also wait up to one polling period. If the page instead appends events and checks for a repeat by scanning its list, $n$ events cost $O(n^2)$ comparisons.

## Optimal approach

**Optimal approach:** Open one SSE stream per page and push each event when it is created. The key insight is that one increasing integer id solves three problems.

1. It tells the server where a returning client stopped. The browser sends it back in the `Last-Event-ID` header.
2. It tells the client which events it already has, so history and stream may overlap safely.
3. It shows a gap. Ids have no holes, so the server knows that events were dropped when the client's next id is older than the oldest retained one.

The server must add a client and copy the missed events in one step that no new event can interrupt. Python uses one lock for this. In Node the step is synchronous code on one thread, so it needs no lock.

A new client gets the whole retained history from the stream. This closes the window between the history request and the stream request.

## Why it is optimal

**Why it is optimal:** Sending $k$ missed events takes at least $\Omega(k)$ work, because each one must be written. Delivering one event to $c$ open connections takes at least $\Omega(c)$, because each connection needs its own write. The design meets both, apart from the size of the message itself. It reads the $k$ missed events from the newest end of the queue, so it does not walk the older history.

## Complexity

**Complexity:**

| Operation | Time | Space |
|---|---|---|
| `create` | $O(c)$ for $c$ connections | one stored event, plus one pending block per connection |
| `connect` | $O(k)$ for $k$ replayed events | $O(k)$ |
| `history` | $O(n)$ | $O(n)$ |
| `Feed.add` | $O(\log n)$ for the newest id, $O(n)$ for an older one | $O(n)$ in total |

The Next.js code below is shorter and simpler than the Python. It scans the history on connect, which is $O(n)$, and its `merge` sorts again after each new event. Both are fine for 1,000 events. Say this aloud, and name the change that you would make for much larger histories.

## Next.js implementation

Node 25 ran `lib/events.ts`, `lib/merge.ts` and the three route files, and a small script called the handlers with standard `Request` objects. That run did not type check the code. The code has not been run inside Next.js, and the two `.tsx` files have not been run at all.

`lib/events.ts`

```ts
export type EventItem = { id: number; type: string; message: string };
type Send = (text: string) => void;

export const RELOAD = "event: reload\ndata: {}\n\n";
const frame = (e: EventItem) => `id: ${e.id}\ndata: ${JSON.stringify(e)}\n\n`;

export function createStore(retention = 5000) {
  const events: EventItem[] = [];
  const clients = new Set<Send>();
  let newest = 0;
  return {
    create(type: string, message: string) {
      const event = { id: ++newest, type, message };
      events.push(event);
      if (events.length > retention) events.shift();
      const text = frame(event);
      clients.forEach((send) => send(text));
      return event;
    },
    history: () => events.slice(),
    clientCount: () => clients.size,
    // Synchronous on purpose: no event can be created between the replay and the add.
    connect(lastId: number | null, send: Send) {
      const oldest = newest - events.length + 1;
      const reload = lastId !== null && (lastId > newest || lastId + 1 < oldest);
      if (reload) send(RELOAD);
      for (const e of events) {
        if (reload || lastId === null || e.id > lastId) send(frame(e));
      }
      clients.add(send);
      return () => {
        clients.delete(send);
      };
    },
  };
}

// One store per process, kept across hot reloads and separate route bundles.
const holder = globalThis as typeof globalThis & { eventStore?: ReturnType<typeof createStore> };
export const store = (holder.eventStore ??= createStore());
```

`app/api/events/route.ts`

```ts
import { store } from "@/lib/events";

export const dynamic = "force-dynamic";

const isText = (v: unknown): v is string => typeof v === "string" && v.trim() !== "";

export async function GET() {
  return Response.json(store.history());
}

export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  if (!body || !isText(body.type) || !isText(body.message)) {
    return Response.json({ error: "type and message are required" }, { status: 400 });
  }
  return Response.json(store.create(body.type, body.message), { status: 201 });
}
```

`app/api/events/stream/route.ts`

```ts
import { store } from "@/lib/events";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  // The header is newer than the query value, so it wins.
  const raw =
    request.headers.get("last-event-id") ?? new URL(request.url).searchParams.get("lastEventId");
  const lastId = raw !== null && /^[0-9]{1,18}$/.test(raw) ? Number(raw) : null;
  const encoder = new TextEncoder();
  let stop = () => {};

  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      let done = false;
      let unsubscribe = () => {};
      let timer: ReturnType<typeof setInterval> | undefined;
      stop = () => {
        if (done) return;
        done = true;
        clearInterval(timer);
        unsubscribe();
        try {
          controller.close();
        } catch {
          // The reader already cancelled the stream.
        }
      };
      const send = (text: string) => {
        if (done) return;
        try {
          controller.enqueue(encoder.encode(text));
        } catch {
          stop();
        }
      };
      if (request.signal.aborted) return stop();
      request.signal.addEventListener("abort", stop);
      send("retry: 2000\n\n");
      unsubscribe = store.connect(lastId, send);
      timer = setInterval(() => send(": keep-alive\n\n"), 15000);
    },
    cancel() {
      stop();
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      "X-Accel-Buffering": "no",
    },
  });
}
```

`app/api/chat/route.ts`

```ts
// MOCK chat service. No model is called.
export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  const text = typeof body?.text === "string" ? body.text.trim() : "";
  if (!text) return Response.json({ error: "text is required" }, { status: 400 });
  return Response.json({ reply: `[mock] You said: ${text}` });
}
```

`lib/merge.ts`

```ts
import type { EventItem } from "./events";

export function merge(shown: EventItem[], incoming: EventItem[]): EventItem[] {
  const byId = new Map(shown.map((e) => [e.id, e]));
  let added = false;
  for (const e of incoming) {
    if (!byId.has(e.id)) {
      byId.set(e.id, e);
      added = true;
    }
  }
  return added ? [...byId.values()].sort((a, b) => a.id - b.id) : shown;
}
```

`app/page.tsx` (not run)

```tsx
"use client";

import { useEffect, useState } from "react";
import type { EventItem } from "@/lib/events";
import { merge } from "@/lib/merge";
import Chat from "@/components/Chat";

export default function Page() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [status, setStatus] = useState("connecting");

  useEffect(() => {
    let active = true;
    let reloaded = false; // a history reply from before a reload must not come back
    let lastId = "";
    let source: EventSource;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const open = () => {
      const query = lastId ? `?lastEventId=${lastId}` : "";
      source = new EventSource(`/api/events/stream${query}`);
      source.onopen = () => setStatus("live");
      source.onmessage = (message) => {
        lastId = message.lastEventId;
        const event: EventItem = JSON.parse(message.data);
        setEvents((shown) => merge(shown, [event]));
      };
      source.addEventListener("reload", () => {
        reloaded = true;
        lastId = "";
        setEvents([]);
      });
      source.onerror = () => {
        // CONNECTING means that the browser retries by itself. CLOSED means that it gave up.
        const closed = source.readyState === EventSource.CLOSED;
        setStatus(closed ? "closed" : "reconnecting");
        if (closed) timer = setTimeout(open, 3000);
      };
    };

    open();
    fetch("/api/events")
      .then((r) => (r.ok ? r.json() : []))
      .then((history) => {
        if (active && !reloaded) setEvents((shown) => merge(shown, history));
      })
      .catch(() => {});

    return () => {
      active = false;
      clearTimeout(timer);
      source.close();
    };
  }, []);

  return (
    <main>
      <p role="status">Stream: {status}</p>
      <ul>
        {events.map((e) => (
          <li key={e.id}>
            #{e.id} {e.type}: {e.message}
          </li>
        ))}
      </ul>
      <Chat />
    </main>
  );
}
```

`components/Chat.tsx` (not run)

```tsx
"use client";

import { FormEvent, useState } from "react";

type Message = { role: "user" | "assistant"; text: string };

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function submit(form: FormEvent) {
    form.preventDefault();
    const text = input.trim();
    if (!text || sending) return;
    setSending(true);
    setError("");
    setMessages((m) => [...m, { role: "user", text }]);
    setInput("");
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
        signal: AbortSignal.timeout(10000),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const { reply } = await response.json();
      setMessages((m) => [...m, { role: "assistant", text: reply }]);
    } catch {
      setError("The reply failed. Send it again.");
      setInput(text);
    } finally {
      setSending(false);
    }
  }

  return (
    <section aria-label="Chat (mock service)">
      <h2>Chat (mock service)</h2>
      {messages.map((m, i) => (
        <p key={i}>
          <b>{m.role}:</b> {m.text}
        </p>
      ))}
      {error && <p role="alert">{error}</p>}
      <form onSubmit={submit}>
        <input value={input} onChange={(e) => setInput(e.target.value)} />
        <button disabled={sending}>{sending ? "Sending..." : "Send"}</button>
      </form>
    </section>
  );
}
```

The component is simpler than `ChatState` in `solution.py`. It puts the failed text back in the input, so a second send adds the message to the list again. `ChatState.retry` avoids that repeat.

## Variants

**Variants:** The source reports none. Two likely extensions are these.

- **Filter by type:** Keep the global ids and filter on write. The client then sees holes in its ids, so it must not treat a hole as loss.
- **Streaming chat reply:** Return a stream from the chat route and append each piece to the last message.

## Follow-ups

**Follow-ups:**

1. **How did you use AI tools and check them:** A strong answer is concrete. "I write the event contract and the reconnect rule first, and I give both to the tool. I ask for one small piece at a time and read each diff. I check behavior myself with `curl -N` on the stream. I post an event, stop the client and resume with a `Last-Event-ID` header." Add one suggestion that you rejected and why. Report only the checks that you really ran.
2. **The server restarts:** Ids start at 1 again. A returning client with a larger id gets the reload block, clears its list and takes the new events. The rule fails when the new process has already issued as many ids as the client saw. The fix is an id such as `<process start>-<number>`, so the server can tell the processes apart.
3. **An event arrives between history and stream:** The page still shows it, because a stream without a last id replays all retained events. The client drops the overlap by id. With a long history, I would instead return the newest id with the history and open the stream after that id.
4. **Several instances:** Memory is no longer enough. A shared log such as Redis Streams or Kafka keeps the history and assigns ordered ids. Every instance reads the log and writes to its own clients. A client can then reconnect to any instance.
5. **A slow client:** `controller.enqueue` does not block, so unread data collects in memory. I would check `controller.desiredSize` and close a connection that falls too far behind. It then reconnects and resumes from its last id. The Python model has the same gap, because its pending list has no limit.
6. **Proxies:** A comment line every 15 seconds keeps an idle connection open. `no-transform` and `X-Accel-Buffering: no` ask proxies not to buffer. I would still test through the real proxy.
7. **SSE, WebSockets or polling:** The events flow one way, so SSE fits. It is plain HTTP and the browser reconnects by itself. WebSockets fit two-way, frequent or binary traffic. Polling fits rare updates where some delay is acceptable. Over HTTP/1.1 a browser allows only about six connections per origin, so many open tabs can block each other.
8. **100,000 events:** Draw only the visible rows with a virtual list. Collect events for one animation frame and update state once. Keep the list sorted by appending, and cap how many rows stay in memory. Load older events by page.
9. **Token streaming:** The chat request is a POST, and `EventSource` only sends GET. I would read `response.body` with a reader and append each decoded piece. A stop button would call `AbortController.abort`, and the server would cancel the model call.

## Pitfalls

**Pitfalls:**

- **Named events:** A block with `event: order` does not reach `onmessage`. The client needs `addEventListener("order", ...)`.
- **Missing blank line:** The browser dispatches nothing until the block ends with an empty line.
- **Two stores:** A module variable can exist twice in development. Keep the store on `globalThis`.
- **Leaks:** Remove the client on abort and on cancel, and clear the keep-alive timer.
- **Cached route:** Mark the routes `force-dynamic`, so that history is not served from a build-time cache.
- **Effect cleanup:** React runs effects twice in development. Without `source.close()`, the page holds two streams.
- **Serverless hosting:** Each instance has its own memory, and long responses may be cut off.
- **Silent loss:** A limited history drops events. Tell the client with a reload block instead of skipping them.

## How to say it in the interview

**How to say it in the interview:**

1. "I will agree on the event shape, the reconnect rule and the order of work. SSE comes first, and chat comes last."
2. "I will build the store and the POST endpoint, and check them with `curl`."
3. "Now I add the stream. One increasing id handles resume and repeats."
4. "I will cut the connection and resume it, to prove that nothing is lost or shown twice."
5. "The page merges history and stream by id and shows the status."
6. "The chat uses a labeled mock. For production I would move the history to a shared log, limit slow clients and add a process mark to the id."
