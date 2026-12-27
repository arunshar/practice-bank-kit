# l016: Inclusive and exclusive time of a function from logs

**Kind:** coding. **Topic:** stacks, queues and monotonic structures. **Roles:** SWE. **Level:** not stated. **Round:** onsite coding, 55 minutes. **Reported month:** Nov 2025. **Mentions:** 2, marked as low frequency. **Difficulty:** medium.

**Source:** a reported LinkedIn interview (Nov 2025). A full question page was available. It gives the three fields of a log line, the form `id:start|end:timestamp`, the two times to compute, one worked example and the signature `function_times(logs, target)`. It calls the task a variant of LeetCode 636. It leaves two rules open, which are the meaning of an end timestamp and which called time the exclusive time leaves out. The choices for both are in Assumptions, and the constraints are ours.

## Problem

A program with one thread writes a log line each time a function starts and each time it ends. A line has the form `function_id:event:timestamp`, where `event` is `start` or `end`. The lines are in the order in which the events happened. A function may call other functions and may call itself.

Write `target_times(logs, target)`. It returns the pair `(inclusive, exclusive)` for the function named `target`, added up over the whole log.

- **Inclusive time:** This is the total time during which at least one call of `target` is open. Time spent in the functions that it calls is part of it.
- **Exclusive time:** This is the total time during which `target` itself is running. Time spent inside any call that it makes is left out of the caller's share.

A timestamp is a point in time, so a call that starts at 2 and ends at 5 lasts 3.

## Examples

Example 0 is from the source. Examples 1 to 3 are ours.

**Example 0:** The example from the source.

```
AB:start:0
CD:start:3
EF:start:5
EF:end:6
CD:end:8
AB:end:9
```

For the target `AB`, the source gives an inclusive time of 10 and an exclusive time of 4. It counts an end as covering its whole time unit, which is variant 2 below. Under the rule of the main problem, where a timestamp is a point in time, the result is `(9, 4)`.

**Example 1:** One function calls another.

```
main:start:0
parse:start:2
parse:end:5
main:end:9
```

| target | result | reason |
|---|---|---|
| `main` | `(9, 6)` | It is open from 0 to 9, and `parse` uses 3 of that time. |
| `parse` | `(3, 3)` | It calls nothing. |

**Example 2:** A function calls itself.

```
f:start:0
f:start:2
g:start:3
g:end:6
f:end:7
f:end:10
```

| target | result | reason |
|---|---|---|
| `f` | `(10, 7)` | The inner call lies inside the outer one, so its time is not added to the inclusive time again. Only `g` is left out of the exclusive time. |
| `g` | `(3, 3)` | It calls nothing. |

**Example 3:** The target is called twice, and the program is idle from 3 to 5.

```
a:start:0
a:end:3
b:start:5
a:start:6
a:end:8
b:end:9
```

| target | result | reason |
|---|---|---|
| `a` | `(5, 5)` | The two calls last 3 and 2. |
| `b` | `(4, 2)` | The call of `a` uses 2 of its 4. |
| `c` | `(0, 0)` | It never runs. |

## Constraints

The source states none. We choose these.

- The log has up to 200,000 lines, and calls may be nested 100,000 deep.
- Timestamps are integers of at least 0, written with the digits 0 to 9.
- A function id is any non-empty string. It may contain colons, as in `net::send:start:4`.
- A log that breaks a rule raises `ValueError`.

## Variants

Variant 2 and variant 5 come from the source. Variants 1, 3 and 4 are ours. All five are in the tests.

