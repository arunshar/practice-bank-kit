# n022: Review and improve pull requests with an AI coding tool, solution

The source shows no diff, so every line number below refers to this bank's practice files. Node 25.9 ran the TypeScript files, and "confirmed" marks a failure that was seen in a run. The TypeScript compiler was not available, so the types were not checked.

**Clarifying questions:**

- Do you prefer that I talk while I work, or that I write first and explain after each pull request?
- Do the comments go on the site, or is a document fine?
- Should the improved version stay inside the scope of the pull request, or may I change its interface?
- Which commands run the tests and the type check? Does the main branch pass them now?
- Do the four pull requests depend on each other, or touch the same files?
- Who uses this code in production, and is any of it live already?

**Brute force:** Ask the AI tool to "review all four pull requests and fix everything", and paste its answer. This takes a few minutes of typing, and it leaves four unread diffs and one unread rewrite. It fails on the graded points, because you cannot say why a comment is right or how a fix was checked. The other weak plan is to read every line alone in file order. With $L$ lines and $c$ review areas, that is about $L \cdot c$ checks at equal attention, and the fourth review may never happen.

**Optimal approach:** Split the work by who can be trusted with it. The tool is good at reading quickly, listing suspects and typing code. You decide what matters, demand proof and own the result.

1. **Map (3 minutes):** Run the tests on the main branch, so that you know the starting state. Ask the tool for a short map of the repository. Read the four descriptions yourself.
2. **Review (20 minutes, about 5 each):** Start a review by the tool on the next pull request while you read the current one. Write one sentence on the problem, then the worst finding, then the smaller ones.
3. **Prove:** For each serious finding, ask for the smallest failing test. A finding with a failing test is a fact. A finding without one is a question.
4. **Choose (1 minute):** Pick the pull request with the most harmful bug that you can fix and test alone.
5. **Improve (18 minutes):** Write the rules first, then the failing tests, then the code. Read the full diff before you accept it.
6. **Close (8 minutes):** Run the full tests and the type check. Update the pull request with what changed, how you checked it and what is still open. The remaining 5 minutes are a buffer.

The key insight is that the tool makes writing cheap and leaves checking as the scarce step. So spend your minutes on checks that can fail, and keep each request small enough to check.

The source suggests a visible cycle for this round: find the issues, rank them, implement, verify and explain. The six steps above follow that cycle. The source also says to begin with the changes that you understand, so review a confusing pull request last. The minutes in the steps are this bank's own plan.

**Prompts that delegate well:**

```text
Read the diff of PR 4 only. Do not edit files. State in one sentence what problem it solves.
Then list possible bugs, worst first. For each one give the line, an input that triggers it,
and what the user would see. Mark anything that you did not verify.
```

```text
Write one failing test for this claim: "a tool that needs approval runs even when the user says no".
Do not change pr4_tools.ts. Run the test and show me the output.
```

```text
Change only runToolCalls so that the tests pass. Rules: one result per call, in call order.
An error, an unknown tool or a refusal becomes a result with isError true. No tool starts before
its approval. At most maxParallel run together. Do not edit the tests. Show the diff.
```

## Model review, PR 1

**Problem it solves:** A busy API returns errors that users see. The change tries again with a growing wait.

**Summary:** The idea is right, but the retry never runs. I would request changes.

| Line | Label | Comment |
|---|---|---|
| 25 | blocker | `return send()` hands the promise back before it settles, so the `catch` never sees a rejected call. The first 529 goes straight to the user (confirmed). Use `return await send()`. |
| 23 | blocker | `attempt <= maxAttempts` starts at 0, so 3 attempts become 4 calls. This is visible only after line 25 is fixed (confirmed). |
| 28 | blocker | `sleep(wait)` is not awaited, so all attempts go out at once and add load to a busy server. |
| 27 | blocker | `retryAfterSeconds` is used as milliseconds. A request to wait 2 seconds waits 2 ms (confirmed). Multiply by 1000. |
| 26 | blocker | Every error is retried, including a 400 and a bug in our own code. Retry only when no reply arrived, or on 408, 409, 429, and 500 and above. |
| 31 | blocker | The real error is lost, and the caller sees only "request failed" (confirmed). Throw the last error again. |
| 27 | non-blocking | `\|\|` treats a wait of 0 as missing. Use `??` or compare with `undefined`. |
| 28 | non-blocking | The code also waits after the last attempt, so the user waits for nothing. |
| 27 | non-blocking | All clients wait the same time. Add some random spread, and set a maximum wait. |
| 19 | question | Can `send` have a side effect? A call that timed out may have worked, so a retry can repeat it. |

