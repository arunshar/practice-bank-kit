# x005: Command system with undo by tag (solution)

**Clarifying questions:**

- What should `undo` return when nothing matches? We return `None`, as in the confirmed interview test. The sample solution on the source page raises an error, so ask this first.
- Does an undo with a tag also take back the newer commands? It does not. It removes one command and leaves the newer ones active.
- Can a tag repeat on one command, and can two commands have the same text? Both can happen, so the code identifies a command by a number and not by its text.
- Is a command only text, or must the system run it? The base problem uses text. Variant 2 runs real functions.
- Is there a redo or a limit on the history? The base problem has neither one.

**Brute force:** Keep one list of commands with their tags. For each `undo`, walk from the newest entry to the oldest, and remove the first active one that matches. With $n$ recorded commands and at most $k$ tags each, one `undo` costs $O(nk)$ with tag lists, or $O(n)$ with tag sets. For $10^5$ calls this can reach billions of steps. The tests use this method as the reference.

**Optimal approach:** Give each command an id that grows by one. Keep one stack of ids for the whole history, and one stack of ids for each tag. `execute` pushes the id on the history stack and on the stack of each of its tags.

The difficulty is that one command sits in several stacks. An undo finds it on top of one stack, but it may be buried in the others. The key insight is that the other stacks do not need an immediate update. We set one shared flag, `undone[id] = True`. When a stack is used later, it first pops every id on its top that has the flag. This is called lazy deletion.

This is correct for two reasons. Ids are pushed in increasing order, so each stack is sorted by time. Only undone ids are ever popped, so an active id stays in all of its stacks. After the cleanup, the top is therefore the newest active command of that stack.

Here is Example 1. The history stack is `[A, B, C]`, stack `x` is `[A, C]` and stack `y` is `[B, C]`.

| Call | Cleanup | Result |
|---|---|---|
| `undo()` | The top `C` is active. | `C` is flagged. |
| `undo("x")` | Stack `x` pops the flagged `C`. | `A` is on top and is flagged. |
| `undo("y")` | Stack `y` pops the flagged `C`. | `B` is on top and is flagged. |

**Why it is optimal:** The system must read every tag at least once. If it skipped one tag of one command, a later `undo` with that tag could need this command, and the answer would be wrong. So any solution needs time at least proportional to the number of calls plus the total number of tags. Our total time has the same order, with hash lookups counted as expected $O(1)$. Each id is pushed once per stack, and it can be popped at most once per stack, so all cleanups together cost no more than all pushes.

**Complexity:** Let $K$ be the total number of tags passed to `execute`, with repeated tags counted, and let $n$ be the number of commands.

| Operation | Time |
|---|---|
| `execute` with $k$ tags | $O(k + 1)$ amortized |
| `undo` | $O(1)$ amortized, $O(n)$ for one bad call |
| `undo_any` with $m$ tags | $O(m + 1)$ amortized |
| Total for $q$ calls of `execute` and `undo` | $O(q + K)$ |

The memory is $O(n + K)$. With the stated limits, that is at most $10^5$ ids in the history stack and $10^6$ ids in the tag stacks.

**Variants:**

1. **An error for the empty case:** Only the last step changes. The code raises `ValueError` where it would return `None`. Both rules live in one helper, so `undo` and `undo_any` cannot disagree.
2. **Commands that really run:** `CommandExecutor` uses the same stacks, but it stores objects with `apply` and `revert`. The order of the steps matters. `apply` runs before the command is recorded, so a failed command leaves no trace. `revert` runs before the flag is set, so a failed undo can be tried again.
3. **Limited history:** Lazy deletion is a poor fit here, because flagged ids still take memory. `BoundedCommandSystem` deletes at once. It keeps an `OrderedDict` of active commands and one `OrderedDict` of ids per tag. This type can remove the first key, the last key or any given key in $O(1)$ expected time. An `undo` or an eviction removes the command from all of its tags, which costs $O(k + 1)$. The class stores entries only for active commands. A Python dict does not shrink right after deletions, so its table can keep the size that it needed for the largest number of active commands so far.
4. **Redo:** Redo is itself a stack of undone ids, and a new command clears it. The hard part is the return to the original place. Suppose `A` with tag `x` and `B` with tag `y` are active, `undo("x")` removes `A`, and a later cleanup has dropped `A` from a stack. Pushing `A` on top of `B` would make `A` look newer. `RedoCommandSystem` uses a max-heap of ids in place of each stack, so an old id can return at any time. A heap may then hold several copies of one id, and this is harmless because all copies share one flag. `execute` and `redo` cost $O((k + 1) \log N)$ amortized, where $N$ is the number of heap entries. A single `execute` can take longer, because it also clears every id that waits for redo. `undo` costs $O(\log N)$ amortized, because each push pays for one later pop. The memory grows with the number of `execute` and `redo` calls.
5. **Several tags at once:** Clean the stack of each given tag and compare the tops. The largest id is the newest match. Only the winner is flagged, and the other tops stay where they are.

