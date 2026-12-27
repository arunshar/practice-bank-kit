# x033: Schedule ML jobs on CPU and GPU clusters

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, ML Infra | **Level:** not stated | **Round:** onsite round 3, system design, 60 minutes | **Reported:** Mar 2026 | **Mentions:** 1

**Source:** a reported Netflix interview (Mar 2026). The candidate passed this part of the loop.

## Problem

Many users submit ML jobs to one shared service. The company owns several compute clusters, and each one has a different amount of CPU and GPU capacity. Design the service that decides where and when each job runs, and then runs it. The service must keep the hardware busy and finish as much work as possible.

The candidate remembered only that short prompt. The write-up beside the report adds a longer list of areas, given below. Treat the list as a guide to what an interviewer may probe, because the report does not say that the interviewer asked for each item.

**Requirements to settle:**

- A job may state its CPU, GPU and memory needs, its expected run time, its priority, its queue, its deadline, and whether it may be interrupted.
- Decide whether a distributed training job must get all of its machines at the same moment. This is called gang scheduling.
- Decide how tenants are kept apart, how much each one may use, what counts as fair, and what service level you promise.

**Parts to design:**

- The design needs a way to submit jobs, a queue, a scheduler, a record of resource state, agents that run the work, and monitoring.
- Compare one central scheduler for all clusters with a federated or layered design.

**Scheduling rules to explain:**

- Explain how you pack CPU and GPU work onto machines, and how you deal with fragmented free capacity.
- Explain how priority and fairness work together.
- Explain how small jobs can use gaps while a large job waits. This is called backfilling.
- Explain how you interrupt a job and how checkpoints limit the lost work.

**Correct state:**

- Explain how machines report their health and free resources.
- Explain what happens when the scheduler decides on old information and the real allocation differs.

**Reliability and monitoring:**

- Give the states of a job, the retry rules, the protection against duplicate work, and the recovery steps after a failure.
- Track waiting time in the queue, utilization, throughput, failure rate and the service level.

**Growth and cost:**

- Keep the scheduler available when one of its machines dies, and grow or shrink the clusters with demand.
- Show the main APIs and data models, and explain how the design changes as usage rises.

## Examples

The report gives no example inputs or outputs.

## Constraints

- The resources include both CPUs and GPUs.
- There are several clusters, and their capacities differ.
- Users submit the jobs, and the system must execute them as well as place them.
- Efficient use of the hardware is an explicit goal.
- The report gives no numbers for jobs, machines, latency or budget. You must propose them.
- The round lasts 60 minutes.

## Variants

The report describes no variants.

## Follow-ups

The report records no follow-up questions. The practice questions below were written for this bank, and they were not reported.

1. How do you stop a 64-GPU job from waiting forever behind a stream of small jobs?
2. The placement layer sends a job to a cluster and the call times out. What do you do next?
3. Dashboards show that 90% of GPUs are allocated, but users say the platform is slow. How do you investigate?
4. A team marks every job as urgent. How does the system respond?
5. One whole cluster becomes unreachable for an hour. What happens to its jobs?
6. How would you add interactive notebooks to the same GPU pool?
7. Would you build this on Kubernetes or Slurm, or write a new scheduler?
8. What changes when usage grows by a factor of ten?

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Kind of work | Batch jobs only: data preparation, training, tuning sweeps and offline inference. Online serving has its own capacity. |
| Volume | 49,550 jobs per day, with a burst of 10,000 submissions in one minute from a tuning sweep |
| Hardware | 641 GPU nodes with 8 GPUs each and 298 CPU nodes with 64 cores each, spread over 6 clusters |
| Largest job | 64 GPUs on 8 nodes. One job never spans two clusters. |
| Gang scheduling | Required for every job that uses more than one node |
| Tenants | Internal teams that are trusted but still need separate permissions, quotas and network rules |
| Quota | Each team has a guaranteed amount of each GPU type and of CPU cores, and it may borrow idle capacity that others can take back |
| Priority tiers | Production, standard and best effort |
| Run time | The user gives a hard limit. The system also predicts the likely run time. |
| Deadline | A soft target that raises a job inside its own team. It never takes the guaranteed share of another team. |
| Interruption | Best-effort jobs and borrowed capacity can be interrupted. Users write checkpoints through a platform library. |
| Execution promise | A job may run more than once after a failure, but only one attempt can publish the final result |
| Service level | Submission answers within 300 ms at p99. Within a team's guarantee, 90% of jobs on one node or less start in 5 minutes, and 90% of 64-GPU jobs start in 2 hours. |
| Implementation in the round | Commenters asked whether the round needed code, and no clear answer is shown. Prepare for a design discussion without code. |
