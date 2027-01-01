# o059 answer: GPT-3 playground full-stack architecture

**Short version:** The site solves one problem: people who want to learn what a prompt does need a fast way to try it, change it and get back to it. Treat every click on Submit as a **run**, which is a fixed copy of the prompt, the model and the parameters. The browser sends the run to a playground backend, which checks the quota, calls the GPT-3 API and relays tokens as server-sent events. Postgres keeps presets, runs and usage. A short-lived Redis stream keeps recent tokens, so a dropped connection can resume. In the browser, the editor document, the parameter form, the live run and the saved server data live in four separate places.

**Suggested pace for 60 minutes:** Spend 4 minutes on the problem that the site solves, 5 on scope and 3 on numbers. Spend 10 on the whiteboard picture with one run traced end to end, 8 on backend data and 6 on how it reaches the browser. Then spend 14 on UI state and user actions. Use the last 10 for layout, trade-offs, failures and follow-ups. Draw from the first minute of the architecture part, because the round is a whiteboard discussion.

**Define the problem first:** The prompt asks for this before any design. I would make four short points.

- **Who:** A developer or writer wants to find out what GPT-3 can do for a task.
- **Pain today:** Each try needs code, an API key and a place to note the text and the settings. A good result is hard to find again.
- **What the site changes:** A try takes one click, the answer appears as it is written, and a good prompt is saved with its exact settings.
- **How I would know that it works:** I would count users who save a preset and come back to run it again, and I would measure the time from opening the page to the first completion.

**Clarify:**

- I would ask who uses the site. I assume developers and writers who tune prompts, so repeatable settings matter more than a chat feeling.
- I would ask whether the model takes one text block or a list of messages. GPT-3 takes a text block, so the screen is a document that the model continues. The mockup confirms this.
- Saving presets, loading them and running them again are given. I would ask whether users also want history and sharing. I plan both as later steps.
- I would ask about the limits and the price of the GPT-3 API. I design up to its streaming interface.
- I would ask what should happen when the tab closes during a run. I assume the run finishes, because `max_tokens` keeps its cost small.
- I would leave out live group editing, files and fine-tuning at first.

The four reported requirements are to run a prompt with a streamed answer, change parameters, save a preset, and load and rerun it. I add stop, regenerate, history and sharing. The other requirements are a fast first token, no lost work, correct usage records, and privacy for prompts.

**Technology choices as the only developer:** I own every choice, so I prefer few parts that one person can run.

| Part | Choice | Why | When I would change it |
|---|---|---|---|
| Frontend | React with TypeScript, built as static files | The page is an app behind a sign-in, so it gains little from server rendering. Types protect the event format | Public pages that search engines must read |
| Editor | A ready-made editor library that supports marked ranges | The green text needs marks, undo and a stable cursor. Writing that myself would take weeks | Never for version one |
| Backend | One Python service with FastAPI and async streaming | One deployment, and it can hold many open streams that mostly wait | Split out the run part when it needs its own scaling |
| Database | Managed PostgreSQL | Presets and usage need transactions, and somebody else does the backups | Move old run text to object storage when it grows |
| Temporary data | Managed Redis | Rate counters and the resume buffer | Leave it out on day one and add it with resume |
| Hosting | A content delivery network for the files, and containers for the service | It is simple to roll back | No change planned |

In this answer, the run service and the preset service are two modules inside that one backend. The names show the boundary where I could split them later.

**Scale:**

These numbers come from the assumptions in `question.md`.

| Quantity | Arithmetic | Result |
|---|---|---|
| Runs per day | 200,000 users x 20 | 4 million |
| Runs per second | 4,000,000 / 86,400 s | about 46 average, 231 at a 5x peak |
| Time per run | 0.5 s wait + 250 tokens / 50 per s | 5.5 s |
| Open streams at peak | 231 x 5.5 s | about 1,270 |
| Output tokens at peak | 231 x 250 | about 58,000 per s |
| Relay events at peak | 1,270 streams x 20 batches per s | about 25,000 per s |
| Run storage | 4 million x (750 tokens x 4 bytes + 1 KB) | about 16 GB per day |
| Run history | 16 GB x 30 days | about 480 GB before replicas |
| Resume buffer | 231 x 600 s x (100 batches x 160 bytes) | about 2.2 GB in Redis |

The numbers lead to three conclusions:

