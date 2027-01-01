# g153 answer: CPU architecture oral and simulator design

**Core idea:** Treat the CPU as a set of queues with limits, and follow one instruction through them. For the simulator, separate two questions. The first is how the clock moves forward, and the second is how much of the real timing the model claims to reproduce. For the predictor module, separate prediction, history and training, because the three happen at different times.

## Clarify

1. Which decision will the simulator support? Choosing between two predictors needs a different model than predicting the run time of a program.
2. Which instruction set and which core do we target? I assume the 6-wide, 3 GHz core in the question file.
3. Is the input a trace or a running program? A trace is simple and repeatable. A running program can also show the wrong path.
4. How many cores are in scope? I start with one core and a simple memory model.
5. How large may the error be, and against which reference? I assume that the ranking of options must be right, and that real hardware counters or a trusted detailed model give the reference.
6. How long may one experiment take? I assume that an architect wants an answer within an hour.

**Requirements:** The results are repeatable, every module can be replaced, the statistics explain the result, and a pure speed change never alters a statistic.

**Non-goals:** I leave out power, chip area, operating-system devices and graphics.

## Scale

The speeds of the simulator are assumptions for planning, except where I say that I measured them.

1. **Work for one second of target time:** At 3 GHz and 2 instructions per cycle, one second is $6 \cdot 10^9$ instructions.
2. **Detailed simulation alone:** At 200,000 instructions per host second, that takes $6 \cdot 10^9 / 2 \cdot 10^5 = 30{,}000$ seconds, or about 8.3 hours.
3. **Sampling:** Take 30 regions. Each one warms the caches and the predictor with 50 million instructions in a fast functional mode at 10 million per second, which is 5 seconds. Then it runs 10 million instructions in detail, which is 50 seconds. One region takes 55 seconds, and 30 regions take 1,650 seconds, or 27.5 minutes. With 30 host cores this is about one minute plus the time to load checkpoints.
4. **Branch trace:** If one instruction in five is a branch, 100 million instructions hold 20 million branches. At 16 bytes per record that is 320 MB. The sample C++ module handled between 20 and 44 million branches per second in four runs on one Mac. So this trace takes about one second or less.
5. **Value of the predictor:** A rate of 5 mispredictions per 1,000 instructions (MPKI) at 15 cycles each costs 75 cycles per 1,000 instructions. That is 0.075 cycles per instruction. On a core that otherwise needs 0.5 cycles per instruction, it is 15% more time.
6. **Predictor state:** A gshare table with $2^{14}$ two-bit counters holds 32,768 bits, which is 4 KB.
7. **A DRAM miss at the head of the reorder buffer:** 80 ns is 240 cycles. A 512-entry buffer fills in $512 / 6 \approx 85$ cycles. The core can then stall for about 155 cycles.
8. **MSHRs and bandwidth:** With 16 MSHRs, 64-byte lines and 80 ns per miss, the limit is $16 \cdot 64 / 80\,\text{ns} = 12.8$ GB/s. To reach 40 GB/s, one core needs $40 \cdot 80 / 64 = 50$ misses in flight.

## API

The simulator core needs a small contract that every module follows. This block is a sketch, and I did not compile it.

```cpp
class Module {
 public:
  virtual void evaluate(Cycle now) = 0;   // read old state, compute the next state
  virtual void commit(Cycle now) = 0;     // make the next state visible
  virtual Cycle next_change(Cycle now) const = 0;  // now + 1 when it cannot tell
};

class MemoryPort {
 public:
  // Returns false when no MSHR is free, and the caller must try again later.
  virtual bool request(const MemRequest& r, Cycle now) = 0;
};
```

The predictor interface below is from `branch_predictor_sim.cpp`, which I compiled with `clang++` and ran.

```cpp
struct Prediction { bool taken; uint32_t index; uint64_t history_before; };

class BranchPredictor {
 public:
  virtual Prediction predict(uint64_t pc) const = 0;        // reads state, changes nothing
  virtual void push_history(bool) {}                        // one more outcome in the history
  virtual void restore_history(uint64_t) {}                 // after a wrong prediction
  virtual void train(const Prediction&, bool /*taken*/) {}  // when the branch resolves
  virtual uint64_t storage_bits() const = 0;
};
```

