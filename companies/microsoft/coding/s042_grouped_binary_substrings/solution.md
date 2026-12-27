# s042 solution: Count substrings with equal grouped zeros and ones

**Clarifying questions:**

- Do repeated texts at different positions count separately? The source says yes.
- May the ones come before the zeros? I assume yes, so `10` counts.
- Can the string be empty, or hold other characters? I return 0 for the empty string and raise `ValueError` for other characters.
- How long can the string be? The source gives no limit, so I aim for one pass.

**Brute force:** Check every substring. There are $n(n+1)/2$ of them, and each check reads up to $n$ characters, so this takes $O(n^3)$ time. A better version starts at each boundary between two different characters and expands outward while both sides keep their character. Each valid substring costs one expansion step, and each boundary costs at most one failed step. The boundary version is already $O(n)$ in total, because the successful steps at a boundary never exceed the length of the run on its left, and the run lengths add up to $n$.

**Optimal approach:** Split the string into runs, where a run is a maximal block of one repeated character. A valid substring has all its zeros on one side and all its ones on the other. It therefore crosses exactly one boundary between two neighboring runs.

Take a boundary with a run of length $a$ on the left and a run of length $b$ on the right. A valid substring takes $k$ characters from the left and $k$ from the right, for some $k$ from 1 to $\min(a, b)$. Each $k$ gives exactly one substring, so the boundary adds $\min(a, b)$. The answer is the sum over all boundaries.

The scan needs only two numbers, which are the previous run length and the current run length. When the character changes, the current run is complete. The code adds `min(previous_run, current_run)` and then shifts the current length into the previous one. No change follows the final run, so the code adds its pair after the loop.

For `00110011` the runs are 2, 2, 2, 2. The three boundaries add $2 + 2 + 2 = 6$.

**Why it is optimal:** Consider the input of $n \ge 2$ zeros, whose answer is 0. Suppose a correct deterministic algorithm skips one position on this input. Change that position to `1`. The algorithm sees the same characters and still returns 0, but the new string contains `01` or `10`, so its answer is at least 1. This is a contradiction, so the algorithm must read all $n$ characters. The $O(n)$ scan matches that $\Omega(n)$ bound.

**Complexity:** The time is $O(n)$. The extra space is $O(1)$, because the scan keeps only a few integers.

**Variants:** The source listed none, and both of these are my additions.

- **Input in pieces:** Keep the two run lengths and the last character between chunks. This version adds 1 at each character where `current_run <= previous_run`, because exactly one valid substring then ends there. A run of length $b$ after a run of length $a$ adds 1 exactly $\min(a, b)$ times, so the total is the same. The running total is also correct after every character, and no step is needed at the end. Time is $O(n)$ and extra space is $O(1)$ beyond the current chunk.
- **Distinct texts:** A valid text is fixed by its order (`0` first or `1` first) and its half-length $k$. A boundary with minimum $m$ contains every half-length from 1 to $m$. The number of distinct texts for one order is therefore the largest minimum among boundaries of that order. The answer adds the two largest values. Time is $O(n)$ and extra space is $O(1)$.

**Follow-ups:**

1. **Constant memory and the last run:** Two counters replace the list of run lengths, because each boundary needs only its two neighbors. The last pair is added after the loop, since no character change triggers it. The chunk version avoids this step by counting at each character.
2. **Checking the answer:** I compare the scan with a direct enumeration of all substrings on every binary string of up to 10 characters. The named edge cases are the empty string, one character, identical characters, alternating characters and unequal neighboring runs. For alternating input of length $n \ge 1$, the answer is $n - 1$.
3. **Any characters:** The same scan works after the character check is removed. Every pair of neighboring runs has two different characters, so each boundary still adds $\min(a, b)$.
4. **Only equal counts matter:** The run argument no longer applies, because `0110` becomes valid. I would treat `1` as $+1$ and `0` as $-1$, and keep prefix sums. A substring is balanced when the prefix sums at its two ends are equal. A hash map that counts earlier prefix sums gives $O(n)$ time and $O(n)$ space.

**Pitfalls:**

- Forgetting the last pair returns 0 for `0011`, and the correct answer is 2.
- Adding `max` or the product of the two runs overcounts, because both sides must supply the same number of characters.
- Counting all balanced substrings wrongly includes `0110`.
- Resetting the current run to 0 at a change loses the character that starts the new run.
- Calling `s.count` inside nested loops hides a cubic running time.

**How to say it in the interview:**

1. "I will confirm that repeated occurrences count separately and that either digit may come first."
2. "The direct solution checks every substring, and that is cubic."
3. "Every valid substring crosses exactly one boundary between two runs, so I can count by boundary."
4. "Runs of lengths a and b give min(a, b) substrings, one for each half-length."
5. "I keep the previous and current run lengths, add the minimum at each change, and add the last pair after the loop."
6. "On `00110` the runs are 2, 2 and 1, so the answer is 2 plus 1, which is 3. This takes linear time and constant space."