1. **Web traffic:** It is small. A few gateway servers can hold 1,270 streams, and I would run more of them only for safety.
2. **Model capacity:** This is the scarce part. A run with `best_of = 20` and `max_tokens = 2,000` can produce 40,000 tokens. That equals 160 average runs, so quotas must count tokens and not only requests.
3. **Storage:** Run text takes most of the space. Run history needs daily partitions and a retention rule from the first day.

For cost, take a placeholder price of $0.02 per 1,000 tokens. An average run then costs 750 / 1,000 x $0.02 = $0.015, and 4 million runs cost $60,000 per day. The exact price will differ, but the size of the number explains why cancel and quotas matter.

**API:**

| Call | Purpose |
|---|---|
| `GET /v1/playground/models` | List models with their limits and the allowed range of each parameter |
| `POST /v1/playground/runs` | Start a run and stream the result |
| `GET /v1/playground/runs/{id}/events?after={seq}` | Resume a stream |
| `POST /v1/playground/runs/{id}/cancel` | Stop the model |
| `GET /v1/playground/runs?cursor=` | Page through run history |
| `GET /v1/playground/presets?cursor=` | List saved presets, with title and time but without the full text |
| `GET /v1/playground/presets/{id}` | Load one preset with its prompt and parameters |
| `POST /v1/playground/presets` | Create a preset |
| `PUT /v1/playground/presets/{id}` | Save a new version, with `If-Match` holding the version the user started from |
| `DELETE /v1/playground/presets/{id}` | Hide a preset through `deleted_at` |
| `POST /v1/playground/presets/{id}/shares` | Create a read-only link to one version |
| `DELETE /v1/playground/shares/{id}` | Revoke a link |

The browser creates the run ID, so a repeated request is safe:

```text
POST /v1/playground/runs
{
  "runId": "client-made-uuid",
  "presetVersionId": "pv_12",            // optional, shows where the run came from
  "prompt": "Write a tagline for an ice cream shop.",
  "params": {
    "model": "gpt-3-example", "temperature": 0.7, "top_p": 1, "max_tokens": 60,
    "stop": ["\n\n"], "frequency_penalty": 0, "presence_penalty": 0,
    "best_of": 1, "logprobs": 0
  }
}
```

The answer is an event stream:

```text
id: 1
event: started
data: {"runId":"...","promptTokens":9}

id: 2
event: delta
data: {"index":0,"text":"Life is short."}

id: 3
event: completed
data: {"finishReason":"stop","usage":{"prompt":9,"output":6}}
```

- A stream ends with exactly one of `completed`, `cancelled` or `failed`. A connection that closes without one of them counts as a dropped connection.
- The same `runId` with the same body attaches to the existing run. The same `runId` with a different body gets a 409.
- Errors before the stream starts use normal status codes. A 400 names the bad field, a 402 means no budget, and a 429 carries a wait time.
- `index` is always 0 in the first version. It leaves room for several answers per run.

**Data model:**

```text
org            (id, name, monthly_budget, history_enabled)
user           (id, email)
membership     (org_id, user_id, role)

model_catalog  (model_id, context_limit, param_schema JSONB, status)

preset         (id, org_id, owner_id, title, latest_version_no, deleted_at)
preset_version (id, preset_id, version_no, prompt, params JSONB, created_by, created_at)
               unique (preset_id, version_no), rows never change

run            (id, org_id, user_id, preset_version_id NULL, model_id, model_build,
                prompt, params JSONB, output, finish_reason, status,
                prompt_tokens, output_tokens, created_at, first_token_at, ended_at)
               partitioned by created_at, primary key (id, created_at),
               index (user_id, created_at DESC)

run_key        (run_id PK, org_id, request_hash, created_at)
               not partitioned, one small row per run

share_link     (id, token_hash, preset_version_id, created_by, expires_at, revoked_at)

usage_ledger   (id, org_id, run_id, kind, tokens, created_at)
               append only, unique (run_id, kind), kind is reserve, settle or release
```

- **Run key:** Postgres cannot enforce a unique run ID across date partitions, because a unique key must include the partition column. The small `run_key` table enforces it. It also gives the date that finds the right partition.
- **Preset and run:** These are different things. A preset is a saved recipe that the user names and edits. A run is a record of one execution, and only its status and results change while it is active.
- **Copied inputs:** A run copies its prompt and parameters. A later edit to the preset cannot change what an old run says it used. The cost is some repeated text, which the 16 GB per day already includes.
- **Parameters:** They use JSONB with a schema. Models differ in their settings, and a new setting should not need a table change. The backend checks the values against `param_schema` from the catalog, so the JSON is never free-form.
- **Postgres:** It fits this load. Each run needs about five small writes, so the peak is 231 x 5, or about 1,200 per second. Also, presets and usage need transactions. Large old partitions can move to object storage later.
- **Redis:** It holds only temporary data. It keeps the event buffer for 10 minutes and the rate counters. Losing Redis breaks resume, but it does not lose a preset or a bill.

