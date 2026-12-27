# c019 solution: five short Python tasks

**Clarifying questions:**

- Should a negative `n` raise an error or print nothing? I raise `ValueError`, and `n = 0` prints nothing.
- Does the blank line appear only between copies? The statement says yes, so there is none after the last copy.
- Are `The` and `the` the same word, and does `end.` equal `end`? The source leaves this open. I split on whitespace and keep case and punctuation, and I say so aloud.
- Does "second largest" mean distinct values? The statement says yes, so `[5, 5, 4]` gives `4`.
- Should each function print or return? Tasks 1 and 3 print, and tasks 2, 4 and 5 return.

**Brute force:** Tasks 1 and 3 have one natural loop each. The other three have slower first versions.

- Task 2 can call `insert(0, square)` for each number. Each insert shifts the list, so the total is $O(n^2)$ time.
- Task 4 can call `words.count(word)` for each word. With $w$ words this makes $O(w^2)$ word comparisons.
- Task 5 can run `sorted(set(numbers))` and take the second value from the end. That costs $O(n \log n)$ time and $O(n)$ extra memory. It is correct and short, so it is a fair first answer.

**Optimal approach:**

1. **Repeat a message:** Print the blank line before every copy except the first. The separator then never appears at the start or at the end.
2. **Squares backwards:** Walk the list with `reversed(numbers)` and square each value in one list comprehension. The input does not change.
3. **FizzBuzz:** Test for a multiple of 15 first. A number is a multiple of both 3 and 5 exactly when it is a multiple of 15, because 3 and 5 share no factor.
4. **Word counts:** Call `text.split()` and add 1 in a dictionary for each word. `collections.Counter` does the same job, and it is a subclass of `dict`.
5. **Second-largest distinct value:** Keep `largest` and `second` during one pass, and start both as `None`. A value above `largest` moves the old `largest` into `second`. A value strictly between them replaces `second`. A value equal to `largest` or `second` changes nothing.

The key insight is the invariant of task 5. After each step, `largest` and `second` are the two largest distinct values seen so far, and `None` marks a value that does not exist yet.

**Why it is optimal:**

- **Tasks 1 and 3:** The program must write the whole output, and the loop does a constant amount of work for each printed value plus the cost of its characters.
- **Task 2:** Every output value depends on one input value, so all $n$ values must be read.
- **Task 4:** Suppose one character is never read. Two different letters that occur nowhere else in the text could stand there, and they give two different dictionaries. All $L$ characters must therefore be read.
- **Task 5:** Take $n \ge 2$ and suppose one value $x$ is never read. If the other values are all equal to $v$, then $x = v$ gives `None` and $x \ne v$ gives a number. If they contain two distinct values with maximum $M$ and second value $S$, then $x = S$ gives $S$ and $x = M + 1$ gives $M$. The answer depends on $x$ in both cases, so every value must be read. One pass is $O(n)$ and matches this bound.

**Complexity:** Integer arithmetic and comparisons count as constant time here.

| Task | Time | Extra memory |
|---|---|---|
| 1, message of length $m$ | $O(n(m + 1))$ | $O(1)$ besides output buffering |
| 2 | $O(n)$ | $O(n)$ for the result |
| 3 | $O(n)$ printed lines | $O(1)$ besides output buffering |
| 4, text of length $L$ | $O(L)$ expected, because of hashing | $O(L)$ for the words |
| 5 | $O(n)$ | $O(1)$ |

**Variants:**

- **Normalized word counts:** A regular expression finds runs of letters and digits, and it keeps an apostrophe between two of them. Each match is then case-folded. Folding happens after matching because it can add combining marks, and those would split a word. The input can also hold such marks from the start, for example an `e` followed by a separate accent. The rule in the question splits there, so real text should first go through `unicodedata.normalize("NFC", text)`. The time is $O(L)$ expected.
- **k-th largest distinct value:** A min-heap holds the $k$ largest distinct values so far, and a set of the same values rejects duplicates. A new value replaces the smallest kept value only when it is larger. The time is $O(n \log k)$ expected, and the memory is $O(k)$. A value that left the heap cannot return, because the smallest kept value never decreases once the heap is full.

**Follow-ups:**

1. **Print or return:** A printed value goes to standard output, and the call itself gives `None`. The caller cannot use the result in later code. In a test I capture the output with `contextlib.redirect_stdout(io.StringIO())` and compare the exact text. In real code I would return or yield the lines and print them at the edge of the program, because that is easier to test.
2. **First inputs for task 5:** I try the inputs below.
   - `[]` and `[7]` expose a crash on missing values.
   - `[7, 7, 7]` exposes a version that counts duplicates.
   - `[-1, -2]` exposes a start value of 0 or -1.
   - `[5, 4]` exposes a version that updates `second` only when a new maximum arrives.
   - `[5, 0, -3]` exposes `not second` used in place of `second is None`. That version treats 0 as missing and returns -3.
   - `[0, 5]` exposes the same mistake in the return statement, because the right answer is 0 and not `None`.
3. **Cost of task 5:** The sorted set costs $O(n \log n)$ time and $O(n)$ memory. The single pass costs $O(n)$ time and $O(1)$ memory, and it also works on a stream. For small lists I would accept the sorted version, because it is easier to read.
4. **Configurable FizzBuzz:** I keep an ordered list of pairs and join the labels that apply. New rules then change only the data. The pairs `(3, "Fizz")` and `(5, "Buzz")` give the original output.

   ```python
   def label(value, rules):
       return "".join(word for divisor, word in rules if value % divisor == 0) or str(value)
   ```

5. **A log larger than memory:** I read the file line by line and update one dictionary, so memory grows with the number of distinct words. If the distinct words do not fit either, I hash each word to one of several partition files and count each partition alone. All copies of a word land in the same partition, so the counts are exact. One very long line would still need chunked reads that carry the unfinished word to the next chunk.

**Pitfalls:**

- `print((message + "\n\n") * n)` leaves extra blank lines at the end.
- `numbers.reverse()` changes the caller's list and returns `None`.
- Testing `value % 3` before the combined case makes 15 print `Fizz`.
- `range(n)` starts at 0 and misses `n`. The loop needs `range(1, n + 1)`.
- `text.split(" ")` creates empty words when spaces repeat, and it does not split on tabs or newlines. `text.split()` handles both.
- A start value such as 0 or -1 in task 5 gives a wrong answer when all inputs are negative. `float("-inf")` works for comparisons, but the code must turn it back into `None` at the end.
- The condition `value > second` alone lets a repeated maximum become the second value. The check `value < largest` prevents this.

All six source examples agree with this code.

**How to say it in the interview:**

1. "There are five tasks and a design part, so I will keep each one short and run it before I move on."
2. "Tasks 1 and 3 print, and the other three return. I will treat a negative `n` as an error."
3. "For the message, I print the blank line before each copy except the first. For FizzBuzz, I test 15 first."
4. "For word counts, I split on whitespace and keep case and punctuation. Tell me if you want them normalized."
5. "For the second largest, sorting a set works in $O(n \log n)$. One pass with two variables takes $O(n)$ time and constant memory, and `None` marks a missing value."
6. "I will test an empty list, one value, all duplicates and negative numbers. Then I am ready for the design part."
