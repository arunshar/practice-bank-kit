# p079: OS fundamentals and concurrency drill

**Kind:** ml-fundamentals (this is computer science fundamentals, not machine learning) | **Topic:** ML system design | **Roles:** SWE, Infra Eng (Core OS, low-level and infrastructure teams) | **Level:** untagged | **Round:** hiring manager round, seen at the phone screen and onsite deep dive stages | **Reported month:** Oct 2026 (also Jun 2026) | **Mentions:** 2 | **Difficulty:** medium | **Reported frequency:** low

**Source:** a reported Apple interview (Oct 2026).

## Problem

You are in a hiring manager round for a team that works close to the operating system. The round is a spoken conversation, and you will not solve a LeetCode-style problem. The interviewer picks a basic operating-system idea, asks you to explain it, and then questions your answer.

Prepare to explain and reason about these six topics.

1. **Processes and threads:** Compare how each one uses memory and what the system saves when it switches between them. Say which one you would choose for a given job.
2. **CPU scheduling:** Describe the usual scheduling policies and what each one gives up.
3. **Synchronization primitives:** Explain the mutex, the semaphore and the condition variable. Say which situation calls for each.
4. **Race conditions:** Explain where they come from and how you stop them.
5. **Deadlock:** Name the four conditions that must all hold. Then explain how a system can detect, prevent or avoid deadlock.
6. **Synchronization on many cores:** This is the hardest part. Cover when one core sees another core's writes, atomic operations, memory barriers, cache coherence, and how to design a lock when threads truly run at the same time.

## Examples

The report gives no sample questions and no sample answers.

## Constraints

- The hiring manager version is spoken and has no algorithm coding.
- The reported difficulty is medium.
- The report gives no length for the hiring manager round. The phone round in the infrastructure variant lasts 60 minutes.
- Challenges come quickly one after another, so each answer must be short and exact.

## Variants

1. **Infrastructure phone round (60 minutes):** This round for a compute infrastructure SDE role covers operating-system and networking basics. The candidate also builds a producer-consumer queue with threads. The round ends with about ten quick fundamentals questions. The queue has its own entry in p017.
2. **Virtual onsite round with a lock:** The candidate implements a lock and then answers questions about TLS details. See p019 for the lock and p081 for TLS.
3. **Virtual onsite round with events:** The candidate solves an event-system question that uses a time window. The interviewer then asks about distributed-systems basics.

## Follow-ups

1. Your explanation works on one core. What changes when the threads run on several cores at once?
2. What does a mutex promise, and how does that differ from what a condition variable gives you?
3. A semaphore holds a number. What does it provide beyond a plain counter?
4. Describe the TLS handshake from the first message to the first application data.
5. Build producer-consumer and readers-writers by hand with only a mutex and condition variables.
6. Give one concrete way to break each of the four deadlock conditions.
7. Explain atomicity, ordering and barriers. Then explain why cache coherence matters when you reason about lock-free code.

The report raises items 1 to 3 as weak spots that interviewers probe. It lists items 4 to 7 as preparation tasks, so they are likely questions and not confirmed ones.

## Assumptions

1. **The exact questions are unknown:** The report lists topics only. The answer bank covers every listed topic, and its rapid-fire questions are practice questions written for this bank.
2. **The ten quick questions are unknown:** The report does not list them. The answer bank supplies more than ten across operating systems, networking and distributed systems.
3. **Operating system:** The report names none. Answers use POSIX and Linux terms first, and they add Apple platform details where those help.
4. **Processor:** The report names none. Answers treat ARM64 as the main target because Apple silicon uses it, and they compare it with x86-64.
5. **Memory model:** The report names none. Answers use the C11 and C++11 model, because it gives exact names for ordering.
6. **Code language:** The report names none. The hand-built examples use Python for clarity, and the lock sketches use C.
7. **TLS version:** The report names none. Answers use TLS 1.3 with a server certificate and no client certificate.
8. **Scope of the infrastructure loop:** The report describes three rounds of it and does not say whether there were others. This entry does not guess at more.
9. **Networking and distributed-systems depth:** The report gives only the area names. The answer bank gives a short core for each.
