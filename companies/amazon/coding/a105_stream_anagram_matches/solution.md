# a105: Solution

The source gives only a one-sentence summary. It names a fixed-size sliding window with a frequency array, and that is the approach below. The interface and every example are mine.

**Clarifying questions:**

- What should I report: the start position, the end position or the text? I choose the start position.
- Do overlapping occurrences all count? I assume yes.
- Is the alphabet small and known, such as `a` to `z`, or can any character appear?
- Do case, spaces and punctuation matter? I assume that matching is exact.
- Can the stream be endless, and must I report before the next character arrives? I assume yes to both.
- Can the target be empty? I reject it, because an empty word would match everywhere.

**Brute force:** Keep the last $m$ characters, where $m$ is the target length. After each character, sort them and compare with the sorted target. This costs $O(m \log m)$ per character. Counting the last $m$ characters again each time costs $O(m)$ per character. Both use $O(m)$ memory.

**Optimal approach:** Order does not matter in an anagram, so only the counts matter. When one character arrives, the window of the last $m$ characters gains one character and loses one. At most two counts change, so there is no reason to count again.

1. Store `need[c]`, the copies of `c` in the target minus the copies of `c` in the window. Keep entries only for characters of the target.
2. Store `missing`, the sum of the positive values of `need`. It is the number of target characters that the window still lacks.
3. When a character leaves, add 1 to its `need`. If the new value is above 0, the window lost a copy that it needed, so add 1 to `missing`.
4. When a character enters, look at its `need` first. If it is above 0, the character fills a gap, so subtract 1 from `missing`. Then subtract 1 from `need`.
5. Report `position - m + 1` when `missing` is 0.

**Why it is correct:** If `missing` is 0, the window holds at least as many copies of each target character as the target does. That is already $m$ characters, and the window holds at most $m$. So the window is full and has no extra character, and it is an anagram. In the other direction, an anagram has every `need` equal to 0, so `missing` is 0. This also explains why the base problem needs no separate test for a full window.

A short trace for the target `tea` and the stream `eata` follows.

| Enters | Leaves | `need` (t, e, a) | `missing` | Report |
|---|---|---|---|---|
| start | | 1, 1, 1 | 3 | |
| `e` | | 1, 0, 1 | 2 | |
| `a` | | 1, 0, 0 | 1 | |
| `t` | | 0, 0, 0 | 0 | 0 |
| `a` | `e` | 0, 1, -1 | 1 | |

**Why it is optimal:** The detector is called once per character, and each call does a constant number of expected-constant-time steps. A call cannot cost less than constant time, so the time per character is optimal up to constant factors.

The memory is also needed for some targets. Take a target with $h$ copies of `a` and $h$ copies of `b`, so $m = 2h$. Consider the $2^h$ windows built from $h$ pairs, where each pair is `ab` or `ba`. Suppose two such windows first differ in pair $j$, counted from 0. Feed $2j + 1$ more characters, so that the first half of pair $j$ has just left. The two windows now keep different numbers of `a`: either $h - 1 - j$ or $h - j$. We can choose the new characters to contain exactly the number of `a` that completes the first window, because that number is $j$ or $j + 1$ and there are $2j + 1$ new characters. The first window then matches and the second does not. A correct detector must therefore be in different states for all $2^h$ windows, which takes at least $h = m/2$ bits. So memory linear in $m$, measured in bits, cannot be avoided for this target.

This bound does not hold for every target. For `aaaa`, one counter of the current run of `a` is enough.

**Complexity:** Let $n$ be the number of characters read and $d$ the number of distinct characters in the target.

| Part | Time | Memory |
|---|---|---|
| Setup | $O(m)$ | $O(d)$ |
| Each character | $O(1)$ expected, with a hash map | $O(m)$ in total |
| Whole run | $O(m + n)$ expected | $O(m)$ |

**Variants:**

