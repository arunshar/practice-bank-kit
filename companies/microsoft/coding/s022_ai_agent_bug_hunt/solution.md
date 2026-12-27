# s022: AI agent round: find planted bugs in a small project, then persist its data to disk (solution)

The source gives only the shape of this round. The project, its bugs and the file rules are this bank's stand-in, so practice the method more than the details.

**Clarifying questions:**

1. Which parts may the agent do, and do you want to see my prompts?
2. Is there a written specification, or is the behavior of the demo the specification? Are there tests?
3. May I change public signatures, or only the bodies?
4. What must survive: a normal exit, a killed process, or a power cut?
5. Is saving on request enough, or must every change be safe at once?
6. How large can the data get, and does another process read the file?
7. May I add a dependency, or should I stay with the standard library?

**Brute force:** For the bug hunt, the naive way is to ask the agent to "find and fix all bugs" and accept the diff. It gives no evidence that a finding is real. For the feature, the naive way is `open(path, "w")` and `json.dump` after every change. With $n$ tickets and $m$ changes it writes $O(nm)$ data. A stop in the middle also destroys the only copy, because opening with `"w"` empties the old file first.

**Optimal approach:** Work in two halves, and commit between them so that each diff stays readable.

*Half 1, the bug hunt.*

1. Run the demo and read all the code. The project has about 110 lines, so reading takes a few minutes.
2. Write down one rule per method. Ask the agent for the same list, and compare the two.
3. Ask the agent for suspects, each with an input, the expected output and the actual output. Reject any suspect without such an input.
4. Turn each real suspect into a failing test, make the smallest fix, and run the tests again.

The stand-in holds ten planted bugs.

| # | Place | What is wrong | Input that shows it | Smallest fix |
|---|---|---|---|---|
| 1 | `add` | The default `tags=[]` is one shared list, and a caller's list is stored without a copy. | Add two tickets without tags, then `add_tag(1, "x")`. Ticket 2 has the tag too. | Default to `()` and copy the tags. |
| 2 | `add` | The id is the number of tickets plus 1. | Add 3, remove 1, add 1. The new ticket overwrites ticket 3. | Keep a `_next_id` counter that only grows. |
| 3 | `get` | It returns the live dict. | `get(1)["title"] = "z"` changes the store. | Return a copy, with a copy of `tags`. |
| 4 | `set_tags` | The old tags stay in the tag index. | Retag ticket 1, then look up its old tag. | Remove the id from its old tags first. |
| 5 | `resolve` | A second call lowers the open count again. | Resolve ticket 1 twice, then call `counts()`. | Return `False` when it is already resolved. |
| 6 | `purge_resolved` | It removes from a dict while it loops over the dict. | Resolve one of three tickets and purge. Python raises `RuntimeError`. | Collect the ids first. |
| 7 | `ranked` | `reverse=True` flips the tie rule as well. | Two tickets with priority 3 come out as 2, 1. | Sort by `(-priority, id)`. |
| 8 | `page` | Page 1 starts at index `size`. | `page(1, 2)` skips the two most urgent tickets. | Start at `(number - 1) * size`. |
| 9 | `due_before` | `if t["due"]` treats 0 as "no due time". | A ticket with `due=0` is never returned. | Test `is not None`. |
| 10 | `due_before` | `<=` includes the boundary. | `due=10` is returned by `due_before(10)`. | Use `<`. |

The starter also lacks some checks that the rules ask for. It accepts an empty tag, one plain string as the tags, a due time of the wrong type and `True` as a page number. It also keeps repeated tags, and `set_tags` loses the index entries when the tags come from a generator. I would report these as gaps, apart from the bugs.

*Half 2, persistence.* The first question is which state is real and which is derived. The tickets and `_next_id` are real. The tag index and the counters follow from the tickets, so I rebuild them on load and never save them. `_next_id` looks derived, but it is not. If the highest ticket was removed, the maximum id on file is too small, and an id would be used twice.

`save` then works in this order:

1. Write all bytes to a temporary file in the same folder.
2. Flush that file with `os.fsync`.
3. Rename it over the target with `os.replace`. A reader sees the old file or the new one, and never a mixture.
4. Flush the folder, so that the rename itself survives a power cut.

The file is one line with a CRC-32 checksum, a space, compact JSON and a newline. The loader checks the newline, the checksum, the version, and then each field.

**Why it is optimal:** A full snapshot of $n$ tickets must contain all of them, so $\Omega(n)$ work per snapshot is needed, and `save` does $O(n \log n)$ with a small sort. For safety after each change, some bytes about that change must reach the disk before the call returns. The log in the variant writes just one record per change, so its write volume is proportional to the size of the changed tickets. The code does not claim the best constant factor.

**Complexity:** Let $n$ be the number of tickets, $k$ the number of tags on one ticket, and $c$ the number of changes in the log. Title lengths are treated as constant.

| Operation | Time | Notes |
|---|---|---|
| `add`, `get`, `set_tags`, `resolve`, `remove` | $O(k)$ expected | hash map and tag index |
| `find_by_tag` | $O(r \log r)$ | $r$ results |
| `ranked`, `page` | $O(n \log n)$ | sorts on each call |
| `due_before` | $O(n + r \log r)$ | a scan and a sort of the results |
| `save`, `load_store`, `checkpoint` | $O(n \log n + T)$ | $T$ is the total number of tags |
| Open the durable store | snapshot plus log | the work grows with the $c$ logged changes |

