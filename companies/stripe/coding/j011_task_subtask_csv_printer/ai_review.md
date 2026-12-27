# j011 AI review card

**Task:** The input is CSV text. Each row is a task or a subtask, and a subtask names its parent. The rows come in any order. The code must list the tasks, group the subtasks under their tasks, and draw the full hierarchy as a tree of any depth with a different connector for the last child. It must also support both orders of the ID columns, work out an unknown order, accept a custom drawing style, and print from a stream. The full statement, with the error rules and the assumptions, is in `question.md`.

**What you get:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the exercise. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read `question.md`, and then read the code before you run anything.
2. Find the problems in the code.
3. Prove each problem with a small failing input and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Say which rule of the statement each problem breaks. Do not treat a passing test suite as proof that the code is right.

**Commands:** Run these from the root of the bank.

```bash
practicebank test j011 --target candidate
```

This command runs the candidate against the tests. Once the card is committed, the next command restores the original candidate, so you can practice again:

```bash
git checkout -- coding/j011_task_subtask_csv_printer/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
