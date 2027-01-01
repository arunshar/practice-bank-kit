# t012: Solution

**Clarifying questions:**

- Does the match have to be a run of neighboring characters? Yes, it is a substring.
- What do I return for an empty query? The source says 0, like `indexOf`.
- Which characters can appear: only `a` to `z`, or any Unicode text? I assume any text.
- Do case, spaces and punctuation matter? I assume that matching is exact.
- What do I do with bad input? I raise an error, so that -1 means only "not found".

Let $n$ be the length of the text, $m$ the length of the query and $d$ the number of distinct characters in the query.

**Brute force:** Sort the query. For each of the $n - m + 1$ start positions, sort the window of $m$ characters and compare. This takes $O(n \cdot m \log m)$ time and $O(m)$ space. Counting each window instead of sorting it takes $O(n \cdot m)$ time.

**Optimal approach:** Order does not matter in an anagram, so only the counts matter. When the window moves one step, one character enters and one leaves. At most two counts change, so there is no reason to count the window again.

1. Return 0 for an empty query, and -1 when $m > n$.
2. Store `need[c]`, the copies of `c` in the query minus the copies of `c` in the window. Keep entries only for characters of the query.
3. Store `missing`, the sum of the positive values of `need`. It is the number of query characters that the window still lacks.
4. When a character leaves, add 1 to its `need`. If the new value is above 0, the window lost a copy that it needed, so add 1 to `missing`.
5. When a character enters, look at its `need` first. If it is above 0, the character fills a gap, so subtract 1 from `missing`. Then subtract 1 from `need`.
6. The first time `missing` is 0, return `end - m + 1`.

The common version keeps two count maps and compares them at each step. That is fine when the alphabet is small and fixed. With any Unicode text, one comparison can cost $O(d)$. The single number `missing` makes the check constant time for every alphabet.

**Why it is correct:** If `missing` is 0, the window has at least as many copies of each query character as the query does. That is already $m$ characters, and the window never holds more than $m$. So the window is full and has nothing extra, which makes it an anagram. In the other direction, an anagram has every `need` equal to 0, so `missing` is 0. Windows are checked from left to right, so the first hit is the first match.

This trace uses the text `abbaab` and the query `aab`.

| End | Enters | Leaves | `need` (a, b) | `missing` |
|---|---|---|---|---|
| start | | | 2, 1 | 3 |
| 0 | `a` | | 1, 1 | 2 |
| 1 | `b` | | 1, 0 | 1 |
| 2 | `b` | | 1, -1 | 1 |
| 3 | `a` | `a` | 1, -1 | 1 |
| 4 | `a` | `b` | 0, 0 | 0, so return 4 - 3 + 1 = 2 |

**Why it is optimal:** Take $1 \le m \le n$ and any deterministic algorithm that is always correct.

- Let the text be $n$ copies of `a`, and let the query be one `b` and $m - 1$ copies of `a`. The answer is -1. If the algorithm skips one text position, that position could hold `b`, and then a window with that position would match. So the algorithm must read all $n$ characters.
- Let both strings hold only `a`. The answer is 0. If the algorithm skips one query character, that character could be `b`, and then the answer would be -1. So it must read all $m$ characters.

The worst case therefore needs at least $\max(n, m)$ reads, which is $\Omega(n + m)$. The solution matches that bound in expected time, because a hash map gives expected constant time per step. Some inputs allow fewer reads, as follow-up 4 shows.

**Complexity:** The base problem takes $O(n + m)$ expected time and $O(d)$ extra space. The source states $O(1)$ space, and that holds only for a fixed alphabet.

**Variants:**

1. **Every match:** Collect each hit and keep going. The time is still $O(n + m)$, and the output holds at most $n + 1$ indices.
2. **Ignore case:** Lowercase each character on its own, and run the same search on the two lists. Lowercasing the whole string can change its length. For example, the Turkish `İ` (U+0130) becomes two code points, and then every later index is off by one. For full Unicode matching I would discuss `casefold()`, which also joins the two lowercase forms of the Greek sigma.
3. **Letters only:** Keep a list of the original positions of the letters. Search the letters, and map the result back through that list. The space grows to $O(n + m)$, because the code stores lists of the letters of both strings. A window with a skipped character inside has no fixed length in the original text, so the formula `end - m + 1` works only on the filtered list.
4. **Many queries:** One search per query costs $O(k \cdot n)$ for $k$ queries. The code does one pass per distinct query length.
   - Queries that are anagrams of each other share one sorted key.
   - Each character gets a random 64-bit value, and a window's fingerprint is the sum of its values. A sum ignores order and updates in constant time.
   - A dictionary maps a fingerprint to the waiting keys. On a hit, the code sorts the window and compares the real letters. A collision can therefore cost time but cannot give a wrong answer. Two fixed, different multisets collide with probability at most $2^{-64}$.
   - A key leaves the dictionary at its first match, and the pass stops when none is waiting.
   - With $L$ distinct lengths and total query length $S$, the expected time is about $O(L \cdot n + S \log S)$. The lengths 1 to $L$ already add up to $L(L+1)/2 \le S$, so $L < \sqrt{2S}$.
