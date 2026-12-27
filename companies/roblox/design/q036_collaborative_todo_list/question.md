# q036: To-do list that many users edit together

**Metadata:** kind: system-design. Topic: ML system design. Roles: SWE. Level: not tagged. Round: phone screen and onsite system design, 60 minutes. Reported month: Sep 2026 (last asked 5 Sep 2026). Difficulty: medium. Frequency: low. Mentions: 1 (May to Oct 2026). Source: a reported Roblox interview (Sep 2026).

## Problem

Design a to-do list product in which several people can read and change the same list at the same moment. The interviewer gives little detail on purpose. You must ask for the missing requirements, choose a scope and lead the discussion.

The product must support five things:

1. A user can create lists and manage them.
2. A user can add, change, complete, reorder and delete tasks.
3. A user can share a list, and each collaborator gets either read or write permission.
4. Collaborators who have the list open see each other's changes in near real time.
5. A user is notified about important events, such as an invitation or a mention.

The interviewer cares most about three parts. They are the database schema, the rule for conflicting reads and writes, and the API that collaborators use.

## Examples

This trace was written for the bank. It shows the behavior that the requirements ask for.

| Step | Event | Expected result |
|---|---|---|
| 1 | Ana creates the list "Launch checklist" and invites Ben as an editor and Cy as a viewer. | Ben and Cy are each notified. They get access after they accept. |
| 2 | Ben adds the task "Run load test". | Ana and Cy see the task in under one second without a refresh. |
| 3 | Cy tries to complete the task. | The service refuses, because Cy can only read. |
| 4 | Ana and Ben both open the task. Ana renames it, and Ben then saves a different name from his old copy. | Ana's name is not silently lost. You must say what Ben sees. |
| 5 | Ben drags the task between two others. | Every collaborator ends with the same order. |
| 6 | Ana loses her connection for two minutes and returns. | Ana's screen catches up with everything that she missed. |
| 7 | Ana removes Ben while he has the list open. | Ben receives no later changes and can save nothing more. |

The report also gives these numbers for a capacity estimate:

| Quantity | Value |
|---|---|
| Registered users | 50M |
| Daily active users | 10M |
| List opens per active user per day | 10 |
| Task changes per active user per day | 20 |
| Peak load compared with the average | 20 times |
| Average collaborators on a list | 5 |

## Constraints

The report suggests these targets. The interviewer may not state them, so propose them yourself.

- **Read latency:** A list opens in under 100 ms at P95.
- **Write latency:** A task change is acknowledged in under 150 ms at P95.
- **Live updates:** An online collaborator sees a change in under 1 second.
- **Availability:** The create, read, update and delete APIs are available at least 99.9% of the time.
- **Durability:** An accepted write is never lost.
- **Consistency:** Permissions and task writes are strongly consistent. Notifications may arrive later.
- **Scale:** There are millions of users and many small lists. A few shared lists are large.
- **Time:** The round lasts 60 minutes.

## Variants

These wordings were reported for the same question:

1. **Plain to-do list:** The prompt is only "design a to-do list", and you must raise sharing yourself.
2. **Shared to-do list:** The prompt mentions sharing but not live updates.
3. **Collaborative to-do app:** The prompt asks for a whole app, so you must also cover the client.
4. **Explicit feature list:** The prompt names sharing, real-time collaboration and update notifications.

The question listing and the trend guide describe the same prompt in one short summary. They add no new rule, and their keywords are collaboration, concurrency and websocket.

## Follow-ups

These follow-ups were reported:

1. How do you handle conflicting reads and writes, and two edits that arrive at the same time?
2. A user edits while offline. How do those edits sync after the client reconnects?
3. How would you add comments and mentions?
4. How would you add assignees, due dates and reminders?
5. How would you add undo and an audit history?
6. How would you support a different permission for each task?
7. You put a queue between a write and the collaborators' screens. What does it cost in delay? In one phone screen, a candidate placed Kafka there and later called it a mistake, because the asynchronous flow made collaborators' updates late.

These practice follow-ups were written for this bank:

8. One list has 500 people online at once. Which part fails first?
9. A client is loading page 3 of a large list when someone moves a task from page 4 to page 1. Does the client end with the right list?
10. The API server crashes after the database commit and before it tells anyone. Who finds out, and when?
11. How would the design change for collaborators on several continents?

## Assumptions

1. **Editing granularity:** Users change whole fields of a task. Typing together inside one text field is out of scope for the base design. The report also makes this choice.
2. **List size:** Most lists have fewer than 500 tasks, and rare lists reach 10,000. The report suggests these limits but does not confirm them.
3. **Collaborators:** A typical list has 2 to 20 collaborators, and a large team can have hundreds. The design sets a hard cap of 1,000 members. The cap is a choice made here.
4. **Roles:** The roles are owner, editor and viewer. A list has one owner. Only the owner can invite and remove people, unless the owner turns on "editors may invite".
5. **Invitations:** An invited user has no access until the invitation is accepted.
6. **Conflict rule:** Edits to different fields of one task are both kept. When two people change the same field, the second save is refused and that user sees both values.
7. **Order conflicts:** The last accepted move decides the position of a task. A move never fails because of another move.
8. **Delete conflicts:** A delete wins over an edit that arrives later. A deleted task can be restored for 30 days.
9. **Offline work:** The base design covers a lost connection and missed updates. Full offline editing is a follow-up.
10. **Notifications:** Invitations, assignments, mentions and major list changes create a stored notification. Checking a box does not.
11. **Event size and history:** A change event takes 400 bytes on average. The history stays online for 90 days.
12. **Live connections:** At peak, 10% of daily active users (1M) hold a live connection. The report gives no such number.
13. **Region:** The base design runs in one region across three availability zones.

**Sample data that hints at a design:** The report includes these samples. They are kept here so that a drill does not show them early.

- A task sits at position 1000 and its neighbor at 2000. A task that is moved between them gets position 1500.
- A client reads version 3 of a task and sends an update that expects version 3. The server accepts it only if the task is still at version 3, and then writes version 4. If the task is already at version 4 or higher, the server answers 409 Conflict.
- Creating "Launch checklist" returns `list_123` at version 1. Inviting `user_456` as an editor returns the status `invited`. A later read returns the list at version 42.
- Adding "Run load test" after `task_abc` returns `task_789` at task version 1 and list version 43.
- Renaming it to "Run load test at 5K RPS" from task version 3 returns task version 4 and list version 44. A stale rename returns 409 with the current task at version 5.
- A client subscribes with last seen list version 41. The server sends a `task_updated` event for `task_789` with list version 44 and the patch `status: completed`.
- These samples are separate illustrations. They do not form one history, because list version 44 appears with two different changes.
