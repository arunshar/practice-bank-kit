# m018 AI review card

**Task:** Two parallel sensor lines record only the times at which dinosaurs cross them. Pair each crossing of the first line with a later crossing of the second line, using a window of believable travel times, and report the speed of each pair. The same file also answers four related questions: a version for a very long second line, a version that pairs the smallest gaps first, a filter by speed, and a filter in miles per hour. Read `question.md` for the full statement, the examples and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that statement. It has the same five public functions as the reference solution. Treat it as a pull request from a teammate that you must approve or reject.

**Your job:** You have 30 minutes. Do these steps in order, and speak your reasoning aloud.

1. Read the code before you run anything, and say what each function promises.
2. Find the problems. Check the results, the edge cases and the running times that the docstrings state.
3. Prove each problem with a failing input. Give the expected output and the output that the code produces. For a problem with running time, give a measured count or time.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test m018 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/m018_dinosaur_speed/ai_candidate.py
```
