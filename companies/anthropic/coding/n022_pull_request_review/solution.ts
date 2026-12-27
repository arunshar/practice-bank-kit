/**
 * Corrected TypeScript for the practice pull requests in this folder.
 * Run the tests with: node --test test_solution.ts
 */

// ---------------------------------------------------------------- PR 1

export class ApiError extends Error {
  status: number | null; // null means that no reply arrived
  retryAfterSeconds?: number;

  constructor(status: number | null, retryAfterSeconds?: number) {
    super(`API error ${status}`);
    this.status = status;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

export type Sleep = (ms: number) => Promise<void>;
const realSleep: Sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function canRetry(error: unknown): error is ApiError {
  if (!(error instanceof ApiError)) return false; // a bug in our own code must surface
  const { status } = error;
  return status === null || [408, 409, 429].includes(status) || status >= 500;
}

/** Calls `send` until it works, at most `maxAttempts` times in total. */
export async function withRetry<T>(
  send: () => Promise<T>,
  maxAttempts = 3,
  sleep: Sleep = realSleep,
): Promise<T> {
  if (!Number.isInteger(maxAttempts) || maxAttempts < 1) {
    throw new RangeError("maxAttempts must be at least 1");
  }
  for (let attempt = 1; ; attempt++) {
    try {
      return await send(); // without await, the catch below never sees a rejection
    } catch (error) {
      if (!canRetry(error) || attempt === maxAttempts) throw error;
      const { retryAfterSeconds } = error;
      await sleep(retryAfterSeconds !== undefined ? retryAfterSeconds * 1000 : 500 * 2 ** (attempt - 1));
    }
  }
}

// ---------------------------------------------------------------- PR 2

export type Message = {
  role: "user" | "assistant";
  text: string;
  toolCallIds?: string[];
  toolResultIds?: string[];
};

/** Returns the longest recent part of the chat that fits and starts with a plain user message. */
export function trimHistory(
  messages: readonly Message[],
  countTokens: (message: Message) => number,
  maxTokens = 100_000,
): Message[] {
  if (!(maxTokens >= 1)) throw new RangeError("maxTokens must be at least 1"); // also rejects NaN
  if (messages.length === 0) return [];
  let total = 0;
  let start = -1;
  for (let i = messages.length - 1; i >= 0; i--) {
    total += countTokens(messages[i]);
    if (total > maxTokens) break;
    // A tool result needs the call before it, so it cannot open the chat.
    if (messages[i].role === "user" && !messages[i].toolResultIds?.length) start = i;
  }
  if (start === -1) throw new RangeError("the latest turn does not fit");
  return messages.slice(start);
}

// ---------------------------------------------------------------- PR 3

export type ModelRequest = { model: string; system: string; prompt: string; temperature: number };

export class ReplyCache {
  private replies = new Map<string, { text: string; savedAt: number }>(); // least recently used first
  private inFlight = new Map<string, Promise<string>>();
  private load: (request: ModelRequest) => Promise<string>;
  private maxEntries: number;
  private ttlMs: number;
  private now: () => number;

  constructor(
    load: (request: ModelRequest) => Promise<string>,
    maxEntries = 1000,
    ttlMs = 60_000,
    now: () => number = Date.now,
  ) {
    if (!(maxEntries >= 1) || !(ttlMs > 0)) throw new RangeError("the limits must be positive");
    this.load = load;
    this.maxEntries = maxEntries;
    this.ttlMs = ttlMs;
    this.now = now;
  }

  async get(request: ModelRequest): Promise<string> {
    const key = JSON.stringify([request.model, request.system, request.prompt, request.temperature]);
    const hit = this.replies.get(key);
    if (hit !== undefined) {
      this.replies.delete(key);
      if (this.now() - hit.savedAt < this.ttlMs) {
        this.replies.set(key, hit); // moves the key to the most recent end
        return hit.text;
      }
    }
    let pending = this.inFlight.get(key);
    if (pending === undefined) {
      pending = this.loadAndSave(key, request).finally(() => this.inFlight.delete(key));
      this.inFlight.set(key, pending);
    }
    return pending;
  }

  private async loadAndSave(key: string, request: ModelRequest): Promise<string> {
    const text = await this.load(request); // a failure is never stored
    this.replies.set(key, { text, savedAt: this.now() });
    if (this.replies.size > this.maxEntries) {
      this.replies.delete(this.replies.keys().next().value!);
    }
    return text;
  }
}

// ---------------------------------------------------------------- PR 4

export type ToolCall = { id: string; name: string; input: unknown };
export type ToolResult = { toolUseId: string; content: string; isError: boolean };
export type Tool = { run: (input: unknown) => Promise<string>; needsApproval: boolean };

/** Returns one result per call, in the order of the calls. A failure becomes an error result. */
export async function runToolCalls(
  calls: readonly ToolCall[],
  tools: Record<string, Tool>,
  askUser: (call: ToolCall) => Promise<boolean>,
  maxParallel = 4,
): Promise<ToolResult[]> {
  if (!Number.isInteger(maxParallel) || maxParallel < 1) {
    throw new RangeError("maxParallel must be at least 1");
  }
  const results = new Array<ToolResult>(calls.length);
  const approved: number[] = [];
  const fail = (i: number, content: string) => {
    results[i] = { toolUseId: calls[i].id, content, isError: true };
  };

  // Ask one question at a time, before anything runs.
  for (const [i, call] of calls.entries()) {
    if (!Object.hasOwn(tools, call.name)) { // tools["constructor"] would find a built-in
      fail(i, `unknown tool: ${call.name}`);
      continue;
    }
    let allowed = !tools[call.name].needsApproval;
    if (!allowed) {
      try {
        allowed = (await askUser(call)) === true;
      } catch {
        allowed = false; // no clear yes means no
      }
    }
    if (allowed) approved.push(i);
    else fail(i, "the user did not approve this call");
  }

  let next = 0;
  const worker = async () => {
    while (next < approved.length) {
      const i = approved[next++]; // no await between the check and the step
      try {
        const content = await tools[calls[i].name].run(calls[i].input);
        results[i] = { toolUseId: calls[i].id, content, isError: false };
      } catch (error) {
        fail(i, `tool failed: ${error instanceof Error ? error.message : String(error)}`);
      }
    }
  };
  await Promise.all(Array.from({ length: Math.min(maxParallel, approved.length) }, worker));
  return results;
}

// ---------------------------------------------------------------- Frontend variant

export class SearchBox {
  results: string[] = [];
  loading = false;
  failed = false;
  private latest = 0;
  private search: (query: string) => Promise<string[]>;

  constructor(search: (query: string) => Promise<string[]>) {
    this.search = search;
  }

  /** Called on every key press with the full text of the box. */
  async type(query: string): Promise<void> {
    const ticket = ++this.latest;
    this.failed = false;
    if (query.trim() === "") {
      this.results = [];
      this.loading = false;
      return;
    }
    this.loading = true;
    let results: string[] = [];
    let failed = false;
    try {
      results = await this.search(query);
    } catch {
      failed = true;
    }
    if (ticket !== this.latest) return; // a newer key press owns the screen
    this.results = results;
    this.failed = failed;
    this.loading = false;
  }
}

export type ChatMessage = { id: string; sentAt: number; text: string };

/** Returns each message id once, oldest first. The fetched copy replaces the shown one. */
export function mergeMessages(
  shown: readonly ChatMessage[],
  fetched: readonly ChatMessage[],
): ChatMessage[] {
  const byId = new Map<string, ChatMessage>();
  for (const message of [...shown, ...fetched]) byId.set(message.id, message);
  return [...byId.values()].sort((a, b) => a.sentAt - b.sentAt); // the sort is stable
}

/** Returns true when the Send button should work. */
export function canSend(text: string, replyInProgress: boolean, maxChars = 10_000): boolean {
  return !replyInProgress && text.trim() !== "" && Array.from(text).length <= maxChars;
}

/** Returns the text of the unread badge, or "" when there is no badge. */
export function badgeText(unread: number): string {
  if (!Number.isInteger(unread) || unread < 0) throw new RangeError("unread must be 0 or more");
  if (unread === 0) return "";
  return unread > 99 ? "99+" : String(unread);
}

/** Returns a one-line title of at most `limit` characters. */
export function shortenTitle(title: string, limit = 40): string {
  if (!Number.isInteger(limit) || limit < 1) throw new RangeError("limit must be at least 1");
  const clean = title.trim().replace(/\s+/g, " ") || "New chat";
  const chars = Array.from(clean); // code points, so an emoji is not cut in half
  return chars.length <= limit ? clean : chars.slice(0, limit - 1).join("").trimEnd() + "…";
}
