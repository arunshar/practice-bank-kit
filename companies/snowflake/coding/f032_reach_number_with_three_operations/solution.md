# Solution: f032

**Clarifying questions:**

- Is any valid path fine? The report says yes, and this answer decides the whole approach.
- Do you want operation names or the values visited? I return names.
- May a value become 0? All values are positive, so I never split 1.
- Is there a cap on the values in between, and how large can `b` be?

**Brute force:** Run a breadth-first search from `a`, where each number has up to three neighbors, and stop at `b`. It finds a shortest list. A search without pruning can visit up to $3^d$ values at depth $d$, although many of them repeat. The report says that this interviewer did not want a search. They wanted the simplest construction with a plain `while` loop.

**Optimal approach:** The question asks for any path, so the best answer here is the simplest correct one. The number 1 is a good meeting point, because repeated halving takes every positive integer there.

1. Split until the value is 1.
2. If `b` is even, double once, so the value is 2.
3. Add 2 until the value is `b`.

The key insight is parity. The `add` operation never changes whether a number is odd or even. From 1 it reaches every odd number, and from 2 it reaches every even number. The code therefore fixes the parity first, and then the climb cannot step over `b`.

For `a = 10` and `b = 7`, the values are 10, 5, 2, 1, 3, 5, 7. That is 6 operations. The shortest list has 2 operations, and the question allows the longer one.

**Why it is optimal:** `func` is not the shortest path, and it does not claim to be. It is correct for every pair, for three reasons.

- Halving with rounding down makes any value above 1 smaller and keeps it at 1 or more. The first loop therefore ends at exactly 1.
- After step 2, the value is at most `b` and has the same parity as `b`.
- Each `add` closes the gap by 2, and the gap is even, so the last loop ends at exactly `b`.

`short_sequence` below also has the best possible order of growth in the worst case. One operation at most triples a value, because $v + 2 \le 3v$ when $v \ge 1$. Going from 1 to $b$ therefore needs at least $\log_3 b$ operations. One operation also cuts $v + 1$ at most in half, so going from $a$ to 1 needs at least $\log_2((a+1)/2)$ operations.

**Complexity:**

| Function | List length | Largest value visited |
|---|---|---|
| `func` | $\lfloor \log_2 a \rfloor$ splits, at most one `dub`, about $b/2$ adds | $\max(a, b)$ |
| `short_sequence` | at most $L_a + 2L_b$, where $L$ is the bit length | at most $\max(a, 2b)$ |
| `shortest_sequence` with a limit | the minimum under the limit | the limit |

`func` runs in $O(\log a + b)$ steps, and its output has the same size. `short_sequence` uses $O(L_a + L_b)$ operations on integers. The search with a limit $M$ visits each value at most once, so it takes $O(M)$ time and memory. The search without a limit has no such simple bound. It always ends, but it can visit values well above `b`, so I use it only for small inputs.

**Variants:**

1. **Replay:** Apply the names one at a time and check each result. It is also the tool that tests the other functions.
2. **Short list for large numbers:** Build `b` from its binary digits. A direct build needs "double, then add 1", but `add` gives 2. The fix is to hold twice the number that we want.
   - Suppose that the current value is $2p$, where $p$ is the part of `b` built so far. The next bit $c$ turns $p$ into $2p + c$, so the value must become $4p + 2c$. That is one `dub`, plus one `add` when $c = 1$.
   - After the last bit, the value is $2b$, and one `split` gives `b`. When `b` is even, the value already equals `b` before the last bit, so the code stops there.
   - On the way down, the code stops splitting as soon as the bits of the value are the leading bits of `b`. The value 1 satisfies this for every `b`, so the loop ends.
   - From 1 to 7 the values are 1, 2, 4, 6, 12, 14, 7. This is longer than three adds, so the method helps only when `b` is large.
3. **Fewest operations:** Use breadth-first search and store the previous value and the operation for each new value. Then walk back from `b`. The code uses the length of `short_sequence` as a budget. With $r$ operations left, a value $v$ can fall no lower than $\lfloor v / 2^r \rfloor$. If that is still above `b`, the value is dropped safely.
4. **Bounded values:** Run the same search and drop every value above the limit. A path exists whenever the limit is at least $\max(a, b)$, because the path from `func` stays under it.

**Follow-ups:**

1. **Any path or the shortest:** For any path, I write the two loops. For the shortest path, I use breadth-first search, because every operation costs 1. A greedy rule needs a proof first. For example, from 10 to 7 the short answer is `split`, `add`, and the full walk down to 1 is wasteful.
2. **Bounded values:** `func` already stays within $\max(a, b)$. The short method can reach $2b$. This gap has a real cost when the cap is `b` itself and `b` is odd. An odd number $x$ with $2x > b$ cannot come from `dub`, and a `split` into it would need a value of at least $2x$, which is over the cap. Only `add` can produce it. If `a` starts at or below $b/2$, the path must add through every odd number between $b/2$ and $b$, which is about $b/4$ operations. For 1 to 23, the shortest list has 8 operations with no cap and 11 with a cap of 23.
3. **Proof that a path exists:** The walk down ends at 1. Then 1 reaches every odd number by adding 2, and `dub` followed by adds reaches every even number. This covers every pair.
4. **When `b` is one billion:** `func` returns about 500 million names, which wastes several gigabytes of memory in Python. `short_sequence` returns 41 names from `a = 1`, because one billion has only 30 bits. Another choice is to return runs such as ("add", 499999999).
5. **Testing many correct answers:** I check the property and not one fixed list. The test replays the list, confirms that it ends at `b`, and confirms that no value drops below 1. For the shortest version, it compares only the length with a plain search.

**Pitfalls:**

- The hint to go down to a small number is not enough by itself. Starting at 1 and adding 2 steps over every even `b`, and a loop with `while value != b` then never ends.
- Splitting until the value is 0 breaks the positive rule. After that, `dub` changes nothing, because 0 doubled is still 0, and the odd numbers can no longer be reached by adding 2.
- `add` means plus 2 here. Many people read it as plus 1.
- A breadth-first search over an uncapped range still ends, because a path exists for every pair. A depth-first search may never end.
- A recursive version of the climb fails for large `b`, because Python's default recursion limit is 1000.

**How to say it in the interview:**

1. "I will confirm that any valid path is fine, that I return operation names, and that values must stay at 1 or more."
2. "Breadth-first search would give the shortest path, but you do not need the shortest, so I can build a path directly."
3. "Halving always brings me to 1. From there, adding 2 reaches all odd numbers. If `b` is even, I double once first."
4. I write the two `while` loops and trace 10 to 7 and 3 to 8 by hand.
5. "The list has about $\log_2 a + b/2$ operations, and no value goes above the larger input."
6. "If `b` is huge, I can build it from its bits while holding twice the value, which cuts the list to logarithmic length."
