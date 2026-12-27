# o044: Video generation pipeline with a limited GPU pool (Sora-like)

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng, EM | **Level:** not stated | **Round:** phone screen and onsite system design, 60 minutes | **Reported:** Sep 2026 | **Mentions:** 29 linked discussions, and 4 reports in the August to October 2026 trend period (23 in the period before)

**Source:** a reported OpenAI interview (Sep 2026). The listing rates it medium in difficulty and very high in frequency.

## Problem

Users ask your service to generate short videos from text. One video keeps one GPU busy for minutes. You do not have as many GPUs as you want, and the number you have changes because machines are taken away or fail. Design everything between the user's request and the finished file. The interviewer cares most about what happens when something breaks.

**What the service must do:**

1. A user submits a prompt with a model version, a video length and output settings.
2. A user checks status and progress without holding a connection open, and later downloads the finished video.
3. A user cancels a job that is waiting or already running.
4. The system matches waiting jobs to free GPU workers. A worker handles no more than one video at a time.
5. A job that the service has accepted is never lost. It survives a killed worker, a failed GPU provider and a short network fault.

**What is out of scope:** Another service handles prompt safety, content moderation and billing.

**API rule:** The submit call returns at once with a durable `job_id`. It must not wait for the video.

**Where to spend the time:** This is a job scheduler problem. Interviewers tell candidates to skip the inside of the video model, and several also wave off questions about user counts.

## Examples

Submit a job:

```
POST /api/video-generations
{"prompt": "drone shot over a snowy mountain at sunrise", "model_version": "sora-v1",
 "duration_sec": 10, "resolution": "720p", "callback_url": "<callback address>",
 "idempotency_key": "req_7cfa9c1a"}

202 {"job_id": "job_123", "status": "queued", "estimated_wait_seconds": 45}
```

Read its status later:

```
GET /api/video-generations/job_123

200 {"job_id": "job_123", "status": "running", "progress_pct": 62, "attempt_no": 2,
     "result_url": null, "failure_reason": null}
```

The `job_id` has not changed, but `attempt_no` is 2. The first worker was lost, and a second worker resumed the job.

## Constraints

| Item | Reported value |
|---|---|
| Submit acknowledgement, P95 | under 500 ms |
| Scheduling delay when a GPU is free, P95 | under 30 s |
| Age of the progress a user sees | under 5 s |
| Accepted jobs lost | none |
| Availability | 99.9% |
| Work lost when a worker is preempted | under 30 s |
| Load | 100,000 videos per day, with a peak of 20 submits per second |
| Mean generation time | 3 minutes on one GPU |
| Mean output size | 25 MB |
| Worker messages | progress every 5 s and a heartbeat every 10 s |

When GPUs run short, the wait can exceed 30 s. The service must then show an estimated wait and limit what it accepts.

## Variants

1. **Single-GPU onsite variant:** Each task needs at most one GPU. Compare several ways to queue fairly across tenants, with their trade-offs. Then compare ways to cancel a task when cancellations are rare.
2. **Direct cancellation (onsite, Sep 2026):** The interviewer preferred that the service call the GPU worker directly, over RPC or HTTP, to stop a task. The reasons were one GPU per task and few cancellations. State those assumptions, and discuss how the choice extends, before you commit.

## Follow-ups

1. Every GPU is busy. How do queued jobs wait, and what does the user see?
2. A worker is preempted or killed halfway through. Does the job restart or resume, and how do you avoid wasting the GPU time already spent?
3. Why would you choose AWS SQS as the queue? Defend it against the delivery behavior that the rest of your design assumes, then trace several failures from end to end.
4. The pool is fixed at N GPUs and the request rate rises 10 times. What gives?
5. How would you raise GPU utilization? When are batching or sharing a GPU acceptable?
6. Two tenants always have queued work, but their jobs differ in length. How much GPU time does each one get under each fairness policy? What does one long job that cannot be preempted do?
7. Walk through a cancel that arrives before completion, after completion, twice, for an old attempt, with a lost reply, and when the worker is unreachable. When is the GPU safe to reuse in each case?

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Meaning of fairness | Weighted GPU time, first between tiers and then between tenants in a tier |
| Cancel delivery | Durable intent first, then a direct call to the worker, with the heartbeat as the backup path |
| Queue | PostgreSQL holds the queue. SQS carries webhook deliveries. The answer also shows how to defend SQS for jobs. |
| Checkpoint interval | 20 s, because a 30 s interval plus upload time would break the 30 s target |
| Checkpoint size | 200 MB. The report gives no size. |
| Progress interval | 3 s, because a 5 s interval plus delivery time cannot keep progress under 5 s old |
| Mean time between losses of one worker | 4 hours |
| Cold start of a GPU worker | 5 minutes, including loading the model weights |
| Meaning of "work lost" | GPU work that must be repeated after one worker is lost. The time to notice the loss is measured separately. |
| Loss of a whole region | Jobs survive, but they may restart from zero |
| Tiers | Free, pro and enterprise |
| Video retention | 30 days |
| Regions | One control-plane region across three zones, with GPU pools in several regions and providers |