- `predict` is `const`, so looking at a prediction can never change the state by accident.
- `Prediction` carries the table index and the history from fetch time. Training uses exactly the entry that made the prediction, even though the history has moved on.
- `storage_bits` keeps comparisons fair, because every design gets the same bit budget.

## Data model

| Structure | Key fields | Rule that must always hold |
|---|---|---|
| Dynamic instruction | sequence number, pc, operands, destination, stage cycles, fault flag, prediction snapshot | The sequence number never repeats |
| Reorder buffer | ring of instructions, head, tail | Entries leave the head in program order |
| MSHR | line address, state, list of waiting requests | At most one entry for each line |
| Cache line | tag, coherence state, replacement bits | Two ways of one set never hold the same valid tag |
| TLB entry | virtual page, physical page, permissions, address-space id | A hit must match the address-space id, or the entry is global |
| Event | cycle, priority, insertion number | Ties break by priority and then by insertion number |
| Statistics | counters with names and units | Every cycle is charged to exactly one cause |

## Architecture

The target core:

```text
        +--------------------- redirect after a wrong prediction --------------+
        v                                                                      |
 [Predictor + BTB] -> [Fetch: L1I, I-TLB] -> [Decode] -> [Rename] -> [Dispatch] |
                                                            |            |     |
                                                   map table and         v     |
                                                   checkpoints    [Issue queue]|
                                                                         |     |
                                                                         v     |
 [Retire in order] <- [Reorder buffer] <- results <- [ALU | Branch | Load/Store]
        |                                                            |
        v                                                            v
 [Store buffer] ----------------------------> [L1D + D-TLB] -> [MSHRs] -> [L2] -> [L3] -> [DRAM]
                                                   |
                                                   v
                                             [L2 TLB] -> [Page walker]
```

The simulator:

```text
 [Workload or trace] -> [Functional model] -> instructions with known results
                                                      |
                                                      v
 [Config] -----> [Core timing model] <----> [Memory timing model]
                     ^          |                   |
                     |          v                   v
              [Predictor]   [Event queue and clock: step, or jump to the next change]
                                |
                                v
                 [Statistics] -> [Regression checks] -> [Report]
```

The functional model decides **what** each instruction computes, and the timing model decides **when**. This split lets me test correctness apart from timing.

## Deep dives

### Deep dive 1: follow four events through the pipeline

**Branch miss:** Fetch follows the predicted path. The branch waits in the issue queue until its operands are ready, and then it executes and finds the error.

1. The core removes every younger instruction from the reorder buffer and the queues.
2. It restores the register map from a checkpoint. It also restores the global history and the return-address stack.
3. It sends fetch to the right address.

The cost is at least the 15 cycles that refill the front end. It is much more when the branch waits for a load that missed the cache, because the core keeps fetching the wrong path until the load returns. Wrong-path loads can change cache contents, and they never change registers or memory as the program sees them.

**Cache miss:** The load checks the L1 cache and finds no match.

1. It looks for an MSHR with the same line address. If one exists, the load joins its waiting list, and this is a secondary miss.
2. If none exists, it takes a free MSHR and sends the request to L2. This is a primary miss.
3. If no MSHR is free, the load waits and tries again. This is a structural stall.
4. Independent instructions continue until the reorder buffer is full. Retirement is blocked when the load reaches the head.
5. When the line arrives, the MSHR wakes all of its waiting requests.

Two overlapping misses cost little more than one. So I report memory-level parallelism next to the miss rate.

**TLB miss:** The load has a virtual address and no translation.

1. The second-level TLB is checked.
2. On a miss, the hardware page walker reads the page table. With four levels and a 48-bit address, each level uses 9 bits and the page offset uses 12, so $4 \cdot 9 + 12 = 48$. A walk needs up to four memory reads. A page-walk cache skips the upper levels, and the reads themselves can hit in the data caches.
3. If the page is not mapped, the instruction gets a fault mark in the reorder buffer. The fault is raised only when the instruction reaches the head, so a wrong-path access never raises it.

**TLB reach** is the memory that the TLB covers. With 1,536 entries, 4 KB pages cover 6 MB, and 2 MB pages cover 3 GB. In a virtual machine with four levels on both sides, one walk can need 24 reads.

**Coherence change (MOESI):**