5. **Longest section:** This window can change its size.
   - **Limited use:** Take the new character. If it is now used too often, drop characters from the left until it is not. A character outside the query resets the window to start after it. Each position enters once and leaves at most once, so the time is $O(n + m)$. The section has length $m$ exactly when an anagram of the query exists.
   - **Unlimited use:** Only membership matters, so the answer is the longest run of characters from the query's set.

**Follow-ups:**

1. **Unicode:** There are three levels, and I say which one I use.
   - **Bytes:** Counting UTF-8 bytes is wrong. The strings `Àĩ` and `éĀ` hold the same four bytes in a different order, but they share no character. I decode first and count code points. Bytes that do not decode are an input error.
   - **Code points:** Python strings work at this level, and the base solution uses it. Java and JavaScript strings use UTF-16 units, so an emoji takes two units there and I would iterate by code point.
   - **What a reader sees:** `é` can be one code point, or `e` plus a combining accent. `anagram_index_visible_chars` keeps marks with their base and compares NFC forms. It also stops `e` from matching half of an accented letter. The full rule is the grapheme cluster of Unicode Standard Annex 29. The standard library has no splitter for it, so in production I would use a library for joined emoji.
   - **Index unit:** The caller must know whether the index counts bytes, code points or visible characters. The map also grows with the distinct characters of the query, so an array of 26 does not work here.
2. **Tests:** I test the empty query, the empty text, both empty, a query longer than the text, and equal lengths. I also test a match at index 0, a match in the last window, repeated letters in wrong amounts, several matches, and no match. Then I compare random short strings over three letters with the sorting brute force. A small alphabet makes matches common.
3. **Invalid input:** "Not found" is a normal result, so it returns -1. A wrong type is a bug in the caller, so it raises an error at once. This bank uses `ValueError` everywhere, and `TypeError` is the more usual choice in Python. In a new interface I might return `None` for "not found", because -1 is a valid Python index and `text[-1]` silently reads the last character. In a service, I would send a client error for bad input and also cap the input size.
4. **Scale:**
   - **Long text in one process:** `anagram_index_in_chunks` keeps only the last $m$ characters and the counts. It needs $O(m)$ memory besides the current chunk, and it stops at the first match.
   - **Fewer reads:** With random access, I can check the last character of a window first. If it is not in the query, no window that contains it matches, so I can jump $m$ positions. This helps on some inputs, and the bound above shows that the worst case stays linear.
   - **Many machines:** I split the start positions into ranges. Each worker also reads $m - 1$ characters past its range, so no match on a border is lost. Each worker returns its first start, and the answer is the smallest one. Once a worker finds a match, ranges to its right can be canceled, but ranges to its left must finish.
   - **Spark:** For a table with many texts, each row is independent, so this is a plain map over rows. For one huge file, I create the overlapping ranges myself, because a normal split would cut matches at the borders. If the offsets are in bytes, each worker must start at a UTF-8 character border.
5. **Only `a` to `z`:** I replace the map with a list of 26 integers at `ord(c) - ord('a')`, and I check the range first. Without the check, `T` gives -13, and Python then reads the slot of `n`. The array code would say that `T` matches `n`.

**Pitfalls:**

- Three checks in the source contradict its own definition. In `aabbcc`, the windows of length 3 are `aab`, `abb`, `bbc` and `bcc`, and none is an anagram of `abc`. In `aaabbbccc`, no window of length 3 holds all three letters either. The right answer is -1. If an interviewer gives such a test, I would list the windows and ask whether a subsequence was meant.
- Comparing two plain maps fails when a zero count stays in one of them. Delete zero entries, or use the `missing` number.
- Checking `need` on the wrong side of the update shifts the boundary by one. A leaving character is tested after the update, and an entering character is tested before it.
- A set of letters is not enough, because `aab` and `abb` have the same set.
- Index 0 is a valid match and is false in Python. Never write `if index:`.
- Handle the empty query before the loop. The loop would never see it in an empty text.

**How to say it in the interview:**

1. "I need the first substring that is a permutation of the query. An empty query returns 0, and no match returns -1. Can the text hold any Unicode character?"
2. "The simple way sorts every window, which costs $O(n \cdot m \log m)$."
3. "Only counts matter, and one step changes at most two counts. So I slide a window of length $m$ and update the counts."
4. "I also keep the number of characters still missing. The window matches exactly when that number is 0, so I never compare whole maps."
5. Write the code, trace `aab` in `abbaab`, and then run the edge cases: empty strings, a query that is too long, and a match in the last window.
6. "This takes $O(n + m)$ expected time and space for the distinct characters of the query. For Unicode I count code points and normalize if needed, and for a huge text I read chunks or split it with an overlap of $m - 1$."
