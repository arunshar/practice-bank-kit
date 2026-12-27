# l048: AI Coding: log processing by priority and time window in an existing codebase

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE, infrastructure. **Level:** Senior. **Round:** onsite AI Coding, with an assistant allowed. **Reported month:** Oct 2026. **Mentions:** 1. The same question also appears in the trends report.

**Source:** a reported LinkedIn interview (Oct 2026). Only a short summary was available. It says that the prompt was long, that the code was spread over several files, and that there were about three parts: sort the logs into ordered priority levels, write tests, and return the logs in the time window that matches a given time. It does not show the levels, the files, the window rule or any example. This bank made up the code, the level names, the signatures, the examples and the constraints below.

## Problem

You join a small project that reads log lines. Three files already exist and work. Read them first, and do not change their behavior.

```python
# models.py
PRIORITY_ORDER = ("FATAL", "ERROR", "WARN", "INFO", "DEBUG")   # most urgent first

@dataclass(frozen=True)
class LogRecord:
    timestamp: int      # whole seconds
    priority: str
    service: str
    message: str
```

```python
# parser.py
def parse_line(line: str) -> LogRecord:
    parts = line.strip().split("|", 3)
    if len(parts) != 4:
        raise ValueError("a log line needs four fields")
    stamp, priority, service, message = (part.strip() for part in parts)
    if not (stamp.isascii() and stamp.isdigit()):
        raise ValueError("the timestamp must be a whole number of seconds")
    priority = priority.upper()
    if priority not in PRIORITY_ORDER:
        raise ValueError(f"unknown priority {priority!r}")
    return LogRecord(int(stamp), priority, service, message)

def parse_log(text: str) -> list[LogRecord]:
    return [parse_line(line) for line in text.splitlines() if line.strip()]
```

```python
# report.py
def format_record(record: LogRecord) -> str:
    return f"{record.timestamp}|{record.priority}|{record.service}|{record.message}"
```

For practice, all of this code sits in one module next to the functions that you write. Records may arrive in any time order, and other code may build a `LogRecord` without the parser.

**Part 1:** Write `group_by_priority(records)`. It returns a dictionary from each priority level to the list of its records. The keys follow `PRIORITY_ORDER`, and a level without records has an empty list. Each list is in time order, and records with equal timestamps keep their input order.

**Part 2:** Write the tests for Part 1 as a function, `check_grouping(group)`. It receives any function that claims to do Part 1. It returns `True` when that function obeys every rule of Part 1 and `False` when it breaks one. The bank runs your checks against correct functions and against many broken ones.

**Part 3:** Write `logs_in_window(records, at, window_seconds)`. Time is cut into fixed windows of `window_seconds` seconds, and the first window starts at time 0. The function returns the records in the window that contains the time `at`. They are in time order, and equal timestamps keep their input order.

## Examples

The source shows no examples. Every example here is ours. Examples 1, 3, 4, 5 and 6 use this log.

```text
100|INFO|web|request started
130|error|db|connection lost
60|WARN|web|slow response
119|DEBUG|api|cache miss
120|INFO|api|retry 1|2
130|ERROR|api|request failed
179|FATAL|db|disk full
180|INFO|web|request started
```

**Example 1:** `group_by_priority(parse_log(text))` returns these groups, in this key order.

| level | timestamps | messages |
|---|---|---|
| FATAL | 179 | disk full |
| ERROR | 130, 130 | connection lost, request failed |
| WARN | 60 | slow response |
| INFO | 100, 120, 180 | request started, retry 1\|2, request started |
| DEBUG | 119 | cache miss |

**Example 2:** `group_by_priority([])` returns all five levels, each with an empty list.

**Example 3:** The windows are 60 seconds long.

| `at` | window | timestamps returned |
|---|---|---|
| 59 | 0 to 59 | none |
| 119 | 60 to 119 | 60, 100, 119 |
| 120, 150 or 179 | 120 to 179 | 120, 130, 130, 179 |
| 180 | 180 to 239 | 180 |

## Constraints

The source states none. We choose these.

- There are up to 200,000 records.
- Timestamps and `at` are integers of at least 0, and `window_seconds` is an integer of at least 1.
- A bad time, a bad window length or a record with a bad timestamp or priority raises `ValueError`.
- The functions do not change the input list or the existing code.

## Variants

The source shows no variants. These three are ours, and all are in the tests.

1. **Trailing window:** `logs_in_trailing_window(records, at, window_seconds)` returns the records of the last `window_seconds` seconds up to `at`. A record at time `t` counts when `at - window_seconds < t <= at`. **Example 4:** With `at = 160` and 60 seconds, the timestamps are 119, 120, 130, 130. With `at = 159`, the record at 100 also counts.
2. **One window length per level:** `logs_in_priority_windows(records, at, seconds_by_priority)` returns the groups of Part 1, but each level keeps only the records of its own trailing window. **Example 5:** With `at = 180` and the lengths FATAL 3600, ERROR 600, WARN 60, INFO 60 and DEBUG 10, the result keeps FATAL 179, both ERROR records and INFO 180. WARN and DEBUG are empty.
3. **Many questions on a growing log:** Build `LogArchive(window_seconds)`. The method `add(record)` stores one record, and records may arrive late. The method `window(at, least_urgent="DEBUG")` returns the records in the fixed window of `at` whose level is at least as urgent as `least_urgent`. **Example 6:** On the log above with 60 seconds, `window(150, "ERROR")` returns the timestamps 130, 130, 179.

## Follow-ups

The report advises practice with follow-up questions, but it lists none. These are ours.

1. How would you plan this task before you ask the assistant for any code?
2. How do you know that the code from the assistant is correct?
3. The log is too large for memory. How do you answer Part 1 and Part 3?
4. Several threads add records while others ask for windows. What changes?
5. The team wants a new level, `CRITICAL`, between `FATAL` and `ERROR`. What must change?
6. The archive runs for months. How do you keep its memory bounded?

## Assumptions

- **Levels:** The five names and their order come from this bank. `PRIORITY_ORDER` is the only place that defines them.
- **Letter case:** The parser accepts any case and stores upper case. The new functions compare exactly, so a record built by hand with `"error"` raises `ValueError`.
- **Key order:** The order of the dictionary keys is part of the result, and the tests check it.
- **Fixed window edge:** The window of `at` starts at the last multiple of `window_seconds` that is not after `at`. It holds its start and does not hold its end.
- **Trailing window edge:** A record at `at` counts, and a record at `at - window_seconds` does not. A window may reach back before time 0.
- **Ties:** Equal timestamps keep input order. In `LogArchive` they keep the order of the `add` calls.
- **Repeats:** Two equal records are two events, and both stay in the result.
- **Validation:** Every record is checked, including records outside the window. A boolean or a float is not a valid time.
- **Per-level lengths:** `seconds_by_priority` must hold exactly the five levels. A missing or extra key raises `ValueError`.
- **Rejected calls:** A rejected `add` leaves the archive unchanged.
- **Results:** Each returned list is new, so the caller may change it.
- **Part 2:** `check_grouping` returns `False` when the given function raises an error that Part 1 does not ask for. It does not need to stop a function that never returns.
