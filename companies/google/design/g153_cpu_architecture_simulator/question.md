# g153: CPU architecture oral exam and simulator design, including a branch-predictor module

**Metadata:** kind system-design, topic ML system design, roles performance engineer and CPU architect, level L3 in the report, round onsite deep dive, no length stated, single report, last asked 24 Jul 2026, mentions 1, difficulty hard.

**Source:** a reported Google interview (Jul 2026). The source links one related discussion.

## Problem

This is a specialist loop for a CPU architect. It is held by video and in English. It has three technical rounds and then a behavioral talk with the hiring manager. The technical rounds cover three kinds of work.

1. **Assembly test:** You complete a test about assembly code. The source does not describe its format.
2. **Microarchitecture oral:** You explain how a modern CPU works. The listed topics are branch prediction, MOESI coherence, caches, MSHRs (miss status holding registers), VIPT caches (virtually indexed, physically tagged), TLBs, page walks and reorder buffers.
3. **Simulator design in C++:** You compare ways to build a CPU simulator, make one faster, and design one module.

The simulator part has three tasks:

- Compare the two ways to advance time, which are cycle-stepped and event-driven. Keep that apart from the fidelity level, which is cycle-accurate or cycle-approximate.
- Explain how to make a simulator faster while it keeps the fidelity that its use case needs.
- Design a branch-predictor module for a simulator. Justify its interface, its state, the time of its updates, and the balance between accuracy and speed.

## Examples

The source gives no code and no sample question. These prompts are mine, and they match the topics in the source.

| Part | Example prompt |
|---|---|
| Assembly | Mark the dependencies in a seven-instruction loop that computes a running sum. How many cycles does one iteration take on a wide out-of-order core? |
| Microarchitecture | A load misses in the L1 cache and in the TLB. Say what happens in each pipeline structure until the load retires. |
| Coherence | Core 0 holds a line in state M. Core 1 reads it and then writes it. Name every state change. |
| Simulator | Your simulator runs 200,000 instructions per second. How do you evaluate a workload with six billion instructions? |
| Module | When do you update the global history, and what do you do after a wrong prediction? |

## Constraints

- The questions are hard, and the interviewer gives hints when the reasoning goes in a useful direction.
- A definition alone is not enough. Connect each mechanism to pipeline behavior, to correctness, or to a performance effect that you can measure.
- The source names no instruction set and no target machine.

## Variants

These variants are mine.

1. **Trace-driven or execution-driven:** The input is a recorded list of instructions, or the simulator runs the program itself.
2. **Another module:** Design the L1 cache with its MSHRs, or the TLB with its page walker, in place of the predictor.
3. **Many cores:** The simulator must model coherence traffic between 64 cores.

## Follow-ups

The source asks for the comparisons above and lists no separate follow-ups. These are mine.

1. How do you know that the simulator is right?
2. Your predictor gains accuracy in the trace model and loses speed in the full model. What could explain it?
3. Would you run the simulator on several host threads?
4. How does the predictor interact with the instruction fetch of the wrong path?
5. Which predictor would you model after gshare, and why?

## Assumptions

- **Target core:** A core with a 3 GHz clock that fetches and retires up to 6 instructions per cycle. It has a 512-entry reorder buffer and a minimum branch penalty of 15 cycles. These numbers are invented for the arithmetic. They do not describe a real product.
- **Memory:** A load takes 5 cycles on an L1 hit, and a DRAM access takes 80 ns. Cache lines hold 64 bytes, and pages hold 4 KB.
- **Use case:** The simulator compares design options early in a project. It must rank the options correctly, and a small absolute error is acceptable.
- **Assembly:** The examples use RISC-V, because it is short to read. Ask which instruction set the test uses.
- **Code:** `branch_predictor_sim.cpp` in this folder is part of the answer, so open it only after your own attempt.
