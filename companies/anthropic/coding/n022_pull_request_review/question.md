# n022: Review and improve pull requests with an AI coding tool

**Metadata:** kind coding | topic AI-usage and collaboration probes | roles SWE, MLE, RE, RS, Frontend | level not stated | round AI-assisted coding, 55 minutes, in a browser editor with a GitHub-like site | difficulty medium (the tag of a shared page) | reported Oct 2026 | mentions 1 (a safe minimum, because the source does not split its count)

**Source:** a reported Anthropic interview (Oct 2026). The source describes the format, the task and the grading in a few lines. It shows no repository and no diff. The six pull requests, the issue list, the Python contract and every example below are this bank's own practice material.

## Problem

You join a TypeScript repository that you have never seen. The browser environment looks like VS Code beside a GitHub-like site. It has the Claude Code command line tool, and you may search the web. You do not need to set up an account, and you may not switch to another language.

**Part 1:** Review four open pull requests. For each one, explain which problem it solves and leave comments on the change. All four reviews are required.

**Part 2:** Choose one of the four, improve its code and update the pull request. Only one needs this work.

The AI tool is part of the test. You are graded on how well you hand work to it, check what it returns and review the code that it writes. The exact rubric is not public.

**Practice setup:** This folder stands in for the repository, a small gateway between a chat product and a model API. Each pull request adds one file. For Part 2, edit your chosen file and run its tests with Node 22.18 or later, which runs TypeScript directly:

```bash
CHECK=prs node --test --test-name-pattern="PR 1" test_solution.ts
```

Finish Part 1 before you open the tests, the solution files, `exercise.py`, or the sections from Variants to Assumptions below. All of them give findings away. Work in a copy of the folder if you want to keep the original pull requests.

## Examples

The source has no example. Every pull request here was written for this bank, and the same code is in this folder as separate files. A useful comment can look like this made-up one about another file:

```text
[blocker] cart.ts line 12: `total` is reset inside the loop, so only the last item is charged.
Move it above the loop, and add a test with two items.
```

**PR 1, "Retry failed model calls" (`pr1_retry.ts`):** The description says: "The API is sometimes busy, and users see an error. This retries with a growing wait and respects the wait that the server asks for. Works on my machine."

```text
  1  /** Retries calls to the model API. */
  2
  3  export class ApiError extends Error {
  4    status: number | null; // null means that no reply arrived
  5    retryAfterSeconds?: number; // copied from the reply header when it is there
  6
  7    constructor(status: number | null, retryAfterSeconds?: number) {
  8      super(`API error ${status}`);
  9      this.status = status;
 10      this.retryAfterSeconds = retryAfterSeconds;
 11    }
 12  }
 13
 14  export type Sleep = (ms: number) => Promise<void>;
 15  const realSleep: Sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
 16
 17  /** Calls `send` until it works, at most `maxAttempts` times in total. */
 18  export async function withRetry<T>(
 19    send: () => Promise<T>,
 20    maxAttempts = 3,
 21    sleep: Sleep = realSleep,
 22  ): Promise<T> {
 23    for (let attempt = 0; attempt <= maxAttempts; attempt++) {
 24      try {
 25        return send();
 26      } catch (error) {
 27        const wait = (error as ApiError).retryAfterSeconds || 500 * 2 ** attempt;
 28        sleep(wait);
 29      }
 30    }
 31    throw new Error("request failed");
 32  }
```

**PR 2, "Fit long chats into the token limit" (`pr2_history.ts`):** The description says: "Long chats fail with a 400. This drops messages until the chat fits. The new message of the user is always the last one in the list."