## Model review, PR 2

**Problem it solves:** A long chat goes above the token limit, and the API refuses it.

**Summary:** The chat fits after this change, but it loses the message that the user just wrote. I would request changes.

| Line | Label | Comment |
|---|---|---|
| 19 | blocker | `pop` removes the newest message first. The model then answers an old question (confirmed). Drop from the front. |
| 19 | blocker | `pop` changes the caller's array, so the messages also vanish from the stored chat (confirmed). Return a new array. |
| 18-21 | blocker | The cut can fall between a tool call and its result. The API refuses a result without its call. Start the kept part at a user message without tool results. |
| 16 | blocker | `\|\|` turns a limit of 0 into 100,000 (confirmed). Use a default parameter and reject limits below 1. |
| 18 | blocker | When the first message alone is above the limit, the result is an empty chat (confirmed). Raise a clear error, so that the interface can tell the user. |
| 16 | question | Does the limit leave room for the system prompt, the tool definitions and the reply? |
| 17 | non-blocking | If `countTokens` calls a service, this makes one call per message each turn. Save the count with the message. |
| 9 | question | Should old messages be summarized? Dropping them makes the assistant forget early facts. This can be a later change. |

## Model review, PR 3

**Problem it solves:** The same question is paid for again and again, and each user waits for it.

**Summary:** The key holds only the prompt, so a user can get an answer that was made for another setting. The great hit rate may come partly from this bug. I would request changes.

| Line | Label | Comment |
|---|---|---|
| 30 | blocker | Two requests with the same prompt and a different model or system prompt share a reply (confirmed). Put all four fields in the key. Use `JSON.stringify` on an array, because joined strings can collide. |
| 30 | question (possible blocker) | Can the system prompt or the prompt hold customer data? One cache serves all users, so I want to know who may share a reply. |
| 32 | blocker | `hit?.text` is falsy for an empty reply, so an empty reply is loaded every time (confirmed). Test for `undefined`. |
| 36 | blocker | `>` runs before the insert, so the cache holds one entry too many (confirmed with a limit of 2 and 3 entries). |
| 31-34 | blocker | A hit does not move the entry, so the cache drops the oldest saved reply. The description promises the least recently used one. Delete the key and set it again on a hit. |
| 35 | non-blocking | Ten equal requests at once cause ten loads. Keep the pending promise and share it, but remove it when it fails. |
| 32 | question | Is reuse right when the temperature is above 0? A user who presses "try again" expects a new answer. |
| 40 | non-blocking | Please count hits, misses and evictions, so that the hit rate comes from production. |

## Model review, PR 4

**Problem it solves:** The model asks for several tools in one turn, and running them one by one is slow.

**Summary:** A tool that needs approval runs whatever the user answers, and the caller gets an empty list. This one must not ship. I would request changes.

| Line | Label | Comment |
|---|---|---|
| 19 | blocker (safety) | `askUser` is neither awaited nor checked. A shell command runs after the user says no (confirmed). Await it, allow only a clear `true`, and treat an error as a no. |
| 16, 24 | blocker | `forEach` ignores the promises of an async callback. The function returns before slow tools finish, so results are missing (confirmed). Use `Promise.all`. |
| 21 | blocker | A failing tool becomes an unhandled rejection (confirmed). Node ends the process on that by default. Turn it into a result with `isError: true`, so that the model can react. |
| 17 | blocker | The model can invent a tool name. `tools[name]` is then `undefined`, and `"constructor"` even finds a built-in (confirmed). Use `Object.hasOwn` and return an error result. |
| 22 | non-blocking | Results arrive in the order of completion. The ids still match, but a fixed order makes logs and tests stable. |
| 16 | non-blocking | Nothing limits how many tools run together. Add a maximum. |
| 21 | non-blocking | A tool without a time limit can hold the turn forever. Add one, and log the tool name, the duration and the outcome. |
| 21 | question | Can two calls in one turn touch the same file? If so, tools that write should run one at a time. |

