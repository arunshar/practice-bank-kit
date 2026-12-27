# f078: Service that sends Jira bug tickets to an AI fixer

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Reported:** Jun 2026 (last asked 22 Jun 2026) | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Snowflake interview (Jun 2026). The full question page was available. The November 2026 trend guide also counts this question once.

## Problem

Your company tracks its bugs in Jira, and new bug tickets arrive all day. Every one of these tickets stands for a test that failed.

Another team already runs an AI service. You give it a Jira ticket, and it produces a pull request (PR) that tries to fix the bug. One fix takes about 30 minutes, and some take longer.

Design the internal service that connects the two systems. It has four jobs:

- It pulls new bug tickets out of Jira.
- It holds waiting work in a message queue.
- It hands each ticket to the AI service.
- It records in a database where every ticket currently stands.

**What to present:** Draw the pipeline and explain the database schema. Then discuss how you would shard the data and how the service scales.

## Examples

The source gives no worked example. This small example was written for the bank, and it only shows the expected behavior.

| Time | Event | Expected result |
|---|---|---|
| 09:00 | Jira creates ticket `ENG-101` for a failure of `test_join_spill` | The service records the ticket, and work on it is waiting. |
| 09:01 | Jira sends the same event for `ENG-101` again | Nothing new starts. |
| 09:02 | The AI service begins on `ENG-101` | A user who looks up the ticket sees that a fix is being generated. |
| 09:34 | The AI service finishes | `ENG-101` has exactly one PR, and the lookup shows its link. |

## Constraints

- AI generation takes roughly 30 minutes or more for each fix.
- Any step may be retried, and the workflow must survive that.
- One ticket must never end up with duplicate PRs.
- Ticket state must live in a database, and a message queue must buffer the work.
- The source gives no ticket volume, no limit on parallel AI runs and no latency target. Ask about all three.

## Variants

The source reports no variant of this question.

## Follow-ups

1. Does a person review every generated PR before it merges? Explain how each answer changes the notifications and the approval flow.
2. Jira replays a webhook that you have already handled. What happens?
3. The AI service times out. What do you do with the ticket, and what if the old run finishes later?
4. A worker crashes just after the PR was created and before it saved that fact. How do you avoid a second PR?
5. The same ticket is updated several times, and the updates arrive twice or out of order. What happens?
6. What would you use as the idempotency key, and what does it protect?
7. Which shard key would you choose if the service covers many repositories? When would you shard by Jira project or team?
8. Which metrics tell you that the service is healthy and that its PRs are useful?

## Assumptions

The source leaves these points open. The model answer uses the choice stated here.

1. **Volume:** Jira produces 2,000 test-failure tickets per day. About 40 percent of them arrive in the two hours after the nightly test run.
2. **AI capacity:** The AI service allows 60 runs at the same time. A run takes 30 minutes on average, and the hard deadline is 2 hours.
3. **AI interface:** The AI service is asynchronous. A submit call accepts an idempotency key and returns a run ID, and a status call returns the result. The answer also covers a service without the key.
4. **Who opens the PR:** The AI service returns a patch, and our own PR service opens the PR. If the AI service insists on opening it, we require a fixed branch name for each job.
5. **Human review:** A code owner reviews every PR before merge. Automatic merge is a later option for narrow cases.
6. **Meaning of "no duplicates":** A ticket has at most one open PR at any time. A second generation attempt updates that PR. If a merged fix fails and the ticket reopens, a new PR is allowed.
7. **Shared failures:** Several tickets can describe the same failing test. They share one fix job, so they also share one PR.
8. **Ingestion:** Webhooks give speed, and a periodic poll finds events that the webhooks missed.
9. **Latency:** A new ticket is visible in our service within 1 minute. The time to a PR depends on AI capacity, so we measure it and make no hard promise.
10. **Jira remains the master copy of the ticket:** Our database is the master copy only of the fix workflow.
