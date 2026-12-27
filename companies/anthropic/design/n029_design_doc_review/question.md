# n029: Review a flawed design document

**Metadata:** kind system-design | topic ML system design | roles EM, SWE, MLE | level not stated, common for engineering managers and growing for senior individual contributors | round onsite system design and phone screen, 55 minutes | reported Sep 2026 (last asked 11 Sep 2026) | mentions 9 related discussions on the listing card, with 6 counted in the trend guide for May to Oct 2026 (the two counts overlap) | difficulty medium | reported frequency high

**Source:** a reported Anthropic interview (Sep 2026). No real document is published, so the practice document below was written for this bank.

## Problem

The interviewer hands you a design document that someone else wrote. You get about 10 minutes to read it, and a guided discussion fills the rest of the 55 minutes. The document may resemble a real project of the hiring team, and it usually leaves things out on purpose.

Your job has three parts:

1. Name the risks, starting with the ones that matter most.
2. Point out what is missing as well as what is wrong.
3. Propose other designs and state what each one costs.

The interviewer grades five things:

- **Priority:** You raise the largest risks first and do not list every small flaw.
- **Gaps:** You notice absent sections and absent numbers.
- **Alternatives:** Each proposal comes with a concrete trade-off.
- **Judgment:** You push back where it counts, and you accept a choice that the author has already thought through.
- **Wording:** Your comments read like real comments in a document thread.

In a manager loop, this round takes the place of a coding round. It sits beside the execution and leadership round and the technical presentation. In an engineer loop, it can fill the system design slot.

## Examples

**Example 1, the practice document:** Set a timer for 10 minutes and read it once. It contains planted flaws, and it also contains at least one sound decision that you should leave alone.

> **Shared Inference Gateway, version 1**
>
> **Goal:** Give product teams one synchronous HTTP endpoint for two text models, Small and Large. The P95 end-to-end latency target is 500 ms. The availability target is 99.9% per 30 days.
>
> **Traffic:** The peak is 10,000 requests per second. Small receives 9,000 and Large receives 1,000. Night traffic is about 1% of the peak.
>
> **Fixed for this release:** The model team owns a closed batch function. It takes 1 to 100 prompts for one model and returns the outputs in the same order. A batch takes about 100 ms at any size. A Small batch uses one GPU and a Large batch uses all eight GPUs of a server. The fleet does not scale automatically. There are no per-customer rate limits.
>
> **Batching choice:** We looked at continuous batching, where new requests join a running batch. The batch function is closed until the next release, so we rejected it for now. We will look again when the model team exposes a step-level interface.
>
> **Cache:** A shared Redis stores each answer for 24 hours under the SHA-256 hash of the prompt text. We replayed one day of staging traffic and saw a 60% hit rate, so 4,000 requests per second reach the GPUs.
>
> **Capacity:** One GPU finishes 100 requests in 100 ms, which is 1,000 requests per second. A server has eight GPUs, which gives 8,000 per second. One server carries the peak, and we buy a second one for redundancy. Total: two servers.
>
> **Request path:** A load balancer sends requests to the two servers in round-robin order. Each server keeps one in-memory queue per GPU for Small and one queue for Large. A queue launches when it holds 100 requests, which keeps every batch full.
>
> **Sharing the GPUs:** Small batches start as soon as a GPU is free. A Large batch starts when all eight GPUs happen to be idle.
>
> **Overload:** The queues have no size limit, so we never drop a request.
>
> **Failures:** A client that waits longer than 500 ms retries at once, up to three times. A supervisor restarts a failed server process in about 30 seconds.
>
> **Rollout:** We deploy the new service to both servers on Tuesday morning and move all product teams the same day.
>
> **Monitoring:** Dashboards show mean latency and GPU utilization. We log full prompts and answers for 90 days to help with debugging.

**Example 2, the phone-screen numbers:** The document states 10,000 requests per second and 100 ms per batch. You find two or three flaws. You then design batching and load balancing in front of inference, estimate the number of servers, explain overload handling, and divide resources among models.

**Example 3, the shared pool of eight GPUs:**

| Model | GPUs per batch | Batch latency |
|---|---|---|
| Large | 8 | the same as Small |
| Small | 1 | the same as Large |

Design the queueing and the dispatch for the shared pool.

**Example 4, a mixed queue to trace by hand:** Each batch runs 100 ms. At time 0, three Small batches are running on GPUs 1, 2 and 3, and they end at 30, 60 and 90 ms. GPUs 4 to 8 are free. New full batches become ready in this order:

| Time (ms) | Ready batches |
|---|---|
| 0 | L1, S4, S5 |
| 50 | S6, S7, S8, S9 |
| 120 | L2 |
| 200 | S10 |

Show every reservation, every drain and the start time of each batch. It is the Large queue's turn at time 0. Allow 15 minutes for this trace, and 10 minutes for the server estimate in Example 2.

## Constraints

- The round lasts 55 minutes, and about 10 of them are for reading.
- Anything that the document marks as fixed stays fixed. In the reported inference documents, those items were the fixed batch function, no automatic scaling and no rate limiting.
- The first question to settle is which parts of the design you may change.
- For the practice document, the latency target is 500 ms at P95, the peak is 10,000 requests per second and a batch takes 100 ms.

## Variants

- **Inference system review:** You examine the assumed cache hit rate, the batching plan and the position of the load balancer in front of GPU dispatch.
- **Batched GPU inference API, dispatch only:** The document describes the fixed-batch API of n032 (llm_inference_api). Its fixed items are off limits, so the whole discussion stays in queueing, batching and dispatch.
- **Wider scope (Aug 2026):** The expected corrections included load shedding, rate limiting, caching and idempotency. Find out whether you have this version or the narrow one before you propose changes.
- **Phone screen:** You read for only a few minutes. The rest is spoken with no diagram. Load balancing and batching come first, and the shared eight-GPU question follows.
- **Team document:** The document comes from the hiring team's own area, so the subject may not be inference at all.

## Follow-ups

1. How do you schedule Large and Small batches on one pool of eight GPUs?
2. How do the measured request rate, the wait to form a batch, starvation and GPU utilization set the priority between the two queues?
3. What is the smallest number of servers for 10,000 requests per second? Which missing values stop you from giving one number?
4. Where does latency headroom enter that estimate?
5. What happens when demand is higher than capacity?
6. What changes if the cache hit rate turns out to be close to zero?
7. Would you approve this document today? What must change first?
8. What would you add in the wider version, where rate limiting and caching are open to change?
9. How would you give this feedback to the author?

Follow-ups 1 to 5 come from the source. The others were written for this bank.

## Assumptions

- **Practice document:** The source shows no real document. The one in Example 1 is invented, and its traffic split, targets and flaws are study values.
- **Scope:** The answer treats the narrow version as the default, so the three fixed items stay fixed. It then says what the wider version adds.
- **Shedding is not rate limiting:** A per-customer limit is ruled out by the document. Refusing work that can no longer meet its deadline is overload handling, so the answer allows it after checking with the interviewer.
- **Batch size:** The phone-screen prompt gives no batch size, so the answer keeps a formula with B and C. For the practice document, the maximum is 100 prompts.
- **Batch slots:** A slot is a place where one batch can run on its own. Work out the number of slots per server for each model from the document, and do not trust the document's own count.
- **Batch latency:** Every batch takes 100 ms, and a running batch cannot be stopped.
- **Pure function:** The batch function has no side effects, so running a request twice wastes GPU time but does no other harm.
- **Seniority:** The source states no level. The answer describes what senior, staff and manager candidates should each show.