```text
  1  /** Shortens a chat so that it fits the token limit of the model. */
  2
  3  export type Message = {
  4    role: "user" | "assistant";
  5    text: string;
  6    toolCallIds?: string[]; // tools that this assistant message asks for
  7    toolResultIds?: string[]; // answers that this user message carries
  8  };
  9
 10  /** Returns the part of the chat to send, using at most `maxTokens` tokens. */
 11  export function trimHistory(
 12    messages: Message[],
 13    countTokens: (message: Message) => number,
 14    maxTokens?: number,
 15  ): Message[] {
 16    const limit = maxTokens || 100_000;
 17    let total = messages.reduce((sum, message) => sum + countTokens(message), 0);
 18    while (total > limit) {
 19      const dropped = messages.pop()!;
 20      total -= countTokens(dropped);
 21    }
 22    return messages;
 23  }
```

**PR 3, "Cache replies" (`pr3_cache.ts`):** The description says: "Many users ask the same thing. This keeps the 1000 most recently used replies for one minute each. The hit rate on my test data is great." One cache serves the whole server process.

```text
  1  /** Remembers replies, so that a repeated question costs nothing. */
  2
  3  export type ModelRequest = {
  4    model: string;
  5    system: string;
  6    prompt: string;
  7    temperature: number;
  8  };
  9
 10  export class ReplyCache {
 11    private replies = new Map<string, { text: string; savedAt: number }>();
 12    private load: (request: ModelRequest) => Promise<string>;
 13    private maxEntries: number;
 14    private ttlMs: number;
 15    private now: () => number;
 16
 17    constructor(
 18      load: (request: ModelRequest) => Promise<string>,
 19      maxEntries = 1000,
 20      ttlMs = 60_000,
 21      now: () => number = Date.now,
 22    ) {
 23      this.load = load;
 24      this.maxEntries = maxEntries;
 25      this.ttlMs = ttlMs;
 26      this.now = now;
 27    }
 28
 29    async get(request: ModelRequest): Promise<string> {
 30      const key = request.prompt;
 31      const hit = this.replies.get(key);
 32      if (hit?.text && this.now() - hit.savedAt < this.ttlMs) {
 33        return hit.text;
 34      }
 35      const text = await this.load(request);
 36      if (this.replies.size > this.maxEntries) {
 37        const oldest = this.replies.keys().next().value!;
 38        this.replies.delete(oldest);
 39      }
 40      this.replies.set(key, { text, savedAt: this.now() });
 41      return text;
 42    }
 43  }
```

**PR 4, "Run tools in parallel" (`pr4_tools.ts`):** The description says: "The model can ask for several tools in one turn. Running them together is much faster. Tools that change something still ask the user first." The caller sends the results back to the model.

```text
  1  /** Runs the tools that the model asked for in one turn. */
  2
  3  export type ToolCall = { id: string; name: string; input: unknown };
  4  export type ToolResult = { toolUseId: string; content: string; isError: boolean };
  5  export type Tool = {
  6    run: (input: unknown) => Promise<string>;
  7    needsApproval: boolean; // true for tools that change something, such as bash
  8  };
  9
 10  export async function runToolCalls(
 11    calls: ToolCall[],
 12    tools: Record<string, Tool>,
 13    askUser: (call: ToolCall) => Promise<boolean>,
 14  ): Promise<ToolResult[]> {
 15    const results: ToolResult[] = [];
 16    calls.forEach(async (call) => {
 17      const tool = tools[call.name];
 18      if (tool.needsApproval) {
 19        askUser(call);
 20      }
 21      const content = await tool.run(call.input);
 22      results.push({ toolUseId: call.id, content, isError: false });
 23    });
 24    return results;
 25  }
```

## Constraints

- The round lasts 55 minutes for both parts.
- The language stays TypeScript.
- All four pull requests need an explanation and at least one concrete comment before the session ends.
- The source warns that two finished changes plus a third review can fill the whole session.
- Every change that you call finished needs a test run that you saw pass.
- The source advises you to start with the changes that you understand, and to keep time for the test runs.
- The interviewer may say very little and only share the task link, so explain your plan without being asked.
- Web search and the supplied AI tool are allowed.

## Practice drills from the source