## The improved pull request

I would choose PR 4. Its bug causes the most harm, the fix fits in one function, and fake tools can test it without a network. `solution.ts` holds the fix, together with fixes for the other files. This is a model update for the author:

```text
What changed: runToolCalls now returns one result per call, in call order.
A tool that needs approval runs only after a clear yes, and all questions come first.
Unknown tools, refusals and failures become error results for the model.
At most 4 tools run together (new optional parameter maxParallel).

How I checked it: I wrote 5 tests with fake tools. All 5 failed on the old code and pass now.

Still open: tools have no time limit yet, and two tools can still write to the same file.
AI use: Claude Code drafted the code. I wrote the rules and read the full diff.
```

Adjust the last line so that it says what really happened in your session.

**Why it is optimal:** This is an argument about order, and it is not a proof about the grade. All four reviews are required and only one improvement is, so the reviews come first. Within a review, assume that comments take about equal time and that the time can end at any moment. If you write from most to least severe, then after any $k$ comments you hold the $k$ most severe findings that you have. No other order holds a more serious set.

For the code of PR 2, the result is the longest legal part. Token counts are not negative, so the total never falls as the part grows to the left. The scan therefore may stop at the first total above the limit, and it returns the leftmost legal start before that point. Any correct method must also count the messages it keeps, because one of them could break the limit.

**Complexity:** Reading is $O(L)$ for $L$ changed lines, plus the checks on risky lines. These are the costs of the corrected code:

| Code | Time | Extra space |
|---|---|---|
| `with_retry` with $a$ attempts | at most $a$ calls, plus the waits | $O(1)$ |
| `trim_history` for $n$ messages | $O(n)$ | $O(n)$ for the new list |
| `ReplyCache.get` | $O(k)$ expected for a key of $k$ characters, plus one load on a miss | at most `max_entries` replies, plus the loads in progress |
| `run_tool_calls` for $n$ calls | $O(n)$ of its own work, with at most `max_parallel` tools at once | $O(n)$ |
| `merge_messages` for $n$ messages | $O(n \log n)$ | $O(n)$ |

**Variants:**

- **PR 5, the search box:** The reply to "c" can arrive after the reply to "ca" and replace it (confirmed). Give every key press a number, and ignore a reply whose number is not the newest. A failed search also leaves the spinner on (confirmed), so handle the error. Then add a short delay before sending, and cancel old requests with an `AbortController`. Those two save traffic, but the number check is what makes the screen correct.
- **PR 6, the reconnect:** `Set` compares objects by reference, so two copies of one message both stay (confirmed). Use a `Map` keyed by id and let the fetched copy win, because it holds the edits. The sort compares ids as text, which puts "10" before "9". Sort by `sentAt`.
- **The product issues:** `canSend`, `badgeText` and `shortenTitle` in `solution.ts` hold the rules. The view stays thin and calls them. This TSX was not run:

```tsx
<button disabled={!canSend(text, replyInProgress)} onClick={send}>Send</button>
{badgeText(unread) !== "" && <span aria-label={`${unread} unread`}>{badgeText(unread)}</span>}
<h2 title={title}>{shortenTitle(title)}</h2>
```

- **Order in the frontend round:** Fix the two pull requests first, because the task asks for that order. Then rank the issues by harm to the user and by effort. The Send button comes first, since it can cause failed or double messages.
- **Python and TypeScript differ here:** Python's `except` around a coroutine has the same trap as line 25 of PR 1 when `await` is missing. Python uses `asyncio.gather` where TypeScript uses `Promise.all`. A Python `dict` lookup has no inherited names such as `"constructor"`.

**Follow-ups:**

