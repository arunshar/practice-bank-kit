# n012 solution: Weighted data batcher with resumable state

The source shows no examples, so there was no source example to check. The interface comes from the source, and the exact rules come from the Assumptions list in question.md.

**Clarifying questions:**

- Does `offset` count examples from the start of the dataset, and is a large offset cheap? I assume yes to both. I read the registry cell first, because that interface is the specification.
- What should happen when a dataset runs out? I support stop and wrap, and I stop by default.
- Which order do you want inside a batch? I use sorted names, with the examples of one dataset together.
- Must the state move to a new process? I assume yes, so it holds only JSON values.
- For a batch size that does not divide, do you need the exact ratio or only the expected ratio? This decides the design of Part 3.

**Brute force:** Save only the number of finished batches $n$. To resume, build a new batcher and call `next_batch()` $n$ times. This gives the right batches, but it reads $nB$ examples again for batch size $B$. A run that stops after millions of steps then waits a long time before it trains. The question rules this out.

**Optimal approach:** The key insight is that an open iterator does not need to be saved. For each dataset, the number of examples already used is exactly the `offset` that reopens it at the right place. The state is therefore one integer per dataset, plus whatever decides the next split of slots.

1. **Part 1:** Let $T = \sum w_i$. Each batch takes $B w_i / T$ examples from dataset $i$, in sorted name order. Iterators stay open between batches.
2. **Part 2:** `state_dict()` copies the positions. `load_state_dict()` checks the state, stores the positions and drops every open iterator. The next read opens each dataset once at its saved offset.
3. **Part 3 with exact shares:** Split $B w_i$ into a base $\lfloor B w_i / T \rfloor$ and a remainder $r_i = B w_i \bmod T$. The base slots are the same in every batch. The leftover is $L = \sum r_i / T$ slots per batch.
4. Keep a credit for each dataset, in units of $1/T$ of an example. Each batch adds $r_i$ to the credit. A dataset that receives a leftover slot pays $T$.
5. Give each leftover slot to a dataset with a positive credit. Choose the one that would reach a full slot soonest, which is the smallest $\lceil (T - c_i) / r_i \rceil$. Sorted name order breaks ties.
6. The credits are part of the state. All of this is integer arithmetic, so no floating point error can build up.

When $B$ is a multiple of $T$, every remainder is 0 and the code does exactly Part 1. In Example 3, $T = 3$, the base is 1, each remainder is 1 and there is one leftover slot. The credits start at $(1, 1, 1)$ and A wins the tie. The next batch sees $(-1, 2, 2)$ and B wins. The third batch sees $(0, 0, 3)$ and C wins, so all credits return to 0.

A simpler rule gives the slot to the largest credit, and it is a good answer in 55 minutes. I tried it on 6,000 random mixes of one to eight weights from 1 to 30, with batch sizes from 1 to 20. It stayed within one example on 5,999 of them. It failed for weights 3, 1, 28, 1, 23, 3, 10 with batch size 1, where one dataset was off by a full example. The deadline rule in step 5 changes one line and has a proof.

**Why it is optimal:**

- **Work:** Every batch returns $B$ examples, so $\Omega(B)$ work is needed. Resuming opens each needed dataset once and reads no old example.
- **The bound of one example:** Look only at the leftover slots. The $j$-th leftover example of dataset $i$, counted from 0, becomes available in the batch where its ideal share first passes $j$. It is due by the batch where its ideal share reaches $j + 1$. Ideal fractional sharing finishes each example inside its own window and uses exactly $L$ slots per batch. The windows start and end at whole batches, so a fractional schedule implies a whole-number schedule, by the integrality of bipartite matching. Unit jobs with whole-number windows on $L$ equal slots are scheduled correctly by the earliest deadline first rule whenever any schedule exists. Meeting every window keeps each count at the floor or the ceiling of its ideal share, so the error is always below 1.
- **Exactness:** After $T$ batches the ideal shares are whole numbers. An error below 1 between whole numbers is 0, so the ratio is then exact.

**Complexity:** Let $K$ be the number of datasets. There are fewer than $K$ leftover slots, because each $r_i < T$. I assume that `get_iterator` takes constant time.

| Operation | Exact shares | Random names |
|---|---|---|
| `next_batch` | $O(B + K^2)$, or $O(B + K \log K)$ with a heap | $O(B \log K + K)$ |
| `state_dict` | $O(K)$ | $O(K)$ plus 625 generator words |
| `load_state_dict` | $O(K \log K)$ with the name sort | $O(K \log K)$ plus 625 generator words |
| First batch after a resume | at most $K$ opens and $B$ reads | at most $K$ opens and $B$ reads |
| Memory | $O(B + K)$ | $O(B + K)$ |

Wrapping adds one open for each new pass over a dataset.

**Variants:**

