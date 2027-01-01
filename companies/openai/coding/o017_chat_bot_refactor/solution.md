# o017: Refactor a legacy chat service with slash-command bots

**Clarifying questions:**

1. Must the output match the old code exactly, including its bugs? I assume yes, and I fix bugs as a separate step.
2. The code stores `msg[7:]` for the guest but prints `msg[6:]`. Is that a bug, or did guests once type `@Alice`? I keep it by default and offer a flag.
3. Do you want an event bus now, or first a plain interface? I start with the interface and leave room for the bus.
4. Is state such as away status kept per room or for the whole workspace?
5. May I add tests, and may I run the old function next to the new one?

**Brute force:** The legacy function is the baseline. For a message of length $L$, $A$ away users and $B$ command checks, it costs $O(B + A \cdot L)$ plus the size of its output, if one substring search is linear. Its speed is fine. Its structure is the problem, and I would name these points aloud:

- The state is global, so tests and rooms share it.
- Every new bot changes the same function.
- Parsing, rules and text formatting are mixed, and slices such as `msg[7:]` hide an error.
- MeetBot writes AwayBot's data directly.
- One bot cannot be tested alone, and `/givetaco` without arguments crashes.

**Optimal approach:** The room should know only that a bot can answer two questions: "do you have work?" and "what do you say?". This is the strategy pattern.

1. `IBotService` holds `should_activate` and `execute`.
2. Each bot owns its state. `AwayBot` owns the statuses, and `TacoBot` owns the counts.
3. `ChatRoom` records the message, loops over the bots in order, and adds the lines they return.
4. `MeetBot` receives the `AwayBot` and calls `_set_away`. That call is the only link between two bots.

The key insight concerns order. The legacy function scans for mentions first and handles `/away` last, with the other two bots in between. `AwayBot` can do both steps in one call for two reasons. One message matches at most one of the three command words, because the text after the first character cannot start with two of them. The scan also still reads the statuses before the message changes them. So AwayBot, MeetBot, TacoBot is a safe registration order.

I also separate the refactor from the bug fixes. The default classes give the legacy text for every message with a nonempty sender. The random test plays 1,500 short scripts through a legacy copy and both new rooms, and it compares the full transcripts. The guest name fix is a flag, and validation lives in separate classes.

**Why it is optimal:** The claim is about change, since the running time has the same order as before. A new bot needs one new class and one `register_bot` call, and no existing class changes. The mention scan costs $O(A \cdot L)$ per message in both versions. The new code may scan twice, once in `should_activate` and once in `execute`, which is a constant factor of at most 2. A multi-pattern matcher such as Aho–Corasick could cut the scan to about $O(L)$ plus the matches, but the set of names changes often. I would add it only after a profile shows the need.

**Complexity:** One message takes $O(B + A \cdot L)$ time plus the size of the output. Memory is $O(M + A + U)$ for $M$ transcript lines, $A$ statuses and $U$ taco totals, counting each string as one unit. Publishing an event costs one call per subscriber.

**Variants:**

- **Part 2, events:** `EventMeetBot` publishes `user_meeting_started` once per participant, and `EventAwayBot` subscribes to it. The bus is synchronous, so the statuses are updated before `publish` returns. This keeps the output equal to Part 1, and the same random test checks both rooms. The command rules are shared through the function `_run_meet` and small hook methods.
- **Onsite without tests:** I keep the old function, run the sample through both versions, and compare the two lists. When they differ, I print the first index that differs. When a given expected value disagrees with the old code, I show that to the interviewer and leave the design alone.
- **Several channels:** `ChannelHub` maps a channel name to a room and builds the room with a factory on first use. Channels then share nothing. If away status should follow a user across channels, the factory can pass one shared status store to every room.
- **Chatbot service:** `ChatService` owns the loop, and three parts plug in.
  - A conversation holds its settings and its history of messages. The roles are user, assistant and tool. The system prompt stays in the settings and travels with each request.
  - `ModelProvider` has `generate` and `stream`. The default `stream` yields the whole reply as one piece, so a simple rule-based bot needs one method.
  - `Tool` has a name, a schema and `execute`.
  - The flow stores the user message, builds a request, and asks the provider. If the reply asks for a tool, the service checks the allow list and the arguments, then stores the call and the result, and asks again. A tool that raises gives an error text as its result, so no call is left without one. Otherwise the service stores the final text.
  - In production I would add message ids, timestamps, idempotency keys for client retries, an owner check on every call, and a storage interface. A policy layer around the provider would hold timeouts, retries and moderation. Text could reach the browser over server-sent events.
  - This version saves a streamed reply only when the stream ends. If the caller stops early, the partial text is not saved.

