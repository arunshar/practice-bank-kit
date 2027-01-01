# t007: Solution

**Clarifying questions:**

- Is a BP run a list of 8 integers, or do you want real bit manipulation? I would build the list first and add the bits later.
- Must a BP group take exactly 8 values, even when a long repeat starts inside it? The seventh source example says yes.
- Is the last run RLE when the values left over are all equal? The third source example says yes.
- Can values be negative, and how large can a repeat count get?
- What should `append` do after `finish`?

**Brute force:** Store every value until `finish()`, then run the batch algorithm. This takes $O(n)$ time and $O(n)$ extra memory for the raw input, which breaks the streaming rule. A second simple version keeps the pending values in a list and rescans its equal prefix on every `append`. With an RLE run left open, one run of length $n$ then costs $O(n^2)$ time.

**Optimal approach:** The encoder can describe all pending values with a small state.

- `head` is the first pending value, and `head_count` is how many times it repeats from the start.
- `tail` holds the pending values after the head. It is empty while all pending values are equal.

The key insight is that the first different value settles the question for the head. The head cannot grow after that, so it either has at least 8 copies and becomes RLE, or it can only be part of a BP group.

For each new value, the encoder does one of four things:

1. If `tail` is empty and the value equals `head`, it adds 1 to `head_count`. Nothing is emitted, so the RLE run stays open.
2. If `tail` is empty, the value differs and `head_count` is at least 8, it emits `RLE[head, head_count]`. The new value becomes the head.
3. If `tail` is empty, the value differs and the head is short, it puts the value into `tail`. The pending values are now committed to BP.
4. If `tail` is not empty, it adds the value to `tail`.

After steps 3 and 4, a total of 8 pending values becomes one BP run, and the state is cleared. At `finish()`, an empty `tail` gives a final RLE run and a filled `tail` gives a final BP run.

The batch version applies the same rules with an index. It counts the equal values from the current position. It emits RLE when the count is at least 8 or reaches the end of the input, and otherwise it takes the next 8 or fewer values as BP.

**Why it is optimal:**

- **Time:** Each value must be read at least once, because changing an unread value would change the correct output. So $\Omega(n)$ is a lower bound for single appends, and the encoder does $O(1)$ work per value.
- **Memory:** The state is one value, one counter and at most 7 pending values in total whenever `tail` is not empty. The working memory is $O(1)$ apart from the output.
- **Number of runs:** With the minimum of 8, the greedy rules give the fewest runs that any legal split can have. The proof shows that after $k$ runs, the greedy position $p$ is never behind the position $q$ of another legal split. Assume $p \ge q$ and look at the next run of the other split.
  - If that run is BP, it ends at most at $q + 8$. Greedy moves by at least 8 or reaches the end, so it stays level or ahead.
  - If that run is RLE and ends at $e$, then either $p \ge e$ already, or $p$ is inside the same stretch of equal values. In the second case greedy takes the whole rest of the stretch with RLE, or takes 8 values because fewer than 8 equal ones are left. It passes $e$ in both cases, or it reaches the end of the input.
- The tests also compare the run count with a dynamic program over all legal splits. The proof uses the fact that both minimum sizes are 8, so it does not carry over to other minimum sizes.

**Complexity:** Let $n$ be the number of values and $k$ the number of runs.

| Part | Time | Space |
|---|---|---|
| `append(value)` | $O(1)$ for a minimum of at most 8, since a flush handles at most 8 values. $O(1)$ amortized for a larger minimum | $O(1)$ working state |
| Whole stream | $O(n)$ | $O(1)$ state plus $O(k)$ output |
| `append(value, count)` | $O(1)$ for a minimum of at most 8. For a larger minimum $m$, one call can emit up to $m/8$ groups | $O(1)$ |
| `encode_batch` | $O(n)$ | $O(k)$ output |
| `decode` | $O(n)$ | $O(n)$ output |
| `DecodingIterator` | $O(1)$ per value | $O(1)$ beyond the runs |

**Variants:**

- **Batch encoder:** `encode_batch` remembers where the current stretch of equal values ends. Without that, a minimum of $m$ makes the code recount a stretch shorter than $m$ after every BP group, and the time grows to $O(nm)$. With $m = 1000$ that can mean about 60 reads for each value, and the time becomes quadratic when $m$ grows in proportion to $n$. For a minimum of 8, a recount covers fewer than 8 values, so the simple version is also linear.
- **Iterator-style decoder:** `DecodingIterator` keeps the current run and the number of values already returned from it. `has_next()` loads the next run if needed and does not consume a value. It can read runs from a generator, so neither the runs nor the values need to fit in memory.

**Follow-ups:**

