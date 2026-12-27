# p033: Solution

**Clarifying questions:**

- What separates the fields, and is a doubled space an error?
- Which timestamp format and time zone should I expect? Must the date be real?
- Are leading zeros allowed in an octet? Can IPv6 addresses appear?
- Does the failure percentage divide by all lines or only by valid lines?
- What should I print when no line is valid, and how should I round?
- Should an invalid line be skipped silently, counted or raised as an error?

The reported prompt was short, so these questions decide most of the behavior.

**Brute force:** Parse every line into a list of records. Then scan the list once for each metric. With $L$ total characters and $n$ lines, this takes $O(L)$ time and $O(L)$ extra space. The time is already linear, so only the memory can improve.

**Optimal approach:** The key insight is that a line is either fully valid or worth nothing, and the four outputs depend only on three counters. So the program checks one line, updates the counters and forgets the line.

1. Split the line on a single space and require exactly four pieces. A doubled space produces an empty piece, so the count becomes wrong and the line is rejected.
2. Check each field with its own small function. Each function can then be tested alone.
3. For the timestamp, check the shape first and the calendar second. A full-match pattern enforces the zero padding, and the `datetime` constructor rejects dates such as 30 February.
4. Add 1 to the total, and add 1 to the 4xx or 5xx counter when the status is in that range.
5. Compute the percentage once at the end. With $f$ failures in $t$ requests, the value in hundredths of a percent is $\lfloor (2 \cdot 10000 f + t) / (2t) \rfloor$. This is the exact ratio $10000f/t$ rounded to the nearest integer, with a half going up.

**Why it is optimal:** Any correct deterministic program must read all $L$ characters in the worst case. Take an input in which every line is valid, and suppose the program skips one character of a line. If the character is inside a field, replace it with a space, and the line now has five pieces. If it is a separator, replace it with `x`, and the line now has three pieces. The line becomes invalid in both cases, so the correct total drops by 1. The program would print its old answer, which is wrong. The time bound is therefore $\Omega(L)$, and this solution matches it.

**Complexity:** The time is $O(L)$, which is at most about $10^8$ characters under the limits. `summarize_logs` keeps three counters and one line of at most $m$ characters, so its extra space is $O(m)$ when the lines arrive as a stream. The `solve` wrapper takes the whole text as one string, so it uses $O(L)$ space.

**Variants:**

- **Short version:** Agree on the format first, and then use the same code. If the interviewer has no strict format in mind, state the rules you chose and keep each rule in its own function so that it is easy to change.

**Follow-ups:**

1. **A file larger than memory:** `summarize_logs` accepts any iterable and reads it once. Pass it the open file with the line ending removed from each line. Memory then depends only on the longest line.
2. **Logs on many machines:** Each machine sends its three counts, and `merge_metrics` adds them. The percentage is computed after the merge. Averaging the percentages is wrong when the machines have different traffic. For example, 1 failure in 1 request and 0 failures in 3 requests give 25 percent together, while the average of the two percentages is 50. A retry can deliver the same counts twice, so each shard needs an id.
3. **Metrics for each URL:** `metrics_by_target` keeps one row of counters per distinct URL. The memory grows with the number of distinct URLs. In production I would group by route template, because `/users/1` and `/users/2` are the same endpoint and raw paths can grow without limit.
4. **The last five minutes, live:** Keep one bucket of counters per second in a ring of 300 buckets, and store the second that each bucket belongs to. Clear a bucket when a new second reuses it, and add up the current buckets for a query. I would bucket by the log's own timestamp, and agree on how late a line may arrive before it is dropped.
5. **Many invalid lines:** Return a count per rejection reason and keep a few sample lines. A sudden rise in invalid lines often means that a format changed, and a silent skip would hide real failures. I would show the invalid share next to the failure percentage and alert on it.
6. **IPv6 or quoted fields:** IPv6 changes only the address check, and Python's `ipaddress` module can parse both address families. Quoted fields break the split on spaces. I would then use a small scanner that tracks whether it is inside quotes, or one anchored pattern for the agreed format.

**Pitfalls:**

- `split()` with no argument accepts repeated spaces, tabs and outer spaces. The source page's own solution uses it, so that code accepts lines that its one-space rule forbids. Use `split(" ")`.
- `strptime` alone is too loose. On Python 3.14 it accepted `2026-7-1T1:2:3Z`, a lowercase `t` and `z`, and a non-ASCII digit in the year.
- `str.isdigit` is true for characters such as a superscript two, and `int` then raises an error. One such status would crash the source page's solution.
- A pattern that ends in `$` also matches before a final newline. Use `fullmatch`.
- `splitlines()` also breaks at a form feed and at several other characters. Split on the newline only.
- Float formatting does not follow one clear tie rule. In Python, `f"{100 / 800:.2f}"` gives `0.12`, and `f"{100 / 20000:.2f}"` gives `0.01`. The source page prints this way, so its output differs from this bank on some exact halves. Ask which rule the tests expect.
- A zero total needs its own branch before the division.

**How to say it in the interview:**

1. "I will confirm the format first: the separator, the timestamp form, leading zeros, and what the percentage divides by."
2. "Each line is either fully valid or ignored, so I only need three counters and one pass."
3. "I will write one small check per field, and then one function that parses a line or returns None."
4. "For the timestamp I check the shape and then the calendar, because neither check is enough alone."
5. "The time is linear in the input size, and a stream needs memory for one line only."
6. "Now I will test a doubled space, 29 February, status 399 against 400, and an input with no valid line."
