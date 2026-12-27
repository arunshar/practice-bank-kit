# w040 answer: Frontend of an AI chat application

**Short version:** Send each prompt with a `POST` and read the answer as server-sent events through Fetch streaming. Keep the text that is still streaming in a small store outside the main cache, and update the screen about every 50 ms. Parse only the last Markdown block while it grows, sanitize all output, and show only the visible messages of a long chat. Give every message a client-made ID and every event a number, so that retry and resume are safe.

**Suggested pace for 45 minutes:** Spend 5 minutes on scope, 3 on numbers, 7 on the API and data model, and 8 on the architecture and send flow. Spend 15 on two deep dives, and use the last 7 for failures, monitoring and testing.

**Clarify:**

- I would ask whether this is a public product or an internal tool, because that decides sign-in, retention and logging rules. I assume an internal tool.
- I would ask who builds the model context. I assume the server does, so the browser never resends the whole history.
- I would ask whether an answer should survive a closed tab. I assume yes, and this choice shapes both cancel and resume.
- I would ask for the longest conversation and the largest message. I assume 1,000 messages and 100,000 characters.
- I would ask which framework the team uses. The design below is neutral, and one follow-up maps it to Angular.
- I would leave out attachments, voice and shared conversations at first.

**Scale:**

The numbers below are assumptions, and the hard limits are inside one browser tab.

| Quantity | Arithmetic | Result |
|---|---|---|
| Prompts per second | 100,000 users x 10 / 86,400 s | about 12 average, 58 at a 5x peak |
| Open streams at peak | 58 per s x (1 s wait + 500 tokens / 50 per s) | about 640 |
| Text rate per stream | 50 tokens x 4 characters | 200 characters per s |
| Wire rate per stream | 50 events x about 100 bytes with IDs | about 5 KB per s |
| Total stream traffic at peak | 640 x 5 KB | about 3.2 MB per s |
| Screen updates | 50 per s for each token, or 1,000 / 50 ms | 50 falls to 20 per s |
| DOM for 1,000 messages | 1,000 x about 40 nodes | 40,000 nodes |
| DOM with a virtual list | 15 mounted messages x 40 | 600 nodes |

The Markdown cost matters most. A 100,000-character answer takes 100,000 / 200 = 500 s, which is 10,000 updates at 20 per second. Parsing the whole text on every update handles 10,000 x 50,000 = 500 million characters. If the unfinished last block averages 500 characters, parsing only that block handles 5 million, which is 100 times less.

These numbers lead to three choices. Network traffic is small, so readable JSON events are fine. Rendering is the bottleneck, so batching and block-level parsing come first. A 60 Hz screen leaves about 16.7 ms per frame, so one update must stay well below that.

**API:**

| Call | Purpose |
|---|---|
| `GET /api/conversations?cursor=&query=` | List or search conversations, newest first, in pages |
| `POST /api/conversations` | Create a conversation with a client-made ID |
| `DELETE /api/conversations/{id}` | Delete a conversation and stop its running answer |
| `GET /api/conversations/{id}/messages?before=&limit=50` | Load history backwards in pages |
| `POST /api/conversations/{id}/messages:stream` | Send a prompt and stream the answer |
| `GET /api/messages/{assistantId}/stream?after={seq}` | Resume a stream after a lost connection |
| `POST /api/messages/{assistantId}:cancel` | Stop the generation on the server |
| `POST /api/messages/{userMessageId}:regenerate` | Ask for a new answer to the same prompt |

The send request keeps the suggested body with `messageId`, `content` and `parentMessageId`. I make four changes to the suggested events:

```text
event: start
id: 0
data: {"messageId":"m2","userMessageId":"m1"}

event: token
id: 1
data: {"messageId":"m2","delta":"Hello"}

event: done
id: 2
data: {"messageId":"m2","finishReason":"stop"}

event: error
id: 2
data: {"messageId":"m2","error":"rate_limited","retryable":true,"retryAfterMs":4000}
```

1. A `start` event gives the server's ID for the answer before any text arrives. The browser needs that ID to cancel or resume.
2. Every event has a rising number. The browser drops a number it has already applied, and it resumes after the last one.
3. `finishReason` separates a natural end from a length limit, so the UI can offer to continue.
4. The error says whether a retry makes sense and how long to wait.

A stream carries exactly one of `done` or `error`. The server also sends a comment line every 15 seconds, so that proxies keep the connection open and the client can detect a dead one.

The client-made `messageId` is an idempotency key. If the browser sends the same one again, the server attaches to the existing generation and does not start another. The regenerate call carries its own client-made attempt ID for the same reason.

**Data model:**

