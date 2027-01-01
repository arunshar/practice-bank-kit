# a104: Message latency from send and receive logs

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not given | **Round:** onsite coding | **Reported month:** May 2026 | **Difficulty:** easy | **Mentions:** 1

**Source:** a reported Amazon interview (May 2026). A full page was available. The task, the two file names, the three columns and Example 1 come from it. The function names, the limits, the other examples and most choices under Assumptions are mine.

## Problem

One machine writes `ComputeA-send.csv`, with a row for each message that it sends. Another machine writes `ComputeB-receive.csv`, with a row for each message that it receives. Every row has three columns:

```
message_type, id, synchronized_timestamp
```

- `message_type` is text.
- `id` is a whole number that goes up as messages are created.
- `synchronized_timestamp` is a whole number. The name says that the two machines share a clock.

The rows are not sorted by id. For every message that is in both files, print `message_type, id, latency`. The latency is the receive time minus the send time. A message that is in only one file is not printed.

Write these functions. Every `lines` argument is an iterable of text lines, such as a list or an open file.

- `read_log(lines)` yields one `LogRecord(message_type, message_id, timestamp)` for each data row, in file order. `message_id` and `timestamp` are integers.
- `message_latencies(send_lines, receive_lines)` returns a list with one `Latency(message_type, message_id, latency)` for every message that is in both logs. The list is sorted by id as a number, and then by message type.
- `format_latency(item)` returns the output line, such as `altitude, 0, 1`, with no line ending. The line is valid CSV when a space after a comma is skipped.
- `print_latencies(send_lines, receive_lines)` prints one such line per matched message and no header.

A broken row raises `ValueError`.

## Examples

**Example 1:** This example comes from the source. The send log is:

```
altitude, 0, 222
altitude, 2, 224
altitude, 1, 223
altitude, 3, 230
```

The receive log is:

```
altitude, 0, 223
altitude, 1, 225
altitude, 2, 226
```

The program prints:

```
altitude, 0, 1
altitude, 1, 2
altitude, 2, 2
```

Id 3 was sent and never received, so it is not printed.

**Example 2:** This one is mine. It has two message types and a header. The send log is:

```
message_type,id,synchronized_timestamp
order,1,100
refund,1,105
order,2,110
order,3,120
```

The receive log is:

```
message_type,id,synchronized_timestamp
order,2,150
order,1,130
refund,1,106
order,9,200
```

The program prints:

```
order, 1, 30
refund, 1, 1
order, 2, 40
```

**Example 3:** These cases are mine.

| Send rows | Receive rows | Printed | Reason |
|---|---|---|---|
| `order,1,100` and `order,1,90` | `order,1,140` and `order,1,125` | `order, 1, 35` | The earliest times are 90 and 125. |
| `order,1,100` | `order,1,97` | `order, 1, -3` | The value is kept even though it is negative. |
| `order,7,100` | `order,07,130` | `order, 7, 30` | Ids are numbers, so `7` and `07` are equal. |
| `"a,b",1,5` | `"a,b",1,5` | `"a,b", 1, 0` | The type is the text `a,b`. |

## Constraints

These limits are mine.

- Each log has 0 to $10^6$ data rows.
- Each row fits on one line.
- Ids and timestamps are zero or more and fit in 64 bits.
- Both logs use the same time unit.

## Variants

The source lists no variants. These three are mine.

1. **Unmatched messages:** `unmatched_messages(send_lines, receive_lines)` returns two lists of `(message_type, message_id)` pairs. The first list has messages that were sent and never received. The second has messages that were received and never sent. Each list has no repeats and follows the first appearance in its own log.
2. **Summary for each type:** `summarize_by_type(latencies, percent)` returns a list of `TypeSummary(message_type, count, smallest, largest, percentile)` sorted by type. The percentile is the value at position $\lceil \text{percent} \cdot n / 100 \rceil$, counted from 1, after the $n$ latencies of that type are sorted. `percent` is a whole number from 1 to 100.
3. **Sorted logs that do not fit in memory:** Both logs are already sorted by id as a number, and then by message type. `iter_sorted_latencies(send_lines, receive_lines)` yields the same matches in that order. It must not hold a whole log in memory. A log that is out of order raises `ValueError`.

## Follow-ups

The first and the last come from the source. The other five are mine.

1. Are ids unique within one message type, or across all types? Does your program depend on the answer?
2. The logs are 500 GB each and unsorted. How do you compute the latencies?
3. The events arrive as a live stream. How do you report latencies as they happen, and when do you give up on a message?
4. Some latencies are negative. What does that mean, and what do you do?
5. How should retries be counted if the team wants the latency of each delivery attempt?
6. One bad row now stops the whole report. How would you change that in production?
7. What does your program do with a message that was sent and never received, with a repeated id, and with a broken row?

## Assumptions

- **Id scope:** A message is identified by its type and its id together. This is correct whether ids are unique within a type or across all types.
- **Header:** The source does not say whether the files have one. A first non-blank row that reads `message_type, id, synchronized_timestamp` is skipped. Any other first row is data.
- **Spaces:** Spaces and tabs at the start and end of a field's text are removed. A field that contains a comma is wrapped in double quotes. Spaces may come before the opening quote, but a tab may not. The closing quote must be followed at once by a comma or the end of the line.
- **Output order:** The source example is in ascending id order, and it has one type. Across types, I sort by id and break ties by type, in Python string order.
- **Empty log:** A log with no lines, only blank lines, or only the header has no records.
- **Blank lines:** Lines with nothing but whitespace are skipped anywhere in the file.
- **Broken rows:** A row raises `ValueError` when it has the wrong number of fields, an empty type, broken quotes, or an id or timestamp with anything but the ASCII digits 0 to 9. The message gives the line number, and the first line is line 1.
- **When errors appear:** `read_log` and `iter_sorted_latencies` raise while the caller consumes them. All rows of both logs are checked, including rows that match nothing.
- **Exact text:** Message types keep their case and inner spaces.
- **Duplicate ids:** The source calls ids unique, but it also asks the candidate to discuss duplicates. The earliest timestamp counts in each log, and a repeated message is printed once.
- **Equal times:** A latency of 0 is a normal result and is printed.
- **Negative latency:** It is printed as it is.
- **Percent:** A `percent` outside 1 to 100, or one that is not an `int`, raises `ValueError`. An empty latency list gives an empty summary.
- **Sorted variant:** Repeats of one message sit next to each other, and their timestamps can be in any order.
