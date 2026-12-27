# f038: Solution

The source gives only a title and a one-sentence summary. Its tags name a sliding window and a hash map, and that is the approach below.

**Clarifying questions:**

- Do overlapping anagrams all count? I assume yes.
- Should the positions be in increasing order? I assume yes, and the scan gives that order for free.
- Is the alphabet only `a` to `z`, or can any character appear? I support any character.
- Do case, spaces and punctuation matter? I assume that matching is exact.
- Can `p` be empty or longer than `s`? I reject an empty `p`, and a longer `p` gives an empty list.

**Brute force:** Let $n$ be the length of `s` and $m$ the length of `p`. Sort every window of length $m$ and compare it with the sorted `p`. This costs $O(n \cdot m \log m)$ time and $O(m)$ extra memory. Counting the characters of each window from the start costs $O(n \cdot m)$ time.

**Optimal approach:** Order does not matter in an anagram, so only the counts matter. The next window gains one character and loses one, so at most two counts change. There is no reason to count again.

1. Store `need[c]`, the copies of `c` in `p` minus the copies of `c` in the window. Keep entries only for characters of `p`.
2. Store `missing`, the sum of the positive values of `need`. It is the number of characters of `p` that the window still lacks, and it starts at $m$.
3. When a character leaves, add 1 to its `need`. If the new value is above 0, add 1 to `missing`.
4. When a character enters, look at its `need` first. If it is above 0, subtract 1 from `missing`. Then subtract 1 from `need`.
5. When the window is full and `missing` is 0, record its start position.

**Why it is correct:** If `missing` is 0, the window holds at least as many copies of each character as `p` does. That is already $m$ characters, and the window holds exactly $m$. So it has no extra character, and it is an anagram. In the other direction, an anagram has every `need` equal to 0, so `missing` is 0.

This trace uses `s = "eata"` and `p = "tea"`.

| Enters | Leaves | `need` (t, e, a) | `missing` | Report |
|---|---|---|---|---|
| start | | 1, 1, 1 | 3 | |
| `e` | | 1, 0, 1 | 2 | |
| `a` | | 1, 0, 0 | 1 | |
| `t` | | 0, 0, 0 | 0 | 0 |
| `a` | `e` | 0, 1, -1 | 1 | |

**Why it is optimal:** Take `s` as $n$ copies of `a` and `p` as $m$ copies of `a`, with $m \le n$. Every window matches. Changing any one character of `s` to `b` breaks at least one window, and changing any one character of `p` breaks all of them. A correct method must therefore read all $n + m$ characters of this input. So the worst case needs time proportional to $n + m$, and the scan reaches that bound in expected time.

**Complexity:** Let $d$ be the number of different characters in `p`.

| Part | Time | Extra memory |
|---|---|---|
| Count `p` | $O(m)$ expected | $O(d)$ |
| Scan `s` | $O(n)$ expected | $O(1)$ |
| Total | $O(n + m)$ expected | $O(d)$, plus the output |

The word "expected" comes from the hash map. An array over a small fixed alphabet gives the same bound in the worst case.

**Variants:**

1. **Yes or no:** Run the same scan and stop at the first match. The worst case stays $O(n + m)$.
2. **No shared characters:** Walk through the base answers and keep a start when it is at or after the end of the last kept run. This also gives the largest possible number of runs. In any other selection, the first run can be swapped for the earliest one without causing an overlap, and the same argument repeats on the rest.
3. **Almost an anagram:** For a full window, `missing` is exactly the fewest replacements. One replacement can fix at most one missing character, and a full window has as many surplus characters as missing ones. So the test becomes `missing <= max_changes`. The test for a full window now matters, because a short window with a large limit would also pass.
4. **One character at a time:** A stream gives no way to look back, so keep the last $m$ characters in a queue to know which one leaves. Each character takes $O(1)$ expected time, and the memory is $O(m)$.

**Follow-ups:**

1. **Letters `a` to `z` only:** I replace the map with an array of 26 integers indexed by `ord(c) - ord('a')`. I check the range first, because a negative index in Python reads from the end of the list. I could also compare two arrays of 26 counts at each step. That is still linear, with a larger constant.
2. **Skipping:** I can look at the last character of a window first. If it is not in `p`, no window that contains it can match, so I jump past it by $m$ positions. This helps when many characters of `s` are not in `p`. The all-`a` input above shows that it cannot improve the worst case.
3. **Very large text:** I split the text into segments, and each worker also reads the $m - 1$ characters after its segment. A worker reports only the windows that start in its own segment, so no match is lost or repeated. Each worker adds the offset of its segment, and joining the results in segment order keeps them sorted.
4. **Thousands of patterns:** I first merge patterns that are anagrams of each other, because they share one answer. Then I group the rest by length and make one scan for each different length. I give each character a random 64-bit value and use the sum over the window as a fingerprint, which updates in constant time. A dictionary maps a fingerprint to its patterns, and I compare the real counts on a hit, so a collision cannot cause a wrong answer. With $L$ different lengths, the scans cost $O(L \cdot n)$ plus the comparisons and the output.
5. **Ignoring case, spaces and punctuation:** I keep only the letters, apply `casefold` to each one, and store the original position of each kept letter. The scan runs on the kept letters, and I translate the start back. One letter can fold to two, such as the German sharp s, so both copies keep the same original position and I drop repeated starts. I would ask whether to return the end position too, because the runs no longer have a fixed length in the original text.
6. **Testing:** I compare random short strings over three or four letters with the sorting brute force, because a small alphabet makes matches common. I also test a match at the first and last position, repeated letters, `p` longer than `s`, equal lengths, a letter outside `p`, and one large input for speed.

**Pitfalls:**

- The order of the check and the update matters. A leaving character is checked after its update, and an entering character is checked before it.
- A set of characters is not enough, because `abb` and `aab` have the same set.
- The window must drop its oldest character once `end >= m`. An off-by-one error there keeps $m + 1$ characters.
- Sorting or counting every window again brings back the factor $m$.
- In the stream version, position 0 is a valid answer and is false in Python. Test `is not None`.

**How to say it in the interview:**

1. "I will return every start position in increasing order, overlaps included. For `cbaebabacd` and `abc`, that is 0 and 6. Is that what you want?"
2. "The simple way sorts every window, which costs $O(n \cdot m \log m)$."
3. "Only counts matter, and moving the window by one changes at most two counts. So I update the counts and do not rebuild them."
4. "To avoid comparing all counts, I keep one number, the characters of `p` still missing. A full window matches exactly when it is zero."
5. Write the loop, then trace `eata` against `tea` and point out the second `a`, where `need` goes to -1.
6. "The time is $O(n + m)$ and the memory is one counter for each different character of `p`. Now I will run my own tests: a match at each end, repeated letters, and a pattern longer than the text."
