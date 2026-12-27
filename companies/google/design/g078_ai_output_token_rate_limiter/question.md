# g078: AI output-token rate limiter for streaming text generation

**Metadata:** kind system-design | topic ML system design | roles SWE (also useful for Research Engineer loops) | level L5 | round onsite design round | reported Jul to Sep 2026, a reported Google interview (Oct 2026) | mentions 1

Tags from the record: rate limiting, token bucket, distributed consistency, stream processing, idempotency, LLM tokens. The trends summary for the period called this a new AI-scenario design question. The same L5 loop also asked g016 and g010, and the candidate passed.

## Problem

A text-generation service runs a large language model and streams each answer back to the client one token at a time. The company wants to limit how many output tokens each customer can consume. The limit counts tokens that the model generates. It does not count requests, and it does not count input (prompt) tokens.

Design the rate limiter for this service. The hard part is the end of the allowance. A customer may send a request when only a small amount of quota is left, and the system cannot know in advance how many tokens the model will generate. The interviewer stressed this case: the last request in a window may not have enough tokens left to finish, and streaming may already have started when the quota runs out.

Your design should cover these points.

1. Define what a token means, what the time window is, who owns a quota, and how usage is counted.
2. Describe admission of a new request, quota checks while the model is generating, and final settlement after the stream ends.
3. Say what happens when the quota runs short, and how the client learns that its request was rejected, delayed, or cut off early.
4. Explain how many service instances, and many concurrent requests from one customer, share one quota without charging twice and without overspending.
5. Handle client cancellation, crashes of the generation service, and outages of the rate-limit store.

## Examples (data)

These examples use a limit of 10,000 output tokens per minute for one API key.

| Case | State before the request | Request | What should happen (to be decided by your policy) |
|---|---|---|---|
| A | 9,000 tokens left | max_tokens = 1,000, model writes 400 | Admit. Charge 400 at settlement and return 600 of the hold. |
| B | 300 tokens left | max_tokens = 1,000, model would write 800 | This is the hard case. Reject up front, admit and cut off near 300, or admit with a small overdraft. |
| C | 5,000 tokens left | Five concurrent requests, each max_tokens = 2,000 | The sum of holds (10,000) exceeds the balance, so at least one request must shrink, wait, or be rejected. |
| D | 4,000 tokens left | Client disconnects after 150 tokens of a 1,000-token hold | Charge the tokens already generated and release the rest. |
| E | Any | Generation server crashes mid-stream after 600 tokens | The hold must not leak forever, and the customer must not be charged twice when a retry runs. |

## Variants

1. **Strict mode:** the customer requires that no response is ever cut off by the limiter, so the full max_tokens must fit at admission.
2. **Hierarchical quotas:** an organization limit, a project limit, and a per-key limit all apply to one request.
3. **Multiple windows:** a per-minute token bucket plus a daily or monthly hard cap.
4. **Multi-region serving:** the same API key sends traffic to several regions.
5. **Combined limits:** output tokens plus input tokens plus concurrent-stream count.
6. **Billing variant (question g079):** the same accounting for AI agents, where the count is used for invoices and must be exact.

## Follow-ups

1. The final request does not have enough quota left. What exactly does your system do, before streaming and after streaming has started?
2. How does the client learn about a rejection, a wait, or an early stop? Which status codes, headers, and stream events do you send?
3. Two instances serve two concurrent requests from the same key. How do you prevent overspending and double charging?
4. The client cancels the stream halfway. What do you charge?
5. The generation server crashes mid-stream. How do you recover the hold and avoid a double charge on retry?
6. The rate-limit store (for example Redis) is down. Do you fail open or fail closed, and for how long?
7. How would the design change if the count drives billing (g079) and must be exact?
8. A single very large customer creates a hot key. How do you scale it?

## Assumptions

**Assumptions:**

1. A token is one unit of the serving model's own tokenizer. Hidden reasoning tokens count as output tokens because they cost the same compute.
2. The quota owner is an API key that belongs to a project and an organization. Each level can carry its own limit, and a request must fit all of them.
3. The main window is a token bucket with capacity equal to the per-minute limit and a steady refill rate of limit / 60 per second. A daily hard cap uses a fixed UTC-day window.
4. The limiter is a quota and fairness control. Exact invoicing comes from a separate durable usage ledger, so the limiter may be slightly conservative.
5. The default policy for a short quota is: admit if a minimum lease fits, extend in chunks while generating, allow a small bounded overdraft so the model can finish cleanly, then stop with an explicit quota_exhausted finish reason. Strict mode (Variant 1) is an opt-in flag.
6. Tokens that the model generated are charged, even if the client disconnected before they were delivered.
7. Scale is 50,000 new requests per second at peak, 500 output tokens per request on average, and 50 tokens per second of decode speed per stream.
8. Admission may add at most 5 ms at p99. Mid-stream checks must never stall the token stream that the user sees.
9. Each API key has a home region that holds its counters. Other regions forward admission and lease calls to the home region.
10. On a store outage the service fails open for a short period with a conservative local limit, and it reconciles usage from the ledger afterward.