```ts
type Conversation = { id: string; title: string; createdAt: number; updatedAt: number };

type Message = {
  id: string;
  conversationId: string;
  parentMessageId?: string;          // allows edits and several answers
  role: "user" | "assistant" | "system";
  content: string;
  status: "pending" | "streaming" | "completed" | "failed" | "cancelled";
  createdAt: number;
  finishReason?: "stop" | "length";
  error?: { code: string; retryable: boolean; retryAfterMs?: number };
};

type LiveAnswer = {                  // one per running generation
  messageId: string;
  text: string;
  lastSeq: number;
  phase: "connecting" | "open" | "resuming";
  abort: AbortController;
};

type ChatUiState = {
  draftByConversation: Record<string, string>;
  liveByConversation: Record<string, LiveAnswer>;
};
```

- **Server state:** Conversations and finished messages live in a data-fetching cache, which handles paging, refetching and staleness.
- **Live state:** The growing text lives in its own store. Only the bubble for that message subscribes to it.
- **URL state:** The active conversation ID lives in the route, so links, reload and the back button work.
- **Drafts:** Drafts live in memory with a copy in `sessionStorage`, which ends with the tab.

The simple version of the UI state has one ID for the running request. I use a map by conversation, because one ID breaks when the user starts a second answer elsewhere.

The message status follows a small state machine:

```text
pending ---> streaming ---> completed
   |             |
   +-------------+--------> failed     (retry makes a new attempt)
   +-------------+--------> cancelled
```

The last three states are final. The reducer ignores a late token after a final state, which settles the race between Stop and the last chunk.

**Architecture:**

```text
+----------------------------- Browser tab ------------------------------+
|  ChatApp (routes, layout, error boundary, sign-in)                     |
|    |-- ConversationSidebar (list, search, new, delete, running badge)  |
|    '-- ChatWindow                                                      |
|          |-- MessageList (virtual list, scroll control)                |
|          |     '-- MessageBubble --> MarkdownView --> CodeBlock (copy) |
|          '-- Composer (draft, Send, Stop)                              |
|                |                                    ^                  |
|           send | stop                 one bubble    | every 50 ms      |
|                v                      subscribes    |                  |
|  ChatController --> StreamClient --> SSE parser --> LiveAnswerStore    |
|        |             (fetch, abort, resume)            | on done       |
|        '----------> Server-state cache <---------------'               |
|  Telemetry (timings and codes only, never prompt text)                 |
+-------------------------------|----------------------------------------+
                                | HTTPS, HTTP/2
                      Chat API --> event buffer --> model service
```

**Send flow:**

1. The controller creates `messageId`, adds the user message at once, clears the draft and adds an empty assistant message. That message is `pending`.
2. The stream client sends the `POST`. The `start` event replaces the temporary assistant ID with the server's ID, and the status becomes `streaming`.
3. The parser adds each delta to a buffer. A timer moves the buffer into the live store about every 50 ms.
4. On `done`, the controller flushes the rest, copies the message into the cache and removes the live entry. It then refreshes the conversation title and order.
5. On `error`, the message becomes `failed`, keeps its partial text and shows a reason with a Retry button.
6. On Stop, the UI marks the message `cancelled` at once, sends the cancel call and aborts the fetch.

**Deep dives:**

**1. Transport:** I choose SSE framing over Fetch streaming.

| Option | Strength | Weakness here |
|---|---|---|
| `EventSource` | It reconnects by itself and sends the last event ID | It only makes `GET` requests, with no body or custom headers |
| Fetch streaming | It supports `POST`, headers, normal status codes and abort | We write the parser and the reconnect logic |
| WebSocket | It carries messages both ways | It needs its own request matching, sign-in refresh and connection-aware scaling |

The traffic is one request followed by one long answer, so WebSocket adds work without a gain. I would revisit it for voice or shared editing. HTTP/2 matters, because browsers allow only about six HTTP/1.1 connections per host and several open streams could use them all.

A network chunk is not an event. One chunk can hold half an event or half of a UTF-8 character. This parser handles both cases:

```ts
type SseEvent = { event: string; id?: string; data: string };

async function* readSse(body: ReadableStream<Uint8Array>): AsyncGenerator<SseEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();          // keeps a split UTF-8 character
  let buffer = "";
  let event = "message", id: string | undefined, data: string[] = [];
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) return;                       // an unfinished event is dropped
      buffer += decoder.decode(value, { stream: true });
      let end: number;
      while ((end = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, end).replace(/\r$/, "");
        buffer = buffer.slice(end + 1);
        if (line === "") {                    // a blank line ends the event
          if (data.length) yield { event, id, data: data.join("\n") };
          event = "message"; data = [];
          continue;
        }
        if (line.startsWith(":")) continue;   // heartbeat comment
        const colon = line.indexOf(":");
        const field = colon < 0 ? line : line.slice(0, colon);
        const text = colon < 0 ? "" : line.slice(colon + 1).replace(/^ /, "");
        if (field === "event") event = text;
        else if (field === "id") id = text;
        else if (field === "data") data.push(text);
      }
    }
  } finally {
    await reader.cancel().catch(() => {});    // runs on abort and early exit
  }
}
```

