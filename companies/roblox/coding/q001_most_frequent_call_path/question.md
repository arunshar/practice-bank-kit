# q001: Most frequent call path in function trace logs, with a threaded follow-up

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, MLE, Infra Eng | **Level:** not stated in most reports, one report is for a senior MLE | **Round:** phone screen and onsite coding, 45 minutes | **Reported month:** Jul, Aug, Oct and Nov 2026 (last asked 4 Nov 2026) | **Mentions:** 15 (8 from May to Oct 2026 and 7 in the six months before) | **Difficulty:** medium

**Source:** a reported Roblox interview (Nov 2026). The full text of the three-part version was available. A second report (Aug 2026) gave the START and END form, but its hint and test panels were closed. The source says that its function signatures are practice material and are not confirmed as official.

## Problem

A tracer writes one line each time a program enters a function and one line each time it returns from one. You receive the lines in the order in which they happened.

At any moment, the active functions form a chain. It starts at the outermost call and ends at the function that is running now. The names in this chain, joined by `->` with no spaces, are the current call path. An example is `main->handleEvents->handleClickEvent`.

Each enter line counts the full current path once, right after the function is entered. A return line counts nothing.

| line | meaning |
|---|---|
| `-> main` | The program enters `main`. |
| `<- main` | The program returns from `main`. |
| `0 -> main` | The thread with prompt ID 0 enters `main`. Only Part 3 and variant 4 use this form. |
| `12 <- worker` | The thread with prompt ID 12 returns from `worker`. |

The space after the arrow may be missing, so `->main` is also valid.

**Part 1:** Write `most_frequent_call_path(traces: List[str]) -> str`. It returns the path that was counted most often. A tie goes to the path that reached that count first during the scan. An empty trace gives `""`.

**Part 2:** Write `most_frequent_call_path_deepest_tie(traces: List[str]) -> str`. A tie now goes to the deeper path. When the depth is also equal, it goes to the path that reached that count first.

**Part 3:** Write `most_frequent_call_path_by_thread(traces: List[str]) -> Dict[str, str]`. Every line starts with a prompt ID, and lines from different IDs may be interleaved. Each ID has its own calls and its own counts. Return the Part 2 answer for each ID. One reported interviewer required this part to reuse the code from the earlier parts.

## Examples

Examples 1 to 6 come from the source. Example 7 is mine.

**Example 1 (Part 1):** The result is `"main->handleEvents->handleClickEvent"`.

```python
["-> main", "-> handleEvents", "-> handleClickEvent", "<- handleClickEvent",
 "-> handleClickEvent", "<- handleClickEvent", "<- handleEvents", "<- main"]
```

The paths `main` and `main->handleEvents` are each counted once, and the full path is counted twice.

**Example 2 (Part 1):** The input `[]` gives `""`.

**Example 3 (Part 1):** The input `["-> A", "-> B", "<- B", "-> C", "<- C", "<- A"]` gives `"A"`. All three paths have count 1, and `A` got there first.

**Example 4 (Part 2):** The input `["-> A", "-> B", "<- B", "<- A"]` gives `"A->B"`.

**Example 5 (Part 2):** The result is `"main->handleEvents->handleClickEvent"`.

```python
["-> main", "-> handleEvents", "-> handleKeyEvent", "<- handleKeyEvent",
 "-> handleClickEvent", "<- handleClickEvent", "-> handleClickEvent", "<- handleClickEvent",
 "-> handleKeyEvent", "<- handleKeyEvent", "<- handleEvents", "<- main"]
```

The click path and the key path both occur twice at the same depth. The click path reached 2 first.

**Example 6 (Part 3):** The result is `{"0": "main->func_1", "1": "func_2->func_3"}`.

```python
["0 -> main", "1 -> func_2", "0 -> func_1", "0 <- func_1",
 "1 -> func_3", "1 <- func_3", "1 <- func_2", "0 <- main"]
```

**Example 7 (Part 1, mine):** The input `["-> A", "<- A", "-> B", "<- B", "-> B", "<- B", "-> A", "<- A"]` gives `"B"`. The path `A` appears first, but `B` is the first to reach the count 2.

## Constraints

- Function names use letters, digits and underscores.
- The log is well formed. Each return names the function that is active in its own thread.
- The arrow form gives no size limits and says only that the call depth is bounded.
- The START and END form allows $1 \le N \le 200{,}000$ entries and gives no limit on the depth.

## Variants

Variants 1 to 7 come from the source. The function names in variants 2, 6 and 7 are mine.