| State | Meaning | Is memory up to date? | May other caches hold the line? |
|---|---|---|---|
| M (modified) | The only copy, and it is dirty | No | No |
| O (owned) | This cache must supply the data and write it back | Not guaranteed | Yes, in S |
| E (exclusive) | The only copy, and it is clean | Yes | No |
| S (shared) | A read-only copy | Only if no cache holds O | Yes |
| I (invalid) | No copy | Not relevant | Not relevant |

Core 0 holds the line in M. Core 1 reads it, so core 0 supplies the data and goes from M to O, and core 1 goes from I to S. Memory is not written. Core 1 then writes the line. It asks for ownership, core 0 goes from O to I, and core 1 goes from S to M after the invalidation is acknowledged.

- **Why O exists:** A protocol without O writes the dirty line back to memory when another core reads it. O saves that traffic.
- **Why E exists:** A core that reads and then writes private data goes from E to M without any message.
- **The rule for correctness:** At any time, one core may write a line, or any number may read it.
- **The link to the pipeline:** Suppose another core invalidates a line that an unretired load has already read. In a strict memory model such as x86, the core may have to run that load again, or the program could see loads out of order.
- **What makes it hard:** Messages take time, so real controllers need extra states for changes in progress. For example, core 1 can lose its S copy while it waits for ownership. It then needs the data again.

### Deep dive 2: VIPT caches and the reorder buffer

**VIPT:** The cache uses virtual address bits to choose the set and compares physical tags. The set lookup and the TLB lookup run at the same time, which saves a cycle or more on every load. It is safe without extra work when the index bits lie inside the page offset:

$$\frac{\text{cache size}}{\text{ways}} \le \text{page size}.$$

A 32 KB cache with 8 ways has 4 KB per way, so it fits a 4 KB page. A 64 KB cache with 8 ways has 8 KB per way. One index bit then comes from the virtual page number, and two virtual addresses of the same physical line can land in two sets. The fixes are more ways, larger pages, page coloring in the operating system, or a check in the L2 cache that removes the second copy.

**Reorder buffer:** Instructions finish in any order and retire in program order. This gives three things. A fault is precise, a wrong path can be removed, and a store reaches the cache only after it is certain to be on the right path. The buffer also sets how far the core can look past a slow load. Doubling it helps only when independent work lies in the added part, and the issue queue, the registers and the load and store queues must grow with it.

### Deep dive 3: reading assembly aloud

```text
loop:
  ld   t0, 0(a0)     # 1
  add  t1, t1, t0    # 2  needs t0 from 1 and t1 from the previous iteration
  sd   t1, 0(a1)     # 3  needs t1 from 2
  addi a0, a0, 8     # 4
  addi a1, a1, 8     # 5
  addi a2, a2, -1    # 6
  bnez a2, loop      # 7  needs a2 from 6
```

1. **What it does:** It writes the running sum of an array into a second array.
2. **Limit from width:** Seven instructions on a 6-wide core need at least $7 / 6 \approx 1.17$ cycles per iteration.
3. **Limit from dependencies:** The chain through `t1` adds once per iteration, so it needs 1 cycle per iteration. The loads do not depend on each other, so they overlap.
4. **Limit from the front end:** Many cores handle at most one taken branch per cycle. Each iteration has one, so this limit is 1 cycle per iteration when fetch can continue at the target in the same cycle. On a simpler core, the fetch group ends at the taken branch. Seven instructions then need two groups of up to six, and the limit is 2 cycles.
5. **The answer:** The largest limit wins. An iteration takes about 1.17 cycles at best, and 2 cycles on a core whose fetch group ends at each taken branch. Cache misses and a narrower load or store path can only add to this.
6. **Memory effect:** Now suppose that `a1` equals `a0 + 8` at the start. Each store writes the value that the next load reads. The chain becomes load, add, store, load. With about 5 cycles to forward a store to a load and 1 cycle for the add, an iteration needs about 6 cycles. The text of the loop has not changed.
7. **Speculation:** The core predicts that the load does not conflict with an older store whose address is unknown. A wrong guess removes the load and the instructions after it. A memory-dependence predictor learns to wait.
8. **Branch:** The branch is taken until the last iteration. A simple predictor misses once at the exit.

### Deep dive 4: time and fidelity are two separate axes

