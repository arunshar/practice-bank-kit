# a104 solution: message latency from send and receive logs

The source example is correct: the three latencies are 1, 2 and 2, and id 3 has no receive row. The rules below follow the Assumptions in `question.md`.

**Clarifying questions:**

- Do the files have a header, and are there spaces after the commas? I accept both.
- Are ids unique within one message type or across all types? Keying on type and id is safe either way.
- Can a message appear twice in one log? I assume yes, and I use the earliest time on each side.
- Are both timestamps in the same unit and from one synchronized clock? I assume so, and I keep negative results.
- In what order should I print? The example is by ascending id, so I sort by id and then by type.
- What should a broken row do? I stop with an error that names the line.
- Do the logs fit in memory? I assume yes for the base problem.

**Brute force:** For every send row, scan the whole receive log for the same type and id. With $n$ send rows and $m$ receive rows, this takes $O(nm)$ time. At a million rows each, that is $10^{12}$ comparisons.

**Optimal approach:** This is a join of two tables on the key (type, id). The key insight is that a hash map answers "when was this message sent?" in constant expected time, so nobody needs to rescan a file.

1. Read the send log into a map from `(type, id)` to the earliest send time. A Python dict keeps insertion order, and lowering a value does not move its key. The map therefore remembers the order of first appearance.
2. Stream the receive log. Skip a key that was never sent, because it cannot match. Keep the earliest receive time for the other keys.
3. Sort the matched keys by id and then by type. Output the receive time minus the send time for each.

Ids are compared as integers, so 9 comes before 10. The program cannot print during step 2, because the rows are not sorted and a later row may hold an earlier receive time. If receive rows are unique and any output order is fine, it can print at once and drop the second map.

On the source example, the send map holds times 222, 224, 223 and 230 for ids 0, 2, 1 and 3. The receive log fills in 223, 225 and 226 for ids 0, 1 and 2. Sorting the matched ids gives the latencies 1, 2 and 2.

**Why it is optimal:** Take logs in which every message appears once on each side. Changing any one timestamp changes the output, so a correct program must read every row. That gives a lower bound of $\Omega(n + m)$ time. The sorted output adds a second bound. If every sent message is received, the output lists all keys in order. A program that orders keys only by comparing them therefore needs $\Omega(k \log k)$ comparisons in the worst case for $k$ matches. The hash join followed by one sort meets both bounds in expectation.

The memory is also needed when the send log is read once, before the receive log, in arbitrary order. Suppose two different sets of sent keys left the program in the same memory state. Some key is in one set and not in the other. A receive log with only that key must then give different outputs, but the program would act the same way on both. So each possible set needs its own state. For subsets of a universe of $u$ keys, that takes at least $u$ bits. Sorted input avoids this bound, and Variant 3 uses that.

**Complexity:** The time is $O(n + m + k \log k)$ expected for $k$ matched messages, with field lengths treated as constant. The space is $O(s)$ for $s$ distinct sent messages, since unknown receive keys are never stored. If any output order is accepted, the sort goes away and the time is $O(n + m)$ expected.

**Variants:**

1. **Unmatched messages:** Build a map for each log and list the keys that are missing from the other map. This takes $O(n + m)$ expected time and stores both key sets.
2. **Summary for each type:** Group the latencies by type and sort each group. The percentile uses the nearest-rank rule, and the integer form `(percent * n + 99) // 100` avoids floating-point rounding. The time is $O(k \log k)$ for $k$ latencies. A selection algorithm could find one percentile in linear expected time.
3. **Sorted logs:** Move one pointer through each log. The key is (id, type). Advance the side with the smaller key, and output a result when the keys are equal. Repeats of a key are adjacent, so one running minimum per side is enough. The time is $O(n + m)$, and the memory is a constant number of records. The code checks the order, because unsorted input would lose matches without any warning.

**Follow-ups:**