Memory is $O(n + T)$. Loading also holds the whole file in memory.

**Variants:**

1. **No change is ever lost:** `DurableTicketStore` keeps a snapshot and an append-only log. This is the write-ahead rule: write the change, flush it, then change memory.
   - **One path for changes:** Every method sends a small record through `_commit`. The base class applies it to memory. The durable class writes it to the log first. The query code does not change.
   - **Records hold results:** A record says "ticket 4 is now this" or "tickets 2 and 5 are gone". Replay needs no logic from `resolve` or `set_tags`.
   - **Torn tail:** A stop in the middle of a write leaves bytes without a final newline. The caller never got an answer for that change, so dropping it is correct. The file must also be cut there, or the next record would be joined to the garbage.
   - **Stop during a checkpoint:** The new snapshot may exist while the old log is still full. Each record has a number, and the snapshot stores the last number it includes. Replay skips every record up to that number. If the old log ends before that number, the store empties it, because a new record after it would leave a gap.
   - **Failed write:** The bytes may or may not be on the disk. The store cuts the log back to its last good length and refuses further changes. If that cut also fails, the change can still show up when the folder is opened again. An error from `fsync` therefore means "unknown", and it does not mean "not saved".

**Follow-ups:**

1. **How do you know that you found all the bugs?** I do not know it for certain. I raise my confidence with one test per rule, and with a random test that compares the store to a slow and obvious model. I also put each bug back, one at a time, and check that a test fails. I would tell the interviewer which rules have tests and which do not.
2. **What do you check in an agent's fix?** I read the whole diff and ask whether it touches anything outside the bug. I run the failing test before and after the fix. I look for typical mistakes, such as a caught and ignored exception, a changed test, or a file opened with `"w"`. I also ask the agent what happens if the process stops between two given lines, and I check its answer myself.
3. **Why JSON?** It needs no dependency, a person can read it, and loading it never runs code. `pickle` can run code while it loads, so I avoid it for files that others can touch. I would choose SQLite once the data needs partial reads, several processes or queries on disk. It already solves atomic changes and recovery, and I would say so early in the round.
4. **Threads and processes?** For threads, I add one lock around each public method, so that the log order matches the memory order. For processes, a lock in memory does not help. I would take an exclusive file lock when the folder opens and refuse a second opener. If several processes must write, I would use SQLite or a small server that owns the files.
5. **Faster than one flush per change?** Group commit is the first step: several waiting changes share one flush, and each caller waits for it. No confirmed change is lost, and a single caller gains nothing. The second option is a flush on a timer. It is faster, but a power cut loses the last interval. The product owner should make that choice.
6. **A new field in the next release?** The file carries a version number. The new loader reads version 1, fills in a default for the new field, and writes version 2 at the next save. An old program refuses version 2 with a clear error. I keep one small sample file per version in the tests.
7. **Data larger than memory?** I would move to SQLite, or keep only an index in memory with the position of each record in the files. The log then becomes the main storage, and old parts are rewritten in the background to free space.

**Pitfalls:**

- A demo that prints the right answer proves little. This one passes with ten bugs in place.
- Do not let the agent rewrite the project. A large diff hides the fixes, and you must explain every line.
- `os.replace` without `os.fsync` can leave an empty or partial file under the right name after a power cut.
- A temporary file in `/tmp` may be on another file system, and then the rename fails.
- JSON turns integer dict keys into strings. The file here stores a list of tickets, so the ids stay integers.
- `bool` is a kind of `int` in Python. `remove(True)` finds ticket 1, so the code logs the stored id and never the argument.
- On macOS, `os.fsync` hands the data to the drive, but the drive may still hold it in its own cache. `fcntl.F_FULLFSYNC` is the stronger call.
- `tempfile.mkstemp` creates a file that only its owner can read. Set the mode if other users need the file.
- A checksum finds accidents. It does not stop an attacker, because anyone can compute a CRC again.
- If an accident hits the final newline of the log or cuts off its end, the lost changes look half-written and are dropped without an error. A missing log is also accepted while the snapshot has number 0. Storing the expected log length in a second place would detect both.
- If the folder flush after the rename fails, `save` raises although the new file already has the name. Both versions are complete, so the caller can simply save again.

**How to say it in the interview:**

1. "I will first run the project and read it myself. Then I will ask my agent for suspects and compare them with my own list."
2. "Here are the rules I believe each method follows. Please correct me if one is wrong."
3. "The agent says that `page` skips the first page. I check: `page(1, 2)` starts at index 2, so it is right. I write the failing test, then the fix."
4. "Before I add the feature, I separate real state from derived state. I save the tickets and the next id, and I rebuild the index."
5. "The save writes a temporary file, flushes it and renames it. The agent's first version may write in place, and I would reject that, because a stop in the middle destroys the old data."
6. "I tested a cut at every byte and a failed flush. The limits that remain are one process, one thread, and data that fits in memory."

**Notes on the tests:** I left each planted bug in the starter alone, with the other nine fixed. Each time at least one more tracker test failed than with all ten fixed. A few tracker tests also fail on the repaired starter, because they check the missing validation or call `save`. The fault tests replace `os.fsync` or `os.replace` with a version that raises. They cannot prove safety against a real power cut, because that also depends on the drive and the file system.
