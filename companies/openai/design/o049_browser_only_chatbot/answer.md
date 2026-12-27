# o049 answer: ChatGPT-style chatbot with browser-only chat state

**Short version:** Keep the transcript in JavaScript memory, so a refresh clears it with no extra code. Each turn sends the needed history to a small stateless backend. That backend checks the user, adds the secret API key and the system prompt, calls the model, and relays the answer as server-sent events (SSE) over `fetch`. The server stores no text, so a cut stream cannot be replayed. The browser keeps the partial answer and offers Retry. Only the growing message renders while text arrives.

**Suggested pace for 60 minutes:** Spend 7 minutes on scope, 5 on numbers, 8 on the API and state model, and 10 on the architecture and one full turn. Spend 20 on deep dives, starting with frontend state and streaming. Use the last 10 for failures, scale and metrics.

**Clarify:**

- Does "no storage" cover caches and logs, or only databases? I assume that no prompt or answer text is stored anywhere on our servers. Text exists in memory while a request runs.
- May the server keep accounts and request counters? I assume yes, because login needs an account and abuse control needs a counter. Neither one holds chat text.
- Must a refresh also sign the user out? I assume no. A refresh clears the chat and keeps the login.
- Can one chat survive a crash or a closed tab? I assume no, because the chat is temporary by design.
- Do we own passwords, or can we use an identity provider? I assume a provider, and I cover our own passwords in deep dive 4.
- I would leave out a history sidebar, attachments, voice and tools.

**Targets:** First text appears within 2 s for 95% of prompts. More than 99% of answers finish without a system failure. Typing and scrolling stay smooth during a stream. These are my proposals, because the report gives no targets.

**Scale:**

The load numbers are assumptions from `question.md`.

| Quantity | Arithmetic | Result |
|---|---|---|
| Prompts per second | 1,000,000 users x 10 / 86,400 s | about 116 average, 579 at a 5x peak |
| Time per answer | 1 s wait + 500 tokens / 50 per s | 11 s |
| Open streams at peak | 579 per s x 11 s | about 6,400 |
| Text added per turn | (50 + 500 tokens) x 4 characters | 2,200 characters, about 2.2 KB |
| Request size at turn 10 | 9 earlier turns x 2.2 KB + 0.2 KB | about 20 KB |
| Upload for a 10-turn chat | 2.2 KB x (0 + 1 + ... + 9) + 10 x 0.2 KB | about 101 KB, or 10 KB per request |
| Upload at peak | 579 x 10 KB | about 5.8 MB per s |
| Model input for a 10-turn chat | 550 x 45 + 50 x 10 tokens | 25,250 tokens in, 5,000 out |
| Relayed events at peak, one per token | 579 x 500 | about 290,000 per s |
| Relayed events, one per 50 ms | 579 x 10 s x 20 | about 116,000 per s |

Four conclusions follow:

1. Upload grows with the square of the chat length, because every turn resends the earlier ones. It is still small for normal chats, so the no-storage rule is affordable.
2. The model input would be the same with server storage, because the model needs the history either way. Storage would save upload and not tokens.
3. The context limit arrives before any browser limit. Suppose the model budget is 32,000 tokens, with 1,000 kept for the system prompt and 2,000 for the answer. The remaining 29,000 tokens hold about 52 turns, which is only about 116 KB of text.
4. The relay is limited by events per second and not by open connections. Grouping tokens for 50 ms cuts that work by 60%.

**API:**

| Call | Purpose |
|---|---|
| `GET /auth/login`, `GET /auth/callback` | Start and finish login with the identity provider |
| `POST /auth/refresh`, `POST /auth/logout` | Renew the short token, or clear the cookies |
| `GET /api/me` | Return the display name and limits when the page loads |
| `POST /api/chat` | Send the history and stream one answer |

There is no `GET /messages` call, because the server has nothing to return.

```text
POST /api/chat
Cookie: (session cookie)
{
  "requestId": "7f3c...",
  "messages": [
    {"role": "user", "content": "What is a tide?"},
    {"role": "assistant", "content": "A tide is ..."},
    {"role": "user", "content": "Why are there two a day?"}
  ]
}

HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-store

event: start
data: {"requestId":"7f3c..."}

event: delta
data: {"text":"Because the Moon"}

event: done
data: {"finishReason":"stop"}
```

