/** Retries calls to the model API. */

export class ApiError extends Error {
  status: number | null; // null means that no reply arrived
  retryAfterSeconds?: number; // copied from the reply header when it is there

  constructor(status: number | null, retryAfterSeconds?: number) {
    super(`API error ${status}`);
    this.status = status;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

export type Sleep = (ms: number) => Promise<void>;
const realSleep: Sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Calls `send` until it works, at most `maxAttempts` times in total. */
export async function withRetry<T>(
  send: () => Promise<T>,
  maxAttempts = 3,
  sleep: Sleep = realSleep,
): Promise<T> {
  for (let attempt = 0; attempt <= maxAttempts; attempt++) {
    try {
      return send();
    } catch (error) {
      const wait = (error as ApiError).retryAfterSeconds || 500 * 2 ** attempt;
      sleep(wait);
    }
  }
  throw new Error("request failed");
}
