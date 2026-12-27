# v003 solution: Host log key-value parser

**Clarifying questions:**

- What should happen to a malformed line: raise, skip or return a partial record?
- Which escapes exist besides `\"`? Is `\\` an escaped backslash?
- Can a key repeat, and can a key be called `timestamp`?
- Should the function take a path or any iterable of lines?
- Is there a maximum line length, and what encoding does the device write?

**Brute force:** Read the whole file, split it into lines, and keep cutting the front off each line as you consume pairs. The file needs $O(F)$ memory for $F$ bytes, which breaks the multi-gigabyte requirement. Cutting the front off copies the rest of the line each time, so a line of length $L$ with $k$ pairs costs $O(Lk)$, up to $O(L^2)$. Splitting on whitespace is not even correct, because quoted values and the spaced timestamp contain spaces.

**Optimal approach:** Iterate over the file object, which hands out one line at a time. Parse each line in one left-to-right pass with an index that only moves forward. The key insight is that the character in front of you and your current state decide what happens next.

1. Match the timestamp first with an anchored pattern, so its inner space never acts as a separator.
2. Skip spaces and tabs.
3. Read key characters, then require `=`.
4. If the next character is a quote, read until an unescaped quote and undo the escapes on the way. Otherwise read until a space or a tab.
5. Store the pair and return to step 2.

`parse_line` does this with a character scanner. `parse_line_alternative` uses one anchored pattern per pair. Two details matter in that version. The quoted branch is written as `[^"\\]*(?:\\.[^"\\]*)*`, so each character can match in only one way. The unquoted branch starts with `(?!")`, so an open quote cannot fall through and become an unquoted value. The pattern suggested in the source lacks that guard.

**Why it is optimal:** A parser must read every character in the worst case, because each character of a long value appears in the output. The output alone can have size proportional to $L$, so no parser can beat $\Omega(L)$ time per line. A generator needs to hold only the current line and its record.

**Complexity:**

- Time is $O(L)$ per line and $O(F)$ for the file.
- Memory is $O(L_{\max})$, where $L_{\max}$ is the longest line. It does not depend on the number of lines.

**Variants:** No variants are reported. The regular expression version is a practice exercise from the source. It is shorter and usually faster in CPython, because the matching runs in C. The scanner is longer, but it can report the exact column and makes each rule visible. I have not timed the two versions here.

**Follow-ups:**

- **Why is memory bounded?** The file object reads fixed-size blocks and cuts lines from its buffer. The generator pauses at `yield`, so it asks for the next line only when the caller asks for the next record. The bound covers one buffer, one line and one dict. It breaks if the caller does `list(parse_log(path))`, because then the caller holds every record.
- **Malformed lines in production:** I would not raise and lose the rest of a long job. I would count bad lines, write them with their line numbers to a dead-letter file, and alert when the bad fraction passes a threshold. The default in this code raises, because a silent skip hides bugs during development.
- **A line of several gigabytes:** Line iteration would load all of it. I would read with `handle.readline(limit)`, treat a chunk that reaches the limit without a newline as malformed, and discard chunks until the next newline.
- **Faster parsing:** Parsing is CPU work, so threads in CPython with the global interpreter lock would not help much. I would split the file into byte ranges, move each boundary to the next newline, and give each range to a process. Output order then needs a merge by range number. This split is safe if a record never contains a raw newline, which the format description implies.
- **A file that is still being written:** The reader must not parse a half line. I would keep a buffer, emit only text that ends in a newline, and remember the byte offset so a restart can resume. Log rotation needs a check of the file identity (the inode) and of a shrinking size.

**Practice suggestions from the source:**

- In 20 minutes, write a one-pass character scanner and run it on the three examples.
- In 10 minutes, write the regular expression version and compare the two.

**Pitfalls:**

- `line.split()` breaks quoted values and the spaced timestamp.
- A pattern such as `"(.*?)"` stops at the first escaped quote.
- Replacing `\"` and then `\\` in two separate passes can misread a value that ends in a backslash. Undo escapes in one left-to-right pass.
- An open quote must be an error, and it must not turn into an unquoted value.
- `\d` and `str.isdigit` accept non-ASCII digits.
- `readlines()` and `read().split("\n")` load the whole file.
- Text mode treats a lone CR as a line end by default, so the code opens the file with `newline="\n"`.
- A generator raises on the first `next`, not when it is created. A wrong path or a wrong `on_error` shows up late.

**How to say it in the interview:**

1. "I will confirm the line format, the escapes, and what to do with a malformed line."
2. "Splitting on spaces fails here, so I will match the timestamp first and then scan the pairs."
3. "I will write `parse_line` as a pure function, so I can test it without a file."
4. "The generator loops over the file object, so memory holds one line and one record."
5. "I will run the three examples, then an empty value, an open quote and a trailing backslash."
6. "Each line costs linear time. For more speed I would split the file on newline boundaries across processes."