1. **Id scope:** The program keys on (type, id), so it is correct in both cases. With global ids the type adds nothing to the match, and the output order is simply ascending id. With ids per type, the type is required, or `altitude,1` would match `speed,1`. I would still ask, because a global id that shows up under two types points to a logging bug.
2. **500 GB unsorted logs:** Hash each row by `(type, id)` into, for example, 1,000 partition files for each log. The same message lands in the same partition number on both sides. Each pair of partitions is about 0.5 GB per side, so the in-memory join works on each pair, one at a time or on many workers. A hot type is not a problem, because the hash includes the id. Each partition gives sorted output, and a k-way merge of those outputs gives the global order. An external sort by (id, type) followed by Variant 3 also works.
3. **Live stream:** Keep a map of pending sends. When a receive arrives, look up the key, report the latency and remove the entry. A receive can arrive before its send is seen, so hold early receives in a second map. Give each entry a deadline, and count it as lost when the deadline passes. The timeout sets the memory use, which is about the message rate times the timeout. To handle repeats, remember finished keys until the same deadline. A repeat after that shows up as unmatched.
4. **Negative latency:** A message cannot arrive before it was sent, so the clocks are not as synchronized as the column name says, or the data is wrong. I would report the values and count them, because replacing them with zero hides the fault. The positive values contain the same clock error. The fixes are better clock synchronization or a round-trip measurement on one clock. If traffic runs both ways and the delays are about equal, half the difference between the two one-way averages estimates the offset.
5. **Each delivery attempt:** Type and id are not enough to match an attempt. I would ask for an attempt number in both logs and add it to the key. Without one, pairing the first send with the first receive is a guess, because a lost attempt shifts every later pair. I would also state what the current number means. It is the time from the first send to the first arrival, which is what a user feels.
6. **Bad rows in production:** Skip the row, count it, and write it to a separate reject file with its line number. Fail the run when the rejected share passes a set limit, such as 1%. A report that drops rows silently is worse than one that stops.
7. **Three edge cases:** A send with no receive is left out of the output, and Variant 1 lists it for anyone who wants to see losses. A receive with no send is left out too. A repeated id under one type keeps its earliest time in each log and prints once. A broken row stops the run with its line number, and follow-up 6 gives the softer policy for production.

**Pitfalls:**

- Using the id alone as the key mixes up `order,1` and `refund,1`.
- Joining type and id into one string can make two keys equal. The pairs `ab` + `c` and `a` + `bc` both become `abc`. A tuple avoids this.
- `line.split(",")` breaks on quoted fields that contain a comma. The `csv` module handles them.
- Letting the last duplicate overwrite the first gives a latency that depends on file order.
- A test such as `if received.get(key)` drops a valid timestamp of 0.
- Sorting ids as text puts 10 before 9.
- Printing in send-log order gives ids 0, 2, 1 on the source example.
- The space after each comma stays in the field unless it is trimmed, and it breaks a header check or a text comparison.
- `str.isdigit` accepts characters such as a superscript two, and `int` accepts `1_0` and Arabic-Indic digits.
- A file from a spreadsheet can start with a byte order mark, which breaks the header check. `main` opens files as `utf-8-sig` for this reason.
- Sorting raw CSV lines is not the same as sorting by key for Variant 3, because the id is the second column and is text in the raw line.

**How to say it in the interview:**

1. "I will confirm the header, the key, duplicates, clock units, output order and bad rows first."
2. "Comparing each send row with each receive row is quadratic. This is a join on type and id, so I will use a hash map."
3. "I load the send log into a map from the pair to the earliest send time. Then I stream the receive log and keep the earliest receive time for known keys."
4. "I sort the matched keys by id, because your example prints in id order, and I print receive minus send."
5. "I will trace your example, then add a duplicate and the same id under two types."
6. "This takes linear expected time plus a sort of the matches, and memory grows with the distinct sent messages. For larger files, I would partition both logs by a hash of the key, or merge them if they are sorted."
