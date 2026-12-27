# a078: Task scheduler with timed execution and cancellation

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** SDE II | **Round:** onsite round 1 of 4 | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Amazon interview (Oct 2026). The candidate described the question in a few sentences. The source page then added a command format, timing rules, limits and one example, and it says that these are not confirmed interview requirements. The hints and test cases were not available, so they are missing here.

**Round context:** The interviewer first offered Word Ladder and changed the question when the candidate said that they knew it. The interviewer gave no hints, the code was only checked by hand, and the candidate ran out of time.

## Problem

**What was reported:** Tasks keep arriving, like a stream. Each task has a time at which it must run. A task can also be cancelled, and a cancelled task must not run when its time comes.

**The version to code:** Write `run_commands(commands)`, which simulates the scheduler over a list of commands. It returns the tasks that ran as `(execution_time, task_id)` pairs, in the order in which they ran. The program never waits for real time and never calls a real task.

There are two commands:

- `["schedule", time, task_id, run_at]` means that a task arrives at `time` and must run at `run_at`.
- `["cancel", time, task_id]` cancels a task that has not run yet. It does nothing if the task is unknown, already cancelled or already run.

The rules for time are:

- The command times strictly increase.
- Tasks due before `t` run before a command at time `t` is handled.
- Tasks due exactly at `t` run after that command is handled. A cancel at the due time therefore stops the task.
- Tasks with the same `run_at` run in the order in which they were submitted.
- All tasks that are still pending run after the last command.
- Each task runs at most once, and an id is never submitted twice.

`run_at` is the instant at which the task runs. A task has no duration.

The source page reads the input as a JSON object, `{"commands": [...]}`, and prints a JSON array of `[execution_time, task_id]`. `run_json(text)` covers that form.

## Examples

The first example comes from the source. The others are mine.

1. **Source example:** A is cancelled at time 2, before it is due.
   - Input: `{"commands":[["schedule",0,"A",5],["schedule",1,"B",3],["cancel",2,"A"]]}`
   - Output: `[[3,"B"]]`
2. **Cancel at the due time:** The cancel wins.
   - Commands: `["schedule",0,"A",5]`, `["cancel",5,"A"]`
   - Result: `[]`
3. **Cancel after the due time:** The task has already run.
   - Commands: `["schedule",0,"A",5]`, `["cancel",6,"A"]`
   - Result: `[(5,"A")]`
4. **Equal times:** Submission order decides, and the ids do not.
   - Commands: `["schedule",0,"Z",4]`, `["schedule",1,"A",4]`, `["schedule",4,"M",4]`
   - Result: `[(4,"Z"), (4,"A"), (4,"M")]`

## Constraints

These limits come from the source page:

- $0 \le$ number of commands $\le 100000$.
- $0 \le$ `time` $\le$ `run_at` $\le 10^{18}$, where `run_at` appears only in schedule commands.
- Each id is a string of length 1 to 100.

## Variants

1. **Live interface:** Offer `schedule`, `cancel` and an `execute_due_tasks(now)` method instead of a command list. A reader of the report asked whether this interface was enough, and no answer is visible. The class is `TaskScheduler`. It also has `pending_count()`, which returns the number of tasks that have not run and are not cancelled.
2. **Real background execution:** The scheduler runs real functions by itself when their time comes. The same reader asked whether this was required, and no answer is visible. The class is `BackgroundScheduler`.
3. **Cooldown:** Another reader asked about a cooldown version. The candidate said that nothing else was asked. The rules here are mine: each task has a kind, and two tasks of one kind must start at least `cooldown` time units apart. The function is `run_commands_with_cooldown`. The classic cooldown problem is a130.

For the third variant, this example is mine. With `cooldown = 3` and the commands `["schedule",0,"A",5,"mail"]`, `["schedule",1,"B",5,"mail"]`, `["schedule",2,"C",6,"log"]`, the result is `[(5,"A"), (6,"C"), (8,"B")]`.

## Follow-ups

The candidate reported no follow-ups. The first one comes from the source page's notes, and the rest are mine.

1. The service runs for months, and most tasks are cancelled. How do you keep memory under control? The tests check this for `TaskScheduler`.
2. How do you run tasks on time with threads, without a loop that wastes CPU?
3. One task is slow or raises an error. What happens to the others?
4. The process crashes. How do you avoid losing tasks?
5. There are too many tasks for one machine. How do you split the work, and can a task run twice?
6. How would you support a task that repeats every hour?
7. If all commands are known in advance, is there a simpler solution?

## Assumptions

- **Command format:** I use the format of the source page, because the report gives none. In an interview I would propose it and ask.
- **Tie at the due time:** A cancel at exactly `run_at` wins. A cancel at a later time does nothing.
- **Zero wait:** A task may have `run_at` equal to its arrival time. It runs right after its own command, so no later cancel can stop it.
- **Equal run times:** Submission order decides.
- **Early cancel:** A cancel for an id that has not been submitted yet does nothing, and it does not block a later task with that id.
- **Bad input:** Malformed commands, wrong types, times out of range, times that do not strictly increase, `run_at` before `time` and repeated ids raise `ValueError`. `True` and `False` are not accepted as times. JSON text that is invalid or nested too deeply to read also raises `ValueError`.
- **Ids in the live classes:** `TaskScheduler` and `BackgroundScheduler` accept an id again once its earlier task has run or was cancelled. The command list never allows this.
- **Late tasks in `TaskScheduler`:** `schedule` rejects a `run_at` before the latest time that `execute_due_tasks` received. An equal time is allowed, and the task runs at the next call.
- **Background execution:** I assume that it was not required. In `BackgroundScheduler`, delays are in seconds, actions run one at a time, and a slow action can make later ones start late. An action that raises an error, or calls `sys.exit`, is recorded and does not stop the rest. `failures()` returns these as `(task_id, error)` pairs. `close` drops the tasks that have not started.
- **Cooldown rules:** Gaps are measured from start to start, and a gap of exactly `cooldown` is allowed. When a kind becomes free, its waiting task with the smallest `run_at` starts, and submission order breaks ties. A task that waits for its kind can still be cancelled.
