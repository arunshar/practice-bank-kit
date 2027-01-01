# u110: Time each function spends running, from start and end logs

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported month:** Apr 2026 | **Mentions:** 1, marked as a single report | **Difficulty:** medium

**Source:** a reported Uber interview (Apr 2026). The page gives a full statement with one example. The code started from a related entry in the linkedin bank (l016) and was rewritten for this interface.

## Problem

A program runs on a processor with one thread. It contains `n` functions, and their ids are the numbers 0 to `n - 1`. The program writes a log line each time a call starts and each time a call ends. A line has the form `id:start:time` or `id:end:time`, and the lines are in the order in which the events happened. A function may call other functions and may also call itself.

Time is counted in whole units. A start at time `t` happens at the beginning of unit `t`. An end at time `t` happens at the end of unit `t`. A call that starts at 2 and ends at 5 therefore covers the four units 2, 3, 4 and 5.

The own time of a function is the number of units during which the function itself is running. Units spent inside a call that it makes belong to the called function.

Write `exclusive_time(n, logs)`. It returns a list of `n` integers, and entry `i` is the own time of function `i`, added up over all of its calls. The source shows the two inputs under these names but no function name, so the function name is mine.

## Examples

Example 1 comes from the source. The other examples are mine.

| # | `n` | `logs` | Result | Reason |
|---|---|---|---|---|
| 1 | 2 | `["0:start:0", "1:start:2", "1:end:5", "0:end:6"]` | `[3, 4]` | Function 1 runs in units 2 to 5. Function 0 runs in units 0, 1 and 6. |
| 2 | 1 | `["0:start:0", "0:start:2", "0:end:4", "0:end:5"]` | `[6]` | The inner call is also function 0, so all six units belong to it. |
| 3 | 2 | `["0:start:0", "0:end:0", "1:start:1", "1:end:3", "0:start:4", "0:end:4"]` | `[2, 3]` | The three calls follow each other with no gap. |
| 4 | 3 | `["2:start:5", "2:end:6", "0:start:9", "0:end:9"]` | `[1, 0, 2]` | The program is idle in units 7 and 8, and function 1 never runs. |
| 5 | 2 | `["0:start:3", "1:start:3", "1:end:4", "0:end:4"]` | `[0, 2]` | Function 1 uses every unit of the call that made it. |

## Constraints

These limits come from the source.

- `1 <= n <= 100`
- `1 <= len(logs) <= 500`
- Every log is valid.

The source gives no limit for the times.

## Variants

The source shows no variant. I added these two for practice.

1. **Time including called functions:** Write `inclusive_time(n, logs)`. Entry `i` is the number of units during which at least one call of function `i` is open. A unit counts once, even when several calls of function `i` are open. Example 1 gives `[7, 4]`, and example 2 gives `[6]`.
2. **Times are points:** Write `exclusive_time_points(n, logs)`. A time is now a point on a clock, so a call that starts at 2 and ends at 5 lasts 3. One call may end at `t`, and the next one may start at `t`. Example 1 gives `[3, 3]`.

## Follow-ups

The source shows no follow-up question. Its practice notes advise a hand trace of example 1, a test in which a function calls itself, and a test with two calls that directly follow each other. I added these questions.

1. The program has many threads, and their lines are mixed in one log. What changes?
2. The log does not fit in memory. Does your method still work?
3. The program crashed, so some calls have no end line. What do you report?
4. What does your code do with a log that breaks the rules?
5. A profiler shows the own time and also which caller caused it. What would you store?

## Assumptions

- **Shared units:** One unit belongs to one running function. After an end at `t`, the next start must be at `t + 1` or later in the base problem and in variant 1. Two nested calls may both end at `t`, and then unit `t` belongs to the inner call. Two nested calls may also both start at `t`, and then unit `t` belongs to the inner call as well.
- **Idle time:** A unit with no open call belongs to no function.
- **Empty log:** The source promises at least one line. The code returns `n` zeros for an empty log.
- **Numbers:** An id or a time is written with the digits 0 to 9 only. Leading zeros are accepted, so `01` is id 1.
- **Broken lines:** `ValueError` is raised for a line that is not a string, does not have three fields, has an event other than `start` or `end`, or has an id outside 0 to `n - 1`. A sign, a space, a fraction or a digit from another alphabet also raises it.
- **Broken logs:** The source promises valid logs. The code still raises `ValueError` when time moves backward, when a start falls in a unit that an earlier end has used, when an end does not match the latest open call, and when a call is still open after the last line.
- **Value of `n`:** `n` is an integer of at least 1. Anything else raises `ValueError`, and so does a boolean.
- **Upper limits:** The code does not enforce the upper limits. Calls may be nested as deeply as memory allows.