The caller checks the status and content type first, because a 401 or 429 arrives as a normal response and not as a stream. If the body ends with no `done` or `error`, the caller treats that as a lost connection. It must never treat it as success.

**2. Cancel and resume:** These two features pull against each other. If the server stops work whenever a connection closes, cancel is easy and resume is impossible. I let the generation continue after a disconnect and make Stop an explicit call. The server keeps recent events in a short-lived buffer, for example for ten minutes. `AbortController.abort()` only closes the browser's side, so on its own it would leave the model running and costing money. If the user presses Stop before the `start` event arrives, the browser has no answer ID yet, so the cancel call also accepts the user's `messageId`.

The retry rules depend on what the browser knows:

| Situation | Action |
|---|---|
| The send failed and no event arrived | Send again with the same `messageId` |
| The stream broke after event 40 | Resume with `after=40`, using backoff with random jitter |
| The buffer has expired | Fetch the stored message and show what the server has |
| The server sent an error with `retryable: true` | Show Retry, which calls `:regenerate` after the wait time |
| The error is permanent, such as a blocked prompt | Show the reason and return the text to the composer |
| The response is 401 | Refresh the session once, then send again with the same ID |

Automatic resume stops after a few attempts, for example three. The user then gets a button.

**3. Rendering a growing answer:** The live store holds plain text, and the renderer does the following:

- It splits the text into top-level Markdown blocks. A finished block is memoized and never parsed again.
- It parses only the last block on each update. An open code fence counts as code until its closing fence arrives, so the layout does not jump.
- It shows plain monospace text while code is streaming. It highlights a code block once the fence closes, and a Web Worker does this for large blocks.
- It parses the whole message once more on `done`. Some Markdown, such as a link defined at the end, changes the meaning of earlier text.
- It loads the Markdown and highlighting libraries on demand. The composer is therefore usable before they arrive.
- It collapses a very large message behind a "Show more" button.

When the tab is in the background, browsers slow down timers. The store must take all pending text at the next flush, and it must not assume one flush per 50 ms.

**4. Long lists and scrolling:** A virtual list mounts only visible messages plus a few extra on each side. Message heights vary, so the list measures each row and caches its height. The growing answer changes height often, so I keep it mounted while it streams.

The view follows new text only if the user is already near the bottom, for example within 80 pixels. If the user scrolls up, following stops and a "Jump to latest" button appears. When older messages load at the top, the list keeps the first visible message at the same place on screen.

**5. Security:** Model output is untrusted input. It may repeat text from a hostile document, even when the user is honest.

- The Markdown parser has raw HTML switched off, and a maintained sanitizer with an allowlist checks the result.
- Links allow only `https` and `mailto`, open with `rel="noopener noreferrer"`, and show their real target.
- Remote images are blocked or go through a proxy. An injected prompt could make the model write an image URL that holds private chat text, and the browser would leak it by loading the image.
- Code is inserted as text and is never executed. If the product adds live previews, they run in a sandboxed iframe on another origin.
- A strict content security policy is a second layer. It uses script nonces, allows no inline script, and limits `img-src` and `connect-src`.
- The session cookie is `HttpOnly`, `Secure` and `SameSite`, and changing requests carry a CSRF token. No token goes into `localStorage`.
- Logs and error reports remove prompts, answers, drafts and titles before they leave the browser.
- Sign-out clears the cache, the live store and saved drafts.

**6. Accessibility:** A screen reader should not read every token. The app announces that an answer has started, and it announces the finished text once. Stop and Retry work from the keyboard, and focus stays in the composer after Send. Enter must not send while an input method for a language such as Chinese or Japanese is still composing text.

**7. Testing:**

- **Unit tests:** The reducer gets every event in every state, including late, duplicate and missing ones. The parser gets one fixture cut at every possible byte position, and the result must always be the same.
- **Component tests:** These cover each message status, each composer state and a set of Markdown attack strings.
- **Integration tests:** A fake streaming server covers send, stop, retry, resume, 401, 429 and a stream that ends early.
- **End-to-end tests:** These cover a 1,000-message chat, a slow network and a dropped connection.
- **Performance test:** CI replays a 100,000-character answer and fails when long tasks or DOM size pass a set budget.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Fetch streaming with SSE events | One plain HTTP path that works with `POST` | We own the parser and the reconnect code |
| Update every 50 ms | Up to 60% fewer updates (50 to 20 per s) | Text can appear up to 50 ms late |
| Live store apart from the cache | One bubble renders for each update | A careful handover is needed on `done` |
| Generation survives a disconnect | Resume works and paid work is kept | The server needs a buffer and an explicit cancel |
| Virtual list | DOM size stays flat | Browser find and screen readers miss unmounted messages |
| Show the user message at once | Send feels instant | A rejected send needs a visible failed state |
| Server builds the context | Requests are small and history is trusted | The browser must be told when old turns were dropped |