**Architecture:**

*The first picture on the board:* I start with three boxes and number the arrows. Everything later is a detail of this picture.

```text
 +-----------+  1 POST run (prompt, params)   +-----------+  2 request + secret key  +-----------+
 |  Browser  | -----------------------------> |  Backend  | -----------------------> | GPT-3 API |
 |           | <----------------------------- |           | <----------------------- |           |
 | prompt    |  4 numbered events (SSE)       | checks,   |  3 token stream          +-----------+
 | + green   |                                | quota,    |
 | completion|  5 GET / POST presets (JSON)   | presets   | ---- 6 read and write ---> [PostgreSQL]
 +-----------+ <----------------------------> +-----------+
```

*The second picture, with the parts inside:*

```text
+------------------------------ Browser -------------------------------+
|  Prompt editor        Parameter panel        Preset and history list |
|       |                     |                         |              |
|  Editor document      Parameter form            Server cache         |
|       +----------+----------+                         |              |
|                  v  copy on Submit                    |              |
|            Run controller <--- live run store         |              |
+------------------|------------------------------------|--------------+
                   | POST, then events (SSE)            | REST
                   v                                    v
          +------------------ API gateway: sign-in, limits ------------+
          |                                                            |
          v                                                            v
   Run service ------ quota reserve and settle ------>  Preset and history service
     |      |                                                          |
     |      +--> Redis: event buffer, rate counters                    |
     |      +--> Postgres: run, usage_ledger, preset, share_link <-----+
     v
  GPT-3 API (called "inference service" below: scheduler, GPU workers, stop sequences)
     |
     +--> safety checks on the input and on the output
```

**How data reaches the frontend:** Three kinds of data travel in three ways.

| Data | Way | Why |
|---|---|---|
| The page itself | Static files from a content delivery network | They are the same for everyone |
| Presets, models, history | JSON over normal requests, kept in the browser's server cache | The data is small and changes rarely. The list loads first, and the full text loads when the user opens a preset |
| The completion | Server-sent events on the answer of the `POST` | It arrives in small pieces, and only the server sends |

One run goes through these steps:

1. The user presses Submit. The controller copies the editor text and the parameters into a run request and creates `runId`.
2. The run service checks the session, the parameters and the token count. It inserts `run_key` and `run` in one transaction, and a repeated `runId` fails there.
3. The service reserves tokens from the organization's budget. The reservation is the prompt plus `max_tokens x best_of`.
4. The service opens a stream to the inference service with the organization's internal identity. No API key ever reaches the browser.
5. Tokens come back. The service groups them for up to 50 ms, numbers the group, adds it to Redis and sends it to the browser.
6. The browser adds the text to the live run store and draws it in the editor with a highlight.
7. At the end, the service stores the output, the finish reason and the token counts. It then settles the reservation to the real usage.
8. The browser commits the text into the document as one undo step and refreshes the history list.

**Load a preset and run it again:** This is a reported requirement, so I trace it as well.

1. The user picks a preset in the list. If the draft has unsaved changes, the page asks before it replaces them.
2. The page address changes to the preset, and the browser loads its latest version.
3. The prompt replaces the document, and the parameters fill the form. If a model or setting no longer exists, the form picks a valid value and says so.
4. The user presses Submit. A new run copies the text and settings and notes the `preset_version_id`.
5. If the user changed something, the page shows "edited". Save writes a new version, and "Save as" makes a new preset.

**User actions:** Each action changes one piece of state, and most of them show the result before the server answers.

| Action | State that changes | Call | What the user sees at once |
|---|---|---|---|
| Type in the editor | Document and local draft | None | The text and a token count after a short pause |
| Move a slider | Parameter form | None | The new value, and a warning when it is not valid |
| Submit | Live run | `POST /runs` | Submit becomes Stop, and the cursor waits at the end of the prompt |
| Stop | Live run | `POST /runs/{id}/cancel` | The text stays, and the editor unlocks |
| Save | Server cache | `POST` or `PUT /presets` | The preset appears in the list and is removed again if the save fails |
| Load a preset | Document, form and page address | `GET /presets/{id}` | The saved prompt and settings |
| Delete a preset | Server cache | `DELETE /presets/{id}` | It disappears, with an Undo button for a few seconds |