**Time** says how the clock moves. A cycle-stepped model calls every module in every cycle. An event-driven model jumps to the next cycle in which something is scheduled. **Fidelity** says what the timing claims. A cycle-accurate model is meant to match the cycle count of a given design. A cycle-approximate model replaces details with simpler rules and accepts an error.

| | Cycle-accurate | Cycle-approximate |
|---|---|---|
| **Cycle-stepped** | It models each latch and arbiter in every cycle. It is slow, the order inside a cycle is easy to define, and a wrong cycle is easy to find in a log. | It ticks every cycle and uses fixed latencies or simple queues. It is faster to write, and its error comes from the missing contention. |
| **Event-driven** | It schedules each change at its exact cycle. It is fast when little happens, such as during DRAM waits. The order of events in one cycle needs strict rules, and bugs are harder to trace. | It schedules whole operations with estimated latencies. It is usually the fastest of the four, and it can hide effects such as full queues. |

- An event-driven model is not approximate by nature. Its accuracy depends on the rules inside the events.
- A busy out-of-order core changes state in nearly every cycle, so an event queue there adds work and skips little. A memory system is often idle between changes, so events fit it well.
- I would step the core and use events for memory. When every module reports a later `next_change`, the clock jumps to the earliest one.
- **Order inside a cycle:** `evaluate` reads old state only, and `commit` publishes the new state. The result then does not depend on the order in which modules are called. Events with equal cycles use the priority and then the insertion number, so each run is identical.

### Deep dive 5: the branch-predictor module

**State:** The sample has a table of two-bit counters, a global history register and a snapshot for each unresolved branch. A full front end also needs a branch target buffer for target addresses and a return-address stack. Direction accuracy alone does not cover those.

**Update timing:** This is the part that interviewers press on.

| Step | When | Reason |
|---|---|---|
| Read the counter | Fetch | The next address is needed at once |
| Shift the predicted outcome into the history | Fetch | The next branch needs recent history, and the real outcome is not known yet |
| Restore the history | After a wrong prediction | The younger outcomes came from the wrong path |
| Train the counter | Resolve or retire | Training at retire keeps wrong-path branches out of the table, and it reacts later |

**Measured results:** I ran the C++ file with a table of $2^{12}$ counters. Gshare uses 12 history bits. The `loop` trace has one branch that is taken 9 times out of 10. In the `copy` trace, branch A is pseudo-random and branch B repeats the result of A. Each trace has 100,000 branches, and every branch stands for 5 instructions.

| Trace | Predictor | Unresolved branches | History updated at | Accuracy | MPKI |
|---|---|---|---|---|---|
| loop | bimodal | 0 | not used | 90.00% | 20.00 |
| loop | gshare | 16 | fetch | 100.00% (rounded) | 0.00 |
| loop | gshare | 16 | resolve | 90.00% | 20.00 |
| copy | bimodal | 0 | not used | 50.05% | 99.91 |
| copy | gshare | 16 | fetch | 74.73% | 50.54 |
| copy | gshare | 16 | resolve | 64.45% | 71.11 |

- The `copy` trace has a limit of about 75%, because A cannot be predicted and B can.
- The late history loses part of the gain. B then has to be predicted before the result of A reaches the history, except when A was wrong and the model waited for it.
- On the `loop` trace with late history, the queue is empty after each miss. The next 17 predictions would see the same old history, and the next exit is already the tenth one. So the exit looks like any other iteration.
- At 15 cycles per miss, 20 MPKI cost 0.3 cycles per instruction.

**Limits of the sample:** The trace has only the correct path, so wrong-path branches never touch the predictor. The delay counts branches, while a real core counts cycles. The model ranks predictors well enough for a first choice, and the full core model must confirm it.

**Accuracy and speed of the module:** A virtual call for each prediction is clear and costs host time. In the full simulator I would make the predictor a template parameter, so the compiler can inline it. A larger table can also cost target time, because a slow read delays fetch. Real designs often use a small fast predictor first and let a larger one correct it a few cycles later.

### Deep dive 6: make the simulator faster without losing the needed fidelity

I change one thing at a time in this order.