For chats below about 100 messages, I would skip the virtual list. The CSS property `content-visibility: auto` is simpler and keeps browser find working. I would also add search inside a conversation, which covers the gap in long chats.

**Failure modes and monitoring:**

| Failure | How it is detected | What the user sees |
|---|---|---|
| The stream stalls with no event or heartbeat | No bytes for 30 s, which is two missed heartbeats | "Reconnecting", then the text continues |
| A proxy buffers the whole answer | First-token time is close to total time | Nothing breaks, but an alert fires for us |
| Rate limit or overload | 429 or an `error` event | The wait time and a Retry button |
| Tokens arrive after Stop | The reducer sees an event after a final state | Nothing changes |
| The renderer throws on odd Markdown | An error boundary around each bubble | That message falls back to plain text |
| An old tab meets a changed API | An unknown event type arrives | The event is ignored, and the app suggests a reload |

I would record these metrics by release, browser and region:

- **Speed:** time to first token as the user sees it, longest gap between events, and total time
- **Outcome:** shares of answers that completed, failed, were cancelled, or needed a resume
- **Smoothness:** interaction delay (INP), long tasks during streaming, and dropped updates
- **Errors:** script errors, parser errors, CSP reports, and failures by code

My starting targets are a first token within 2 s for 95% of prompts, more than 99% of answers without a system failure, and INP below 200 ms at the 75th percentile. These are proposals to check against real data. Cancelled answers are not system failures, but a rising cancel rate is a quality signal. A trace ID travels with each request, so one slow answer can be followed from the browser to the model. New releases go to a small share of users first, and a feature flag can switch off resume or highlighting.

**Follow-ups:**

These are the practice follow-ups from `question.md`. The report names none.

1. **Dropped network:** The browser resumes with the last event number, and the server replays the missing events and continues. Duplicate numbers are ignored. If the buffer is gone, the browser loads the stored message.
2. **Switching conversations:** The stream belongs to the controller and not to the visible window, so it continues. The sidebar shows a running badge and then an unread mark. The app limits open streams, for example to three, and resumes the others when they are opened.
3. **Edits and new answers:** Messages form a tree through `parentMessageId`. An edit creates a sibling prompt, and a new answer creates a sibling answer. The screen shows one path through the tree and offers "2 of 3" arrows. Nothing is overwritten.
4. **Two tabs:** A `BroadcastChannel` message tells the other tab to refresh a conversation after a change. The server remains the source of truth and rejects a second running answer in the same conversation with a 409.
5. **Angular:** The stream client and live store become injectable services. The live text is a signal, components use `OnPush`, and the token loop runs outside `NgZone` in apps that still use zones. The CDK virtual scroll works best with fixed heights, so variable heights need its experimental autosize strategy or a custom one. Angular sanitizes bound HTML by default, so the review rule is that nobody calls `bypassSecurityTrustHtml` on model output.
6. **Tool calls:** Message content becomes a list of typed parts, such as text, tool call and tool result. Each tool call has its own status card. An action with side effects, such as launching a simulation, shows its exact inputs and waits for approval. The server enforces that approval, because a check in the UI alone can be skipped.
7. **Feedback:** Each answer gets thumbs up or down with an optional reason, linked to the message ID, model version and prompt version. Few users vote and those who do are not typical, so I would also watch copy, regenerate and cancel rates. A sample goes to human review before anyone uses it to compare models.

**What a strong answer shows at each level:**

- **Mid level:** The candidate gives a sensible component tree, streams text into the page, handles loading and error states, and knows that Markdown needs sanitizing.
- **Senior:** The candidate drives the scope and gives numbers. They separate server, live and UI state, and they explain partial chunks, batching and variable row heights. They define retry precisely and notice that aborting the fetch does not stop the model.
- **Staff:** The candidate treats the event protocol as a long-lived contract with versions, numbering and tool parts. They connect resume, cancel and cost in one decision, name the image leak through prompt injection, and set metrics, budgets and a rollout plan. They also say what they would leave out of the first version.

**Common mistakes:** Weak answers spend the time on model serving, although the round is about the frontend. Others put every token into global state, treat a closed stream as success, or retry with a new ID and create duplicate answers.
