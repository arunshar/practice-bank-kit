# s124: Sort a CSV file that is larger than memory by one column

**Metadata:** kind: system-design | topic: ML system design | roles: Software Engineer | level: Principal position, exact level not confirmed | round: first round of a two-day virtual onsite, behavioral plus design | reported month: Jun 2026 | mentions: 1

**Source:** a reported Microsoft interview (Jun 2026). The candidate confirms only the core task, which is to sort a huge CSV file by one column. The practice write-up adds the list of areas to cover, and nobody confirms that the interviewer asked for each one. The hints were not available.

## Problem

You receive one CSV file that is far larger than the memory of a single machine. The caller names one column. Design a system that puts all the rows of the file in order by that column and writes the result as a new CSV file. The order must hold across the whole output, so sorted pieces alone are not enough.

The practice write-up expects the design to cover these areas:

- **Reading:** Explain how the system reads the file, splits it and processes the pieces.
- **Sorting:** Explain how the sort works when only a small part of the data fits in memory.
- **Merging:** Explain how the intermediate results become one ordered result.
- **CSV details:** Explain the treatment of parsing, quoted fields, null values and different data types.
- **Performance and reliability:** Explain how the job becomes faster and how it survives failures.
- **Growth:** Explain how the design moves to several machines when the data grows further.

## Examples

The source shows no examples.

This small file was written for practice, and the answer uses it. The sort column is `amount`, an integer, in ascending order with nulls last.

```text
input:
id,amount,note
1,10,first
2,,"no amount, yet"
3,9,"two
lines"
4,10,"said ""hi"""
5,-3,last

output:
id,amount,note
5,-3,last
3,9,"two
lines"
1,10,first
4,10,"said ""hi"""
2,,"no amount, yet"
```

The file has five data rows on six data lines. Rows 1 and 4 tie, and they keep their input order. A sort by text would wrongly place 10 before 9.

## Constraints

- The file is much larger than the memory of one machine.
- The output is one new CSV file in global order by the chosen column.
- The source gives no numbers for file size, memory, row size or time limit. You must propose them.

## Variants

- The Citadel bank has a coding form (c026) that sorts more integers than memory can hold. It has fixed-size values, so it skips parsing, nulls, types and row overhead.

## Follow-ups

The write-up includes one follow-up:

1. How do you scale to several machines if the data grows?

These are practice questions that fit the prompt:

2. Why not load the file into a database and page through the rows in order?
3. What changes when there are more sorted runs than the process can open?
4. One value fills 30% of the column. What happens to the distributed version?
5. How do several workers split a CSV file when a quoted field can contain a newline?
6. The job dies during the final merge. What does the reader see, and what can you reuse?
7. How do you prove that the output is correct?
8. What changes if the caller needs only the first 1,000 rows?
9. What changes if rows are very wide and the key is small?
10. The same file must be sorted by many different columns. What would you build?

## Assumptions

- **Size:** The base case is a 1 TB file with rows of about 200 bytes. The growth case is 100 TB.
- **Machine:** One worker has 16 cores, 64 GB of memory, 4 TB of local NVMe disk and a 10 Gb/s network link. The sort may use 32 GB of that memory.
- **Goal:** This is a batch job. Throughput and correctness matter, and nobody waits for a fast first row.
- **Format:** The file is UTF-8 with a header row, a comma delimiter, double quotes, and a doubled quote as the escape. Fields may contain commas and newlines inside quotes. Other dialects are job settings.
- **Type:** The caller states the column type. The system does not guess it, because a guess from the first rows can fail later.
- **Nulls:** An empty field without quotes is null. A quoted empty field is an empty string for a text column. Nulls go last by default, in both directions, and the caller can change this.
- **Text order:** Text sorts by its UTF-8 bytes by default. A language-aware order is an option.
- **Ties:** Rows with equal keys keep their input order, so the same input always gives the same output.
- **Bad rows:** A row that does not parse stops the job by default. The caller can choose to send bad rows to a separate file, up to a limit.
- **Row content:** The output keeps the original bytes of each row and adds a missing final newline. The system never rewrites values.
- **Input:** The input does not change while the job runs. The job records the file version and fails if it changes.