- **Endings:** A stream ends with exactly one `done` or `error` event. An `error` event looks like `{"code":"model_unavailable","retryable":true,"retryAfterMs":2000}`. If the body ends with neither event, the browser treats it as a cut stream and never as success.
- **Heartbeat:** The server sends a comment line every 15 s, so proxies keep the connection open and the browser can notice a dead one.
- **Status codes:** Failures before the stream starts use normal codes. They are 400 for a bad body, 401 for an expired login, 403 for no access, 413 for a body that is too large, 429 for a limit and 503 for overload.
- **Request ID:** The ID joins browser, backend and model logs. It is not an idempotency key, because the server keeps no finished answer to return for a repeated request.
- **Stop:** The browser aborts the `fetch`. The backend sees the closed connection and cancels its call to the model. No cancel endpoint is needed, because no answer continues without a reader.

The backend translates the model API's own stream into these events. In the Chat Completions format, each text chunk holds `choices[0].delta.content`. A last chunk with an empty delta holds the `finish_reason`, and `data: [DONE]` closes the stream. My own event format lets us change model or provider without changing the browser code.

**Data model:**

All of this lives in browser memory:

```ts
type Message = {
  id: string;                         // made in the browser
  role: "user" | "assistant";         // "system" is never accepted from a browser
  text: string;
  status: "waiting" | "streaming" | "done" | "stopped" | "failed";
  finishReason?: "stop" | "length" | "content_filter";
  errorCode?: string;
};

type ChatState = {
  order: string[];                    // message IDs in screen order
  byId: Record<string, Message>;      // finished messages keep the same object
  live: null | {                      // the one running answer
    messageId: string;
    attemptId: string;                // events from an older attempt are ignored
    text: string;
    abort: AbortController;
  };
  draft: string;
};
```

A message moves from `waiting` to `streaming`, and then to `done`, `stopped` or `failed`. The reducer ignores text that arrives after a final state, so a late chunk cannot change a stopped answer. A retry on a failed message starts a new attempt and clears its old text.

The server side holds only this:

| Data | Place | Lifetime |
|---|---|---|
| Account and plan | Identity provider or a small account table | Until the account is deleted |
| Request and token counters by user | In-memory store with expiry | Minutes to one day |
| Metrics and logs without text | Monitoring system | For example 30 days |
| Prompts and answers | Process memory only | One request |

**Architecture:**

```text
+------------------------------ Browser tab ------------------------------+
|  App shell: auth gate, error boundary                                   |
|    '-- ChatPage                                                         |
|          |-- MessageList --> MessageItem (memo) --> Markdown, CodeBlock |
|          |-- LiveMessage  (the only subscriber to live text)            |
|          '-- Composer     (draft, Send, Stop)                           |
|                 | send, stop                     ^ about 20 per s       |
|                 v                                |                      |
|  ChatController --> ContextBuilder --> StreamClient --> ChatStore       |
|  (turns, retries)   (trims history)    (fetch, SSE)     (memory only)   |
+---------------------------------|---------------------------------------+
        static files from a CDN   | HTTPS, HTTP/2, same origin
                                  v
                  Load balancer (no response buffering)
                                  |
              Stateless backend (many copies, several zones)
     check token --> check limits --> check input --> add system prompt
                 --> call model --> check output --> relay events
        |                |                               |
  Identity provider   Counters (no text)       Chat Completion API
```

**One turn:**

1. The user presses Send. The controller adds the user message and an empty `waiting` answer, and it clears the draft. The screen responds at once.
2. The context builder picks the newest turns that fit the token budget.
3. The stream client sends the `POST`. The backend checks the token, limits and body, adds the system prompt and API key, and calls the model with streaming on.
4. The browser parses events into a buffer and moves that buffer into `live.text` every 50 ms.
5. On `done`, the controller moves the text into `byId` and clears `live`. The finished message then never renders again unless it changes.

The browser must not call the model API directly. That would expose the API key, and users could skip the limits and safety checks.

**Deep dives:**

**1. Frontend state and rendering:**

I split the code into four layers. The components only draw. The controller owns the turn logic. The stream client knows about bytes and events. The store holds state and knows nothing about React. I can therefore test the controller with a fake stream and no browser.

The naive version keeps one `messages` array in React state and copies it for each token. Every message then renders 50 times per second. Four steps fix this:

- **Separate live text:** Only `LiveMessage` subscribes to `live.text`, through `useSyncExternalStore` with a narrow selector. Finished messages are memoized and keep the same object reference.
- **Batching:** The store publishes every 50 ms, so 50 updates per second become 20. I use a timer and flush everything pending, because `requestAnimationFrame` pauses in a background tab.
- **Block-level Markdown:** The renderer keeps finished blocks and parses only the last open block again. It parses the full message once on `done`. Code highlighting waits until the code block closes.
- **Long chats:** The CSS rule `content-visibility: auto` skips layout for messages off the screen. The context budget suggests about 52 full turns, so I would add a virtual list only if measurements show a problem.

