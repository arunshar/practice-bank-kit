# i059 solution: List every run-length encoding of a digit string

**Clarifying questions:**

- Is a count one digit, or may it be longer? A longer count makes a plain output string ambiguous. For example, `"1115"` could mean one `1` and one `5`, or 111 copies of `5`.
- May neighboring pairs use the same digit? The split of four `5`s into `"15"` and `"35"` says yes.
- Is a count of 0 allowed?
- What order should the results have, and how long can the input be?
- What should the empty string return?

**Brute force:** Cut the text at every possible set of gaps. Keep a cut only if each piece holds one repeated digit and has at most 9 characters. There are $2^{n-1}$ cuts of $n$ characters, so this costs $O(n \cdot 2^{n-1})$ even when only one result exists.

**Optimal approach:** Compute, for each position, how many equal digits start there. Call it $k$. The next pair can then take any count from 1 to $\min(9, k)$. Every such choice leads to at least one full encoding, because the rest of the text can use counts of 1. So the search never reaches a dead end.

A pair never crosses from one digit to another. So each stretch of equal digits is divided independently, and the full result set combines one choice from each stretch.

`solution.py` walks these choices without recursion. It fills the rest of the text with 1s, records the result, and then enlarges the last pair that still can grow. This produces the results in ascending string order. The reason is that two results first differ at a count, and a count is a single character.

**Why it is optimal:** The function must write its whole output. Each result has at least $\lceil n/9 \rceil$ pairs and at most $n$ pairs. So with $T$ results the output has $\Theta(nT)$ characters, and the walk takes $O(n + nT)$ time.

**Complexity:**

- Let $T$ be the number of results. A stretch of length $k$ has $f(k) = \sum_{j=1}^{\min(9,k)} f(k-j)$ results, with $f(0)=1$. $T$ is the product of $f(k)$ over all stretches.
- For $1 \le k \le 9$, $f(k) = 2^{k-1}$, because each of the $k-1$ gaps is cut or not. $f(10) = 511$, because the single uncut case is not allowed.
- Time is $O(n + nT)$. Extra space is $O(n)$ beyond the returned list.

**Variants:**

- **Encoded input:** Decode first, then list the encodings of the result.
- **One at a time:** `iter_encodings` yields from the same walk. It checks the input when it is called, before the first value is requested.
- **Only the count:** Fill `ways[i]`, the number of encodings of the suffix at `i`, from right to left. This takes at most $9n$ additions. The numbers can have many digits, so each addition is not constant time for very long stretches.
- **By position:** At each position, try counts in ascending order. Each count covers a block of `ways[i + count]` results, so skip whole blocks until the index falls inside one.
- **Fewest pairs:** A stretch of length $k$ needs $\lceil k/9 \rceil$ pairs. Give the remainder to the first pair and 9 to each later pair, which is also first in string order.
- **Neighbors must differ:** Each stretch must be one pair. There is one result, or none when a stretch is longer than 9.
- **Counts of any length:** Each gap inside a stretch is cut or joined, so a stretch has $2^{k-1}$ results. The code returns tuples.

**Follow-ups:**

- **How many results does a stretch of length k have?** It has $2^{k-1}$ for $1 \le k \le 9$. For longer stretches it follows the nine-term recurrence above.
- **What breaks with thousands of digits?** A full list can be far too large when the stretches are long. A recursive version can also pass Python's default limit of 1000 frames. I would return a generator, or answer only the count or the result at one position.
- **Do you need a set?** No. Counts and digits have fixed width, so two different choice sequences give two different strings.
- **Why tuples in the last variant?** A string such as `"1115"` does not show where a long count ends. Tuples keep the count and the digit apart. A separator character would also work.

**Pitfalls:**

- Grouping each whole stretch into one pair and returning a single answer misses the split forms.
- Forgetting the cap of 9 produces two-digit counts that the decoder reads differently.
- Letting a pair cross two different digits is wrong.
- `str.isdigit` also accepts characters such as `"²"`, so the code compares against the ten ASCII digits.
- Adding the number of results per stretch is wrong. The counts multiply.

**How to say it in the interview:**

1. "I will restate the format and write the decoder first, so the contract is testable."
2. "I want to confirm three rules: one-digit counts, split stretches allowed, and no zero counts."
3. "Pairs cannot cross different digits, so each stretch of equal digits is divided on its own."
4. "At each position I try every count up to the smaller of 9 and the remaining stretch, so there are no dead ends."
5. "The output is exponential in the stretch length, and my time is proportional to the output size."
6. "I will test `333`, a stretch of 10, the empty string and a string of all different digits."
