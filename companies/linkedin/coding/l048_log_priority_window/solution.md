# l048: solution

Only a short summary of this question was available. The existing code, the level names and the window rules come from this bank, so there is no source example to check. In a real round, read the given files and ask the questions below before you rely on these choices.

**Clarifying questions:**

- What are the levels, and which end is the most urgent? Here `PRIORITY_ORDER` lists the most urgent level first.
- Should a level without logs appear in the result? We say yes, with an empty list.
- What order do logs have inside a group? We use time order, and ties keep input order.
- What does "the matching time window" mean? It can be a fixed block of time that contains the given time, or the last $w$ seconds before it. Part 3 uses the fixed block, and Variant 1 uses the other reading.
- Which ends of the window count? The fixed window is $[s, s + w)$.
- Are the logs already sorted by time? We say no.
- May I change the existing files, and which test framework does the project use?

**Brute force:** For Part 1, scan the whole list once per level and pick the earliest remaining record again and again. With $n$ records this takes $O(n^2)$ time in the worst case. For Part 3, step through the windows from time 0 until one contains `at`, and then test each record. The stepping alone takes $O(at / w)$ time.

**Optimal approach:** Both parts are one scan, followed by a stable sort of what the scan kept.

1. **Part 1:** Create the dictionary with all five keys in `PRIORITY_ORDER` before reading any record. This one step fixes both the key order and the empty levels. Append each record to its level, and then sort each list by timestamp only.
2. **Part 3:** The window start is `at - at % window_seconds`, so no stepping is needed. Keep a record when `start <= timestamp < start + window_seconds`, and sort the kept records by timestamp.

The key insight is that a stable sort never swaps records with equal keys. Python's `list.sort` is stable, so sorting by timestamp alone gives the tie rule for free. If the message or the service enters the sort key, ties move out of input order.

**Part 2, the tests:** Each rule of Part 1 needs an input on which a function that breaks the rule gives a different answer. I use an empty list, a single record, one mixed list and six bad records. The mixed list has out-of-order times, and one of them is 10, which sorts before 5 as text. It also has a tie whose input order matches no sorted order of its text, and one record that appears twice. Each bad record goes first, in the middle and last, because a broken function may check only one end of the list. `check_grouping` also compares the key order separately, because two Python dictionaries with the same items are equal in any key order. Finally, it checks that the input list did not change.

**Why it is optimal:** The input has no known order, so any correct function must look at every record. If it skipped one, that record could belong in the result or could be invalid, and the function could not tell. This gives $\Omega(n)$ time for both parts. The scan matches that bound. The sort adds $O(k \log k)$ for $k$ kept records, and a method that only compares timestamps needs $\Omega(k \log k)$ comparisons in the worst case. Integer timestamps in a short window also allow a counting sort in $O(k + w)$ time, but it is rarely worth the extra code.

**Complexity:**

| function | time | extra space |
|---|---|---|
| `group_by_priority` | $O(n \log n)$ worst case, $O(n)$ when the input is already in time order | $O(n)$ |
| `logs_in_window` | $O(n + k \log k)$ | $O(k)$ |
| `logs_in_trailing_window` | $O(n + k \log k)$ | $O(k)$ |
| `logs_in_priority_windows` | $O(n \log n)$ | $O(n)$ |
| `LogArchive.add` | $O(b)$ for a window with $b$ records, and $O(\log b)$ when the record is the newest | $O(1)$ per record |
| `LogArchive.window` | $O(b)$ expected | $O(b)$ for the result |

The already sorted case is linear because Python's sort detects runs that are in order. The number of levels is a constant 5 here.

**Variants:**

