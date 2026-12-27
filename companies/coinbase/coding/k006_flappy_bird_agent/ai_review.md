# k006 AI review card

**Task:** The code plays a Flappy Bird game. In every frame it receives the position and speed of the bird and the next pipe, and it decides whether to jump. The main agent plans ahead and looks for a series of jumps that survives as long as possible. The module also holds the rules of one frame, two simpler policies for comparison, and a local simulator that plays whole games. The full statement, the examples, the variants and the assumptions are in `question.md`. Treat the assumptions as part of the specification.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public API as the reference solution. The author wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**
1. Read the code before you run anything, and say what each part is meant to do.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that the specification requires.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is right, so compare the code with the statement as well.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test k006 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/k006_flappy_bird_agent/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Explain your reasoning aloud, as you would to an interviewer.