**Deep dives:**

**1. Frontend state:** The main risk is one large global store, where every token redraws every slider. I split the state by who owns it and how often it changes.

| State | Where it lives | Why |
|---|---|---|
| Prompt document, cursor, undo | The editor component's own model | It changes on every key press |
| Parameters | A small form store, checked by the catalog schema | The panel and the Submit button read it |
| Live run | A separate store that updates about 20 times per second | Only the streaming text and the Stop button subscribe |
| Presets, history, models | A server cache with refetch rules | The server owns this data |
| Open preset or share link | The page address | Reload, back and copy link must work |
| Unsaved draft | `localStorage`, saved after a short pause, keyed by user and preset | A crash or reload must not lose work |

A run is a small state machine. The reducer ignores repeated events and detects missing ones:

```ts
type Phase = "starting" | "streaming" | "resuming" | "done" | "cancelled" | "failed";
type LiveRun = { runId: string; phase: Phase; text: string; lastSeq: number; reason?: string };
type RunEvent =
  | { runId: string; seq: number; type: "started" }
  | { runId: string; seq: number; type: "delta"; text: string }
  | { runId: string; seq: number; type: "completed" | "cancelled" | "failed"; reason: string };

const FINAL: Phase[] = ["done", "cancelled", "failed"];

function applyEvent(run: LiveRun, ev: RunEvent): LiveRun {
  if (ev.runId !== run.runId || FINAL.includes(run.phase)) return run; // old run or late token
  if (ev.seq <= run.lastSeq) return run;                               // replayed event
  if (ev.seq > run.lastSeq + 1) return { ...run, phase: "resuming" };  // gap, so refetch
  const next = { ...run, lastSeq: ev.seq };
  switch (ev.type) {
    case "started":   return { ...next, phase: "streaming" };
    case "delta":     return { ...next, phase: "streaming", text: run.text + ev.text };
    case "completed": return { ...next, phase: "done", reason: ev.reason };
    case "cancelled": return { ...next, phase: "cancelled", reason: ev.reason };
    case "failed":    return { ...next, phase: "failed", reason: ev.reason };
  }
}
```

The document mixes human text and model text, which a chat screen does not do. I handle that with four rules:

- Model text carries a mark with its `runId`, and the editor shows it with the green background of the mockup. The mark never becomes part of the prompt text.
- The editor is read-only during a run. This keeps the insertion point fixed. Stop sets the local phase to `cancelled` and unlocks the editor at once, so the reducer ignores any late token.
- The whole completion is one undo step. Regenerate means undo that step and run the same request again with a new `runId`.
- A changed slider during a run affects only the next run, because the request was copied at Submit.

**Layout and visual theme:** The prompt says that this may come up, so I keep a short answer ready.

- **Layout:** The editor takes most of the width, because the text is the product. The parameters sit in a narrow panel on the right, and the preset menu sits above the editor. On a small screen the panel becomes a drawer.
- **Green completion:** The color comes from one named theme value, so light and dark themes can use different greens with enough contrast. Color alone is not enough for every reader, so the model text also has a label for screen readers and a thin line at its side.
- **Loading and errors:** The page keeps its shape while data loads. An error from the API appears next to the Submit button, and the prompt stays in place.
- **Keyboard:** Ctrl or Cmd with Enter submits, and Escape stops. People who try many prompts use these keys all the time.
- **Screen readers:** I announce the start and the end of a completion. Announcing every token would be unusable.

**2. Streaming, cancel and resume:** I read server-sent events through `fetch`, because the browser's `EventSource` cannot send a `POST` body. A WebSocket also works, but one request with one long answer does not need a two-way channel.

- **Partial data:** A network chunk can end in the middle of an event or a UTF-8 character. The client keeps a buffer, uses a streaming text decoder and handles only complete events.
- **Resume:** The client reconnects with the last number that it applied. The server replays later events from Redis and then continues live. It subscribes before it reads the replay, and the client drops duplicates by number.
- **Stop:** Closing the browser connection does not stop the model, because runs survive a disconnect. Stop therefore calls the cancel endpoint. The run service then cancels the inference request and frees the GPU slot.
- **Cancel race:** The model may finish just before the cancel arrives. The first final status written to the `run` row wins, through an update that applies only while the status is active.
- **`best_of`:** The model must finish all candidates before it can pick one, so this mode cannot stream. The UI says so and shows a progress state.
- **Stop sequences:** A stop text can be split across two tokens. The inference service holds back any ending that could be the start of a stop text, so the user never sees half of it.