1. **Trailing window:** Only the test changes, to `at - window_seconds < timestamp <= at`. The window holds exactly `window_seconds` whole seconds.
2. **One window length per level:** Group first with the Part 1 function, and then filter each group with its own length. A filter keeps the order, so no second sort is needed. Compare the set of keys first, so that a missing level gives a clear error.
3. **Many questions on a growing log (`LogArchive`):** Keep a dictionary from window number, `timestamp // window_seconds`, to a list in time order. `insort` puts a late record in its place, and it puts an equal timestamp after the existing ones. A question reads one list and skips the levels that are not urgent enough. If most questions ask only for urgent logs, use the pair (window number, level) as the key and merge a few lists.

**Follow-ups:**

1. **Planning before prompting:** The report says that weak planning was the main problem in this round. I would spend the first few minutes on these steps. I read every file and say aloud what each one does. I write down the open rules and ask the interviewer. I list the functions with their signatures. I then prompt for one function at a time and give the assistant the exact rules, such as "keep empty levels, use a stable sort, and do not edit parser.py".
2. **Trusting the generated code:** I read every changed line and confirm that the existing files did not change. I write the expected values by hand, because tests that the assistant derives from its own code repeat its mistakes. I then break the code on purpose, for example by turning `<` into `<=`, and check that a test fails. A test that never fails gives no evidence. The report names this checking as a skill that the round measures, along with reading code, splitting up the requirements and testing.
3. **A log larger than memory:** For Part 3, stream the file and keep only the records of one window, so memory is $O(k)$. For Part 1, write each level to its own file in one pass, and then sort each file with an external merge sort. If questions repeat, store the log in files by window number, so that one question opens one file.
4. **Threads:** One lock around `add` and `window` is the simplest correct answer, because a reader must not copy a list while a writer inserts into it. If the lock becomes slow, use one lock per window number, plus a short lock for creating a new window. The result is a copy, so a caller can use it after the lock is released.
5. **A new level:** Add `CRITICAL` to `PRIORITY_ORDER`, and the parser, the groups and the ranks all follow. Variant 2 will reject old settings that lack the new level, which is better than dropping those logs silently. Any test with the level names written out must also change. I would search the project for places that compare priorities as plain strings.
6. **Bounded memory:** Choose how long to keep logs, and delete whole windows that are older than that. Deleting a window is one dictionary removal. Move old windows to cheaper storage first if they are still needed. A late record for a deleted window should be counted and reported, so that the loss is visible. Different levels can have different limits, as in Variant 2.

**Pitfalls:**

- Sorting by the priority string gives DEBUG, ERROR, FATAL, INFO, WARN, which is alphabetical order and has no meaning here.
- Building keys only when a record arrives loses the empty levels and makes the key order depend on the input.
- Testing the result with `==` alone does not notice a wrong key order.
- A tie test whose records read the same backward cannot detect a reversed tie order. A tie whose messages happen to be in descending order has a similar gap, because it accepts a function that sorts ties by message in that direction.
- Test times with only one digit cannot detect a function that sorts the times as text.
- Using `timestamp <= end` puts a record on the edge into two windows.
- Sorting the list that the caller passed in changes the caller's data. Sort a new list.
- Code that builds a `LogRecord` by hand skips the parser, so the new functions must check the timestamp and the priority again.
- Reading `defaultdict` entries during a question creates empty windows and slowly fills memory. Use `get`.
- Splitting a line on every `|` breaks a message that contains one. The existing parser stops after three splits, and an assistant that rewrites it may lose this.

**How to say it in the interview:**

1. "Let me read the files first. The model defines the level order, the parser checks and normalizes each line, and the report formats a record. I will not change any of them."
2. "I have four questions: which end of the order is urgent, whether empty levels appear, how ties are ordered, and whether the window is a fixed block or the last few minutes."
3. "For grouping, I create all levels up front in the defined order, append each record, and use a stable sort by time. That is $O(n \log n)$ at worst."
4. "Before I accept the generated code, I write tests with values that I worked out by hand. They cover empty input, ties, late records, bad levels and an unchanged input."
5. "For the window, the start is the time minus its remainder. The start counts and the end does not. I test the last second of one window and the first second of the next."
6. "If you ask for many windows, I would index the records by window number, so that each question reads only its own window."
