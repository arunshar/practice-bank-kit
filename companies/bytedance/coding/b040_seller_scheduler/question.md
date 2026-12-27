# b040: Task scheduler with seller tiers and turns

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported ByteDance interview (Sep 2026). The report gives the two methods and the ordering rules. It gives no example, no size limit, no variant and no follow-up question, and it says that several policies were left open. This bank wrote all the examples, the size guide, the variants and the follow-ups below.

## Problem

Several sellers send tasks to one scheduler. Each task has four fields:

- `task_id` identifies the task.
- `seller_id` names the seller that owns it.
- `tier` is the tier of the seller, either `"VIP"` or `"STANDARD"`.
- `priority` is 1, 2 or 3, where 1 is the most urgent.

Write a class `SellerTaskScheduler` with two methods. A task arrives as a dict with these four keys.

- `receive_task(task)` stores the task.
- `process_next_task()` removes the task that should run next and returns the pair `(seller_id, task_id)`.

Two rules decide which task runs next:

1. **Inside one seller:** The task with the smaller priority number runs first. Tasks with equal priority run in the order in which they arrived.
2. **Between sellers:** The sellers take turns. A VIP seller runs up to two tasks in a row in its turn, and a STANDARD seller runs one. Then the next seller gets its turn.

The two methods can be called in any order, so new tasks can arrive in the middle of a turn.

The report leaves four policies open, and a candidate should ask about each one before coding:

1. What does `process_next_task` return when no task is queued?
2. Where does a seller rejoin the rotation when it ran out of tasks and then gets a new one?
3. What happens when a task ID arrives twice?
4. What happens when a seller's tier changes?

## Examples

All of the examples were written for this bank. They follow the choices under Assumptions.

**Example 1:** Two tiers and equal priorities. These tasks arrive in this order:

| `task_id` | `seller_id` | `tier` | `priority` |
|---|---|---|---|
| `a1` | `A` | VIP | 3 |
| `b1` | `B` | STANDARD | 2 |
| `a2` | `A` | VIP | 1 |
| `a3` | `A` | VIP | 1 |
| `b2` | `B` | STANDARD | 1 |

Six process calls follow.

| Call | Returns | Reason |
|---|---|---|
| 1 | `("A", "a2")` | A arrived first. Tasks a2 and a3 tie, and a2 came earlier. |
| 2 | `("A", "a3")` | A is VIP, so it runs a second task. |
| 3 | `("B", "b2")` | B runs its most urgent task. |
| 4 | `("A", "a1")` | B is STANDARD, so its turn is over. |
| 5 | `("B", "b1")` | A has no task left. |
| 6 | `None` | No task is queued. |

**Example 2:** A seller runs out inside its turn and gets new work later.

| Step | Call | Returns |
|---|---|---|
| 1 | receive `a1` (A, VIP, 2) | nothing |
| 2 | receive `b1` (B, STANDARD, 2) | nothing |
| 3 | receive `b2` (B, STANDARD, 2) | nothing |
| 4 | process | `("A", "a1")` |
| 5 | receive `a2` (A, VIP, 1) | nothing |
| 6 | process | `("B", "b1")` |
| 7 | process | `("A", "a2")` |
| 8 | process | `("B", "b2")` |
| 9 | process | `None` |

Step 4 leaves A without tasks, so its turn ends although it used only one of its two places. At step 5, A rejoins the rotation behind B.

**Example 3:** A sole seller finishes its turn just before a new seller arrives.

| Step | Call | Returns |
|---|---|---|
| 1 to 3 | receive `a1`, `a2`, `a3` (A, VIP, 1) | nothing |
| 4 | process | `("A", "a1")` |
| 5 | process | `("A", "a2")` |
| 6 | receive `b1` (B, STANDARD, 1) | nothing |
| 7 | process | `("A", "a3")` |
| 8 | process | `("B", "b1")` |
| 9 | process | `None` |

The turn of A ends at step 5, and A joins the back of the rotation at once. B arrives later, so it stands behind A.

**Example 4:** A tier changes in the middle of a turn.

| Step | Call | Returns |
|---|---|---|
| 1 to 3 | receive `a1`, `a2`, `a3` (A, VIP, 1) | nothing |
| 4 to 5 | receive `b1`, `b2` (B, STANDARD, 1) | nothing |
| 6 | process | `("A", "a1")` |
| 7 | receive `a4` (A, STANDARD, 1) | nothing |
| 8 | process | `("A", "a2")` |
| 9 | process | `("B", "b1")` |
| 10 | process | `("A", "a3")` |
| 11 | process | `("B", "b2")` |
| 12 | process | `("A", "a4")` |
| 13 | process | `None` |