**3. Parameters as data:** The catalog returns a schema for each model with the type, range, default and help text of each setting. The panel draws itself from that schema, and the backend validates with the same schema.

- When the user changes the model, the form keeps values that are still valid, clamps the rest and says what changed.
- The UI warns when both `temperature` and `top_p` are changed, because the two settings interact and are hard to judge together.
- The UI counts tokens in a Web Worker after a short typing pause. The count is an estimate, and the server's count decides.
- The check is `prompt tokens + max_tokens <= context_limit`. With 3,900 prompt tokens and a 4,096 limit, the largest output is 196 tokens.
- "View code" builds a snippet from the same run request. It shows a placeholder for the API key and never a real key.

**4. Quota and usage:** A rate counter in Redis limits requests and tokens per minute. The ledger in Postgres protects money.

1. The service locks the organization's budget row, checks the balance and writes a `reserve` entry.
2. At the end it writes a `settle` entry with the real token count. The difference returns to the budget.
3. If our system fails at any point, it writes a `release` entry in place of `settle`, and the run costs nothing.
4. A stopped run pays for the tokens that the model already produced.

The unique key on `(run_id, kind)` makes a repeated settle harmless. The closing entry commits in the same transaction as the run's final status, so one run can never get both a `settle` and a `release`. A cleanup job finds runs with no heartbeat for 30 seconds, marks them failed and closes their reservations. One budget row per organization can become busy, so a very active organization gets its budget in blocks that each server spends locally.

**5. Sharing and privacy:** A share link points to one fixed preset version. Later edits stay private until the owner shares again.

- The link holds a random token of at least 128 bits, and the database stores only its hash.
- The viewer sees the prompt and settings. Pressing Submit copies them into the viewer's own draft, and the viewer's organization pays.
- The viewer never sees the owner's email address, history or usage.
- Every query filters by organization on the server. A guessed run ID returns 404.
- Model output is untrusted. The editor inserts it as plain text, so the page never runs HTML from the model.
- If an organization turns history off, the `run` row keeps only counts, settings and status. The text exists only in the browser and in the 10-minute buffer.
- Application logs hold IDs, counts and timings. They do not hold prompts or outputs.

**6. The model side in brief:** The inference service owns batching and GPU scheduling. The playground still needs a view on quality and safety.

- **Framing:** The site shows the raw model fairly. It adds no hidden prompt, because hidden text would make experiments misleading.
- **Baseline:** The default model and default settings are the baseline for any new default. A change of default goes out behind a flag.
- **Offline checks:** A new model build runs a fixed prompt set for quality, safety and speed before it enters the catalog.
- **Online measures:** I would watch first-token time, stop rate, regenerate rate, saves per user and an optional thumbs vote.
- **Feedback loop:** Votes and regenerates are biased, because few people vote. Prompts are used for training only under the organization's data policy.
- **Safety:** An input check runs beside the model call to save time, and its result must arrive before the first text is shown. An output check reads the text in windows and can end the run with a clear reason.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| A separate playground backend in front of inference | Keys stay hidden, and history and quota sit in one place | One more hop and one more service |
| Immutable runs and preset versions | Every result can be explained later | Repeated text in storage |
| Runs survive a disconnect | Resume works, and a reload loses nothing | Redis buffer and an explicit cancel call |
| Read-only editor during a run | Simple and correct insertion point | The user cannot edit while text arrives |
| Reserve the worst case before a run | The budget cannot be overspent | A large `max_tokens` can block a run that would be cheap |
| Group tokens for up to 50 ms | 50 events per second fall to 20 | Text can arrive up to 50 ms later |
| JSONB parameters | New settings need no migration | The schema check must be strict |
| One backend with two modules | One person can build, deploy and watch it | A bug in one module can take down the other |

If the interviewer asks for a first release that one person can build in a few weeks, I would drop resume, share links and the history page. I would keep the run ID, the parameter copy, cancel and the usage ledger, because those are hard to add later.

**Failure modes and monitoring:**

