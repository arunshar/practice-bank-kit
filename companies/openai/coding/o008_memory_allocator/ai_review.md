# o008 AI review card

**Task:** Build a memory allocator over a row of numbered units. `malloc` takes the leftmost free run that is long enough and returns its first address. `free` gets only the pointer, releases that block and joins it with its free neighbors. The interviewer wants logarithmic time per call. The file also covers five variants: the caller passes the size back, best fit, aligned pointers, resizable blocks, and calls from many threads. Read [question.md](question.md) for the full statement, and pay attention to its Assumptions section.

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It defines `Allocator`, `MemoryAllocator`, `BestFitAllocator`, `AlignedAllocator`, `ResizableAllocator` and `ThreadSafeAllocator`. Treat it as a pull request that you must approve or send back.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input, the output that you got and the output that the statement requires.
4. Fix each problem in `ai_candidate.py`. Keep the public API and the stated complexity.
5. Say which tests were missing. Passing tests do not prove that the code is right.

Speak your reasoning aloud, as you would in the real round.

**Commands:** Run these from the top folder of the bank.

```
practicebank test o008 --target candidate
git checkout -- coding/o008_memory_allocator/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

When you finish, compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
