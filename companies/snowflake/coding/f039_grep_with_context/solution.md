# f039: Solution

The source is one listing card with one sentence and no examples. The rules here follow `grep`, so confirm them with the interviewer before you code.

**Clarifying questions:**

- Is the pattern plain text or a regular expression, and does case matter?
- Do I get one context number, or separate counts for the lines before and after?
- When two contexts overlap, should I merge them or repeat the lines?
- Should the output be plain lines, or should it have line numbers and separators?
- Does the document fit in memory, or should I read it as a stream?
- What should an empty pattern do?

**Brute force:** Find all the matches. For each line of the document, check whether any match is close enough to cover it. With $n$ lines and $k$ matches, this costs $O(nk)$ checks after the search, which is $O(n^2)$ when most lines match. A second simple idea adds every context index to a set and then sorts the set. That costs $O(k(b + a + 1))$ insertions for $b$ lines before and $a$ lines after, so it is slow when the counts are large.

**Optimal approach:** Scan the lines once, from top to bottom. Keep `next_free`, the index of the first line that has not been written yet. When line $i$ matches, its context runs from $i - b$ to $i + a$. Start writing at the larger of `next_free` and $i - b$, and stop at $i + a$ or at the last line. Then move `next_free` to the end of what you wrote.

The key insight is that the matches arrive in order and all contexts have the same shape. The start and the end of the context therefore never move backward. One number is enough to remember everything that was already written, and no set or sort is needed.

**Why it is optimal:** Take a one-character pattern and a document that does not contain it. An algorithm that skips some character cannot tell this document from one where that character is the pattern, and the two answers differ. So the worst case needs $\Omega(L)$ character reads, where $L$ is the total length of the document. The scan does $O(n)$ bookkeeping, one substring search for each line, and one list append for each output line. For a fixed pattern length this is $O(n + L)$, so it matches the bound up to the $O(1)$ cost of visiting each line.

**Complexity:** Let $m$ be the pattern length.

- **Time:** The bookkeeping and the output cost $O(n)$ together, because each line is written at most once. The search costs $O(L + m)$ with an algorithm such as KMP, if its table is built once. A simple substring search can cost $O(Lm)$ in the worst case. Python's `in` operator is usually close to linear, and its worst case depends on the Python version and the input sizes.
- **Space:** The base version uses $O(1)$ extra space beyond the output and the slice that is being copied.

**Variants:**

- **Block ranges:** `find_blocks` builds the range of each match and extends the last block when `first <= last_block_end + 1`. The `+ 1` joins blocks that only touch. The new end is never smaller than the old one, so no `max` is needed.
- **Stream:** `stream_context` keeps two things. `waiting` is a queue of at most $b$ recent lines that were not written. `after_left` counts the trailing lines that are still owed.
  - On a match, write the queue, write the match, and set `after_left` to $a$.
  - On another line, write it when `after_left` is positive, and otherwise put it in the queue. A full queue drops its oldest line.
  - A line is either written or queued, never both, so it cannot appear twice.
- **Printed report:** `grep_report` reads the stream records. It adds `--` when the line number jumps by more than one. We print no separator when both counts are 0. Some `grep` versions may treat an explicit `-C 0` differently, so ask if it matters.
- **Match options:** The options change only the yes or no test for one line. Build that test once, before the loop, so that the context logic stays the same. `casefold` turns the German sharp s into `ss`, which is why `STRASSE` finds it.
- **Separate blocks:** `context_per_match` slices the list for each match. The output can have $k(b + a + 1)$ lines, so its cost cannot be linear in $n$ in general.

**Follow-ups:**

1. **A file larger than memory:** Use the stream version. It holds at most $b$ waiting lines plus the current one. A one-pass program cannot keep less in general. If the next line matches, it must print the last $b$ lines exactly, so it needs enough memory to tell all their possible contents apart. One very long line can still be a problem, so set a maximum line length.
2. **A live log:** Print a match as soon as it arrives, and print a trailing line as soon as it arrives. A leading context line has to wait for a match, because before that nobody knows whether it belongs. Flush the output after each line. A generator gives this behavior, and the tests check that it does not read ahead.
3. **Many patterns:** Only the line test changes. For plain text patterns, build an Aho-Corasick automaton. It scans the text once for all patterns, in time linear in the text, the total pattern length and the number of reported matches. For a yes or no answer, stop at the first match in the line.
4. **Only the first k matches:** Stop testing after match $k$, write up to $a$ more lines, and stop reading. Agree on what happens when match $k + 1$ sits inside that trailing context. I would print it as a plain context line. For $k = 0$ there is nothing to print.
5. **Thousands of queries on one document:** Build an inverted index from each three-character piece to the sorted line numbers that contain it. Intersect the lists for the pieces of the pattern, and then check each candidate line with a real search. The check is needed because a line can hold all the pieces in the wrong places. Patterns shorter than three characters need a full scan. Merging the contexts then takes time linear in the number of matches, plus the output.
6. **Scanned text:**
   - For a phrase that breaks across lines, join the lines into one text and keep the start offset of each line. Join a line that ends in a hyphen with the next one, and keep the offset map correct. Search the joined text, and use binary search on the offsets to turn a match into its first and last line. The context then runs from $b$ lines above the first to $a$ lines below the last.
   - For wrong characters, allow a small edit distance. A dynamic program costs $O(Lm)$. Report such matches as approximate, because they can be wrong.
7. **Several workers:** Split the file at line boundaries. Each worker returns the match positions and the line count of its part. A prefix sum of the counts turns local line numbers into global ones. One final pass merges the contexts, so a context that crosses a split needs no special case. That pass can fetch the context lines through stored byte offsets.

**Pitfalls:**

- A negative start such as `lines[-1:3]` silently counts from the end of a Python list. Clip the start at 0.
- Removing duplicates by text is wrong, because two different lines can hold the same text. Track positions.
- A match inside the trailing context must reset the count to $a$. It must not be treated as a context line.
- Putting a trailing context line into the queue as well prints it twice when the next match arrives.
- Touching blocks need no separator, and one missing line does need one.
- `re.compile` does not always raise `re.error`. A huge repeat count raises `OverflowError`, and very deep nesting raises `RecursionError`.
- In Python, the checks inside a generator body run at the first `next()`. A small wrapper function makes the errors appear at the call.

**How to say it in the interview:**

1. "I will treat this like `grep` with context. I want to confirm plain text matching, separate counts before and after, and merged overlaps."
2. "Here is a small example with two matches whose contexts overlap, and here is the output I expect."
3. "The simple way checks every line against every match. That is quadratic when many lines match."
4. "The matches come in order, so I only need to remember the first line that I have not written. That gives one pass."
5. "Now I will code it and run it on a match at the first line, a match at the last line, overlapping contexts, touching contexts and no match."
6. "If the file does not fit in memory, I keep a queue of the last few unwritten lines and a counter for the trailing lines. I can code that version next."
