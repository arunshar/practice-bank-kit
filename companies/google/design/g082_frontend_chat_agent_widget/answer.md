# g082 answer: Frontend chat-agent widget with streaming replies

This is a 45-minute plan. Spend about 5 minutes on clarifying, 5 on scale, 10 on the API, data model and architecture, 15 on deep dives, and the rest on failure modes, metrics and follow-ups.

## Clarify

**Functional requirements:** A host site embeds the widget with one script tag. A visitor opens the panel, sends messages, and sees agent replies stream in token by token. The visitor can stop a reply, retry a failed reply, and scroll back through earlier turns. The conversation survives a page refresh and a return visit.

**Non-functional requirements:** The first reply text should appear within about 1 second of send (time to first token, TTFT). The widget must not slow the host page, so the loader must be tiny and must not block rendering. Scrolling must stay at 60 frames per second on a mid-range phone. The widget must be isolated from host styles and scripts in both directions. It must meet WCAG 2.1 AA for accessibility.

**Non-goals:** This design does not cover file upload, voice, multi-agent handoff to human support staff, or the internals of the LLM. It also does not cover an admin console for host sites.

**Questions to ask the interviewer:** Is the visitor anonymous or logged in? Does the host need to style the widget? Must the widget work on pages with a strict Content Security Policy (CSP)? Is rich content needed beyond markdown, such as product cards?

## Scale

The arithmetic below uses the stated assumptions.

- **Widget loads:** 10 million per day. That averages 10,000,000 / 86,400 ≈ 116 loads per second, and a 5x peak gives about 580 per second.
- **Loader bandwidth:** The loader is about 5 KB gzipped, so 10,000,000 × 5 KB = 50 GB per day, all served from a CDN with long cache lifetimes.
- **Conversations:** 5 percent of loads open a chat, so 500,000 conversations per day.
- **Agent replies:** At 6 turns per conversation, there are 500,000 × 6 = 3,000,000 replies per day. That averages 3,000,000 / 86,400 ≈ 35 replies started per second, and about 175 per second at a 5x peak.
- **Stream duration:** A 500-token reply at 50 tokens per second lasts 10 seconds.
- **Concurrent open streams:** By Little's law, concurrency equals arrival rate times duration. At peak that is 175 × 10 = 1,750 open streams. Even with 10x headroom, 17,500 connections fit on a small gateway fleet.
- **Stream bytes:** If each token event carries about 40 bytes including framing, one reply is 500 × 40 = 20 KB. Daily egress is 3,000,000 × 20 KB = 60 GB.
- **Server history storage:** A conversation of 12 messages at about 1 KB each is 12 KB. Keeping 30 days gives 500,000 × 30 × 12 KB = 180 GB, which is small.
- **DOM cost without virtualization:** A support thread of 1,000 messages with about 50 DOM nodes each yields 50,000 nodes, which causes slow layout on phones. A windowed list keeps about 30 rows mounted (20 visible plus 10 overscan), so about 1,500 nodes.
- **Render rate:** Tokens arrive at 50 per second, but the screen paints at 60 frames per second at most. Coalescing tokens into one state update per animation frame caps the work at one render per frame.

The conclusion is that this system is bounded by client rendering and connection reliability, and raw throughput is not the hard part.

## API

The client talks to an edge gateway over HTTPS. All calls carry a short-lived session token in an `Authorization` header.

- `POST /v1/session` with `{siteKey, visitorToken?, visitorKey?}` returns `{sessionToken, expiresAt, config, convId, visitorKey}`. The server issues `visitorKey` as a random secret for an anonymous visitor. The widget stores it and sends it on the next visit to get the same conversation back. The server creates a conversation when none exists. The config holds theme colors, greeting text and feature flags for this host.
- `GET /v1/conversations/{convId}/messages?before={cursor}&limit=30` returns a page of messages, newest first, plus `nextCursor`. Cursor pagination stays stable while new messages arrive.
- `POST /v1/conversations/{convId}/messages` with `{clientMsgId, text, attempt}` stores the user message and starts a reply. A higher `attempt` after a failed reply starts a new reply without storing the message again. The call returns `{messageId, replyId, streamUrl}`. The `clientMsgId` is a UUID the client creates, and the server uses it as an idempotency key.
- `GET /v1/replies/{replyId}/stream` opens an SSE stream. The client sends `Last-Event-ID` on reconnect, and the server resumes from the next event.
- `POST /v1/replies/{replyId}/cancel` stops generation when the visitor presses Stop.
- `POST /v1/replies/{replyId}/feedback` with `{rating, reason?}` records a thumbs up or down.