The list follows new text only when the user is already near the bottom. If the user scrolls up, following stops and a "Jump to latest" button appears. A screen reader hears that an answer started and then the finished text, because reading every update aloud would be unusable.

Model output is untrusted. I turn off raw HTML in Markdown, sanitize the result, allow only safe link types, and block remote images. An injected prompt could otherwise make the page load an image address that contains private chat text. A strict content security policy is a second layer.

**2. Streaming:**

| Option | Strength | Weakness here |
|---|---|---|
| SSE format over `fetch` | It allows `POST`, normal status codes and abort | We write the parser |
| `EventSource` | It reconnects by itself | It allows only `GET`, so it cannot carry the history in a body |
| WebSocket | It sends messages both ways on one connection | It needs its own request matching, login renewal, heartbeats and connection draining |

I choose the first option. A turn is one request followed by one long answer, which is what HTTP already does. I would pick WebSocket for live voice, shared editing, or input that the user sends while the model is still speaking.

A network chunk is not an event. It can hold half an event or half of a UTF-8 character, so the parser keeps a buffer:

```ts
type SseEvent = { event: string; data: string };

async function* readSse(body: ReadableStream<Uint8Array>): AsyncGenerator<SseEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();            // holds a split UTF-8 character
  let buffer = "", event = "message", data: string[] = [];
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) return;                         // an unfinished event is dropped
      buffer += decoder.decode(value, { stream: true });
      let end: number;
      while ((end = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, end).replace(/\r$/, "");
        buffer = buffer.slice(end + 1);
        if (line === "") {                      // a blank line ends the event
          if (data.length) yield { event, data: data.join("\n") };
          event = "message"; data = [];
        } else if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
      }                                         // ":" heartbeats fall through
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
}

async function runAttempt(body: string, signal: AbortSignal, onDelta: (t: string) => void) {
  const res = await fetch("/api/chat", {
    method: "POST", body, signal,
    headers: { "Content-Type": "application/json" },
  });
  if (!res.ok) throw new Error(`http_${res.status}`);   // 401 and 429 arrive here
  for await (const e of readSse(res.body!)) {
    const msg = JSON.parse(e.data);
    if (e.event === "delta") onDelta(msg.text);
    if (e.event === "error") throw new Error(msg.code);
    if (e.event === "done") return msg.finishReason as string;
  }
  throw new Error("stream_cut");                // the body ended without "done"
}
```

**When a stream is cut:** With server storage, I would number the events and replay the missing ones. This design cannot do that, because nothing keeps the text. The rules are therefore simple:

| Situation | Action |
|---|---|
| The connection failed before any text arrived | Retry automatically up to 2 times, with growing random delays |
| The stream was cut after some text | Keep the partial text, mark it `failed`, and show Retry |
| No bytes for 30 s, which is two missed heartbeats | Abort, and treat it as a cut stream |
| The device is offline | Keep the draft, explain why Send is off, and wait for a connection |
| The user pressed Stop | Keep the partial text as a valid part of the chat |

I do not retry automatically after text appears. The model may write a different answer, and text that changes in front of the reader is confusing. A second full answer also costs money. A Continue button can send the partial answer back and ask the model to go on, but the join may not be clean.

If the interviewer allows a short memory buffer, I would hold events for about two minutes and support resume. The generation would then outlive the connection, so Stop would need its own endpoint. This breaks a strict reading of the rule, so I would ask first.

**3. Calling the model API:**

- **Context:** The browser drops the oldest turns first and shows a line where the model's memory begins. The backend counts tokens again, because the browser's count is only an estimate. The backend rejects a body above 512 KB before it parses the JSON.
- **Trust:** A user can edit the history, including text marked as the assistant's. The backend accepts only `user` and `assistant` roles and adds its own system prompt. Safety checks run on the whole input and on the output. No permission may ever depend on what an earlier message says.
- **Retries:** Only one layer retries each kind of failure. The backend retries a model call once, and only if it has not relayed any text. The browser retries only when it could not reach the backend. Three tries in each of two layers would send up to 9 calls for one prompt during an outage.
- **Which errors to retry:** Timeouts, 500-level errors and short rate limits are worth a retry, and the wait follows `Retry-After` when it is present. A bad request, a used-up quota or a blocked prompt fails the same way again, so the user sees the reason at once.
- **Finish reason:** `length` shows a Continue button. `content_filter` shows a clear message. Only `stop` is a normal end.
- **Provider storage:** Our promise is weak if the provider keeps the text. I would turn off optional storage in the API request, and I would read the provider's retention terms before writing the privacy notice.

