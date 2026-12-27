# e016: Durable execution for agent queries that run for hours

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design, length not stated | **Reported month:** Oct 2026, with earlier reports in Jul and Sep 2026 | **Mentions:** 3

**Source:** a reported Perplexity interview (Oct 2026). The frequency label is "Low", and the difficulty label is hard. The prompt may reach you the day before the onsite.

## Problem

A product already has an `ask` endpoint. The service behind it answers a question by calling two outside systems, an LLM API and a search API. It keeps everything it knows about a question in its own memory while it works.

That was acceptable for short questions. Now an agent drives the question. It plans, searches, reads and plans again, and one question may take hours. Redesign the service so that these long questions finish reliably.

The new service must do five things:

1. **Survive a closed tab:** The question runs to its end even if the user closes the browser tab.
2. **Ignore client network trouble:** The user's connection may drop for a while. The work on the server carries on as if nothing happened.
3. **Survive its own failures:** Execution is durable and can resume. The state of a question must therefore live somewhere besides process memory.
4. **Show live progress:** The client sees progress as the question runs.
5. **Give progress back:** A client that reconnects can recover the progress that it missed.

You cannot change the LLM API or the search API, and you do not need to explain how they work inside. Spend the time on orchestration, durability, recovery and the delivery of progress to the client.

## Examples

The report gives no example inputs or outputs.

## Constraints

- One query may run for hours.
- The LLM API and the search API are fixed black boxes.
- Query state may not live only in memory.
- The report gives no traffic, latency, storage or retention numbers. You must propose them.
- The report does not say whether calls to the two APIs are idempotent.

## Variants

The report describes no variants. All three mentions point to this same task.

## Follow-ups

These two follow-ups were reported:

1. The server-sent events (SSE) connection breaks in the middle of a query. How does the client recover?
2. When is a transactional outbox the right tool, and how would you design one?

The interviewer may spend most of the round on the first one. Be ready for these deeper probes, which come from the advice attached to the report:

3. How does the client reconnect, and how does the server replay the events that it missed? Use the last sequence number that the client saw, and explain how duplicates are removed.
4. What goes wrong if the job record and the queue message disagree after a crash? What goes wrong if a checkpoint and its progress event disagree?
5. The request path, the execution path and the progress path are three separate things. How long does each one live?
6. Walk through a closed tab, a network loss, a killed executor, a retry and a reconnect. What is saved at each point?
7. What exactly do completion, retry, cancellation and progress delivery mean in your design? Answer this before you pick a database or a queue.

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Volume | 200,000 agent queries per day, with a peak of three times the average |
| Duration | 20 minutes on average, with a limit of 4 hours of active work |
| Steps | 60 steps per query on average. Half are LLM calls and half are searches. |
| Recovery target | Work resumes within 60 seconds of a worker crash, and at most the calls in flight are repeated |
| Progress target | A saved event reaches a connected client within 1 second at the 99th percentile |
| Idempotency of the two APIs | Neither API accepts an idempotency key. A search only reads. An LLM call has no side effect, but it costs money and may answer differently the second time. |
| Event retention | 7 days for the event log and 30 days for steps and large results. The final answer is kept until the user deletes it. |
| Cancel | Only an explicit request cancels a query. A disconnect never does. |
| Tools that change the outside world | Out of scope for version one, because the prompt names only search and an LLM |
| Regions | One active region across three zones |
| Unit prices and machine capacity | Round planning values made up for the arithmetic. They are not real Perplexity figures. |