**Follow-ups:**

1. **Worst case of one `undo`:** One call can pop a long run of flagged ids, so it can cost $O(n)$. The average over all calls stays constant. If each single call must be fast, use the direct deletion of variant 3, where the cost is $O(k + 1)$ and $k$ is at most 10. The price is more memory and more work per entry.
2. **Memory after many undos:** The lazy version keeps the command text and every buried id. Two fixes exist. One is variant 3. The other counts the undone commands and rebuilds all stacks from the active ones when more than half are undone. A rebuild is paid for by the undos since the last one, so the amortized cost stays constant for a constant number of tags.
3. **All of several tags:** Store the tag set of each command. Take the tag with the fewest ids, walk down its ids from the newest, and return the first active command whose set contains all the tags. The worst case is linear in that list. If the same tag groups are asked for often, treat each known group as an extra tag.
4. **Undo the last `n` with a tag:** Call `undo(tag)` up to `n` times and stop at the first empty result. This costs $O(n)$ amortized. Agree first on whether the call should fail as a whole when fewer than `n` commands exist.
5. **Undo out of time order:** The revert of an old command can be wrong when a newer command depends on it. Suppose the first command sets a price to 5 and the second sets it to 7. If the first one's revert restores the old price, it destroys the second change. Additive changes such as "plus 10" do not have this problem, because they can be undone in any order. The other choices are to refuse the undo when a newer active command touched the same data, or to restore a snapshot and replay the remaining commands.
6. **Threads:** One lock around `execute` and `undo` is the right start, because an undo reads and changes several shared structures. A lock per tag is risky, because one command belongs to several tags and to the global history. Two undos could then pick the same command. If finer locks are needed, the flag must change through an atomic compare-and-set, and the thread that loses looks for the next command.
7. **Restart and many users:** Write each `execute` and each successful `undo` to an append-only log before answering, and rebuild the state from the log plus a regular snapshot. Partition by user or by document, so that one partition sees all commands of one history in order. In a relational database, one table holds the commands with an `undone` column, and a second table maps `(history, tag, command id)` with an index. An undo selects the largest active id and flags it in one transaction.

**Pitfalls:**

- `if not tag` treats the empty string as "no tag". Use `tag is None`.
- A `defaultdict` creates a new empty stack for every unknown tag that someone asks for. A plain lookup with `get` avoids this growth.
- One `if` in place of the `while` in the cleanup removes only one flagged id, and the next one can be returned a second time.
- Removing the id from the middle of each tag list with `list.remove` costs $O(n)$ per call.
- Matching commands by text breaks when the same text is recorded twice.
- A bare string passed as `tags` would become one tag per character.
- After a redo, a plain push puts an old command on top of newer ones.

**How to say it in the interview:**

1. "First I want to settle the rules. An undo with a tag removes only one command, and an empty result returns `None`. Is that right?" Then walk through Example 2 with the interviewer.
2. "The simple version scans the history from the newest command. It is correct, but each undo is linear, and we have up to $10^5$ calls."
3. "I will keep one stack for everything and one per tag. The same command sits in several stacks, so I store ids and one shared undone flag."
4. "When I use a stack, I first pop the flagged ids. Each id is pushed once and popped at most once per stack, so the undo is constant on average."
5. Write the code, then run both examples and three edge cases: an unknown tag, a repeated tag and a command in the middle of the history.
6. "If memory matters, I would delete from every tag at once with ordered maps. If you want redo, the original place in time becomes the hard part, and I would switch to heaps."