1. **Measure first:** Use a host profiler. Report thousands of simulated instructions per second for each workload.
2. **Changes that must not alter any statistic:** Skip idle cycles, cache decoded instructions, use fixed-size rings in place of heap allocation, keep hot fields together in memory, remove virtual calls from the inner loop, and compile out logging. Every counter must match the old version exactly.
3. **Changes that reduce the work:** Use sampled regions, checkpoints and functional warming. These add a sampling error, so I report a confidence interval. Cold caches at the start of a region bias the result, and the warm-up must be long enough.
4. **Changes that reduce fidelity:** Replace a detailed DRAM model with a queue and a fixed latency when the study is about the front end. Keep the detailed model when the study is about memory. Set the allowed error first, and then check it on workloads that were not used for tuning.
5. **Parallel runs:** Different workloads, regions and configurations are independent, so run them as separate processes. This is simple and keeps each run repeatable.

## Trade-offs

| Choice | I pick | It gives | It costs | I would change it when |
|---|---|---|---|---|
| Input | Trace for the predictor, execution-driven for the full core | Fast, repeatable early studies | No wrong path in the trace | The design changes what is fetched on the wrong path |
| Time | Stepped core, events for memory | Simple core code and cheap waits | Two mechanisms to maintain | The core is idle most of the time |
| Same-cycle order | Evaluate, then commit | Results do not depend on the call order | Two passes and some extra state | Profiling shows that the copies dominate |
| History update | At fetch, with a repair | Fresh history | A snapshot for each branch | The pipeline is so short that branches resolve at once |
| Counter training | At retire in the full model | No wrong-path updates | Later learning | Measurements show that the delay hurts more |
| Parallelism | Many processes | Repeatable runs | No faster single run | One run with 64 cores is the bottleneck |

## Failure modes and monitoring

1. **Wrong instruction results:** At retire, compare each instruction with the functional model. Stop at the first difference and print the last instructions.
2. **Deadlock:** If nothing retires for a fixed number of cycles, such as 100,000, stop and dump the reorder buffer head, the MSHRs and the event queue.
3. **Broken coherence:** Check after every state change that a writer has the only valid copy. Random tests on few lines with many cores find races quickly.
4. **Results that change between runs:** The usual causes are hash order, uninitialized memory and events without a tie rule. Run each regression twice and compare all counters.
5. **Silent timing change:** Keep golden statistics for small programs with known answers, such as a chain of dependent loads that measures memory latency. Any change needs a written reason.
6. **Error against hardware:** Track the error in cycles and also in the causes, such as branch misses and cache misses. Two errors can cancel in the cycle count.
7. **Slow simulator:** Track simulated instructions per second in continuous integration, and alert on a clear drop.

## Follow-ups

1. **How do you know that the simulator is right?** I check three layers. The results match the functional model. Small programs with an answer that I can work out match that answer. Full workloads match hardware counters within the agreed error. I also check that the model moves in the right direction when one parameter changes.
2. **The accuracy rose and the speed fell. Why?** The new predictor may take longer to read. It may fix cheap misses and miss more branches that depend on slow loads. Wrong-path loads may also have been useful prefetches before. I would compare the cost per miss for each branch address.
3. **Several host threads for one run?** It is possible to run cores in parallel and synchronize at intervals. An interval no longer than the smallest latency between cores keeps the exact order, and it limits the gain. A longer interval is faster and adds error. I would first use the host cores for independent runs.
4. **Wrong-path fetch:** The model needs the program code to know what the wrong path holds. Those instructions read the predictor, move the history and load cache lines. They are removed after the branch resolves, and the history and return stack are repaired.
5. **After gshare:** I would model TAGE. It keeps several tables that use longer and longer history, and its entries carry tags. Easy branches use short history, and hard ones use long history. The tags reduce the harm when two branches share an entry. It needs more state per snapshot and more careful allocation rules.
6. **64 cores:** Use a directory in place of a broadcast, because a broadcast reaches every core on each miss. The simulator cost grows with the number of messages, so count messages for each miss as a first check.

## What a strong answer shows at each level

- **L3:** The candidate draws the pipeline from memory and follows one miss through it correctly. They name true dependencies in a short loop. They can write a two-bit counter table and say why the history needs repair.
- **L4:** The candidate also puts numbers on each effect, such as the cost of a misprediction or the bandwidth limit of the MSHRs. They separate time advance from fidelity without a prompt. Their module has clear interfaces and tests with known answers.
- **L5:** The candidate starts from the decision that the simulator must support and chooses the fidelity to match. They plan validation and sampling error, and they know which shortcut breaks which study. They find second-order effects such as wrong-path prefetches.
