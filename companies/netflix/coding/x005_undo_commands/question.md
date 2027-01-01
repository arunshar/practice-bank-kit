# x005: Command system with undo by tag

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** Software Engineer, Ads | **Level:** not stated | **Round:** onsite coding round (the trend guide also lists it as a newer phone screen question) | **Reported:** Feb 2026, Apr 2026 (guide) | **Mentions:** 3

**Source:** a reported Netflix interview (Feb 2026) and a trend guide (Apr 2026). The base problem, its limits and two examples come from the source. The guide says that an Ads onsite coding round almost always uses either this question or x001.

## Problem

Write a class that keeps a record of commands and can take them back. Time order matters, so a command that ran later counts as more recent.

- `execute(command: str, tags: list[str]) -> None` records one command together with its tags. A command may have several tags or none.
- `undo(tag: str | None = None) -> str` takes back one command and returns its text.
  - Without a tag, it takes back the most recent command that is still active.
  - With a tag, it takes back the most recent active command that carries this tag. Newer commands without the tag stay active.
- A command can be taken back only once. After that, no later `undo` may return it.

In the base problem a command is only text. Nothing is really run, so an undo means "remove it from the record and return it". The two calls should stay fast over a long history.

The tests use the class name `CommandSystem`.

## Examples

**Example 1 (from the source):**

| Call | Result |
|---|---|
| `execute("A", ["x"])` | |
| `execute("B", ["y"])` | |
| `execute("C", ["x", "y"])` | |
| `undo()` | `"C"` |
| `undo("x")` | `"A"` |
| `undo("y")` | `"B"` |

**Example 2 (from the source):** The candidate confirmed that this sequence matches the test in the interview.

| Call | Result |
|---|---|
| `execute("c1", ["a"])` | |
| `execute("c2", ["b", "a"])` | |
| `execute("c3", [])` | |
| `undo()` | `"c3"` |
| `undo("a")` | `"c2"` |
| `undo("a")` | `"c1"` |
| `undo()` | `None` |

**Example 3 (ours):** An undo with a tag takes a command from the middle of the history.

| Call | Result |
|---|---|
| `execute("A", ["x"])` | |
| `execute("B", ["x", "y"])` | |
| `execute("C", ["z"])` | |
| `undo("y")` | `"B"` |
| `undo("y")` | `None` |
| `undo("x")` | `"A"` |
| `undo()` | `"C"` |

## Constraints

- There are at most $10^5$ calls in total, counting both methods.
- Each command has 0 to 10 tags.
- The command text has no meaning to the system. Two commands may have the same text.

## Variants

Variant 1 comes from a conflict inside the source. Variant 2 follows the guide, which describes the question only briefly as object-oriented design with a history and an optional tag. Its exact interface is ours. Variants 3 to 5 are ours.

**Variant 1, an error for the empty case:** `CommandSystem(raise_when_empty=True)` raises `ValueError` when no active command matches.

**Variant 2, commands that really run:** A `ReversibleCommand` has a `name`, an `apply` function and a `revert` function. `CommandExecutor.execute(command, tags)` runs `apply` and records the command. `CommandExecutor.undo(tag)` runs `revert` on the matching command and returns its name.

**Variant 3, limited history:** `BoundedCommandSystem(max_history)` remembers at most `max_history` active commands. When a new command goes over the limit, the oldest active one is forgotten and can no longer be undone. `None` means no limit. Memory must depend only on the commands that are still active. For example, the limit is 2 and `A` has tag `x`, `B` has `y` and `C` has `x`. After all three, `undo("x")` gives `"C"`, a second `undo("x")` gives `None`, and `undo()` gives `"B"`.

**Variant 4, redo:** `RedoCommandSystem` adds `redo()`. It reverses the latest undo that has not been reversed yet, and it returns the text of that command. The command goes back to its original place in time. A new `execute` removes everything that waits for redo. For example, run `A` with `x` and then `B` with `y`. Then `undo("x")` gives `"A"`, `redo()` gives `"A"`, and `undo()` gives `"B"`, because `B` is still newer.

**Variant 5, several tags at once:** `CommandSystem.undo_any(tags)` takes back the most recent active command that has at least one of the given tags. For example, `A` has tag `x`, `B` has `y` and `C` has `z`. Then `undo_any(["x", "y"])` gives `"B"`, and the same call again gives `"A"`.

## Follow-ups

The candidate did not remember a follow-up, and said that there may have been a talk about optimizations if time was left. The guide says that phone screen questions in general grow through cleanup, capacity and scale. The questions below are ours.

1. Which cost does one single `undo` have in the worst case, and can you improve it?
2. How much memory does your system keep after most commands were undone?
3. How would you support "undo the latest command that has all of these tags"?
4. How would you undo the last `n` commands with a tag?
5. What can go wrong when real commands are undone out of time order?
6. How would you make the system safe for many threads?
7. The history must survive a restart and serve many users. How would you store it?

## Assumptions

1. **Empty case:** `undo` returns `None` when nothing matches. The source conflicts here, because the confirmed interview test expects `None` and the sample solution on the page raises an error. We follow the interview test, and variant 1 covers the other rule.
2. **Failed undo:** A call that matches nothing changes nothing, also for a tag that was never used.
3. **Repeated tags:** A tag that appears twice on one command counts once.
4. **Same text twice:** Two calls with the same text are two separate commands, and each can be undone once.
5. **Empty strings:** The empty string is a legal command and a legal tag. `undo("")` looks for the tag `""`, and only `undo()` or `undo(None)` means "no tag". Tags are case-sensitive.
6. **Order:** The order of the calls defines the time, so two commands never tie.
7. **Bad input:** A command or tag that is not a string raises `ValueError`. Tags must come as a list or a tuple, so a bare string such as `"xy"` also raises `ValueError`. A rejected call changes nothing.
8. **Tag limit:** The limit of 10 tags describes the input. The code does not enforce it.
9. **Tag list:** Tags are optional in our code and default to none. The system copies them, so a later change to the caller's list has no effect.
10. **Errors in variant 2:** If `apply` raises, the command is not recorded. If `revert` raises, the command stays active and can be tried again. Both errors reach the caller.
11. **Limit in variant 3:** The limit must be an integer of at least 1, or `None`, and a boolean does not count as an integer. Anything else raises `ValueError`. An undone command frees its place.
12. **Redo in variant 4:** `redo()` returns `None` when nothing waits. An `undo` that matches nothing adds nothing to redo and keeps what already waits.
13. **No tags in variant 5:** An empty list of tags matches nothing, even a command without tags.
