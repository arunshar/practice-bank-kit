# q045: Loader that schedules work over several limited resources

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** system design, stage untagged | **Reported month:** untagged | **Mentions:** 1 (a single report) | **Difficulty:** untagged, judged hard

**Source:** a reported Roblox interview (month not shown). Only a one-line summary was visible. Its tags are scheduling, concurrency, backend and scaling.

## Problem

**Confirmed prompt:** Design a loader. It has many pieces of work to run, and each piece competes for more than one resource that is in short supply. The loader decides what runs and when. It must meet three demands:

1. **Dependencies:** A piece of work waits for the pieces that it depends on.
2. **Fairness:** No user of the loader may crowd out the others.
3. **Failure handling:** The loader copes when a piece of work fails.

**Working version for practice:** The report does not say what is loaded, so this version picks a setting that fits Roblox. Many game experiences run on one server host. Each one needs a set of assets, such as meshes, textures, sounds and scripts. Design the loader that brings those assets onto the host.

- One request names many assets, and assets can depend on each other.
- To load one asset, the loader downloads it, checks and decodes it, and writes the result to local disk. These steps use network, CPU, memory and disk in different amounts.
- Several experiences ask at the same time, and they may ask for the same asset.
- Many hosts read from the same origin storage, which has its own limit.

Your answer should cover these areas:

- State what the work is, which resources are limited, and what "fair" means.
- Define the API and the states of a request and of a task.
- Explain how the scheduler picks the next task when each task needs several resources.
- Show why the loader cannot deadlock and why a large task cannot starve.
- Explain retries, failed dependencies, cancellation and a crash of the loader.
- Describe what changes when the limit is shared by thousands of hosts.

## Examples

The report shows no examples. The four cases below were made up for practice.

**Example 1 (fairness with two resources):**

```text
capacity:      12 CPU, 24 GB memory
experience A:  each task needs 1 CPU and 4 GB
experience B:  each task needs 2 CPU and 1 GB

split every resource in half:  A runs 3 tasks, B runs 3 tasks
a better split exists:         A runs 4 tasks, B runs 4 tasks
used in the second case:       12 of 12 CPU, 20 of 24 GB
to explain:                    which rule finds this split, and why is it fair?
```

**Example 2 (dependencies):**

```text
material M needs texture T1 and texture T2
T1, T2 and M may download at the same time
M becomes READY only after T1 and T2 are READY
```

**Example 3 (a deadlock to avoid):**

```text
memory budget: 10 MB
each asset:    2 MB packed + 6 MB decoded = 8 MB

bad plan:   five downloads hold 2 MB each, so all 10 MB are taken
            every decode waits for 6 MB, and nothing can move
required:   the loader can never reach this state
```

**Example 4 (failure):**

```text
T1 times out twice and then succeeds     -> M is READY
T2 does not exist in origin storage      -> M is FAILED, and the reason names T2
sound S does not depend on T2            -> S is still READY
result of the request                    -> PARTIAL
```

## Constraints

- The report gives no numbers. Ask for the number of tasks, their sizes, the resource limits and the load time that users accept.
- System design rounds in these reports last about 60 minutes.
- One task can need several resources at once, and different tasks have different bottlenecks.
- Size and duration estimates can be wrong.
- Any download, any worker and the loader itself can fail at any moment.

## Variants

The report lists no variants. The three below were added for practice.

1. **In-process library:** The loader is a class inside one program. The interviewer wants the scheduling loop and its thread safety.
2. **Phone client:** The loader runs in the Roblox app on a phone. Memory is small, the network changes, and the order follows what the player can see.
3. **Central batch loader:** Work can run on any machine in a cluster, so the system must also decide where each task goes.

## Follow-ups

The report lists no follow-ups. The probes below were added for practice.

1. One experience submits 100,000 assets. What happens to the others?
2. One asset needs most of the memory budget. How does it ever get to run?
3. Two experiences want the same asset, and the first one cancels. What happens?
4. Every team marks its work as urgent. What do you do?
5. Origin storage slows down for all hosts. How do you avoid a retry storm?
6. A dependency is found only after a file has been decoded. How do you handle it, and how do you catch a cycle?
7. The loader crashes halfway through a request. What is lost?
8. A decoded file is far larger than its declared size. What does the loader do?
9. Would you preempt running work for an urgent request?
10. How do you prove that the scheduler is fair and never exceeds a limit?
11. How does the design change when tasks can run on any machine?

## Assumptions

The answer resolves each open point with the choices below.

- **What is loaded:** The work is game assets that move from origin storage to a local disk cache.
- **Where it runs:** One loader agent runs on each server host. A small quota service shares the origin limit between hosts.
- **Unit of work:** The loader admits one asset at a time. Each asset has four steps: fetch, decode, write and publish.
- **Resources on a host:** The loader may use 8 CPU cores, 1 GB of memory, 500 MB/s of network, 600 MB/s of disk writes and 64 connections.
- **Shared resource:** Origin storage accepts 30,000 requests per second from the whole fleet.
- **Tenant:** The unit of fairness is one running experience on the host. Weights are equal by default.
- **Meaning of fair:** Busy tenants in one priority class receive equal dominant shares over time. Idle capacity goes to whoever can use it.
- **Priority classes:** REQUIRED assets are needed before play can start. STREAMING assets are needed soon. PREFETCH assets are guesses.
- **Dependencies:** An asset may download early, but it becomes READY only after its required dependencies are READY. An optional dependency may fail.
- **Identity:** An asset version is named by the hash of its content, so equal hashes mean equal bytes.
- **Sizes:** An average asset is 1 MB packed and 3 MB decoded. The largest allowed asset is 200 MB packed and 600 MB decoded.
- **Failure of one asset:** It fails its required dependents only. The rest of the request goes on, and the request can end as PARTIAL.
- **Delivery promise:** A step may run more than once. The visible result appears once, because publishing is atomic and named by content.
- **Preemption:** Running CPU and disk steps finish. Only PREFETCH downloads may be stopped early.
- **Durability:** The loader keeps no durable queue. Callers send the request again after a crash, and finished assets stay on disk.
- **Out of scope:** Choosing which host runs an experience, building assets and uploading them belong to other systems.