**Stream event types:** Each SSE event has an `id` equal to a sequence number. The types are `delta` (`{seq, text}`), `tool_status` (`{seq, label}`, for example "Searching the catalog"), `done` (`{seq, finishReason, usage}`), and `error` (`{seq, code, retryable}`). The server sends a comment line every 15 seconds as a heartbeat so proxies do not close an idle stream.

## Data model

**Server side:**

- `Conversation`: `convId`, `siteId`, `visitorId`, `createdAt`, `updatedAt`, `status`.
- `Message`: `messageId`, `convId`, `clientMsgId` (unique per conversation), `role` (user or agent), `content`, `status` (complete, cancelled, failed), `createdAt`, `serverSeq`.
- `ReplyEventLog`: `replyId`, `seq`, `payload`, kept in a fast store such as Redis for about 10 minutes so a reconnecting client can replay missed events.

**Client side:**

```ts
type MessageStatus = "sending" | "sent" | "streaming" | "complete" | "cancelled" | "failed";

interface ChatMessage {
  localId: string;        // equals clientMsgId for user messages
  serverId?: string;      // filled when the server acknowledges
  role: "user" | "agent";
  chunks: string[];       // appended deltas, joined lazily for rendering
  lastSeq: number;        // highest stream seq applied, used for dedupe and resume
  status: MessageStatus;
  createdAt: number;
}

interface ConversationState {
  convId: string;
  order: string[];                      // localIds in display order
  byId: Record<string, ChatMessage>;
  oldestCursor?: string;                // for loading older pages
  activeReplyId?: string;
}
```

The store is normalized, so an update to one streaming message does not re-render the whole list. Each row subscribes only to its own message by id.

**Client cache:** IndexedDB holds the last 20 conversations and up to 200 messages each. A small `sessionStorage` entry holds the active `replyId` so a refresh can replay that stream from its first event and rebuild the partial reply.

## Architecture

```
Host page
  |
  |  <script src="cdn/loader.js" data-site-key="...">   (~5 KB, async)
  v
Loader (runs in host page)
  - injects launcher button inside a Shadow DOM root
  - on first open, creates <iframe src="widget.example.com/app">
  - talks to iframe only through postMessage with origin checks
  v
Widget app (inside iframe, own origin)
  - UI: virtualized message list, composer, stop/retry
  - Store: normalized messages, per-row subscriptions
  - Stream client: EventSource or fetch-stream reader, resume by seq
  - Cache: IndexedDB history, sessionStorage for active reply
  - Telemetry: RUM beacons, error reports
  |
  |  HTTPS (REST + SSE over HTTP/2)
  v
Edge gateway / BFF
  - auth (site key + session token), rate limits per site and visitor
  - idempotency on clientMsgId
  - fans stream events to the client, writes ReplyEventLog
  v
Conversation service  <-->  LLM orchestration and serving tier
  - persists messages        - generates tokens, calls tools
  - history API              - safety filters on input and output
```

**Request path for one turn:** The visitor types and presses Enter. The store adds the user message with status `sending` and shows it at once, which is an optimistic update. The client calls `POST /messages` with the `clientMsgId`. The gateway checks the idempotency key, saves the message, starts generation, and returns `replyId`. The client adds an empty agent message with status `streaming` and opens the SSE stream. If a reply is still streaming when the visitor sends another message, the client first calls the cancel endpoint and marks that reply `cancelled`. Each `delta` event goes into a buffer, and one `requestAnimationFrame` callback flushes the buffer into the store per frame. The `done` event marks the message `complete`, and the client writes it to IndexedDB.

**Why the iframe plus a Shadow DOM launcher:** The iframe gives a separate origin, separate JavaScript globals and separate CSS. Host scripts cannot read the conversation, and host styles cannot leak in. The launcher button lives in a Shadow DOM root on the host page because it must sit in the host layout, and a full iframe for a small button costs more memory. The iframe loads lazily on first open, so visitors who never open chat pay only for the loader.

## Deep dives

### 1. Streaming transport and resume

**Options:**