1. **What did you hand over?** I gave the tool the repository map, the first list of suspects, the test code and the typing. I kept the statement of the rules, the ranking, the choice of the pull request and the final read of the diff.
2. **How do you know that it is correct?** Each serious claim has a test that failed on the old code and passes on the new code. I read the tests too, because a tool can write a test that repeats its own mistake. Then I ran the full suite and the type check, and I read the diff for changes that I did not ask for.
3. **A tool finding that looks false:** I ask for an input that triggers it, and I run that input. If it does not fail, I drop the claim and say so. If I cannot test it in a minute, I post it as a question. I never post a claim only because the tool sounds sure.
4. **Half of the time gone:** I stop polishing. Each open pull request gets a problem sentence and its worst blocker, since all four reviews are required. Then I shrink the improvement to the one blocker that matters most, with one test, and I list the rest as open.
5. **Why this pull request?** It has the bug with the worst result, which is a command that runs after a refusal. The fix is small and I can prove it. PR 1 would be my second choice, because its feature does nothing today.
6. **Many clients failing together:** As written, the code never retries a rejected call, so each client fails at once. With the blockers fixed and no wait from the server, they all wait 0.5 seconds, then 1 second, and hit the server in waves. Add a random part to each wait, set a maximum, and follow the wait that the server sends. A shared limit on retries, for example 10% of normal traffic, stops retries from feeding an outage.
7. **AI review in place of human review?** I would use it as a first pass on every change, because it is fast and does not tire. A person still approves code that touches safety, money, data access or permissions. I would measure it by planting known bugs, and by counting missed bugs and false alarms, before I trust it with more.

**Study scope from the source:** The recruiter material for this rotation lists API and agent topics. KV cache internals, linear algebra and PyTorch are out of scope. Be ready to say one clear thing on each topic below, and check the current documentation for exact values.

| Topic | One thing to be able to say |
|---|---|
| Messages and system prompt | The API keeps no state, so each call sends the whole chat. The system prompt sits outside the list of user and assistant turns. |
| Images | They are content blocks inside a message, and they use input tokens. |
| Token limits | The input and the reply share the context window. A reply that stops at its limit reports that as its stop reason, so check it. |
| Reasoning effort | More effort can help on hard tasks. It costs output tokens and time. |
| Prompt caching | It reuses an identical start of the prompt. Put stable text first, and put changing text last. |
| First and last token latency | A shorter or cached prompt helps the first token. A shorter reply helps the last token. |
| Tool use | The model asks, your code runs the tool, and the result goes back in the next user message with the matching id. |
| Parallel and strict tool use | Return all results of one turn together. Strict mode makes the input follow the schema, but your code must still check permissions. |
| Web search, memory, bash and computer use | Each one gives the model more reach, so each one needs its own limits and logs. |
| Tool search and programmatic tool calling | The first loads tool definitions only when they are needed. The second lets code call tools, so large results stay out of the context. |
| MCP | It is a shared protocol that connects a model application to outside tools and data. |
| Subagents and background tasks | A subagent has its own context and returns a summary. Its claims need the same checks as any other output. |
| Permission prompts | Ask before an action that is hard to undo. Too many prompts teach people to click yes. |
| Control loop failures | Watch for loops that repeat a failing call, stop too early or never stop. Set a limit on turns and cost. |
| Hallucinations, jailbreaks, refusals and unintended actions | Ask for evidence, treat text from tools as data, handle a refusal as a normal result, and give the agent the least access that works. |

**Pitfalls:**

- Improving the first pull request before all four are reviewed uses up the session.
- Accepting a large rewrite is a risk, because you now own code that you have not read.
- One bug can hide others. In PR 1 the missing `await` hides the extra call and the unit error, so test again after each fix.
- A green test suite proves little when no test covers the change. Check that a new test fails on the old code.
- Do not say "done" before you saw the test run. The source stresses this point.
- Do not work in silence while the tool runs. Say what you expect it to find. Some interviewers barely speak, and the source still advises you to explain your plan.
- Prepare in TypeScript. Know `await` in `try`, `??` against `||`, `forEach` with async callbacks, `Map` order and text sorting.

**How to say it in the interview:**

1. "I will review all four first, about five minutes each, and then improve one. I will run the tests on main now, so that I know the starting point."
2. "This change solves a real problem, which is busy errors. My main worry is line 25, because the catch never sees the failure. I will prove it with a test."
3. "The tool lists six suspects. I agree with four, I am testing one, and I am dropping this one because the input cannot occur."
4. "I choose PR 4, since a refused command still runs. These are the rules that I want, and here are the failing tests."
5. "The tests pass. Before I accept the diff, I am reading it for changes that I did not ask for."
6. "The pull request is updated. It says what changed, how I checked it, and that a time limit for tools is still open."