A keeps its VIP turn at step 8. Its next turn, at step 10, has the length of a STANDARD turn.

## Constraints

- The priority is an integer from 1 to 3.
- The tier is `"VIP"` or `"STANDARD"`.
- The report gives no size limits. For practice, use up to $10^5$ calls and up to $10^5$ sellers, so a scan of all tasks or all sellers in every call is too slow.
- The source suggests about 20 minutes for the code, with the assumptions written down, and then about 10 minutes for hand traces.

## Variants

The report describes no variant. This bank adds four.

1. **Any integer priority:** `HeapSellerTaskScheduler` accepts every integer as a priority, and smaller still means more urgent.
2. **Other tiers:** Every constructor accepts a table such as `{"GOLD": 3, "BASIC": 1}`. It maps each tier to the number of tasks in one turn, and it replaces the default table.
3. **Late end of a turn:** In `LateTurnEndScheduler`, the end of a turn is decided at the start of the next process call. A seller that ran out keeps its place until then, so new work can still use the rest of its quota. A seller that used its quota goes behind every seller that arrived before that call. Example 2 then returns `a1, a2, b1, b2`, and Example 3 returns `a1, a2, b1, a3`.
4. **Cancellation:** `CancellableScheduler` adds `cancel_task(task_id)`. It deletes a queued task and returns `True`. It returns `False` when no such task is queued.

**Example 5 (for variant 4):** Seller A has `a1` and `a2`, and seller B has `b1`, `b2` and `b3`. Both are VIP and every priority is 1.

| Step | Call | Returns |
|---|---|---|
| 1 | process | `("A", "a1")` |
| 2 | `cancel_task("a2")` | `True` |
| 3 | `cancel_task("a2")` | `False` |
| 4 | `cancel_task("a1")` | `False` |
| 5 | receive `a3` (A, VIP, 1) | nothing |
| 6 to 10 | process, five times | `b1`, `b2`, `a3`, `b3`, then `None` |

## Follow-ups

The report shows no follow-up question. This bank wrote these six.

1. How long can a seller wait for its first task to run after it joins the rotation?
2. A seller sends priority 1 tasks all the time. What happens to its priority 3 tasks, and how would you fix it?
3. How would you let several worker threads call the scheduler?
4. Some tasks take one second and others take one minute. Is the turn rule still fair, and what would you change?
5. The scheduler crashes and restarts. How do you keep the tasks and the turns?
6. Which tests would you write first?

## Assumptions

**The four open policies:**

- **No task:** `process_next_task` returns `None`. More calls keep returning `None`, and later tasks work normally.
- **Rejoining:** A seller joins at the back of the rotation when it gets a task and has no other task queued. This holds for a new seller and for one that ran out earlier.
- **Repeated ID:** A task ID must be unique among all queued tasks of all sellers. A second task with a queued ID raises `ValueError` and changes nothing. The ID can be used again after the task was processed or cancelled.
- **Tier change:** The latest received task sets the tier of its seller. The quota is read when a turn starts, so a change in the middle of a turn counts from the next turn.

**Turns:**

- A turn starts at the first process call that serves the seller. A tier change before that call counts for that turn.
- A turn ends inside the process call that uses the last place of the quota or takes the last task of the seller. The seller goes to the back at that moment if it still has tasks. Otherwise it leaves the rotation.
- Unused places are lost. They do not pass to the next seller or to a later turn.
- A sole seller starts a new turn at once. It is already in the rotation when another seller arrives later, as Example 3 shows.
- A new task that arrives during the turn of its seller can run in the same turn. It goes first if its priority number is smaller than those of the waiting tasks.
- The priority of a task never changes the order of the sellers.
- Cancelling a task uses no place in the quota. If the seller has no task left, it leaves the rotation, and its turn ends.

**Ties:** Equal priority numbers inside one seller are ordered by arrival at the scheduler. The IDs are never compared.

**Input checks:**

- A priority that is not an integer from 1 to 3 raises `ValueError`, and so does a Boolean.
- An unknown tier or a missing key raises `ValueError`. Tier names are case-sensitive, and extra keys are ignored.
- IDs can be any hashable values, including `None`. An unhashable ID, such as a list or a set, raises `TypeError`.
- A rejected task changes nothing, and this includes the tier of its seller.
- A quota table must have at least one tier, and every quota must be an integer of at least 1. Otherwise the constructor raises `ValueError`.

**Other choices:** One thread uses the scheduler. "Processing" means that the task is handed out, and the scheduler does not track whether it finished.