- **SSE:** It is plain HTTP, one direction from server to client, and it works through most proxies and CDNs. The browser `EventSource` reconnects on its own and sends `Last-Event-ID`. Its limits are that it supports only GET and cannot set custom headers. The fix is to read the stream with `fetch()` and a `ReadableStream` reader, which allows an `Authorization` header and gives the same text format.
- **WebSockets:** They are two-way and have low overhead per message. They need sticky connections, they are blocked by some corporate proxies, and they have no built-in resume. Chat does not need client-to-server streaming, because the user sends one message per turn.
- **gRPC-Web:** It gives typed contracts with protobuf and server streaming. It needs a proxy such as Envoy to translate, it does not support client streaming in browsers, and it adds bundle size for the runtime. It suits teams that already use gRPC end to end.
- **Long polling:** It works everywhere but adds latency and server load, so it serves only as a last fallback.

**Choice:** Use SSE semantics read through `fetch` streams over HTTP/2. HTTP/2 removes the old limit of 6 connections per domain. Every event carries a sequence number. On reconnect the client sends the last applied `seq`, and the gateway replays later events from the `ReplyEventLog`. The client drops any event whose `seq` is at or below `lastSeq`, so a replay never duplicates text. If the event log has expired, the client fetches the final message through the history API. Long polling stays as a fallback when a stream fails to open twice in a row.

### 2. Rendering a fast stream without jank

Tokens can arrive faster than the main thread can re-parse markdown. Three techniques keep the UI smooth.

- **Frame batching:** Deltas go into a plain array. One `requestAnimationFrame` callback joins them and applies a single store update. This caps renders at one per frame.
- **Incremental markdown:** Re-parsing the whole reply on every frame costs O(n) per frame and O(n²) overall. The renderer treats completed blocks (finished paragraphs and closed code fences) as frozen and memoized, and it re-parses only the last open block. An unclosed code fence or link renders as plain text until it closes, which avoids flicker.
- **Scroll anchoring:** The list sticks to the bottom only while the visitor is already at the bottom. If the visitor scrolls up to read, new text does not pull the view down, and a "Jump to latest" button appears.

Markdown output passes through a sanitizer such as DOMPurify before insertion, and links get `rel="noopener noreferrer"` and open in a new tab.

### 3. Virtualizing a list with changing row heights

A fixed-height window does not work, because rows wrap differently and the streaming row grows every frame.

- **Measure and cache heights:** Each row reports its height through a `ResizeObserver`. Unmeasured rows use an estimate based on text length. A prefix-sum array of heights maps scroll offset to row index in O(log n) by binary search.
- **Reverse list:** Chat grows at the bottom and loads older pages at the top. When an older page is prepended, the list adjusts `scrollTop` by the added height so the visible content does not jump.
- **Streaming row is pinned:** The active streaming row always stays mounted, even if the visitor scrolls far away, so its state is never lost.
- **Threshold:** Virtualization turns on only above about 100 messages. Short chats render plainly, which keeps browser find-in-page and screen-reader navigation simple for the common case.

## Trade-offs

- **Iframe versus Shadow DOM for the panel:** The iframe gives true isolation and a separate origin for storage and cookies, but it costs about 1 to 3 MB of memory and needs postMessage plumbing. Shadow DOM is lighter but shares the JavaScript realm with the host, so a hostile or buggy host can patch `fetch` or read the DOM. Isolation wins here because the widget handles visitor text.
- **Third-party storage partitioning:** Browsers partition iframe storage by top-level site. A visitor's history on site A is invisible on site B, which is the right privacy outcome. Cross-site continuity requires a logged-in visitor token from the host.
- **Optimistic send versus strict confirmation:** Optimistic send feels instant, but the UI must handle a later failure with a clear retry control on the message.
- **Client cache size:** A bigger IndexedDB cache makes reopen instant, but it holds visitor text on a shared device. The design keeps a small cache, expires it after 7 days, and clears it on logout or when the host revokes the session.
- **SSE versus gRPC-Web:** SSE is simpler and works through more networks. gRPC-Web gives typed schemas. A JSON schema with versioned event types closes most of that gap.

## Failure modes and monitoring

