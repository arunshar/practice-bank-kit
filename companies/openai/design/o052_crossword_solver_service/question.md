# o052: Distributed crossword puzzle solver

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, infrastructure engineer | **Level:** not reported | **Round:** onsite system design, length not shown | **Reported month:** Aug 2026 | **Mentions:** 3 (1 of them in the August to October 2026 trend count)

**Source:** a reported OpenAI interview (Aug 2026). The frequency label is low.

**Tags:** distributed systems, DFS, job system, scheduling, backtracking, messaging, Redis, concurrency

## Problem

Build a service that fills in a crossword. A client sends the shape of the board and names a word list. The service returns one complete and legal fill.

The input has two parts:

1. **Board:** The board is a set of slots. Each slot has a start cell, a direction (across or down) and a length. A slot may also carry a clue.
2. **Dictionary:** The dictionary holds about 1 million words.

A fill is legal when two rules hold:

- Every slot holds a dictionary word of exactly the slot's length.
- Two slots that share a cell put the same letter in that cell.

The service must accept a puzzle, report its progress, and return the finished fill. One legal fill is enough.

The prompt sounds like a coding question, but it is graded as system design. The interviewer wants you to show that one machine cannot search this space. You then design a system that divides the search among many workers, much like a job scheduler.

## Examples

**Submit a puzzle:**

```text
POST /puzzles
{"width": 50, "height": 50,
 "slots": [{"start_row": 0, "start_col": 0, "direction": "across", "length": 5, "clue": "A greeting"}, ...],
 "dictionary_id": "en-1m"}

-> {"puzzle_id": "abc123", "status": "pending"}
```

**Check progress:**

```text
GET /puzzles/abc123
-> {"puzzle_id": "abc123", "status": "solving",
    "progress": {"explored_states": 150000, "active_workers": 8}}
```

**Read the fill:**

```text
GET /puzzles/abc123/solution
-> {"puzzle_id": "abc123", "status": "solved",
    "solution": [{"slot_id": 1, "word": "HELLO", "direction": "across", "position": "1-Across"}, ...]}
```

**How one choice limits another:** Slot 1 (across) can be HELLO, HELPS or HELIX. Slot 2 (down) can be ELITE, EMBER or ENTER. The two slots cross at a cell where HELLO has an L. After slot 1 takes HELLO, only ELITE still fits slot 2.

## Constraints

- The board is about 50 x 50 cells and has about 100 slots. The interviewer may leave the size vague at first, so confirm it early.
- The dictionary has about 1 million words. The report expects 1,000 to 10,000 candidates per slot after grouping by length.
- A solve may take minutes. This is a batch job.
- The service must find a fill whenever one exists.
- The service does not create puzzles, interpret clues, list every fill, or offer an editing screen.

## Variants

1. **Distributed depth-first search (DFS):** This is the standard answer. It covers the whole space, so it can also prove that no fill exists.
2. **Stochastic search:** Simulated annealing or a similar guess-and-improve loop is accepted, and it can carry the whole round. The interviewer will then question whether it is correct and complete, so keep DFS ready as the fallback.

## Follow-ups

1. **Duplicate work:** How do you stop several workers from exploring the same state? Ask what "duplicate" means before you choose a mechanism.
2. **Slot order:** Which slot should the search fill next, and why?
3. **Load balance:** Some tasks end at once and others run for a long time. How do you keep every worker busy?
4. **Dead ends:** How do you reject a bad branch before you explore it?
5. **Early stop:** One worker finds a fill. How do the others learn that they should stop?
6. **Crashes:** What happens when a worker dies? What happens when the coordinator dies?
7. **No fill:** How does the system know that a puzzle has no solution?
8. **Search order:** Why use DFS here and not breadth-first search (BFS)?
9. **Stochastic method:** Is simulated annealing correct, and is it complete?

## Assumptions

The report leaves these points open. `answer.md` uses the stated choices.

1. **Repeated words:** The report does not say whether a word may appear twice. The default allows it, because the prompt gives no rule against it. A request flag can forbid it.
2. **Candidates per slot:** The proof uses 1,000 words per slot, as the report does. An even split of 1 million words over 20 lengths gives 50,000, so 1,000 is a cautious figure.
3. **Letters:** Words use A to Z only, and the service converts input to uppercase.
4. **Clues:** The service stores clues and ignores them.
5. **Crossings:** The slot list defines every crossing. A run of letters that is not a listed slot does not have to be a word.
6. **Meaning of "must find":** The search covers the whole space and never drops a branch without proof. The time to finish has no firm upper limit, because crossword filling is NP-complete in general. "Minutes" is therefore a target.
7. **Dictionary:** A dictionary version never changes after it is published, and each puzzle is tied to one version.
8. **Worker pool:** The pool has 1,000 cores and is shared by at most 20 active puzzles.
9. **Search speed:** One core visits 100,000 search nodes per second. This is a planning number, and a benchmark must confirm it.
10. **Unsolvable puzzles:** `unsolvable` is a final status of its own. `failed` means that the system stopped without an answer.
11. **Duplicate semantics:** Two live tasks never cover the same branch. A task may run again after a crash, but its result counts only once.
