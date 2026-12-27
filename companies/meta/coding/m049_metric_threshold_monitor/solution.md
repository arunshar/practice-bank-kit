# m049 solution: Script that warns after repeated threshold breaches

**Clarifying questions:**

- Do the breaches have to be consecutive? The report says cumulative, so I use a running total.
- Is a value equal to the threshold a breach? I assume that it is not.
- What should happen to headers and short lines? I skip them, and `vmstat` can repeat its header during a long run.
- Does the script stop after the warning, or does it keep watching? The base problem stops.
- Where does the warning go, and does the exit status matter? I print to standard output and return 0.

**Brute force:** Read all lines into a list, pull out the column, count the breaches, and print if the count is at least $x$. For $C$ input characters this takes $O(C)$ time and $O(C)$ memory. At the stated limits the log can hold $10^{10}$ characters, so it does not fit in ordinary memory. It also fails on a live stream, because the read does not finish until the producer closes the pipe.

**Optimal approach:** Go through the lines one at a time and keep a single counter.

The key insight is that a past line matters only through whether it was a breach. The total of past breaches is therefore all the state that the rule needs, and each line can be dropped after use.

1. Read the settings from the flags, or from the first line when there are no flags. Reject bad values before reading any data.
2. Split the line at whitespace, and stop splitting after column $n$.
3. Skip the line if it has fewer than $n$ fields.
4. Convert field $n$ to a number, and skip the line if it is not one.
5. Add 1 to the counter if the value is strictly above the threshold.
6. When the counter reaches $x$, print the warning and return at once.

In the source example, both header lines are skipped because `---swap--` and `swpd` are not numbers. Then 101 makes the count 1, 99 leaves it alone, and 200 makes it 2. The script prints the warning on line 5 of the data.

**Why it is optimal:** The script stops at the earliest correct moment. Before breach number $x$ arrives, the stream could end right there, and then the correct output is empty. So no correct script can warn earlier.

It also cannot skip a line before that point. Suppose the lines hold exactly $x - 1$ breaches and a script never looks at one of the lines that is not a breach. Changing that line into a breach changes the correct output, and the script would not notice. So in the worst case every line must be examined, and the time is linear in the number of lines. This argument covers the time. I do not claim an exact minimum for memory.

**Complexity:** Let $C$ be the number of characters read, $L$ the longest line, and $x$ the count.

| Function | Time | Extra memory |
|---|---|---|
| `find_alert_line` | $O(C)$ | $O(L)$ |
| `find_streak_alert_line` | $O(C)$ | $O(L)$ |
| `find_recent_alert_line` | $O(C)$ | $O(L + x)$ |

These bounds treat one comparison of two numbers as linear in their length, and one counter update as constant time.

**Variants:**

1. **Settings on the first line:** I take one line from the input iterator and parse the settings from it. The same iterator then goes to the main loop, so the settings line is never treated as data.
2. **Short command:** I register `--col` as a second name for `--column`, and a missing `--count` means 1. A plain `vmstat` prints one report, and its values are averages since the last boot. A real watch therefore needs an interval, such as `vmstat 1`.
3. **Breaches in a row:** The counter goes back to 0 on a reading that is not a breach. A skipped line leaves the counter alone, because a repeated header says nothing about the metric.
4. **Recent readings only:** I number the readings and keep a queue with the numbers of recent breaches. After each new breach at reading $r$, I drop the numbers that are at most $r - w$, where $w$ is `recent`. The rule holds when the queue has $x$ entries. Only a breach can make the rule become true, so I check it only then. Each reading number enters and leaves the queue at most once.

**Follow-ups:**

1. **How would you test it?** I keep the rule in a function that takes any iterable of lines, so most tests need no process or file. I test an equal value, a short line, a header, a blank line, one breach too few and breaches that are far apart. One test uses a generator that raises an error if the code reads past the deciding line. I run `main` with in-memory streams for the flags, the first-line form and the usage errors. A random test compares the results with a brute force that checks every prefix.
2. **Where can the delay come from?** The producer is the first suspect, because many programs buffer output in blocks when they write to a pipe. On Linux, `stdbuf -oL` can switch a program that uses C standard output to line buffering. My script could also cause a delay if it called `read()` or `readlines()`, because both wait for the end of the stream. My own output is flushed right after the print.
3. **How would you keep watching?** I would warn once and then stay quiet until the metric recovers. Recovery could mean $k$ readings in a row at or below a lower threshold. The gap between the two thresholds stops repeated warnings when a value moves around the limit. A minimum time between warnings is a simpler option.
4. **How would you use a column name?** I would look for a header line that contains the name and take the position from it. `vmstat` prints two header lines, and the second one has the names. If the header repeats, I read the position again. If data arrives before any header, I would report an error, because guessing a column is worse.
5. **How would you watch many columns or machines?** On one machine I keep one counter for each pair of column and threshold, and I split each line once. For many machines, each host should run a small agent that sends its readings to a central metrics system. The alert rules then live in that system. This also lets me notice a host that has gone silent, which a local script cannot report.
6. **What should the exit status be?** I return 0 in both normal cases and 2 for bad settings. If a shell script must react to the warning, a separate status for "warning fired" is useful. I would agree on that value with the caller, because some job runners treat every nonzero status as a crash.

**Pitfalls:**

- Column $n$ is at index $n - 1$. A column of 0 would silently read the last field, so it must be rejected.
- A plain `float` call accepts `nan`, `inf` and `1_000`. The value `inf` would count as a breach. A `nan` threshold would silence the script, because every comparison with it is false.
- A `float` also rounds large integers. Byte counters above $2^{53}$ can compare as equal when they differ, so I use `Decimal`. In an interview, `float` is a fair first choice if you say this out loud.
- The code must skip a bad line and continue. A `break` or an uncaught `ValueError` on the header ends the run before any data.
- One undecodable byte can crash a text stream, so the real script reads standard input with `errors="replace"`.
- Older versions of `argparse` can read `--threshold -1e3` as an unknown option. The form `--threshold=-1e3` avoids the problem.
- Printing the parsed `Decimal` turns `1e3` into `1E+3` and `0.0000001` into `1E-7`. The script prints the original text to avoid this.
- After the script exits, the producer gets a broken pipe on its next write. That is the normal end of a pipeline.

**Difference from the source's answer:** The source's own solution prints nothing when the settings line does not have three fields, or when its column or count is not positive. If any flag is given, it requires all three. I report bad settings on standard error, because a monitor that quietly does nothing is dangerous. I let the count default to 1, because the candidate's own command leaves it out. That solution also prints a threshold of `100.0` as `100`, and mine prints the text that the user typed. The source example gives the same output with both.

**How to say it in the interview:**

1. "I will confirm the rule first. The count is cumulative, the comparison is strict, and headers and short lines are skipped."
2. "I will put the rule in a function that takes an iterable of lines, so I can test it without a pipe."
3. "I read one line at a time and keep only a counter, so memory does not grow with the stream."
4. "I return as soon as the count reaches x, because a live stream may never end."
5. "Now I write main. It parses the arguments, rejects a column or count below 1, passes in standard input and flushes the warning."
6. "I will trace the sample, then an equal value, a header and a short line. After that I can add a recent-readings rule if you want one."