| Failure | Detection | Handling |
|---|---|---|
| Network drop mid-stream | `fetch` reader throws, or no heartbeat for 30 s | Reconnect with exponential backoff and jitter (0.5 s, 1 s, 2 s, cap 10 s), resume from `lastSeq` |
| Page refresh mid-stream | `sessionStorage` holds `replyId` on load | Render cached history, then replay the stream from the first event to rebuild the partial reply |
| Duplicate user message (double click, retry after timeout) | Same `clientMsgId` reaches the server twice | Server returns the original `messageId` and `replyId`, and the client merges by `localId` |
| Duplicate stream events after replay | `seq` at or below `lastSeq` | Client drops the event |
| Stream fails with `error` event | `retryable` flag in the event | Retryable errors retry once automatically. Others mark the message `failed` with a Retry button |
| Generation stalls | No `delta` for 20 s while streaming | Show a "still working" note, then cancel and offer retry at 60 s |
| Offline at send time | `navigator.onLine` is false or `fetch` fails | Queue the message in IndexedDB with status `sending`, send when online |
| Host CSP blocks the loader or iframe | Loader `error` event, or no iframe `load` within 10 s | Report to telemetry with the site id, and hide the launcher cleanly |
| Gateway or model outage | Error rate spike on stream opens | Serve a static fallback message with a support link, and stop retries with a circuit breaker |

**Core product metrics:** The product metrics are conversation start rate (opens per widget load), messages per conversation, reply completion rate, thumbs-up ratio, regenerate rate, abandonment during streaming, and resolution or deflection rate if the host defines it.

**Reliability and performance metrics:** The reliability metrics are loader size and load time at p75 and p95, iframe ready time, TTFT at p50 and p95, tokens per second as seen by the client, stream error rate, reconnect success rate, duplicate-message rate after dedupe (target zero), long tasks over 50 ms during streaming, Interaction to Next Paint (INP), and the widget's effect on the host page's Largest Contentful Paint (LCP).

**Observability:** Every request and stream carries a trace id that the client creates, and the gateway and model tier log it too. Real-user monitoring beacons are sampled at 1 to 10 percent and sent with `navigator.sendBeacon`. Every metric is sliced by site id, browser, device class and region, because one broken host page should page its owner without hiding inside the global average. Error reports strip message text before they leave the iframe.

## ML serving side (brief, because the topic is tagged ML system design)

**Problem framing:** The agent answers visitor questions grounded in the host's content, and it calls tools such as catalog search. The frontend's contract with the model tier is TTFT, token rate, and safe output.

**Labels and feedback:** Explicit labels are thumbs up and down with a reason. Implicit labels are regenerate, Stop pressed early, follow-up rephrasing of the same question, and handoff requests. The widget logs these events with the `replyId` so they join cleanly to the model's inputs and outputs.

**Features and model choice:** The orchestrator builds a prompt from recent turns, retrieved host documents and page context such as the product id the host passes in. The baseline is a mid-size instruction-tuned LLM with retrieval. A smaller model can handle greetings and simple intents to cut latency and cost, with a router that sends harder turns to the larger model.

**Offline metrics:** The offline metrics are groundedness against retrieved sources, answer accuracy on a labeled question set per host vertical, refusal correctness, and safety violation rate on a red-team set.

**Online metrics:** The online metrics are thumbs-up ratio, regenerate rate, resolution rate, TTFT, and cost per conversation. Changes ship behind A/B tests with guardrail metrics on latency and safety.

**Serving and latency:** The model tier streams tokens as they decode. Prompt caching for the system prompt and host documents cuts TTFT. The gateway applies per-site rate limits so one busy host cannot starve others.

**Feedback loops:** Thumbs data is biased, because unhappy users rate more often and most users never rate. The team should weight it with implicit signals and periodic human review samples before it feeds training or prompt changes.

**Fairness and safety checks:** Input and output filters run on the server, never only in the client. The model must not reveal other visitors' data or the system prompt. Quality is evaluated across languages and dialects that the host's visitors use, and accessibility of the output (plain language, no meaning carried only by color or emoji) is checked.

## Follow-ups

1. **SSE versus WebSockets or gRPC-Web:** Chat traffic is one request up and one long stream down per turn, which matches SSE exactly. SSE reuses HTTP auth, caching layers and HTTP/2 multiplexing, and it has a standard resume field. I would switch to WebSockets if the product added live two-way features such as typing indicators from a human agent, collaborative sessions or voice. I would choose gRPC-Web if the company already runs gRPC with Envoy everywhere and wants one typed schema across services.

