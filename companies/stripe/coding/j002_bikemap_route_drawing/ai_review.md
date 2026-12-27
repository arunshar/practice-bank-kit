# j002 AI review card

**Task:** The script loads a recorded bike ride, asks a map API for an image over HTTP, and saves that image. It then adds the start and end markers, the route in alternating colors, and the landmarks with their nearest track points. It also covers the CSV input, the pixel projection, the distance to the drawn line, the speeds and the route simplifier. The last functions in the file cover Variants 7 to 9. The full statement, the exact rules and the assumptions are in [question.md](question.md).

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions as the interface in question.md. Nobody has reviewed it yet, so do not trust it because it reads well.

**Your job, in 30 minutes:**

1. Read the code against question.md before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, and state the expected output and the actual output.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Say which rule of the statement you are checking and why.

**Commands:** Run these from the root of the bank.

```bash
practicebank test j002 --target candidate
git checkout -- coding/j002_bikemap_route_drawing/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate after your edits, and it works once the card is committed. Passing tests do not prove that the code is correct.

Keep `ai_review_answers.md` and `solution.py` closed until you finish.