**4. Sign-in without server-side sessions:**

I use OpenID Connect with the authorization code flow and PKCE. The user types the password on the identity provider's page, so our code never sees it. The backend finishes the exchange and sets two cookies:

| Cookie | Content | Lifetime |
|---|---|---|
| Access | Signed token with user ID, plan and expiry | 10 minutes |
| Refresh | Encrypted refresh token from the provider, sent only to the `/auth` path | Days |

Both are `HttpOnly`, `Secure` and `SameSite=Lax`. Any backend copy can check the access token with a public key and no lookup, so we store no sessions. Tokens never go into `localStorage`, where an injected script could read them. The backend also checks the `Origin` header on every `POST`, which guards against cross-site requests.

- **Expiry during a chat:** On a 401, the browser calls `/auth/refresh` once and sends the prompt again. If the refresh token has also expired, the page shows a Sign in button that opens a popup. The click matters, because browsers block popups that open by themselves. A full-page redirect would unload the page and erase the chat.
- **Several tabs:** Two tabs may refresh at once, and a provider that rotates refresh tokens could reject the second one. A Web Lock lets one tab refresh while the others wait. The page cannot read an `HttpOnly` cookie, so the winner broadcasts the new expiry time. The others then skip their own refresh.
- **Sign-out:** The backend clears the cookies and asks the provider to revoke the refresh token. The page clears the store and tells other tabs through a `BroadcastChannel`.
- **The cost:** A stolen access token works until it expires. The short lifetime limits this to 10 minutes. If we need instant removal, a small deny list of user IDs solves it, but that adds a lookup.
- **Our own passwords:** If we must own them, I would store only a salted Argon2id hash. I would also limit login attempts, check new passwords against known leaked ones, and send reset links that expire quickly. The plain password never appears in a log.

**5. Browser storage and refresh:**

| Place | After a refresh | Typical limit | Fit |
|---|---|---|---|
| JavaScript memory | Gone | Tab memory | Best match for the rule |
| `sessionStorage` | Still there | About 5 MB | Wrong default, because it survives a refresh |
| `localStorage` | Still there, and shared by tabs | About 5 MB | Wrong, and it leaves chats on shared computers |
| IndexedDB | Still there | Much larger, set by the browser | Only for a later "keep my chats here" option |

Many candidates choose `sessionStorage` because of its name. It ends with the tab and not with the page, so a refresh would bring the old chat back. Memory gives the required behavior with no cleanup code.

If the interviewer insists on browser storage, I would use IndexedDB with a random ID for each page load. On start, the page deletes the records of page loads that are no longer active. Each page holds a Web Lock with its own ID, so a new page can tell which ones are active and does not delete another tab's chat. When a write fails with `QuotaExceededError`, the app removes the oldest chats, tries again, and then continues in memory with a notice.

Three small cases need a decision. The browser's back button can restore a page from its cache with memory intact, and I accept that because it is not a refresh. A phone may discard a background tab, and the chat is then lost. An accidental refresh also loses the chat, so I would offer a Copy chat button and a leave-page warning while an answer is running.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Chat only in memory | Strong privacy and simple code | A crash or an accidental refresh loses the chat |
| Full history in each request | Any backend copy can serve any turn | Upload grows with the square of the chat length |
| SSE over `fetch` | Plain HTTP path with status codes | We own the parser and the retry rules |
| Closing the connection stops the model | No wasted generation and no buffer | A cut stream needs a new generation |
| Signed tokens in cookies | No session store | Removal takes up to 10 minutes |
| Backend between browser and model | The key, limits and safety checks stay private | One more hop and a fleet to run |
| 50 ms batches | 60% fewer updates and events | Text appears up to 50 ms late |

**Failure modes and monitoring:**

