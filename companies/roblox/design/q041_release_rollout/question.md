# q041: Release rollout workflow

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, Infrastructure Engineer | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Mentions:** 1 | **Difficulty:** untagged, treated as hard in this bank

**Source:** a reported Roblox interview (month untagged). The source gives only a one-sentence summary and four topic tags. The tags are CI/CD, versioning, scaling and distributed systems. The control loop inside one region is adapted from the amazon bank (a146).

## Problem

**Reported prompt:** Design the process that takes a new Roblox release from a finished build to every region where it runs. The process must release in stages, check health along the way, undo a bad release and coordinate the work across regions.

**Working version for practice:** The list below expands the prompt into a full exercise. It was written for this bank and was not reported.

1. An engineer picks a tested build and a rollout policy, and then starts a rollout.
2. The rollout reaches a small group first. It then grows inside one region, and later it moves to other regions.
3. Health checks decide whether each step may begin.
4. A bad release is undone automatically or by one command, in one region or in all of them.
5. Regions can fail or lose contact with each other in the middle of a rollout. The process must stay safe when that happens.
6. Everyone can see which version runs in each region, who started the change and why it stopped.

Your answer should cover these areas:

- the requirements and the scale that you assume
- the API, the data model and the rollout states
- the split between global decisions and regional decisions
- the health gate, including what happens when data is missing
- rollback, including data changes that cannot be undone
- mixed versions, because old and new code run side by side during every rollout

## Examples

The source shows no examples. The three cases below were made up for practice.

**Example 1 (healthy release):**

```text
release:  chat-service 5.2, now running 5.1 in 8 regions
wave 1:   region A, first 1% of instances, then 25%, then 100%
wave 2:   regions C, E and G
wave 3:   regions B, D, F and H
result:   SUCCEEDED, all 8 regions on 5.2
```

**Example 2 (failure in one region):**

```text
state:    A is done. C, E and G are in progress on 5.3.
event:    the error rate of 5.3 in region E rises from 0.1% to 2%
result:   wave 3 never starts, and A, C, E and G all return to 5.2
```

**Example 3 (late order across regions):**

```text
10:00  the global controller sends "open the 100% stage" to region C
10:01  region C sees bad health and returns to 5.2 on its own
10:03  the delayed 10:00 order arrives
result: region C refuses the order and stays on 5.2
```

## Constraints

- The source gives no traffic, region count, instance count, release rate or recovery target. Ask for them, or state your own.
- The source does not say what is being released. It could be a backend service, a game server build or the player's app.
- The four named parts are staged rollout, rollback, health checks and coordination across regions. An answer that skips one of them is incomplete.
- System design rounds at Roblox last about 60 minutes, according to reports about the process.
- No running code is expected.

## Variants

The source reports no variants. These three practice variants follow from the open question about the artifact.

1. **Backend service:** The instances are stateless and sit behind a load balancer. This is the default.
2. **Game server build:** Each server process holds a live session with players in it, so a restart interrupts play.
3. **Player app:** The app runs on phones, computers and consoles. You cannot force every device to update or go back.

## Follow-ups

The source lists no follow-ups. The questions below are likely ones, written for practice, and `answer.md` answers each of them.

1. One region fails its health check after three others have passed. Do the healthy regions go back too?
2. A region loses contact with the global controller in the middle of a stage. What may it do alone?
3. The metrics system goes down during a rollout. What happens?
4. The new version changed a database schema. Is rollback still safe?
5. How do you release a game server build without ending live sessions?
6. How do you release the player app, and how do you undo it?
7. Two services must change together. How do you order them?
8. How do you ship an urgent security fix?
9. A whole region goes down while another region is being updated. What do you do?
10. How do you release the rollout system itself?

## Assumptions

These choices resolve the points that the source leaves open. None of them came from an interviewer, and none is a real Roblox figure.

1. **Artifact:** The main design covers stateless backend services. Game server builds use the same control plane with a different executor. The player app is a follow-up.
2. **Regions:** There are 8 regions, named A to H. They form four failover pairs: A and B, C and D, E and F, G and H.
3. **Traffic:** Each region carries an equal share. Region A is the pilot region.
4. **Services:** There are 300 services with 10 instances per region on average. The largest has 200 instances per region.
5. **Game servers:** There are 1,000 game hosts per region, and each host runs 50 session processes. The average lifetime of a process is 60 minutes.
6. **Release rate:** Teams start 100 service releases per weekday, spread over 8 hours.
7. **Build step:** The CI system builds, tests and signs the artifact before this process begins.
8. **Release unit:** One release binds one artifact digest to one configuration version. They always move together.
9. **Concurrency:** Each service has at most one active rollout. Different services may roll out at the same time.
10. **Spare capacity:** A service uses at most 40% of its capacity at peak, so one region can carry its own traffic and its partner's.
11. **Recovery target:** After a rollback order, every reachable region is back on the old version within 10 minutes.
12. **Missing health data:** It holds the rollout. It never counts as a pass.
13. **Failure in one region:** Every region that received the release goes back by default. An owner can hold the healthy regions with a recorded reason.
14. **Lost contact:** A region may stop or roll back alone. It may not open a new stage alone.
15. **Outage of the control plane:** Running services continue. New rollouts wait.