1. **Return the count too:** `most_frequent_call_path_with_count(traces) -> Tuple[str, int]` uses the Part 2 rules. The input `["-> main", "-> child", "<- child", "-> child", "<- child", "<- main"]` gives `("main->child", 2)`.
2. **Shallower path wins a tie:** Some reports state the opposite tie rule. `most_frequent_call_path_shallowest_tie(traces) -> str` ranks by count, then by smaller depth, then by the path that reached the count first.
3. **Longest call stack:** `longest_call_stack(traces) -> str` returns the deepest path seen. The input `["-> A", "-> B", "-> C", "<- C", "<- B", "<- A"]` gives `"A->B->C"`.
4. **Most frequent function for each ID:** `most_frequent_function_by_thread(traces) -> Dict[str, str]` counts function names, and ignores the paths. The input `["0 -> A", "0 -> B", "0 <- B", "0 -> B", "0 <- B", "0 <- A"]` gives `{"0": "B"}`.
5. **Most called function overall:** `most_called(logs) -> str` reads lines of the form `> name` and `< name`. It returns the function that was entered most often. A tie goes to the function whose first enter is earliest in the log. The result is `""` when nothing is entered. The source assumes matched events and no recursion.
6. **START and END form, one thread:** `smallest_most_frequent_path(text) -> str` reads `N` on the first line and then `N` entries, each `START name` or `END name`. A tie goes to the lexicographically smallest path. The source example has these 8 entries: START main, START parse, END parse, START parse, END parse, START render, END render, END main. The answer is `main->parse`.
7. **START and END form, many threads:** `smallest_most_frequent_path_all_threads(text) -> str` reads entries of the form `START threadId name` or `END threadId name`. It returns one path for the whole log, so equal paths in different threads add up. A tie goes to the lexicographically smallest path. The source example has these 10 entries: START t1 main, START t2 worker, START t1 parse, END t1 parse, START t2 task, END t2 task, START t1 parse, END t1 parse, END t1 main, END t2 worker. The answer is `main->parse`.

This bank also asks for a class `CallPathTracker(tie_rule)` with the methods `enter(name)`, `exit(name)`, `best_path()` and `best_count()`. It holds the state of one thread, so that Part 3 can reuse it. The class is reported, and its exact interface here is my choice.

## Follow-ups

The first three come from the source, and the others are mine.

1. How do you make Part 3 reuse the code from Parts 1 and 2?
2. Is it necessary to avoid storing every path as a full string? A reader of one report asked this, and no answer was shown.
3. Why is one shared record of active calls wrong for interleaved threads?
4. The log can contain missing returns or crashed threads. What do you do?
5. The log is too large for one machine. How do you split the work?
6. How do you return the top $k$ paths?

## Assumptions

- **Tie rule:** The reports give four different rules, so ask first. Part 1 uses "first to reach the count", Part 2 uses "deeper, then first to reach it", and the START and END form uses "lexicographically smallest".
- **First to reach the count:** This means the first to reach the final top count. An earlier lead at a lower count does not matter.
- **Longest stack tie:** The source updates only at a new maximum depth, so the path that was active first wins.
- **Function tie in variant 4:** The function that reached the top count first wins, as in the source code. Variant 5 uses the earliest first enter, which is a different rule.
- **Depth:** The depth of a path is its number of functions.
- **Recursion:** A recursive call makes a longer path. The trace `-> f`, `-> f` counts `f` once and `f->f` once.
- **Open calls:** Functions may still be active when the log ends, because a trace can be cut. Their paths still count.
- **Bad input:** A malformed line, or a return that does not match the active function of its thread, raises `ValueError`. Variant 5 checks the line format only, because its source says to ignore exits.
- **Spacing:** Spaces and tabs around a line and after the arrow are optional. At least one space must separate the prompt ID from the arrow.
- **Characters:** Names use the ASCII letters, the ten ASCII digits and the underscore. Prompt IDs use ASCII digits and are returned as written, so `"0"` and `"00"` are different IDs.
- **Names in variant 7:** The source says only that names and thread IDs contain no spaces, so any character is accepted except a space, a tab and a line break.
- **Lexicographic order:** Paths are compared name by name, and a path comes before any longer path that starts with it. Characters follow their code order, so `Z` comes before `_`, and `_` comes before `a`.
- **Entry count:** `N` must match the number of entries, or the function raises `ValueError`. `N = 0` gives `""`, to agree with Part 1.
