# e002 AI review card

**Task:** Several AI agents share one list of tasks, and a task may have to wait for its parent tasks. The class `ToDoList` creates tasks, changes their status, and passes the effect of each change on to the tasks below. It also answers queries by status, tag and priority, and it lists all tasks in a valid order. The helper `execution_order` orders a plain mapping from task ID to parent IDs. The full statement, with its variants and assumptions, is in `question.md`. Treat that file as the specification.

**What you get:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public names as the reference solution. Nobody has reviewed it.

**Your job (30 minutes):**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a small failing input. State the output you get and the output you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test e002 --target candidate
git checkout -- coding/e002_agent_todo_list/ai_candidate.py
```

The first command runs the candidate against the tests in `test_solution.py`. The second command restores the original candidate once this card is committed, and it discards your edits. A green test run does not prove that the code meets the whole specification.
