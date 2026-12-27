# o056: User-facing AI feature with live or streamed answers

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, full stack | **Level:** not reported | **Round:** onsite system design | **Reported month:** Aug 2026 | **Mentions:** 1 (also 1 in the August to October 2026 trend count)

**Source:** a reported OpenAI interview (Aug 2026). The frequency label is "single report". The question card and the full-stack onsite report are probably the same report. The detailed list below may be a site summary of that report, so the interviewer's exact words are not confirmed.

**Tags:** full stack, streaming, API design, rate limiting, SSE, WebSocket

## Problem

A very large number of people type text into a web app. The backend passes each request to a large language model (LLM), and the answer shows up on the screen piece by piece while the model is still writing.

Design this feature from the browser to the model and back. The round is about a product, so link every backend choice to what the user sees. Your design should cover nine areas:

1. **Architecture:** Show how the client, the API gateway, the application services and the LLM services fit together.
2. **Streaming protocol:** Choose how the answer travels, for example Server-Sent Events (SSE) or WebSocket, and defend the choice.
3. **API:** Define the calls that start an answer, cancel it, reconnect after a drop, and report errors.
4. **Admission:** Explain rate limits, queues and backpressure for one user, for one organization and for the whole system. Say what happens when model capacity runs out.
5. **Cost:** Keep token and compute spending bounded through caching, token accounting and model choice.
6. **Frontend:** Describe how the page treats partial text, loading, cancel, timeouts and failures.
7. **Observability:** Cover logs, metrics, traces and alerts, and show how an engineer would trace a live fault.
8. **Growth:** Explain what changes when traffic or model calls grow 10x.
9. **Judgment:** Name the main trade-offs, the failure modes and the ways the feature degrades gracefully.

## Examples

The report gives no worked example. Its API sketch uses these values, which are useful as test data:

| Item | Value |
|---|---|
| Request body | `{"conversation_id": "...", "input": "Summarize this document", "model": "auto", "stream": true}` |
| Reply to the create call | `202`, with `generation_id` = `gen_123` and `stream_url` = `/v1/generations/gen_123/events` |
| Resume header | `Last-Event-ID: 42` |
| Event types | `message.delta`, `tool_call.delta`, `usage`, `error`, `done` |

## Constraints

- The feature serves a large user base, and answers must arrive live or as a stream.
- The report gives no numbers for users, latency, tokens or budget. The only scale figure is the 10x follow-up.
- The product itself is open. Pick one and say so.
- System design rounds in this loop last about 60 minutes, and they use a live drawing board.

## Variants

- **Short version:** The interviewer asks only for a large-scale AI feature with real-time streaming. You must raise API design, rate limiting and queueing, caching and cost, frontend streaming and errors, and observability yourself.
- **ChatGPT-like chat app:** A reader of the report asked whether the task is simply a ChatGPT-style chat product. The page shows no answer. Entry o049 covers a chatbot that keeps all chat data in the browser.

## Follow-ups

1. What changes when the feature has 10x the users or 10x the model calls?
2. How does the feature degrade when the model tier is slow, full or down?
3. Tell me about a real problem that you met with LLMs, high concurrency or real-time systems. What failed, how did you debug it, and which trade-off did you choose? The report says that interviewers prefer real problems to a memorized template.

## Assumptions

1. **Product:** The feature is a general text assistant inside a web app. Conversations are saved on the server.
2. **Load:** There are 10 million daily users with 5 requests each, and the peak is three times the average.
3. **Sizes:** An average request has 1,500 input tokens, including history. An average answer has 400 tokens. A token is about 4 characters.
4. **Speed:** The model waits 1 second before the first token and then writes 50 tokens per second.
5. **Targets:** Time to first token is under 2 seconds at p95 when there is no queue. Availability is 99.9% per month.
6. **Model tier:** An internal serving cluster already exists behind an API. We call it and protect it, but we do not design its GPU scheduler.
7. **Tenants:** A user may belong to an organization with a plan and a budget. A user without one counts as an organization of one.
8. **Disconnects:** An answer keeps running for 30 seconds after the client disappears. Then the system cancels it and saves the partial text.
9. **Resume:** Resume is best effort while the answer runs and for 60 seconds after it ends. After that, the client loads the saved message.
10. **Tools:** Tool calls are supported in the event format, but the tools themselves are out of scope.
11. **Scope cuts:** Voice, file upload, shared editing and model training are out of scope.
12. **ML part:** The only learned part that we own is the router that picks a small or a large model.
13. **Unit prices and per-machine capacity:** The answer uses round, made-up planning values. They are not real OpenAI figures.