1. **Review drill (20 minutes):** Read four small TypeScript pull requests. For each one, write a short statement of the problem and one concrete comment. Then choose the one to change.
2. **Improvement drill (20 minutes):** Improve the chosen pull request with the AI tool. Read the diff that comes back, and run one narrow check of the behavior that changed. End with a short note on the fix and on anything that is still open.

## Variants

**Frontend round (from the source):** The codebase has two open pull requests and a list of issues from the product side. Fix both pull requests, and then fix the issues in the same codebase. The practice version follows.

**PR 5, "Search chats while typing" (`pr5_search_box.ts`):** The description says: "Searches on every key press, so it feels instant."

```text
  1  /** State of the chat search box. The view redraws from these fields. */
  2  export class SearchBox {
  3    results: string[] = [];
  4    loading = false;
  5    failed = false;
  6    private search: (query: string) => Promise<string[]>;
  7
  8    constructor(search: (query: string) => Promise<string[]>) {
  9      this.search = search;
 10    }
 11
 12    /** Called on every key press with the full text of the box. */
 13    async type(query: string): Promise<void> {
 14      this.loading = true;
 15      this.results = await this.search(query);
 16      this.loading = false;
 17    }
 18  }
```

**PR 6, "Load missed messages after a reconnect" (`pr6_reconnect.ts`):** The description says: "Adds the messages that arrived while the user was offline. No duplicates." A user can edit a message, and an edit keeps its id.

```text
  1  export type ChatMessage = { id: string; sentAt: number; text: string };
  2
  3  /** Joins the messages on screen with the ones fetched after a reconnect. */
  4  export function mergeMessages(shown: ChatMessage[], fetched: ChatMessage[]): ChatMessage[] {
  5    const unique = [...new Set([...shown, ...fetched])];
  6    return unique.sort((a, b) => a.id.localeCompare(b.id));
  7  }
```

**Product issues:**

1. The Send button works when the box holds only spaces, and it works while a reply is still coming in. A text above 10,000 characters is refused by the server.
2. The unread badge shows "0" when nothing is unread, and a large number breaks the layout. The product wants "99+" above 99.
3. Long chat titles wrap onto a second line. The product wants at most 40 characters on one line, and "New chat" for a blank title.

**Python drill (added by this bank):** `exercise.py` asks for corrected behavior in Python, so that you can practice without a TypeScript setup. Plain dicts stand in for the objects.

| Pull request | Python interface | Rule |
|---|---|---|
| PR 1 | `with_retry(send, max_attempts=3, sleep=time.sleep, first_wait=0.5)` | `send` is called at most `max_attempts` times. An `ApiError` is tried again when its status is `None`, 408, 409, 429, or 500 and above. Every other error passes through at once. The wait is `retry_after_seconds` when it is given. Otherwise it is `first_wait` before the second call, and it doubles before each later call. The last error is raised as it is. |
| PR 2 | `trim_history(messages, count_tokens, max_tokens=100_000)` | Messages have a `role`, and may have `tool_call_ids` or `tool_result_ids`. Return the longest run that ends with the newest message, fits the limit, and starts with a user message without tool results. |
| PR 3 | `ReplyCache(load, max_entries=1000, ttl_seconds=60, clock=time.monotonic)` with `await get(request)` | A reply is reused only when `model`, `system`, `prompt` and `temperature` all match. Equal requests that overlap cause one call to `load`. A failure is never kept. |
| PR 4 | `await run_tool_calls(calls, tools, ask_user, max_parallel=4)` | A call has `id`, `name` and `input`. A tool has `run` and `needs_approval`. Return one dict per call, in the order of the calls, with `tool_use_id`, `content` and `is_error`. |
| PR 5 | `SearchBox(search)` with `await type(query)` and the fields `results`, `loading` and `failed` | The screen shows the state of the newest query only. |
| PR 6 | `merge_messages(shown, fetched)` | Messages have `id`, `sent_at` and `text`. Return each id once, oldest first. |
| Issues | `can_send(text, reply_in_progress, max_chars=10_000)`, `badge_text(unread)`, `shorten_title(title, limit=40)` | See the list above. |

