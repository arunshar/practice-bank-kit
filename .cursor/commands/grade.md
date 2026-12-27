# Grade the attempt

Grade the attempt that the person has just finished. This command opens the solution files.

1. Ask for the time cost, the space cost and one edge case that the person worried about.
2. For a coding question, run `practicebank --bank <bank> test <id>` and report the result.
3. Open `solution.md` and `solution.py`, or `answer.md`, and compare the attempt with them. Accept a correct approach that differs from the reference.
4. Give a score from 0 to 4 for correctness, cost, code clarity and communication, with one sentence of evidence for each. For a design or machine learning question, score requirements, main design, trade-offs and communication.
5. Name the one change that would help the most.
6. Suggest a result and ask the person to confirm it. `solved` means that the attempt passed in time with no hint above rung 2. `slow` means that it passed late, or with rung 3 or 4. `missed` means that it did not pass, or that the person gave up.
7. Run `practicebank --bank <bank> review log <id> <result> --minutes <n>`.