**Follow-ups:**

1. **Tests:** Each bot gets its own test with no room, for example 2 tacos and then 1 taco give a total of 3. `EventMeetBot` is tested by subscribing a list to the bus. The integration test plays the sample through the whole room. The strongest test compares random scripts with the old function.
2. **Validation:** `Command.parse` splits the word from the arguments in one place. Each validated bot checks its arguments before it changes state, and returns a usage line on failure. This changes the output, so I would ship it after the refactor.
3. **Priority:** Bots sort by `priority`, and Python's sort is stable, so ties keep registration order. Order is visible to users. If MeetBot runs before AwayBot, then `/meet Bob` also produces a reply that the guest is away. The default classes call that guest `ob`, and `fix_guest_name=True` gives `Bob`.
4. **Async:** `AsyncEventBus.publish` uses `asyncio.gather` for the handlers of one event. It waits for all of them and then raises the first failure. In the room I await bots one at a time, because a later bot may change data that an earlier bot reads. A lock keeps the lines of two messages apart. The cost is that one slow bot delays the room, so very slow work should go to a background job that posts its reply later.
5. **Middleware:** Each step receives the next step as a function, so it can log, change or stop a message. The rate limiter keeps the accepted times per user and drops those outside the window. It takes a clock as an argument, so its tests need no sleep. With many servers this state would move to a shared store, and idle users would need cleanup.
6. **Trade-offs:**
   - Dependency injection is explicit and easy to trace. The number of links grows as bots depend on each other. For three bots with one link, I would ship injection.
   - An event bus lets a publisher ignore who listens. The flow is harder to follow, a misspelled event name fails silently, and cycles are possible. I would use it when several bots react to the same fact.
   - Global state is quick to write, but it leaks between tests and rooms. Classes give each room its own state.
   - Sync code is simpler and keeps order for free. Async code helps when bots wait on a network.
7. **Edge cases:**
   - `/meet` without a name makes the old code store an empty name, and an empty string is part of every message. Every later message then gets an AwayBot reply. The flag and the validated bot both prevent this.
   - A self-mention while away gets a reply, as in the old code. Skipping the sender is a one-line product change.
   - Two away users give two lines, in the order in which they first became away.
   - Unicode names work, because the code compares strings and assumes no alphabet. `len` counts code points, so an emoji built from several code points would count more than once. The taco emoji is one code point.
   - `/MEET` is plain text in the old code. The validated bots accept it.
   - Substring matching means that a user called `Al` is "mentioned" in `Also`. Matching `@name` would fix this, and it needs the product owner's agreement.

**Pitfalls:**

- Returning early for `/away` before the mention scan loses replies. The legacy code still answers `/away with David` when David is away. The solution published with the question has this difference, and the sample does not show it.
- That published solution also stores the full guest name and matches `/meet ` with the slash and the space. Both are sensible, but neither is identical to the old code. Its own test expects the event name `Bob`, which matches `fix_guest_name=True` here.
- `lstrip("@")` removes every leading `@`, while `who[1:]` removes one character.
- "Fixing" the doubled `@` breaks the expected output.
- A closure created in a loop can capture the wrong middleware. The `_wrap` helper gives each layer its own variables.
- A default argument such as `statuses={}` would bring the shared state back.
- A failing bot stops the message here, and the user's line is not recorded. A state change made by an earlier bot does stay. In production I would record the user's line first, catch and log errors per bot, and continue.

**How to say it in the interview:**

1. "I will first keep the old function and turn the sample into a comparison test, so I can refactor safely."
2. "These are the problems I see: global state, one function for all bots, mixed parsing, and MeetBot writing AwayBot's data."
3. "The room needs two methods from a bot, so I define that interface and move the bots one at a time. I run the comparison after each move."
4. "I found that the guest's name loses its first letter in the away map. I keep it for now, because this step must not change behavior. Would you like it fixed next?"
5. "MeetBot depends on AwayBot through one method. If more bots need to react to meetings, I would publish an event. Shall I build that now?"
6. "Next I would add validation and middleware, and I would explain which of these change the output."