| Failure | Handling | What the user sees |
|---|---|---|
| Connection drops during a run | Reconnect with backoff and random jitter, then resume by number | "Reconnecting", and then the text continues |
| Redis buffer is lost or expired | Read the stored run once it is final | The full text appears at the end |
| Run service crashes | The heartbeat stops, and the cleanup job closes the run | The partial text and a Retry button |
| Inference is overloaded | Reject early with a 429 and a wait time, and shed free traffic first | A clear wait message with the prompt kept |
| Postgres is down | Stop new runs, because the budget cannot be checked | A banner, while the draft stays in the browser |
| Two tabs save one preset | `If-Match` fails with a 412 | A choice to overwrite or save a copy |
| A proxy holds back the stream | Turn off proxy buffering and send a comment every 15 s | No change, but an alert fires for us |

I would track these measures by model, region and release:

- **Speed:** first-token time, tokens per second and the longest gap between events
- **Result:** shares of runs that completed, failed, were stopped or needed a resume
- **Money:** open reservations older than 5 minutes, and the gap between the ledger and the inference service's own count
- **Browser:** script errors, input delay while text streams, and failed draft saves

My first targets are a first token within 1 second for 95% of runs and fewer than 1% failed runs. An alert fires when the ledger and the inference count differ by more than 0.1% in a day. A trace ID follows each run from the click to the GPU worker.

**Tests:** The reducer gets duplicate, missing and late events. The stream parser gets one recorded answer cut at every byte position. An integration test kills the run service in the middle of a run and checks that the reservation closes. A load test holds 2,500 open streams, which is about twice the peak.

**Follow-ups:**

These are the practice follow-ups from `question.md`. The report names only layout and theme, which the section above covers.

1. **Side-by-side comparison:** One comparison holds one prompt and several parameter sets. Submit creates one run per column with a shared `comparison_id`. The live store becomes a map from `runId` to live run, and each column can fail or stop alone. The user limit of three active runs also caps the number of columns.
2. **Chat models:** The prompt becomes a typed list of messages with roles. I would add an `input_type` field to the catalog and store the input as versioned JSON. The run, stream, quota and share parts stay the same, and the editor gets a second view.
3. **Safe sharing:** The link points to a fixed version, expires if the owner wants, and can be revoked. The share dialog shows the exact text that others will see, because prompts often contain private data. A public page would also need abuse reports and a safety check.
4. **Same output again:** I promise the same request and not the same text. The run stores the prompt, the settings and the model build. A temperature of 0 makes output much more stable, but parallel GPU math and model updates can still change it. The stored output is the only exact copy.
5. **1,000 saved inputs:** This is a batch job and not 1,000 browser streams. A job table and a queue feed workers that run at low priority with their own limit. The page shows progress and a results table, and each row links to a run.
6. **Fair use:** I limit requests per minute, tokens per minute and active runs per user. The organization has a monthly budget, and new accounts start with small limits. The scheduler takes turns among organizations, so one large customer cannot fill the queue.
7. **Ten times the traffic:** The peak becomes about 2,300 runs per second and 12,700 open streams. The gateways scale by adding servers. The run table grows to 160 GB per day, so the text moves to object storage and Postgres keeps the metadata. Model capacity is the real limit, so I would add a queue, a smaller default model and regional routing.
8. **Team editing:** I would start with shared presets, roles and the version check, which already prevents lost updates. Live editing needs a merge method such as a CRDT and a WebSocket service. I would add it only if teams really edit at the same moment.

**What a strong answer shows at each level:**

- **Mid level:** The candidate states the problem, and draws a browser, a backend, a database and the GPT-3 API. They stream text to the page, keep the API key on the server and save prompts with their settings.
- **Senior:** The candidate names concrete technologies and defends each one as the only developer. They separate presets from runs and explain why runs copy their inputs. They split the frontend state by owner and update rate, define cancel and resume precisely, and use numbers to show that tokens are the scarce part.
- **Staff:** The candidate treats the parameter schema and the event format as long-lived contracts. They connect disconnect behavior, cancel, billing and GPU use in one consistent rule. They also plan for new model types, privacy and rollout, and they say what to leave out first.

**Common mistakes:** Some candidates start to draw before they say which problem the site solves, or they describe the data flow without drawing it. Weak answers design ChatGPT and forget the document, the parameters and saved experiments. Others spend the time on GPU serving, call the model from the browser with a secret key, or treat a closed connection as success. A design that updates a preset in place also loses the link between a result and its settings.