1. **Random names per slot:** Build the running sums of the weights once. For each slot, draw an integer in $[0, T)$ and use `bisect_right` on the running sums. Name $i$ owns exactly $w_i$ integers, so its probability is $w_i / T$. The batcher owns a private `random.Random(seed)`, and the state includes the generator state. Saving only the seed would restart the draws from the beginning.
2. **Offset on a sampling API:** A single global offset cannot say how far each dataset has moved unless you replay the draws. The offset on `get_iterator` gives each dataset its own position, so this older wording should not change the code.

**Follow-ups:**

1. **A short dataset:** There are three choices.
   - Stopping is the safe default, because nobody sees repeated data by accident. My error leaves the batcher unchanged, so the caller can decide.
   - Wrapping keeps the ratio, but the short dataset repeats and the model may memorize it. I count passes in `epochs` so that this is visible in the logs.
   - Dropping the dataset and sharing its slots changes the ratio. The caller can do this by catching `DatasetExhausted` and calling `set_weights` without that name.
2. **Changing weights:** `set_weights` keeps all positions, so no example is repeated or skipped. It clears the credits, because they are measured in units of the old total. This forgets less than one example per dataset for each change. If the weights change at every step, that loss can add up, and I would then carry the credits over as fractions. The state stores the current weights, so a resumed run does not fall back to the old configuration.
3. **Several GPUs:** `ShardedRegistry` gives rank $r$ of $W$ the examples $r, r + W, r + 2W, \dots$ The ranks share no example, and local offset $k$ maps to global offset $r + kW$. There are four points to raise.
   - Each rank still reads past the examples of the others. Splitting by file avoids that cost.
   - All ranks round in the same direction, so the error over the whole job can approach $W$ examples. One schedule for the global batch, with each rank taking a slice, keeps it below 1.
   - Shards can differ by one example, so one rank may stop before the others and leave them waiting. The ranks must agree to stop together, or the tail must be dropped.
   - A resume with a different $W$ breaks the local offsets. A saved global position with a global schedule works for any $W$.
4. **Test plan:**
   - Save at every step, load into a new object through JSON, and compare with an unbroken run.
   - Use a registry that records its calls, and check that a resume opens each dataset once and reads only one batch.
   - Compare the divisible case with plain slices of the lists. Check the bound of one example on random mixes.
   - Cover one dataset, an empty dataset, an exact end, several wraps in one batch, a read error in the middle of a batch, and damaged states.
   - Check that the shards share no example and together cover the data.
   - Before a real run, kill a small training job and compare a hash of the example ids after the restart. Then log the share and the pass count of every dataset.
5. **Which design to choose:**
   - **Variance:** Exact shares stay within one example of the target. With random names, the count of a dataset with share $p$ has standard deviation $\sqrt{nBp(1-p)}$ after $n$ batches. For $B = 32$ and $p = 0.5$, that is about 2.8 examples in a single batch. The relative error shrinks like $1/\sqrt{nB}$.
   - **Determinism:** Both designs repeat exactly after a resume. Exact shares need only small counters. Random names need the generator state, and the draws may depend on the library version.
   - **Exposure bias:** Leftover slots without counters are biased. With weights 1, 1, 1 and batch size 4, always giving the extra slot to A makes its share 50% where it should be 33.3%. Counters remove that bias, but the pattern repeats with a fixed period. Random names have no pattern and the right expected share, but a rare dataset can be absent for many batches by chance.
   - **My choice:** I use exact shares by default, because the mixture is easy to check and small weights are served on schedule. I use random names when the weights are real numbers or change at every step, or when a fixed pattern could interact with the training schedule.

**Practice plan:** The source reports that several candidates had to rewrite Part 2, so practice it first. Aim to write Part 1 in less than 15 minutes. Then compare a resumed batcher with an unbroken one, and write Part 3 both ways.

**Pitfalls:**

- Saving the iterator object, or copying the whole dataset into the state.
- Keeping old open iterators after `load_state_dict`. The positions are then right, but the next examples are wrong.
- Returning the internal dict from `state_dict()`. The next batch then changes the saved checkpoint.
- Leaving the credits or the generator state out of the state. The first resumed batch can look right while later ones differ.
- Giving the leftover slots to the first datasets in every batch.
- Committing positions one example at a time. An error in the middle of a batch then loses examples.
- Wrapping an empty dataset, which loops forever without a check.
- Counting prefetched examples as used. Save the state that belongs to the last batch that the training loop consumed.

**How to say it in the interview:**

1. "I will read the registry cell first. The offset is on `get_iterator`, so each dataset has its own position."
2. "For Part 1, each dataset gets a fixed count per batch. I go through the names in sorted order, so the run does not depend on the order of the config."
3. "For Part 2, an iterator is only a cache. The state is the count of used examples per dataset, and a resume opens each dataset at that offset. I will test it against an unbroken run at every step."
4. "For Part 3, there are two designs. Counters keep the ratio within one example. Random draws are right on average but have variance. I will write the counters first, and they go into the state."
5. "When the batch size divides evenly, all the remainders are zero, so this is the same code as Part 1."
6. "Before real training, I would decide what happens when a dataset runs out, use one global schedule across the GPUs, and run a kill and resume test."
