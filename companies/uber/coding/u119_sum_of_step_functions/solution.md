# u119 solution: Add two step functions

**Clarifying questions:**

- Does a value hold before its timestamp or after it? The source says before, with the timestamp included. This is the detail that decides the whole solution, because many people assume the opposite.
- What does a function contribute after its last checkpoint? The source says 0.
- Should neighboring segments with equal values be joined? The source says no.
- Are the timestamps of one input sorted and distinct? The source says yes.
- Can one input be empty? The source says yes, and the answer is then the other input.

Let $m$ and $n$ be the numbers of checkpoints in the two inputs.

**Brute force:** Collect the distinct timestamps and sort them. For each one, scan each input for the first checkpoint at or after that time, and add the two values. This costs $O((m + n)^2)$ time. A binary search in place of the scan brings it to $O((m + n) \log (m + n))$.

**Optimal approach:** Use two pointers, one per input. Each pointer marks the next checkpoint that has not been passed.

1. Let `time` be the smaller of the two next timestamps.
2. Both functions have one fixed value from the previous event up to `time`, and it is the value of their next checkpoint. Append `[time, a_value + b_value]`.
3. Move every pointer whose checkpoint has the timestamp `time`. Both may move.
4. When one input runs out, it contributes 0, so copy the rest of the other input.

The key insight is to read the value of the upcoming checkpoint. A merge that remembers the last checkpoint it passed solves variant 4 and gives wrong values here.

Here is the trace of example 1. The columns show the next checkpoint of each input before the step.

| Next in `a` | Next in `b` | Output |
|---|---|---|
| `[1,3]` | `[2,3]` | `[1,6]` |
| `[3,1]` | `[2,3]` | `[2,4]` |
| `[3,1]` | `[6,3]` | `[3,4]` |
| `[5,3]` | `[6,3]` | `[5,6]` |
| `[6,4]` | `[6,3]` | `[6,7]`, and both pointers move |
| `[10,1]` | `[11,2]` | `[10,3]` |
| none | `[11,2]` | `[11,2]` |

**Why it is optimal:** When all timestamps differ, the output has $m + n$ checkpoints, so any algorithm needs at least $m + n$ steps to write it. The merge takes $O(m + n)$ time.

For $k$ functions with $N$ checkpoints, the $O(N \log k)$ part cannot be beaten by comparing timestamps. Suppose every input has $N / k$ checkpoints and all timestamps differ. The output reveals the sorted order of all timestamps, and there are $N! / ((N/k)!)^k$ possible orders. The logarithm of that number grows like $N \log k$, and each comparison gives one bit.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `add_step_functions` | $O(m + n)$ | $O(m + n)$ for the checked copies and the output |
| `add_many_step_functions` | $O(k + N \log k)$ for $k \ge 2$ | $O(k + N)$ |
| `iter_sum_of_step_functions` | $O(k + N \log k)$ for $k \ge 2$ and the whole output | $O(k)$ |
| `value_at` | $O(\log n)$ | $O(1)$ |
| `drop_repeated_values` | $O(n)$ | $O(n)$ for the output |
| `add_functions_that_start_at_checkpoints` | $O(m + n)$ | $O(m + n)$ |

For one function, the two functions for $k$ inputs take $O(N)$ time.

**Variants:**

1. **Any number of functions:** Add the functions in pairs, then add the results in pairs, and so on. The number of lists halves in each round, so there are $\lceil \log_2 k \rceil$ rounds. One round touches each checkpoint at most once, and equal timestamps only shrink the lists. The code works from the bottom up. The recursive form adds the two halves of the list, and its depth is only about $\log_2 k$.
2. **Inputs that do not fit in memory:** Keep a heap with the next checkpoint of every input, and keep the sum `total` of their values. The smallest timestamp in the heap is the next event, and `total` is the value up to that event. Output the pair. Then, for every input with a checkpoint at this time, subtract its old value, read its next checkpoint and add the new value. An input that has ended adds 0. The heap never holds more than $k$ entries.
3. **Shortest form:** Walk through the checkpoints. When the value equals the value of the last stored checkpoint, move the timestamp of that stored checkpoint forward. Otherwise store a new checkpoint. The later timestamp must win, because a checkpoint marks the end of its segment.
4. **Values that start at the checkpoint:** Remember the current value of each function, starting at 0. At each event, update the value of every input with a checkpoint at this time, and then output the sum. In the base problem the output comes first and the update second.

**Follow-ups:**

1. **Running time for $k$ functions:** Adding in pairs takes $O(k + N \log k)$. Adding one function after another to a growing result can take $O(N k)$, because the early checkpoints are copied again in each of the $k - 1$ steps. Sorting all $N$ checkpoints together and adding up the value changes takes $O(N \log N)$. That version is short to write, and it ignores that each input is already sorted.
2. **Value at a given time:** The first checkpoint at or after `time` sets the value, so use a binary search for the leftmost timestamp that is at least `time`. If there is none, the answer is 0. Use the leftmost position, because the timestamp belongs to its own segment.
3. **Maximum or product:** The events stay the same, and only the step that combines the two values changes. First ask what a function contributes after its end. The value 0 is neutral for a sum. For a maximum it would hide negative values, and for a product it would turn the result into 0. Adding in pairs works for every operation that does not depend on grouping. The running total of variant 2 needs an operation that can be undone, so it does not work for a maximum. It also fails for a product when one of the values is 0. For a maximum I would keep the current values in a second heap and drop outdated entries when they reach its top. For a product I would count the zeros and keep the product of the other values.
4. **Floating-point values:** The running total of variant 2 adds and subtracts values many times, and the rounding errors pile up. Adding in pairs gives each result only about $\log_2 k$ rounding steps. Recomputing the total from time to time also limits the error. The source uses integers, where this problem does not exist.
5. **Testing without an answer key:** Evaluate the definition directly on small random inputs, and compare at every timestamp, halfway between timestamps and after the end. Also check that swapping the inputs does not change the result, that adding an empty function changes nothing, and that the two methods for $k$ functions agree.

**Pitfalls:**

- Using the value of the last passed checkpoint answers a different question. On example 1 it gives `[1,3]` as the first output, and the right one is `[1,6]`.
- An `if`/`elif` for the two pointers outputs a shared timestamp twice. Use two separate tests.
- Stopping when the first input runs out loses the tail of the other one.
- Joining equal neighbors breaks example 1, where `[2,4]` and `[3,4]` must both stay.
- Returning the other input itself when one is empty lets the caller change your input later. Return a copy.
- In a language with 32-bit integers, two functions are safe. A sum of $k$ values of size $10^4$ can overflow when $k$ is above 214,748.

**How to say it in the interview:**

1. "Let me check the meaning of a checkpoint. The value holds on the segment that ends at the timestamp, and after the last one the function counts as 0. Is that right?"
2. "The sum can change only at a timestamp of one of the inputs, so I need one output per distinct timestamp."
3. "I keep one pointer per input on its next checkpoint. The smaller timestamp is the next event, and the two upcoming values are the ones that hold there."
4. "I output their sum and move every pointer that sits on that timestamp. When one input ends, I copy the rest of the other."
5. Trace the first three rows of the table above, and then the shared timestamp 6.
6. "That is $O(m + n)$. For $k$ functions I add them in pairs, which takes about $N \log k$ steps. If they arrive as streams, I use a heap and keep only one checkpoint per input."