1. **Streaming:** This is the base solution. The state replaces the look-ahead of the batch version, and the tests check that both versions agree.
2. **Bulk input:** `append(value, count)` goes through the same cases with a count. An equal head grows by `count` in one step. If the pending values are committed to BP, the call fills the group with at most 7 copies, and all remaining copies become a new head. No loop runs over `count`, so a trillion copies cost one call.
3. **Real bit-packing:** The width is the bit length of the largest stored code. Value number $j$ goes to bit position $j \cdot w$, so 8 values of width $w$ fill exactly $w$ bytes. For the values 0 to 7 the width is 3 and the bytes are `88 C6 FA` in hexadecimal. Negative values need care, because two's complement turns -1 into 32 one-bits. The code uses zigzag encoding for groups that contain a negative value, which maps 0, -1, 1, -2 to 0, 1, 2, 3. A flag in the header tells the reader which mapping to undo. Using zigzag everywhere would need no flag, but a maximum of 7 would then need 4 bits.
4. **Configurable minimum:** The number 8 has two roles, and only the RLE minimum changes. A minimum below 8 needs no new logic. With a minimum such as 20, a head of 17 copies can turn out to be too short. The encoder then emits two full BP groups of the head value and keeps one copy pending. Forgetting this case creates a BP run with more than 8 values.
5. **Compression ratio:** The ratio depends on the format, so the size definition must come first. This format uses 6 bytes for `RLE[7, 9]`, which replaces 36 bytes, so the ratio is 6. `BP[1, ..., 8]` needs 2 header bytes and 4 data bytes for 32 original bytes, so its ratio is about 5.33. A ratio below 1 is possible, because one single value takes 6 bytes instead of 4.
6. **Smallest output:** The rules give the fewest runs, and they do not give the fewest bytes. Eight zeros followed by 1 and 2 take 9 bytes under the rules here, as `RLE[0, 8]` and `BP[1, 2]`. The split `BP[0 x8]` and `BP[1, 2]` takes 5 bytes, because a group of zeros has width 0. An encoder that wants the fewest bytes needs a cost comparison and some look-ahead. Real formats often fix the width for a whole page, which makes the header smaller and random access easier.
7. **Endless stream:** The encoder should pass each closed run to a callback or a file writer, so it no longer keeps the list. `finish()` then only writes the last run. A crash loses the open state, so a durable writer must also save the state or replay the input from the last saved position. A run count can grow without limit, so I would close a run at a fixed maximum and start a new one.
8. **Read position `i`:** Store the starting position of every run, or of every block of runs. A binary search finds the run in $O(\log k)$ time. An RLE run gives its value directly, and a BP run needs one shift and one mask.

**Pitfalls:**

- The streaming pseudocode in the source emits an RLE run as soon as 8 equal values are pending, and it removes them. Nine 1s would then give `RLE[1, 8]` and a second run, which contradicts the source's own fourth scenario, `RLE[1, 9]`. This solution keeps the run open. The source examples themselves are all consistent with the rules.
- An RLE run cannot be closed at the eighth copy, and a BP group must be closed at the eighth value.
- When 7 equal values are followed by a different one, the group is complete at once. The state must be cleared completely before the next value.
- The leftover copies of a bulk append must become a new head. Dropping them or placing them in `tail` breaks the next RLE run.
- Five pending copies of 3 must stay pending. Writing them out early would cut a repeat that may still grow, and it could also leave a short run in the middle of the output.
- An empty stream must not produce a run with count 0.
- In Java, a count stored as `int` can overflow, and comparing two `Integer` objects with `==` compares references outside the small cached range.
- In zigzag, the value $-2^{31}$ maps to $2^{32}-1$, which does not fit a signed 32-bit integer. Java needs a `long` or unsigned shifts here.

**Where it is used:** The source names columnar storage, as in Apache Spark, as a real use of this scheme.

**How to say it in the interview:**

1. "I will first confirm that BP means a list of 8 values for now, and that only the last run may be short."
2. "I will write the batch version first, because it shows the greedy rule in a few lines. I count equal values, take RLE if the count is at least 8 or reaches the end, and otherwise take 8 values as BP."
3. "For streaming, I keep one repeated value with its count and a small list of values after it. The first different value decides whether the repeated part is RLE or belongs to a BP group."
4. "I keep the RLE run open until the value changes, so nine equal values give one run of 9."
5. "I test the empty stream, one value, 7, 8 and 9 equal values, and a repeat that a BP group cuts. Then I compare streaming with batch on random input."
6. "The time is constant per value with at most 7 values in a mixed buffer. Next I can add bulk append, and then the real bit-packing with a rule for negative values."