| Failure | How we notice | Response |
|---|---|---|
| The model API is down | Error rate and timeouts rise | A circuit breaker opens, and the user gets a clear message and keeps the draft |
| The model is slow | Time to first token rises | Use a fallback model if the product allows it, and say so in the UI |
| A proxy buffers the stream | First-token time is close to total time | Turn off buffering and compression for this route |
| A backend copy stops during a deploy | Cut streams rise with releases | Stop new requests and let streams finish for up to 2 minutes |
| Close signals do not reach the backend | Model tokens exceed relayed tokens | Heartbeat writes fail, which cancels the model call |
| The counter store is down | Counter errors rise | Fall back to a rough limit in each copy, so chat keeps working |
| The identity provider is down | Refresh failures rise | Signed-in users continue until their token expires, and new logins fail clearly |
| Chat text leaks into logs | A test sends a marked phrase and searches the logs for it | Block the release, and delete the text |
| A new frontend is released | Old versions still send requests | Keep the old API format working, and never force a reload, because it would erase the chat |

**Metrics:**

- **User experience:** time to first text, gaps between updates, total time, interaction delay (INP) and long tasks during streaming
- **Outcome:** shares of answers that finished, failed, were stopped or were cut, and how often Retry works
- **Backend:** open streams, events per second, model errors by code, 401 and 429 rates, and tokens by user group
- **Quality signals:** retry, stop and thumbs-down rates

All of these are numbers, codes and IDs. Because no text is stored, we cannot read a bad answer afterwards. A "send feedback" button can share one chat if the user agrees, and test prompts that we wrote ourselves run every few minutes in production.

**Testing:** The stream client gets one recorded stream cut at every byte position, and the result must never change. A fake server covers Stop, 401, 429, a cut stream and an early end. A browser test refreshes the page and checks that the chat is gone, that browser storage holds no text, and that the user is still signed in.

**Follow-ups:**

1. **Streaming choice:** I pick the SSE format over `fetch`, because a turn is one `POST` and one long answer. WebSocket fits when both sides talk at the same time, such as voice. `EventSource` cannot send a body, so it does not fit either.
2. **Dropped streams:** Before any text arrives, the browser retries with growing random delays. After text arrives, it keeps the partial answer and shows Retry. Resume needs a server buffer, which the rules exclude unless the interviewer allows a short one in memory.
3. **Model API:** The browser calls our backend, and the backend holds the key. The backend checks tokens, limits and roles, adds the system prompt and relays events. It retries once, only before the first text and only for errors that can pass.
4. **Sign-in:** The identity provider handles passwords. Our session is a signed 10-minute token in an `HttpOnly` cookie plus an encrypted refresh cookie. The server checks a signature and looks nothing up. Login renewal must not redirect the page, because that erases the chat.
5. **Client code and state:** Components, controller, stream client and store are separate. Finished messages are fixed objects, and only one component subscribes to the live text. It updates about 20 times per second.
6. **Browser storage and outages:** Memory is the default, so a refresh clears it and storage limits do not apply. The model's context limit comes first, at about 52 turns under my numbers. During an outage, the transcript and draft stay on screen, and the user sees the reason and a Retry button.
7. **Beyond the baseline:**
   - **Scalability:** Every request carries its full context, so any copy can serve it and no sticky routing is needed. I would run 12 copies across three zones. At peak that is about 530 streams and 9,700 events per second each. If one zone fails, the other 8 copies handle about 14,500 events per second each. A load test must confirm that a copy can do this.
   - **Availability:** A second region is easy to add, because there is no chat data to copy between regions. Accounts and counters are the only shared state.
   - **Fault tolerance:** Timeouts, one retry layer, a circuit breaker and load shedding protect the model. When capacity runs out, a fast 503 with a wait time is better than a long silent queue.
   - **Later storage:** If the product adds saved history, I would add a message store and event numbers with replay. The browser would then send only the new message. The transcript component and the event format stay the same.

**What a strong answer shows at each level:**

The report gives no level for this question, so these bars are my own.

- **Mid level:** The candidate draws browser, backend and model, keeps the API key on the server, streams text, and shows loading and error states. They keep the chat in memory and send the history with each turn.
- **Senior:** The candidate asks what "no storage" covers and gives numbers. They explain partial chunks, isolate the live message, and know that `sessionStorage` survives a refresh. They set exact retry rules and explain why resume is not possible here.
- **Staff:** The candidate follows the no-storage rule into logs, the provider, debugging and releases. They see that a login redirect or a forced reload would erase the chat. They treat browser history as untrusted, connect cost to retries and Stop, and show how the design grows if storage is allowed later.

**Common mistakes:** Weak answers add a messages table out of habit, or save the chat in `localStorage` and then have to delete it. Others call the model from the browser with the key in the page. Some promise to resume a stream without saying where the missing text would come from.
