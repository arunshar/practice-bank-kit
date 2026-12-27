/** Remembers replies, so that a repeated question costs nothing. */

export type ModelRequest = {
  model: string;
  system: string;
  prompt: string;
  temperature: number;
};

export class ReplyCache {
  private replies = new Map<string, { text: string; savedAt: number }>();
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
    this.load = load;
    this.maxEntries = maxEntries;
    this.ttlMs = ttlMs;
    this.now = now;
  }

  async get(request: ModelRequest): Promise<string> {
    const key = request.prompt;
    const hit = this.replies.get(key);
    if (hit?.text && this.now() - hit.savedAt < this.ttlMs) {
      return hit.text;
    }
    const text = await this.load(request);
    if (this.replies.size > this.maxEntries) {
      const oldest = this.replies.keys().next().value!;
      this.replies.delete(oldest);
    }
    this.replies.set(key, { text, savedAt: this.now() });
    return text;
  }
}
