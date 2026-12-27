# k015: Parse a log file and group entries by thread

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** not tagged, treated as SWE | **Level:** not tagged | **Round:** not tagged, listed under general coding | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Coinbase interview (May 2026). Only a title and three keywords were available. They say to parse strings, group by thread id and sort by time. The line format, the function names, the rules, the limits and all the examples below were written for this bank.

## Problem

A program runs several threads, and all of them write to one log file. The lines of different threads are mixed together, and some lines reach the file out of time order. You want to read what each thread did, step by step.

The interviewer may give no line format, so ask for one. This bank uses the following format, with exactly one space between neighboring parts:

```text
YYYY-MM-DDTHH:MM:SS.mmmZ [thread id] LEVEL message
```

- The timestamp is a real UTC date and time with exactly three digits for the milliseconds.
- The thread id is any text of at least one character without square brackets.
- The level is one or more capital letters from A to Z.
- The message is the rest of the line. It may hold spaces and brackets, and it may be empty.

Write `parse_line(line)`. It returns a `LogEntry(timestamp, thread_id, level, message)` with four strings, or `None` for a line that does not follow the format.

Write `group_by_thread(lines)`. It returns a list of `ThreadGroup(thread_id, entries)`, with one group for each thread id. The entries of a group go from the earliest to the latest. The group that holds the earliest entry comes first. Lines that are not valid are left out.

Also write `bad_line_numbers(lines)`, which returns the 1-based numbers of the damaged lines, so that nothing disappears without a trace.

## Examples

All of these examples were written for this bank, because the source shows none.

**Example 1:** The log has six valid lines and one damaged line.

```text
2026-05-01T10:00:00.250Z [worker-2] INFO load wallet 17
2026-05-01T10:00:00.100Z [main] INFO start
2026-05-01T10:00:00.900Z [worker-1] ERROR price feed timed out
2026-05-01T10:00:00.200Z [worker-1] INFO connect to price feed
connection reset by peer
2026-05-01T10:00:01.000Z [main] INFO stop
2026-05-01T10:00:00.250Z [worker-2] WARN wallet 17 is locked
```

`group_by_thread` returns three groups, and this table shows only the messages:

| Thread id | Messages in order |
|---|---|
| main | start, stop |
| worker-1 | connect to price feed, price feed timed out |
| worker-2 | load wallet 17, wallet 17 is locked |

`bad_line_numbers` returns `[5]`.

**Example 2:** All three lines have the same timestamp. In file order they are thread `b` with message `z`, thread `a` with message `m`, and thread `b` with message `c`. The result is `b: z, c` and then `a: m`.

**Example 3:** An empty log gives `[]`. A log with only blank or damaged lines also gives `[]`.

## Constraints

The source gives no limits. These were written for this bank.

- The log has up to $10^6$ lines, and each line has up to 1,000 characters.
- The number of threads can be anything from 1 to the number of lines.
- The parsed entries fit in memory in the base problem.

## Variants

The source reports none. These three were written for this bank.

1. **Stack traces:** A message may continue on the following lines, as a stack trace does. Write `group_with_continuations(lines)`, in which a line that is not valid belongs to the valid line above it in the file. Its text is added to that message after a newline character.
   **Example 4:** The valid line `failed` is followed by the three lines `"  at pay()"`, `""` and `"  at main()"`. The message becomes `"failed\n  at pay()\n\n  at main()"`.
2. **Time range:** Write `group_between(lines, start, end)`, which keeps only entries with `start <= timestamp < end`.
   **Example 5:** On the log of example 1, the range from `10:00:00.200` to `10:00:00.900` keeps one entry of `worker-1` and two of `worker-2`. The entry at `.900` is out.
3. **Time zones:** Servers in different places write local times. A timestamp may now end in `Z` or in an offset such as `+02:00`. Write `group_with_offsets(lines)`.
   **Example 6:** Thread `a` writes at `12:00:00.000+02:00`, `06:30:00.000-04:00` and `10:15:00.000Z` on the same day. The correct order is the first, the third and then the second.

## Follow-ups

The source reports none. These five were written for this bank.

1. **Stuck threads:** Which thread went silent for the longest time? Write `longest_gaps(lines)`, which returns the longest silence of each thread in milliseconds.
2. **Many files:** Each server gives you its own file, and each file is already in time order. Write `merge_sources(sources)`, which yields all entries in time order without loading the files in full.
3. **Live stream:** Lines arrive without end, and a line can be a little late. Write `LiveLog(max_late_ms)` with `add(line)` and `finish()`, which hand out the entries in time order as early as is safe.
4. **A file larger than memory:** The log is 500 GB and is not sorted. How do you produce the same result?
5. **Id clashes:** Two servers both have a thread called `worker-1`, or one server restarts and uses the id again. What changes?

## Assumptions

- **Equal times:** Entries with equal timestamps keep their file order. When two groups start at the same time, the group whose first entry is higher in the file comes first.
- **Thread ids:** An id is text. The ids `7` and `07` differ, and so do `A` and `a`. Spaces inside the brackets are part of the id.
- **Repeated lines:** Two equal lines are two entries, and both are kept.
- **Line ends:** One `\n` or `\r\n` at the end of a line is removed. All other spaces in the message are kept.
- **Empty message:** A line may stop right after the level, with or without one space. Its message is the empty string.
- **Spacing:** A space before the timestamp, or a second space before the thread id or the level, makes the line damaged.
- **Timestamps:** Only the ten ASCII digits count. The seconds go from 00 to 59, so a leap second is damaged. The base format accepts only `Z`.
- **Blank lines:** They are ignored in the base problem, and `bad_line_numbers` does not list them. In `group_with_continuations` they are kept as part of the message.
- **Lost continuations:** A continuation line above the first valid line has no owner, so it is dropped.
- **Range:** The start is included and the end is excluded. Equal bounds give `[]`. A start after the end, or a bound that is not a valid base timestamp, raises `ValueError`.
- **Offsets:** The hours go from 00 to 23 and the minutes from 00 to 59. The entry keeps the timestamp text of its line.
- **Silence:** It is measured between two neighboring entries of one thread. A thread with one entry has the value 0.
- **Merging:** For equal times, the source that was given first comes first. A source that goes back in time raises `ValueError` when that line is read.
- **Late lines:** A line that is exactly `max_late_ms` older than the newest line is still in time. An older one is left out and counted in `too_late`. A negative or non-integer limit raises `ValueError`, and so does `add` after `finish`.
- **Wrong argument:** One long string in place of a list of lines raises `ValueError`.