1. **Chunks:** The state lives in the object, so a chunk is a loop over `feed`. Occurrences that cross a border need no special code.
2. **No shared characters:** Clear the window after each report. Taking the occurrence that ends first gives the largest possible number of reports. In any other selection, the first occurrence can be swapped for the one that ends earliest without causing an overlap, and the same argument repeats on the rest.
3. **Almost an anagram:** `missing` is exactly the fewest replacements for a full window. Each replacement can fix at most one missing character, and a full window with `missing` gaps has the same number of surplus characters to replace. So the test becomes `missing <= max_changes`. This version does need the test for a full window, because a short window with a large limit would pass.
4. **Phrases:** Skip characters that are not letters, and push the case-folded letter. Keep the stream position of each letter in the window, because skipped characters break the `position - m + 1` formula.
5. **Many targets:** One detector per target costs $O(K)$ per character for $K$ targets. The code groups targets by length instead.
   - All groups share one ring buffer of the longest length. Each group keeps its own window counts.
   - Each character has a random 64-bit value, and the fingerprint of a window is the sum of its values. Order does not change a sum, so the fingerprint updates in constant time.
   - A dictionary maps a fingerprint to the targets that have it. The code compares the real counts on a hit, so a collision cannot cause a wrong report.
   - The time per character is $O(L)$ expected for $L$ distinct lengths, plus $O(d)$ for each comparison of counts, plus the size of the output. The memory for the windows is $O(S)$, where $S$ is the sum of the distinct lengths.

**Follow-ups:**

1. **Memory:** I need the last $m$ characters, because I must know which one leaves. The argument above shows that some targets need at least $m/2$ bits. The `need` map holds only target characters, so strange characters in the stream do not make it grow. A ring buffer of fixed size avoids allocation, and the position counter can be a 64-bit integer.
2. **Letters `a` to `z` only:** I replace the map with an array of 26 integers indexed by `ord(c) - ord('a')`. I first check that the letter is in range, because a negative index in Python reads from the end of the list. I could also compare all 26 counts at each step, and that is constant work too. The `missing` counter is still shorter and faster.
3. **Whole text on disk:** With random access, I can look at the last character of a window first. If it is not in the target, no window that contains it can match, so I jump $m$ positions. This helps when many characters are outside the target, and the worst case stays linear if I keep the counts. For several machines, I split the text into segments that overlap by $m - 1$ characters. Each worker reports only the windows that start in its own segment, so nothing is lost or repeated.
4. **Restart:** The state is the position and the last $m$ characters, and `need` can be rebuilt from them. I save the state with the input offset. If I replay from the saved offset, I may send some reports again, so the consumer uses the pair (stream id, start position) as an idempotency key.
5. **A million streams:** I partition by stream id, so one worker owns each stream and sees its characters in order. Each stream needs its own $O(m)$ window, while the target counts are shared and read only. With $m = 20$ and one byte per character, the raw windows take about 20 MB in total, before the per-stream overhead. I remove idle streams or move them to storage.
6. **Late, repeated or unordered characters:** The detector needs an ordered stream, so I put a small reorder buffer in front of it. Each character carries a sequence number. I drop numbers that I have already passed and hold early ones until the gap fills. If a gap lasts longer than a time limit, I clear the window and continue after the gap, because no window may cross it. That choice can miss an occurrence, so I agree on it with the interviewer.
7. **Testing:** I compare random short streams over a small alphabet with the sorting brute force. A small alphabet makes matches common. I also test repeated letters, a match at position 0, a target of length 1, a stream shorter than the target, chunk borders, and a stream that records its reads to check that reports come out at once.

**Pitfalls:**

- Position 0 is a valid answer and is false in Python. Test `is not None`, and never write `if start:`.
- Checking `need` after the update shifts the boundary by one. A leaving character is tested after the update, and an entering character is tested before it.
- A set of characters is not enough. `abb` and `aab` have the same set.
- Comparing two `Counter` objects at every step costs time that grows with the number of distinct characters.
- Adding every stream character to the map makes memory grow without limit in an endless stream with many different characters.
- `collections.deque` with `maxlen` drops the oldest item silently. Read it before you append.
- A Python generator function checks its arguments only at the first `next`. The code validates first and returns an inner generator.

**How to say it in the interview:**

1. "I will report the start position of each run that is an anagram, overlaps included, as soon as its last character arrives. Is that what you want?"
2. "The simple way sorts the last $m$ characters every time, which costs $O(m \log m)$ per character."
3. "Only counts matter, and one new character changes at most two counts. So I keep the counts for a window of the last $m$ characters and update them."
4. "To avoid comparing all counts, I keep one number, the count of target characters still missing. A match is exactly when it is zero."
5. Write `feed`, then trace `tea` against `eata` and point out the repeated `a`, where `need` goes to -1.
6. "Each character takes constant expected time, and memory is $O(m)$. If the alphabet is `a` to `z`, the map becomes an array of 26 integers."
