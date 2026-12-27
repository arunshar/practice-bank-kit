# r002 AI review card

**Task:** The program manages a list of tasks. It drops duplicates, hides tasks that are done or assigned, sorts the rest by urgency and prints them. A second part uses parents to build an execution order. The variants add a scheduler (`scheduler_order`), a board that accepts tasks one at a time (`TaskBoard`) and a JSON form (`display_order`). Read `question.md` for the full statement, the variants and the assumptions. They define the correct behavior.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, but nobody has reviewed it.

**Your job (30 minutes):**

1. Read the code and say in your own words what each part does.
2. Find the problems.
3. Prove each problem with a small failing input, the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk while you work, as you would with an interviewer. Read the code before you run the tests. Passing tests alone do not show that the code is correct. Open `ai_review_answers.md` only when you are finished.

**Commands:** Run these from the root of the bank.

```bash
practicebank test r002 --target candidate    # run the candidate against the tests
git checkout -- coding/r002_task_list_printing/ai_candidate.py    # restore the original candidate once the card is committed
```
