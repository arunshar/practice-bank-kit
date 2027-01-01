# m087: Online code judge with a contest leaderboard

**Metadata:** kind system-design | topic ML system design | difficulty medium | roles SWE and Infra Eng | level E4 in one report and E5 in another | round onsite system design, 45 minutes | reported Feb 2026, Mar 2026 and May 2026 | mentions 3 | frequency low

**Source:** a reported Meta interview (Feb 2026, Mar 2026 and May 2026). The full question page was available. It names the system, three areas for deeper questions, one follow-up and one variant. It gives no scale, no language list and no scoring rule.

## Problem

Design a service where people submit code to programming problems and learn whether it is correct. The service also runs timed contests, and each contest has a leaderboard that changes while people compete.

Your design should support this flow:

1. A user opens a problem and submits source code in a supported language.
2. The service runs the code against tests in an isolated environment, because the code may be hostile.
3. The user receives a verdict, such as accepted, wrong answer or time limit exceeded.
4. During a contest, an accepted solution changes the user's score, and the leaderboard shows the new order soon after.

The source expects depth in three areas:

- The first area is how you execute untrusted code safely.
- The second area is the pipeline that takes a submission from intake to verdict.
- The third area is how the leaderboard stays current during a contest.

**How the round goes wrong:** The source reports one common failure. Candidates use too many minutes on non-functional requirements and the data schema, and the leaderboard half then gets too little time. Give each half a fixed amount of time, and watch the clock.

## Examples

The source gives no examples. The example below is ours, and it follows the scoring rule in the Assumptions section. The contest has three problems worth 3, 4 and 5 points.

| User | Solved problems | Wrong attempts before a solve | Last solve | Points | Penalty in seconds |
|---|---|---|---|---|---|
| A | 1 and 2 | 1 | 25:00 | 7 | 1,500 + 300 = 1,800 |
| B | 1 and 2 | 0 | 28:00 | 7 | 1,680 |
| C | 1 | 0 | 5:00 | 3 | 300 |
| D | 1 and 3 | 0 | 40:00 | 8 | 2,400 |

The leaderboard order is D, B, A, C. D has the most points. B and A tie on points, and B is ahead because its penalty is smaller.

## Constraints

The source states only that the round lasts 45 minutes. Ask the interviewer for these numbers, or propose your own:

- The number of daily users and daily submissions.
- The size of the largest contest and the shape of its traffic.
- The supported languages, and the time and memory limits for a run.
- The acceptable delay for a verdict and for a leaderboard change.

## Variants

**Friends leaderboard (from the source):** The leaderboard shows the top ten among the user's friends, and not the global top. Everything else stays the same. How does the design change?

## Follow-ups

The first two come from the source. The others are ours, for practice:

1. How does Docker actually run the submitted code? Explain how the container starts, how its file system is isolated, and how its system calls and resources are limited.
2. Compare the ways to build the sandbox: gVisor, Firecracker and nsjail. Does the best choice depend on the language?
3. How do you stop a submission from reading the hidden tests or attacking the host?
4. A worker dies in the middle of a run. What does the user see, and can the verdict be counted twice?
5. Everyone submits in the last minute of a contest. What happens to the queue and to the final ranking?
6. Two verdicts for one user finish in the wrong order. How do you keep the score correct?
7. A test was wrong, and you must judge every submission to that problem again. How do you do it during a live contest?
8. How do you keep time limits fair when hosts differ in speed or are busy?
9. How would the leaderboard change for ten million participants in one global contest?

## Assumptions

The source leaves these points open. We choose the following answers:

- **Traffic:** The service has 500,000 daily users who make 4 submissions each on average.
- **Contest size:** The largest contest has 100,000 active participants, 4 problems and a length of 90 minutes. Each participant submits 6 times on average.
- **Burst:** The design must accept 1,000 submissions per second for 60 seconds.
- **Run cost:** One submission uses about 3 seconds of one core, including setup, compile and tests.
- **Languages:** We support C++, Java and Python first. A new language is a new image plus a set of limits.
- **Verdict delay:** The 95th percentile is under 10 seconds in normal traffic. A wait of up to 30 seconds is acceptable during the burst.
- **Leaderboard delay:** A score change appears within about 5 seconds of the verdict.
- **Friends:** A user has up to 500 friends, and about 20 of them take part in the same contest.
- **Scoring:** More points rank first, and a smaller penalty breaks ties. The penalty is the time of the last scoring solve plus 300 seconds for each wrong attempt on a problem that was later solved.
- **Attempts without a penalty:** Compile errors and internal errors do not count as wrong attempts. Submissions after the first accepted one do not change the score.
- **Official time:** The time when the server receives the submission counts. Queue delay never changes a score.
- **Equal results:** Users with equal points and equal penalty share a rank.
- **Result display:** Users see full output for the sample tests only. For a hidden test they see the verdict and the test number.
- **Out of scope:** We leave out the problem editor, discussion pages, payments and the details of plagiarism detection.
