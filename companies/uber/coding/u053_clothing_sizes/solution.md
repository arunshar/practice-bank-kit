# u053: Sort clothing sizes, solution

**Clarifying questions:**

- Is the input a string or a list? The interviewer in the report did not say until the candidate asked. The answer was a string.
- Which sizes can occur? In the report, only S, M and L.
- What should I do with an unknown size? I can drop it, raise an error or put it at the end.
- Are lowercase letters valid sizes?
- Do I sort plain labels or whole garments? Garments need a stable sort, which keeps ties in input order.
- May I change the input, or should I return a new value?

**Brute force:** Map each size to a rank (S is 0, M is 1, L is 2), drop the unknown characters, and call a comparison sort with the rank as the key. This takes $O(n \log n)$ time and $O(n)$ space for $n$ characters. It is correct and short, so say it first. A plain sort without the rank is wrong, because the alphabet puts L before M and M before S.

**Optimal approach:** There are only three possible values, and two equal letters are identical. The answer therefore depends only on how many times each letter occurs. Count S, M and L in one pass. Then write that many S, that many M and that many L. This is counting sort.

For `"MXLZS"`, the counts are one S, one M and one L. The result is `"SML"`, because X and Z never enter the counts.

**Why it is optimal:** Any correct algorithm must read every character in the worst case. Take an input that is all S, and suppose that the algorithm skips one position. Change that position to M. The algorithm behaves the same and returns the same string, but the correct answer is now different. So the time is at least proportional to $n$, and one counting pass matches that.

The $n \log n$ lower bound for sorting does not apply here. It covers algorithms that only compare items when the items can take many distinct values. This method uses each letter to pick a counter.

**Complexity:** `sort_sizes` takes $O(n)$ time. It uses $O(1)$ extra space for three counters, plus the $O(n)$ output.

| Function | Time | Extra space besides the output |
| --- | --- | --- |
| `sort_sizes` | $O(n)$ | $O(1)$ |
| `sort_size_labels`, with $k$ sizes in the order | $O(n + k)$ expected | $O(k)$ |
| `is_correct_result`, with $r$ labels in the result | $O(n + r + k)$ expected | $O(k + r)$ |
| `sort_sizes_in_place` | $O(n)$ | $O(1)$ |
| `sort_garments` | $O(n + k)$ expected | $O(n + k)$ |

The word "expected" refers to hash map lookups. The table treats the length of a label as a constant.

**Variants:** The source links the question to two known problems, Sort Colors and Relative Sort Array. Follow-up 1 matches the first, and variant 1 is close to the second.

1. **Any size order:** Build a map from each label to its position in `order`, and keep one counter per position. Unknown labels are missing from the map, so they are skipped. The order becomes data, and adding `XXL` needs no code change. This is also why numeric sizes such as `9` and `10` work, although they sort wrongly as text.
2. **Check the output:** Test two properties. The ranks in the result must never decrease, and the counts of the known labels must match the input. The order test alone is too weak, because an empty result is always in order. `is_correct_result` copies `result` into a list so that it can accept an iterator, and this explains the $O(r)$ space.

**Follow-ups:**

1. **In place:** Use the three-way partition, also known as the Dutch national flag method.
   - Keep three indices. Everything before `low` is S. Everything from `low` up to `current` is M. Everything after `high` is L.
   - Read the entry at `current`. Swap an S to `low` and move both indices. Step over an M. Swap an L to `high` and move only `high`.
   - Each step shrinks the unread part by one, so the loop takes $n$ steps.
   - The code first checks every entry, so an unknown size raises an error before any swap.
   - For plain letters, you can also count and then overwrite the list. That is simpler and uses $O(1)$ space too, but it does not work when each entry is a whole record.
2. **Whole garments:** Counts are not enough, because two garments of the same size are different. Append each garment to a bucket for its size, then join the buckets in order. Each bucket keeps the arrival order, so ties are stable. In production Python, `sorted(garments, key=lambda g: rank[g[1]])` is also stable and is often the better choice for its clarity. Filter out the unknown sizes before that call.
3. **Large data:**
   - For a stream, keep only the counters. The memory stays $O(k)$, and the counts describe the sorted order of everything seen so far.
   - For many machines, each one counts its own part and sends $k$ numbers. A single reducer adds them. Addition gives the same total in any order.
   - If messages can arrive twice, add a batch number and ignore a repeated batch. Otherwise the counts are too high.
   - Return the counts instead of the expanded string when the caller accepts them.
4. **Packed string:** Ask for a separator or a list first. If the string must stay packed, read it from left to right.
   - With the labels XS, S, M, L and XL, no label is the start of another label. Each valid string therefore splits in only one way. `"XLSXSM"` reads as XL, S, XS, M, and it sorts to `"XSSMXL"`.
   - An unknown character breaks this, because the reader cannot tell where the bad label ends. Raise an error in that case.
   - A new label can also break it. If both `X` and `XL` are valid, then `XL` can mean one label or two.

**Pitfalls:**

- Coding before you ask about the input. The prompt was one sentence, so the questions are part of the test.
- Sorting by the alphabet, which gives L, M, S.
- Passing `"XL"` where a list of labels is expected. Python splits it into `X` and `L`, so the code raises `ValueError`.
- Moving `current` after a swap with `high`. The entry that arrives has not been read yet.
- Writing `while current < high`, which leaves the last unread entry in the wrong place for inputs such as `["M", "S"]`.
- Dropping unknown sizes silently in a real system. Count or log them, so that bad data is visible.
- Building the output with repeated `+=` on a string. Use `join`.

**How to say it in the interview:**

1. "Is the input a string or a list, and which sizes can appear? What should I do with an unknown one?"
2. "The simple way maps each size to a rank and sorts by rank. That is $O(n \log n)$."
3. "There are only three values and equal letters are identical, so the counts decide the answer. One pass gives $O(n)$ time and three counters."
4. Write the code in a few minutes, then trace `"MXLZS"` aloud and test the empty string.
5. "If the set of sizes can grow, I pass the order as a parameter and count by position." Offer this in one sentence, and code it if the interviewer agrees.
6. "For whole garments, I use stable buckets, or a stable sort with the rank as the key."

The base problem is short, so reach step 3 quickly. The candidate in the report finished the coding and added extensions, but did not pass and was given no reason. Do not assume that working code is enough. Explain each choice, and prepare the resume questions for the last ten minutes.
