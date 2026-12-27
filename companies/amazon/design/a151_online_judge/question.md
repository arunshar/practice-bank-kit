# a151: Online judge like LeetCode

**Metadata:** kind: system-design | topic: ML system design | roles: not stated | level: not stated | round: not stated | reported month: Aug 2026 | mentions: 1

**Source:** a reported Amazon interview (Aug 2026). The trend guide gives only a title and three keywords: online judge, code execution and queueing. Everything beyond those keywords is the standard form of this problem, written for practice.

## Problem

Design a website where people solve programming problems and get their code judged automatically. A user picks a problem, writes a solution in the browser and submits it. The system runs that code against hidden test cases and reports a verdict.

The source confirms only that the design centers on running submitted code and on queueing. The requirements below are the usual ones.

**What the service must do:**

1. A user can browse problems and read a statement with sample cases.
2. A user can run code on sample cases or on custom input. This run does not count as a submission.
3. A user can submit code in one of several languages. The system judges it against the hidden tests.
4. The user sees a status while the code waits and runs, and then sees a final verdict.
5. The user can see past submissions for a problem.

**Verdicts:** Accepted, Wrong Answer, Time Limit Exceeded, Memory Limit Exceeded, Output Limit Exceeded, Runtime Error, Compile Error and Internal Error.

**What to present:** Cover the interface, the data model, the queue, the execution workers, the isolation of untrusted code, scaling and behavior under failure.

## Examples

The source shows no examples. This made-up case shows the expected flow.

| Step | Data |
|---|---|
| Problem | Add two integers, time limit 1 second, memory limit 256 MB |
| Hidden cases | `(1, 2) -> 3`, `(-5, 5) -> 0`, `(2000000000, 2000000000) -> 4000000000` |
| Submission | A C++ solution that stores the sum in a 32-bit integer |
| Status sequence | QUEUED, RUNNING, DONE |
| Result | Wrong Answer, 2 of 3 cases passed |

## Constraints

- Submitted code is untrusted and may be hostile.
- One user's code must not affect another user's result or read another user's code.
- Hidden expected outputs must not leak.
- An accepted submission must not be lost when a worker fails.
- The source gives no numbers for traffic, languages, limits or latency.

## Variants

The source shows no variants. These are common practice versions:

- **Contest version:** Many users submit in the same 90 minutes, and a live leaderboard ranks them.
- **Execution service only:** The interviewer asks only for a service that runs untrusted code safely.

## Follow-ups

The source lists none. These are likely practice follow-ups, and answer.md answers each one:

1. How do you handle a contest with 50,000 participants?
2. How do you build the live leaderboard?
3. What happens when a worker dies in the middle of a run?
4. How do you keep time limits fair across machines and languages?
5. A hidden test turns out to be wrong. How do you judge the old submissions again?
6. How do you support problems with several correct outputs, or interactive problems?
7. How do you detect copied solutions?
8. How do you add a new language?

## Assumptions

1. **Scope:** The core is browse, run, submit, verdict and history. Contests are designed as an extension. Discussion forums, payments and the code editor are out of scope.
2. **Everyday load:** There are 10 million executions per day, made of 3 million submissions and 7 million sample runs. The peak is five times the average.
3. **Contest load:** A contest has 50,000 entrants, 4 problems and 90 minutes. Each entrant makes 3 submissions per problem and 2 sample runs per submission. The peak is three times the contest average.
4. **Work per execution:** An execution occupies one core for 2 seconds on average, including start, compile and tests.
5. **Limits:** Code is at most 64 KB and about 2 KB on average. Compile time is capped at 10 seconds, and all tests together at 20 seconds of wall time.
6. **Catalog:** There are 4,000 problems with about 5 MB of tests each.
7. **Latency:** The 95th percentile verdict time is under 5 seconds on a normal day and under 15 seconds in a contest.
8. **Guarantee:** Delivery to workers is at least once, and each judging request records one verdict.
9. **Stopping rule:** Judging stops at the first failing case. The user sees the number of passed cases.
10. **Contest ranking:** More solved problems rank first. Ties go to the lower penalty, which is the time of the last accepted problem plus 5 minutes for each earlier wrong attempt on a solved problem.
11. **Region:** The service runs in one region across three availability zones.