1. **Every call counts:** `target_times_every_call(logs, target)` adds the full length of each call of the target to the inclusive time, even when the call lies inside another call of the target. The exclusive time does not change. For `f` in example 2 the result is `(15, 7)`.
2. **Whole time units:** `target_times_whole_units(logs, target)` follows the LeetCode 636 rule. A start at `t` happens at the beginning of unit `t`, and an end at `t` happens at the end of unit `t`. A call from 2 to 5 lasts 4. In example 1 the result is `(10, 6)` for `main` and `(4, 4)` for `parse`.
3. **All functions at once:** `all_function_times(logs)` returns a dictionary from each function id in the log to its `(inclusive, exclusive)` pair, with the rules of the main problem.
4. **A program that is still running:** `target_times_so_far(logs, target, now)` accepts a log in which some calls have not ended. It counts them up to the time `now`. Take the lines `main:start:0`, `parse:start:2`, `parse:end:5`, `load:start:7` and `now = 12`. The result is `(12, 4)` for `main` and `(5, 5)` for `load`.
5. **Grandchildren stay with the target:** `target_times_keep_grandchildren(logs, target)` leaves less out of the exclusive time. A child is another function that the target calls directly. Only the time in which a child itself is running is left out. The time in which the functions further down are running stays in the target's exclusive time. The inclusive time does not change. Take the lines of example 0 and the target `AB`. `CD` itself runs from 3 to 5 and from 6 to 8, so the result is `(9, 5)`.

## Follow-ups

The source lists no follow-ups beyond the two open rules, which variants 2 and 5 cover. These are ours.

1. The program has many threads, and their lines are mixed in one file. What changes?
2. The log is far larger than memory. Does your method still work?
3. The process crashed or the logger dropped some lines. What do you report?
4. Many users ask about different target functions in the same log. What do you compute in advance?
5. The lines arrive slightly out of order. How do you repair them?
6. The team wants to know which callers make the target slow. What would you return?

## Assumptions

- **End rule:** The main problem uses `end - start`. A note on the source page says that this interview uses that rule, but the page's own example uses `end - start + 1`. The page does not settle the conflict, so variant 2 holds the other rule.
- **Called time:** The main problem leaves all called time out of the exclusive time. This agrees with the source example and with LeetCode 636. The source also says that only the first level of children is left out and that grandchildren still count. Read with a child's full length, that claim changes nothing, because a child's length already holds its grandchildren. Variant 5 is our reading under which the claim has an effect. It is not confirmed, and it does not give the source's exclusive time of 4.
- **Variant 5 and recursion:** A call that the target makes to itself is not a child. Its running time stays in the exclusive time. A function called directly by any call of the target is a child of that call.
- **Name:** The source calls the function `function_times`. This bank keeps the name `target_times`.
- **Recursion:** The inclusive time counts any moment once, however many calls of the target are open. The source does not settle this, so variant 1 holds the other rule.
- **Threads:** One thread wrote the log, so the call that started last ends first.
- **Ties:** Two lines may have the same timestamp, and their order in the log decides which came first. A call that starts and ends at the same timestamp has length 0 in the main problem and length 1 in variant 2.
- **Touching calls:** In the main problem, one call may end at `t` and the next may start at `t`. In variant 2 the unit `t` is already used by the first call, so a start at `t` after an end at `t` raises `ValueError`. Two nested calls may still end at the same `t`.
- **Idle time:** Time with no open call belongs to no function.
- **Unknown target:** A target that is not in the log gives `(0, 0)`. An empty log gives `(0, 0)` or an empty dictionary.
- **Ids:** Ids are compared exactly, so `"0"` and `"00"` differ. The last two colons separate the fields.
- **Broken lines:** A missing field, an empty id, an event other than `start` or `end`, a sign, a space or a non-ASCII digit in the timestamp raises `ValueError`. Lines carry no trailing newline.
- **Broken logs:** A timestamp smaller than the one before it, an end with no open call and an end that names the wrong function raise `ValueError`. A call left open at the end of the log also raises it, except in variant 4. The whole log is checked, including the parts that do not involve the target.
- **Time of the question:** In variant 4, `now` is an integer of at least 0 and is not earlier than the last line. Any other value raises `ValueError`, and so does a boolean.
- **Target value:** An empty or non-string target raises `ValueError`.
