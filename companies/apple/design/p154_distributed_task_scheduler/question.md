# p154: Distributed task scheduler with priorities, dependencies and retries

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng (the related report is for a storage infrastructure team) | **Level:** not stated | **Round:** onsite system design, 45 minutes | **Difficulty:** medium | **Frequency:** single report | **Reported month:** Nov 2025 (last asked 21 Nov 2025) | **Mentions:** 1

**Source:** a reported Apple interview (Nov 2025). Parts of the answer are reused from the Rippling bank (r025). That entry centers on running work at a given time. This one centers on the queue, the task record, dependencies and priorities.

## Problem

Design a service that runs tasks for other systems on a large group of worker machines.

The service must do five things:

1. **Submit:** A caller sends a task with descriptive data, a priority, the tasks it depends on, and rules about where or how it may run.
2. **Store:** Tasks that can run now and tasks that must wait are both kept durably.
3. **Assign:** Each task goes to a worker, and two workers should not run the same task.
4. **Retry and report:** A failed task is tried again after a growing wait. Callers can see the status of a task at any time.
5. **Scale:** The queue and the group of workers grow separately.

**Where the round went:** The interviewer cared about implementation detail. The follow-ups covered the structure of the queue, the exact record of a task, and how the system scales.

## Examples

The source shows no example. These cases were written for this bank to fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| Dependency | Task C depends on A and B. A finishes first. | C waits until B has finished as well. |
| Delayed task | A task is submitted at 12:00 with a start time of 12:30. | No worker gets it before 12:30. |
| Worker dies | A worker takes a task and then loses power. | Another worker runs the task later, without help from a person. |
| Late answer | The first worker was only slow, and it reports success after the task was given to another worker. | The report is refused. |
| Poison task | A task crashes every worker that runs it. | It stops after a set number of attempts, and other tasks are not held up. |
| Repeated submit | The caller sends the same task twice after a timeout. | One task exists. |

## Constraints

- The system has many tasks and many workers, and no single queue may become the bottleneck.
- A task can fail or run too long, and the worker that holds it can die.
- The source gives no numbers. Ask for the task rate, the run time, the delay that is acceptable and the size of a typical dependency graph.

## Variants

The source describes no variant. In a shorter slot, expect one of its parts alone, such as the worker queue without dependencies.

## Follow-ups

The source says to prepare for questions 1 to 7. Questions 8 to 12 were written for this bank.

1. Which fields does a task record hold, and why does each one exist?
2. Would you use one central queue or many smaller ones?
3. How do you know that a worker that holds a task is still alive?
4. How do you respect priority and stay fair to everyone?
5. How are dependencies stored and resolved?
6. What happens to delayed tasks, crashed workers and tasks that always crash?
7. Which metrics do you watch?
8. Can you promise that each task runs exactly once?
9. Two parents of a task finish at the same moment. What can go wrong?
10. One dependency graph holds a million tasks. What breaks?
11. A caller cancels a task that is running. What happens?
12. Would you build this or use an existing product?

## Assumptions

The source leaves these points open. Each choice was made for this bank.

1. **Load:** Callers submit 100 million tasks per day. The peak is 5 times the average.
2. **Run time:** A task runs for 4 seconds on average. Long tasks go to their own queue.
3. **Delay:** 99% of tasks with free workers start within 2 seconds of becoming ready.
4. **Size:** A task record takes 1 KB. Larger input is stored elsewhere, and the record holds a pointer.
5. **Dependencies:** A task depends on at most 100 others. They must already exist, or they arrive in the same request. An average task has 0.5 parents.
6. **Failed parent:** If a parent fails for good, the tasks that depend on it fail as well.
7. **Priority:** Priorities run from 0 (most urgent) to 9.
8. **Guarantee:** An accepted task is never lost when one zone fails. It may run more than once.
9. **History:** Finished tasks stay visible for 7 days.
10. **Region:** One region with three zones.
11. **Example callers:** The answer uses storage chores, such as repairing lost copies and merging small files, because the report came from a storage team.
