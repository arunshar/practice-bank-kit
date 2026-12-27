# o001 AI review card

**Task:** A disease spreads over a grid of healthy, infected and immune cells, one day at a time. The code must answer five groups of questions about it. They cover the time to full infection, the same question with immune cells, the end of an outbreak with recovery, outbreaks with an infection threshold and with deaths, and the best row or column to burn. It must also support the variants, such as eight directions and letter grids. The full statement, with the examples and the assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Treat it as a pull request from a colleague that you must review before it is merged.

**Your job in 30 minutes:**

1. Read `question.md` and then `ai_candidate.py`. Explain aloud what each part does.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output of the code and the expected output, and work out the expected output by hand from the rules.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

Read the code before you run the tests. Passing tests do not prove that the code is correct, so keep checking it against the statement after the tests pass.

**Commands:** Run these from the root of the bank.

```bash
practicebank test o001 --target candidate
git checkout -- coding/o001_infection_spread/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**Rules:** Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish. You may use an AI assistant if your interviewer allows it, but you must be able to defend every finding yourself.
