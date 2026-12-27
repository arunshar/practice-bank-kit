# m076: Solution

**Clarifying questions:**

- What is a word? I need rules for case, digits, apostrophes, hyphens and underscores.
- How do I order words with equal counts, and what happens when a tie crosses the last place?
- How large is the file, and do the different words fit in memory?
- Can one line be very long, or is this normal text with short lines?
- What is the encoding, and should bad bytes stop the run or be skipped?

**Brute force:** Read all the words into a list. For each different word, scan the whole list to count it, and then sort the words by count. With $T$ words and $d$ different words, this makes $O(T d)$ word comparisons, plus $O(d \log d)$ for the sort. It also keeps the whole text in memory.

**Optimal approach:** Split the work into counting and selecting.

1. Read the file one line at a time. Find the words with one pattern, lowercase them, and add them to a hash map from word to count.
2. Select the best $n$ entries with a heap of size $n$. The sort key is `(-count, word)`, so a larger count wins and the alphabet breaks ties.

The key insight is that the file can be huge while the map stays small, because the map grows only with the number of different words. The selection also does not need a full sort. A word that already loses to $n$ other words can be dropped at once.

`heapq.nsmallest` does the selection and returns the result in the right order. `Counter.most_common` is shorter, but it leaves tied words in the order in which they first appeared, so it breaks the tie rule.

**Why it is optimal:** Any correct algorithm must read a constant fraction of the file in the worst case. Take a file with $m$ words `a` and $m$ words `b`, and let $n = 1$. The answer is `a` with count $m$. Suppose an algorithm skips one of the `a` words. Changing that word to `b` changes the answer, and the algorithm cannot notice. It must therefore read all $m$ of them, which gives $\Omega(C)$ time for a file of $C$ characters. The counting step takes expected $O(C)$ time, so it meets this bound.

I do not claim that the heap is the fastest selection. Quickselect followed by a sort of the winners takes $O(d + n \log n)$ comparisons on average. The heap is simpler, uses only $O(n)$ extra space, and is close in practice when $n$ is small.

**Complexity:** $C$ is the number of characters, $d$ is the number of different words, and $p$ is `parts`. The times are expected values because of hashing, and one word comparison counts as one step in the selection.

| Function | Time | Memory besides the output |
|---|---|---|
| `top_words_in_file` | $O(C + d \log n)$ | the $d$ different words and the longest line |
| `top_words_except` | the same, plus reading `ignored` | the same, plus the ignored words |
| `top_words_in_chunks` | $O(C + d \log n)$ | the $d$ different words, one chunk and the longest stretch with no separator |
| `top_words_in_large_file` | $O(C + (d + p n) \log n)$ | the different words of the largest part, $n$ candidates, $p$ file buffers and the longest stretch with no separator |

The last function also writes $O(C)$ characters to disk.

**Variants:**

1. **Ignored words:** Remove the ignored words before the selection. If you select $n$ words first and filter afterward, the ignored words use up places and the result is too short.
2. **Text in pieces:** Cut each piece at its last separator. Everything before the cut is finished, so it is safe to count. Hold the rest and join it to the next piece. An apostrophe is not a safe cut, because `don'` may continue with `t`. The code keeps the held pieces in a list and joins them once, so a word that spans many pieces is not copied again for each piece. A long run of apostrophes is held in the same way, although it is not a word.
3. **Too many different words:** Hash each word to one of $p$ temporary files. Every copy of a word lands in the same file, so each file gives complete counts for its words. Count one file at a time and keep a running list of the best $n$. A word outside the best $n$ of its own file already loses to $n$ words, so dropping it is safe.

   The hash should spread the different words about evenly, so choose $p$ so that $d / p$ words fit in memory. One very common word makes its file long, but it still adds only one entry to the map. If a part is still too large, split it again with a different hash. The operating system also limits the number of open files, so $p$ cannot grow without bound.

   The code uses `zlib.crc32`. Python's own `hash` for strings changes between processes by default, so it would fail if separate processes wrote the parts. The tests check the results and the cleanup. They do not measure memory.

**Follow-ups:**

1. **Linux commands:** This pipeline works for ASCII text, and I ran it on a small file.

   ```bash
   LC_ALL=C tr -cs '[:alnum:]' '\n' < file.txt \
     | LC_ALL=C tr '[:upper:]' '[:lower:]' \
     | sed '/^$/d' \
     | LC_ALL=C sort | uniq -c \
     | LC_ALL=C sort -k1,1nr -k2,2 \
     | head -n 10
   ```

   The first command puts each word on its own line. The first `sort` is needed because `uniq -c` counts only neighbors that are equal. The second `sort` orders by count and then by word. This version splits `don't` into two words, unlike the Python code. The usual `sort` command can spill to temporary files, so the pipeline also handles many different words. It costs $O(T \log T)$ comparisons.
2. **1,000 machines:** Each machine counts its own text and sends each `(word, partial count)` to a reducer chosen by the hash of the word. Each reducer adds the partial counts and sends its best $n$ to one final merge. Merging the local top $n$ lists directly is wrong. For example, let $n = 1$. Machine 1 has `a` 3 times and `b` 2 times, and machine 2 has `c` 3 times and `b` 2 times. The word `b` wins with 4, but no machine reports it.
3. **Endless stream with fixed memory:** I would promise approximate counts with a known error. The Misra–Gries method keeps $k$ counters. A word that has a counter adds one to it, and a new word takes a free counter. When no counter is free, the new word is dropped and every counter goes down by one. Each such step cancels $k + 1$ occurrences, so there are at most $T / (k + 1)$ of them. Every count is therefore too low by at most $T / (k + 1)$. If recent words matter more, I would keep one summary per time bucket and drop the old buckets.
4. **Several cores:** Split the file into byte ranges and move each boundary forward to the next line break. In UTF-8, the line break byte never appears inside another character, so this cut is safe. Each process builds its own map, and the parent adds the maps. In standard CPython, threads do not speed up the counting because of the global interpreter lock. If the disk is the slow part, more cores will not help.
5. **Text that is not English:** Chinese and Japanese do not put spaces between words, so they need a word segmenter. Some scripts, such as Hindi, use combining vowel signs that `str.isalnum` rejects, so this pattern splits their words. The letter `é` can also be stored as one character or as two, so I would normalize the text to one form (NFC) first. Lowercasing also depends on the language, and Turkish is the usual example.
6. **Keep all ties:** Find the count of the word in place $n$, and return every word whose count is at least that value. The result can then hold up to $d$ words, so the caller must accept a long list.

**Pitfalls:**

- `text.split()` leaves punctuation attached, so `dog` and `dog.` become two words.
- `read()` loads the whole file, although the count needs only one line at a time.
- A heap of `(count, word)` that pops the smallest entry breaks ties the wrong way. It drops the word that comes first in the alphabet, when it should drop the last one.
- `\w` accepts the underscore, so `error_404` would stay one word.
- Reading fixed-size blocks without holding back the end of each block splits words.

**How to say it in the interview:**

1. "I will first agree on what a word is. I will ignore case, keep letters and digits, and break ties alphabetically."
2. "The simple way recounts the text for every different word, which is too slow."
3. "I will read the file line by line and count words in a hash map. Memory then depends on the different words and the longest line."
4. "To pick the top N, I will use a heap of size N with the key negative count, then word. That avoids sorting everything."
5. "The time is linear in the file size plus d log N for d different words. Let me trace a small file that has a tie at the last place."
6. "If the different words do not fit in memory, I will hash them into files on disk and count one file at a time. On many machines, I will route the partial counts by word in the same way."