These are the exact texts of the error results in PR 4:

```text
unknown tool: NAME
the user did not approve this call
tool failed: MESSAGE
```

These are bank examples for the drill:

```text
with_retry: status 529, then no reply, then "ok"   -> waits 0.5 and 1.0, returns "ok"
trim_history: sizes 4 (user), 2 (assistant asks for a tool), 2 (user with the tool result), 3 (assistant), 2 (user)
    limit 13 -> all five messages
    limit 12 -> only the last message
ReplyCache with max_entries 2: prompts a b a c a b -> load runs for a, b, c, b
merge_messages: shown 9 at time 1 and 10 at time 2, fetched an edited 10 at time 2 and 2 at time 3
    -> 9, the edited 10, 2
shorten_title("abcdefghi", 8) -> "abcdefg…"
```

## Follow-ups

The source shows no follow-up question. These are the ones that this bank expects:

1. Which parts did you hand to the AI tool, and which did you keep for yourself?
2. How do you know that the code it wrote is correct?
3. The tool reports a bug that you think is not real. What do you do?
4. Half of the time is gone and two pull requests are not reviewed. What changes?
5. Why did you choose this pull request to improve?
6. Many clients fail at the same moment and all use the retry code of PR 1. What happens next?
7. The team wants an AI review to replace the human one. What do you say?

## Assumptions

- **Unknown repository:** The source shows no code, so the practice files are small and stand alone. Real pull requests will probably touch several files, and they will have a history and existing tests.
- **Grading weights:** They are not public. This bank weighs the four reviews, the improvement and the visible checking about equally.
- **Improve:** It means fixing the blockers of the chosen pull request, adding tests and writing an update for the author. It does not mean a new design.
- **Retry count and wait:** `max_attempts` includes the first call. A wait of 0 from the server is used as 0. There is no wait after the last attempt. A `max_attempts` below 1 or a negative `first_wait` raises `ValueError`.
- **Token limit:** A chat of exactly `max_tokens` fits. Token counts are not negative. An empty chat returns an empty list. When no legal part fits, or `max_tokens` is below 1, the call raises `ValueError`. The input list stays unchanged and the result is a new list.
- **Cache age and size:** A reply saved at time $s$ is used while the age is below the limit, so it is gone at exactly $s + ttl$. Reading it does not extend its life, but it does count as a use. The cache holds at most `max_entries` replies, and an empty reply counts as a reply. Limits of 0 or less raise `ValueError`.
- **Overlapping requests:** All callers of one shared load get the same reply or the same error. A caller that is cancelled does not stop the load for the others.
- **Approval:** All questions are asked first, one at a time in call order, and then the allowed tools run. Only a clear `True` allows a call. A question that fails counts as a no. An unknown tool is never asked about.
- **Parallel limit:** At most `max_parallel` tools run together, and a value below 1 raises `ValueError`. An empty call list gives an empty result.
- **Search box:** A blank query clears the results and sends nothing. A failed search clears the results, stops loading and sets `failed`. A new key press clears `failed`, and the old results stay visible until the new reply arrives.
- **Merge ties:** The last copy of an id wins, and a fetched copy counts as later than a shown one. Messages with the same time keep the order in which their ids were first seen, shown messages first.
- **Issue limits:** Exactly 10,000 characters may be sent, 99 shows as "99", and a negative count raises `ValueError`. Runs of spaces and line breaks in a title become one space. The "…" counts toward the limit, a space before it is removed, and a limit below 1 raises `ValueError`.
- **Characters:** Python and `solution.ts` both count Unicode code points. An emoji built from several code points can still be cut. The two languages disagree on a few rare characters that count as spaces, such as U+FEFF.
