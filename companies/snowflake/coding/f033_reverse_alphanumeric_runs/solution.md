# f033 solution: Reverse each alphanumeric run in a string

**Clarifying questions:**

- Does "alphanumeric" mean only English letters and digits, or all Unicode letters? I use the ASCII set, because the source says English letters.
- Does an apostrophe split a word? Yes. The example turns `Let's` into `teL's`.
- Do letters and digits share one run? Yes, so `abc123` becomes `321cba`.
- What does "in place" mean in Python? A string cannot change, so I work on a list of characters and join it at the end. I ask whether that is fine.

**Brute force:** For each index, scan left and right to find the ends `lo` and `hi` of its run. Then read the character at the mirror index `lo + hi - i`. Each index can scan its whole run, so one run of length $n$ costs $O(n^2)$ time. The test file uses this version as its check.

**Optimal approach:** The key insight is that runs do not affect each other. A character never leaves its own run, and a fixed character never moves. So one scan from left to right can finish each run as soon as it finds the end.

1. Copy the string into a list of characters.
2. Move `start` forward until it meets a run character.
3. Move `end` forward until it meets a fixed character or the end of the list. The run is `chars[start:end]`.
4. Put one pointer at `start` and one at `end - 1`. Swap the two characters and move both pointers inward until they meet.
5. Continue the scan from `end`, and join the list when the scan is over.

On `Let's`, the first run is indices 0 to 2, so `Let` becomes `teL`. The apostrophe at index 3 stays. The second run is index 4 alone, so nothing changes there.

A regular expression gives the same result in one line, and it is a good way to check your code:

```python
re.sub(r"[A-Za-z0-9]+", lambda m: m.group()[::-1], text)
```

Offer it, but write the pointer version unless the interviewer says that a library call is enough.

**Why it is optimal:** The output holds exactly the same characters as the input in a different order. Suppose an algorithm skips one character of the input. Replace that character with another one of the same kind, for example `a` with `b`. The correct output changes, but the algorithm cannot notice, so it is wrong on one of the two inputs. Every correct algorithm therefore reads all $n$ characters, and $O(n)$ time matches that bound.

**Complexity:** The time is $O(n)$. The scan visits each character a constant number of times, and each character takes part in at most one swap. The list and the result string take $O(n)$ space. Variant 1 needs only $O(1)$ extra space, because it changes the list of the caller.

**Variants:**

1. **In place:** The same scan runs on the list of the caller. It takes $O(n)$ time and $O(1)$ extra space. The function checks every item before the first swap, so an error leaves the list unchanged.
2. **Stream:** Keep only the open run in a buffer. When a fixed character arrives, output the buffer in reverse and then that character. When the stream ends, output the buffer once more. The time is $O(n)$. The buffer grows to the length $L$ of the longest run, and the pieces add the size of one chunk plus $L$.
3. **Custom rule:** The scan stays the same and only the test for a run character changes. The cost is $O(n)$ plus $n$ to $2n$ calls of the rule.
4. **One reversal across the string:** Put one pointer at each end of the whole string. Skip fixed characters on both sides, swap, and move inward. The time is $O(n)$. This is a different problem, so confirm which one the interviewer wants. The source example separates them, because `Let's` gives `teL's` here and `ste'L` in this variant.

**Follow-ups:**

1. **No second buffer:** With a mutable list, or a `char` array in C++, the swaps need only a few index variables. In Python the conversion from a string already costs $O(n)$ space, and I say so openly.
2. **Stream that does not fit in memory:** I hold only the open run. That much is needed in general, because the first output character of a run is its last input character. Nothing of the run can be written before its end is known, and all of its characters must be remembered until then. If one run can be larger than memory, I write it to disk in blocks and read the blocks back in reverse order.
3. **Other languages and accents:** I replace the test with `str.isalnum`, which accepts letters and digits of all scripts. One visible character can still be several code points. For example, `e` followed by a combining accent would have its parts separated. To avoid that, I first split the text into grapheme clusters, which are the units that a reader sees as one character. Then I reverse the order of the clusters. The Python standard library has no function for that split.
4. **`Let's` to `s'teL`:** I add the apostrophe to the run characters through variant 3. I also ask about a quoted word such as `'hi'`, because its quotes would then join the run. A stricter rule accepts an apostrophe only between two letters. That rule needs the neighbors of the character, so a test of one character is not enough.
5. **UTF-8 bytes:** The ASCII rule works directly on bytes. Every byte of a multi-byte character has a value of 128 or more, so none of them looks like a letter or a digit. Those bytes stay fixed and in order, and the text stays valid. A Unicode rule needs decoding first, because reversing the bytes of one character would break it.
6. **Several machines:** I cut the text only at fixed characters, so that no run crosses a border. Each part is then solved alone, and the results are joined in order. If the cuts are at fixed offsets, each worker leaves the open runs at its two borders unsolved, and a last step joins and reverses them. One very long run limits the gain from this simple version.
7. **First tests:** I test the source example, the empty string, a string with no run, a run that touches the end, and a string that is one single run. Then I test the characters next to each range in ASCII, which are `/`, `:`, `@`, `[`, `` ` `` and `{`. A second call must also give back the original string, because reversing a run twice restores it.

**Pitfalls:**

- A solution that splits on spaces reverses `Hello!` as one word and moves the punctuation.
- `str.isalnum` accepts `é`, `²` and digits of other scripts. The ASCII comparison does not.
- The range test `"A" <= c <= "z"` also accepts `[`, `\`, `]`, `^`, `_` and the backtick.
- A loop that reverses a run only when it meets a fixed character forgets a run at the end of the string.
- Building the result with `result = char + result` can cost $O(n^2)$ for one long run.
- In the stream version, a run can continue in the next chunk. The end of a chunk is not the end of a run.

**How to say it in the interview:**

1. "I reverse each block of letters and digits, and everything else keeps its index. So `Let's` becomes `teL's`, because the apostrophe splits it."
2. "I will treat only ASCII letters and digits as alphanumeric, and I return a new string. Is that right?"
3. "Checking the run around every index would be quadratic. The runs are independent, so one scan can find each run and reverse it with two pointers."
4. While you code, say what the indices mean: "`start` is the first character of the run, and `end` is one past the last."
5. "Let me run the example, then the empty string, and then a run that ends the string."
6. "The time is linear, and that is the best possible because every character affects the output. If the input is a character array, the extra space is constant."
