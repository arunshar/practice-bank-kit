# s110: Todo list full-stack service

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, length untagged | **Difficulty:** medium | **Reported frequency:** single report | **Reported month:** Jun 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Jun 2026). The report gives requirements and short notes. Everything that this bank added is marked.

## Problem

Design a todo list application from the client to the database. A user must be able to do five things.

1. The user creates a list.
2. The user adds tasks to a list.
3. The user views the tasks of a list.
4. The user updates a task.
5. The user deletes a task.

The round then raised five constraints, and the design has to answer each one.

1. **Heavy single user:** One user can produce about 500 requests per second. You decide if rate limiting, caching, merging of duplicate requests, or a mix should handle it.
2. **Order:** The tasks in a list have a stable order. The client must show the same order every time, and it must be able to move a task without damaging someone else's simultaneous edit.
3. **API:** The interface is REST, and the path carries a version such as `/v1/`. You explain what the version protects and how older clients keep working.
4. **Identity:** The design treats user authentication and authorization as two separate steps. Internal services must also prove who they are to each other.
5. **Cache:** The cache design says what happens to old data after a task is updated or deleted.

## Examples

The source gives no example. Both traces below were constructed for this bank.

**Two edits at once:** The list holds A, B, C, D in that order, with ranks 1024, 2048, 3072 and 4096. The list is at version 7.

| Step | Request | Result | Order after the step | List version |
|---|---|---|---|---|
| 1 | Client X moves D to sit after A | D gets rank 1536 | A, D, B, C | 8 |
| 2 | Client Y, who still sees version 7, renames C | The rename succeeds, because task C did not change | A, D, B, C | 9 |
| 3 | Client Y, who still sees version 7, moves A to sit after D | A gets rank 1792, between D (1536) and B (2048) | D, A, B, C | 10 |
| 4 | Client X renames C with C's old task version | Status 412, and X reloads C | D, A, B, C | 10 |

**Stale cache:** A reader loads version 7 from the database and pauses. A writer deletes task B and commits version 8. The reader then stores its copy in the cache. A correct design never serves that copy as version 8.

## Constraints

- One user can send about 500 requests per second. This is the only number in the report.
- The API is REST with a version in the path.
- Authentication, authorization and service identity all need an answer.
- The source gives no user count, latency target, list size or availability target. It does not say whether lists are shared. Ask about each one.

## Variants

The source shows none. This bank suggests two for practice.

- **Private lists only:** Each list has one owner, so the ownership check is one column. The same user may still edit from two devices.
- **Shared lists:** A membership table gives each member a role, and concurrent moves become common.

## Follow-ups

**Reported:**

1. How do you handle 500 requests per second from one user? Treat bursts of reads and bursts of writes separately.
2. What does the API version protect, and how do old clients keep working?
3. How do services authenticate to each other?
4. How does the cache avoid stale data after an update or a delete?
5. How do two clients change the order at the same time without corrupting it?

**Likely, added by this bank:**

6. Explain authentication and authorization in one minute, and apply both to a shared list.
7. A request timed out and the client retries it. How do you avoid a duplicate task?
8. What happens when Redis is down?
9. How does the web client show an edit at once and recover when the server rejects it?
10. How would you add offline editing?
11. How do you shard the database, and how does `/v1/tasks/{task_id}` find its shard?
12. What changes if 500 requests per second is the load of the whole service?

## Assumptions

- **Meaning of 500:** The full write-up says that one user can produce this load, and the listing only calls it user load. This entry uses the single-user reading and also answers the whole-service reading.
- **Scale:** The service has 10 million daily users. Each one views lists 30 times and writes 10 times per day. The peak is 4 times the average.
- **List size:** A list has 100 tasks on average and at most 1,000.
- **Sharing:** Lists can be shared, with the roles owner, editor and viewer.
- **Order:** Every list has one order that all members see. Sorting by date or status is a client-side view.
- **Consistency:** A user always sees their own completed write. Another member may see it a few seconds later. If a cache update is lost, the delay is at most 30 seconds.
- **Conflicts:** Two edits of the same task do not merge. The second one gets an error and reloads.
- **Delete:** A deleted task disappears at once and stays recoverable for 30 days.
- **Limits:** One user gets 100 reads per second with a burst of 200, and 10 writes per second with a burst of 50.
- **Latency and availability:** The targets are p99 below 200 ms for reads and 300 ms for writes at the server, with 99.9% availability.
- **Region:** One region with three zones serves all traffic at first.
- **Out of scope:** Reminders, attachments, full-text search and moving a task between lists are left out.
