# m081 solution: Longest substring with exactly N distinct characters

I write $L$ for the length of the text and $N$ for the required number of different characters.

**Clarifying questions:**

- Do you want the substring or only its length? The reported title does not say. I return the substring.
- What should I return when no substring has exactly $N$ different characters? I return `None`.
- Which substring wins on a tie? I return the first one.
- Can $N$ be 0? I accept it and return the empty string.
- Which characters can appear? I allow any character, and I treat uppercase and lowercase as different.

**Brute force:** Fix each start and extend the end one character at a time. Keep a set of the characters seen so far, and record the substring when the set has size $N$. Stop extending when the size passes $N$. This takes $O(L^2)$ expected time and $O(N)$ extra memory.

**Optimal approach:** I use a sliding window with a hash map of character counts.

Fix the end of the substring. When the start moves left, the number of different characters stays the same or grows. So there is a leftmost start that keeps the number at $N$ or below, and I call the result the widest window for that end.

The key insight is that the widest window is the only one I need to check for each end. Suppose some substring with this end has exactly $N$ different characters. The widest window contains that substring, so it has at least $N$ of them. It also has at most $N$ by definition, so it has exactly $N$. No valid substring with this end is longer.

The leftmost start never moves back when the end moves right. A longer end only adds characters, so a start that was too early stays too early. Two pointers that only move forward are therefore enough.

1. Add the new right character to the counts.
2. While the map holds more than $N$ keys, remove one copy of the left character and move the left pointer. Delete a key when its count reaches 0.
3. When the map holds exactly $N$ keys, compare the window length with the best one. Use a strict comparison, so the first substring wins a tie.

Here is the trace for `"eceba"` with $N = 2$:

| New character | Window after step 2 | Different characters | Best so far |
|---|---|---|---|
| `e` | `e` | 1 | none |
| `c` | `ec` | 2 | `ec` |
| `e` | `ece` | 2 | `ece` |
| `b` | `eb` | 2 | `ece` |
| `a` | `ba` | 2 | `ece` |

**Why it is optimal:** Each pointer moves at most $L$ times, so the method is linear. A linear bound also holds from below for $N \ge 1$. Take a text of length $L \ge 2N$ with exactly $N$ different characters, where each one appears at least twice. The whole text is the answer. Suppose an algorithm skips one position. I can replace that character with a new one, and the other $N$ characters all remain. The whole text then has $N + 1$ different characters, so the correct answer changes. The algorithm sees no difference and gives a wrong answer on one of the two texts. It must therefore read all $L$ positions of such a text. The argument needs an alphabet with more than $N$ characters. It covers time only, and I do not claim a lower bound on memory.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `longest_substring_exactly` | $O(L)$ expected | $O(\min(N, L))$ plus the result |
| `longest_substring_at_most` | $O(L)$ expected | $O(\min(N, L))$ plus the result |
| `all_longest_starts` | $O(L)$ expected | $O(\min(N, L))$ plus the result |
| `count_substrings_exactly` | $O(L)$ expected | $O(\min(N, L))$ |
| `longest_length_from_stream` | $O(L)$ expected | $O(\min(N, L))$ |

The word "expected" assumes that hash map operations take constant time on average. The map briefly holds $N + 1$ keys before the window shrinks.

**Variants:**

- **At most n:** Use the same window, and compare lengths after every step without the test for exactly $N$ keys. This is LeetCode 340. A result exists for every text, because the empty substring qualifies.
- **All ties:** Keep a list of starts. Replace the list when a longer window appears, and append when the length is equal. The starts come out in increasing order, because windows of equal length with later ends have later starts.
- **Count them:** For a fixed end, every start from the left pointer to the end gives a substring with at most $N$ different characters. Summing the window lengths gives $\text{atMost}(N)$. The answer is $\text{atMost}(N) - \text{atMost}(N - 1)$. The longest window alone cannot give this count, because several starts can share one end.
- **Characters from a stream:** The count version needs the old text to know which character leaves on the left. I store the last position of each character in the window, ordered from least recent to most recent. When there are $N + 1$ characters, I drop the least recent one and move the left edge to just after its last position. The memory depends on $N$ and not on $L$, if I treat a position as one machine word.

**Follow-ups:**

1. **How do "exactly" and "at most" relate?** If the text has at least $N$ different characters, both answers are the same substring. To see why, suppose a longest "at most" window has fewer than $N$ different characters. It cannot be the whole text, so I can extend it by one character. That adds at most one new character, so the longer window still qualifies, which is a contradiction. Every longest "at most" window therefore has exactly $N$. If the text has fewer than $N$ different characters, "exactly" has no answer and "at most" returns the whole text. The tests check this relation on random texts.
2. **How would you find the shortest one?** I look for the shortest window with at least $N$ different characters, for $N \ge 1$. I extend the right side, and while the window has at least $N$ of them I record it and move the left side. The shortest such window has exactly $N$. If it had more, I could remove one end character and still have at least $N$ in a shorter window. This also takes $O(L)$ expected time.
3. **What if you need every $n$ from 1 to $m$?** I run the window once for each value, which takes $O(mL)$ expected time. I first count the different characters in the whole text, because every $n$ above that count has the answer `None`. The runs are independent, so they can run in parallel.
4. **What if a character is what a reader sees?** One visible character can use several code points, such as a letter plus a combining accent. I first split the text into grapheme clusters, and then I run the same window over that list. The Python standard library has no full grapheme splitter, so I would use a library. Unicode normalization (NFC) fixes many accented letters, but it does not merge every cluster.
5. **Which tests would you propose?** I group them by the bug that each one catches.
   - `"aaaa"` with $N = 2$ must give no match, and it catches code that solves "at most".
   - `"aabbcc"` with $N = 2$ catches a wrong tie rule.
   - `"abacadd"` with $N = 2$ has a character that leaves and returns, and it catches bad bookkeeping of counts.
   - `"abcdddd"` with $N = 2$ has its best window at the end, and it catches code that records only when the window shrinks.
   - The empty text and $N = 0$ catch crashes at the edges.
   - Random short texts are compared with the brute force, and one text of $2 \times 10^5$ characters checks the speed.

**Pitfalls:**

- Leaving a key with count 0 in the map makes the number of keys too high, and the window shrinks too far.
- Recording a window before it shrinks accepts $N + 1$ different characters.
- Skipping the check for exactly $N$ keys returns a wrong substring when the text has too few different characters.
- Using `>=` in the length comparison returns the last substring on a tie.
- Returning 0 or `""` for "no match" hides the difference from $N = 0$.
- Building a slice at every improvement can cost $O(L^2)$ in total. I store two indices and slice once at the end.
- An array of 26 counts fails on uppercase letters, spaces and other characters.

**How to say it in the interview:**

1. "I will confirm the contract first. I return the substring, the first one on a tie, and `None` when no substring has exactly $N$ different characters."
2. "The brute force tries every start and extends the end with a set. It takes quadratic time."
3. "For a fixed end, moving the start left never lowers the number of different characters. So I only need the widest window that has at most $N$ of them."
4. "I keep character counts in a hash map. I add on the right, shrink from the left while there are more than $N$ keys, and record the window only when there are exactly $N$."
5. "I will trace `eceba` with $N = 2$. The window grows to `ece`, then `b` pushes out `e` and `c`, and the answer stays `ece`."
6. "Each pointer moves forward at most $L$ times, so the time is linear and the map holds at most $N + 1$ keys. I would test a text with too few different characters, a tie and $N = 0$."