2. **Two-way isolation:** The panel runs in a cross-origin iframe, so the host cannot read its DOM, storage or network calls, and widget CSS cannot affect the host. The launcher sits in a closed Shadow DOM root with all styles reset by `all: initial`. The loader uses no globals except one namespaced object, and it never patches host prototypes. All postMessage traffic checks `event.origin` and a message schema. The iframe gets a `sandbox` attribute that allows only scripts, same-origin storage, forms, popups and popups that escape the sandbox, so that linked pages work normally.

3. **Smooth rendering under fast tokens:** I batch deltas per animation frame, re-parse only the last open markdown block, and memoize finished blocks. Syntax highlighting for code runs after the fence closes, and for long blocks it runs in a Web Worker. I keep the streaming row's subscription separate so other rows never re-render.

4. **Virtualization with changing heights:** I measure rows with `ResizeObserver`, store heights in a prefix-sum array, and estimate unmeasured rows. I keep the streaming row pinned and mounted. I correct `scrollTop` when older pages prepend, and I set `overflow-anchor: none` on the list so the browser does not apply the same correction a second time.

5. **Client cache consistency:** The server is the source of truth, and the cache serves only fast first paint. On open, the widget renders from IndexedDB at once, then requests the newest page of history without a cursor, pages back until it reaches a cached message, and merges by `serverId`. It refreshes older cached pages in the same way when the visitor scrolls back to them. Messages that the server edited or deleted carry a version number, and the newer version wins. A schema version in the cache lets a new widget release discard an old incompatible cache safely.

6. **Network drop, refresh, duplicates and failed streams:** Every user message has a client-made `clientMsgId`, so retries are idempotent on the server. Every stream event has a `seq`, so resume and replay never duplicate text. The active `replyId` lives in `sessionStorage`, so after a refresh the client replays the stream from the start and rebuilds the reply. A failed stream marks the message `failed` with a visible Retry control, and retry sends the same `clientMsgId` with a new attempt number so the server can tell retry from resend.

7. **Metrics:** For product health I track start rate, messages per conversation, completion rate, thumbs-up ratio, regenerate rate and resolution rate. For reliability I track TTFT p95, stream error rate, reconnect success, duplicate rate, loader weight, INP during streaming and the widget's effect on host LCP. Each has a target, for example TTFT p95 under 1.5 s and stream error rate under 0.5 percent, and an alert tied to it.

8. **Security and privacy:** The site key only identifies the host and is not a secret. The gateway checks the request's `Origin` against the host's allowlist, and it issues a short-lived session token. Rendered model output is sanitized against XSS, and the widget itself ships a strict CSP. Visitor text never goes to the host page unless the host asks for it through a documented, opt-in event. Storage is partitioned per top-level site, and logs redact personal data. The widget shows a short notice that the visitor is talking to an AI, and it honors a host-level setting to disable history retention.

9. **Accessibility:** The message list uses `role="log"` with `aria-live="off"`, so token updates and rows mounted by scrolling are not read aloud. A separate, visually hidden polite live region announces the reply once per completed sentence or when it finishes. The launcher and controls have visible focus rings and labels, and Escape closes the panel and returns focus to the launcher. Focus stays trapped in the panel only while it is open as a modal on mobile. The widget respects `prefers-reduced-motion` and passes color contrast checks against every host theme the config allows.

10. **Production observability across many hosts:** I use client-made trace ids that flow through the gateway and model tier, sampled RUM beacons, and error reports with message text stripped. Dashboards slice by site id, widget version, browser and region. Widget releases roll out by percentage of sites, and an automatic rollback fires if stream error rate or host LCP regresses beyond a threshold for the canary group.

## What a strong L4/L5 answer shows

- The candidate scopes quickly and states assumptions, then does back-of-envelope math that proves the hard part is client rendering and reliability.
- The candidate picks SSE with a clear reason and designs resume with sequence numbers and idempotency keys, which handles drops, refreshes and duplicates with one mechanism.
- The candidate explains iframe isolation and the cost of each isolation option, including browser storage partitioning.
- The candidate goes deep on rendering: frame batching, incremental markdown, variable-height virtualization and scroll anchoring.
- The candidate names concrete metrics with targets, slices them per host site, and ties them to alerts and rollout gates.
- The candidate covers accessibility and security as design inputs, and an L5 candidate also raises rollout strategy, the host developer experience and the feedback loop to model quality.
