# p021 AI review card

**Task:** Build a login token manager. Each token stops working a fixed number of seconds after it is created or renewed, and the manager reports how many tokens are valid at a given time. The module holds a main build, a compact second build with the same results, and a build in which each call chooses its own lifetime. Read [question.md](question.md) for the full statement, the practice goal, the variants and the assumptions.

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same public names as the reference solution, and nobody has reviewed it.

**Your job:** You have 30 minutes.

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Compare the code with every rule in the statement, and check the promises that the docstrings make.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them. A green test run is not proof that the code is right.

Talk aloud as you work, because the interviewer grades how you check the code as well as what you find.

**Commands:** Run these from the root of the bank.

```bash
practicebank test p021 --target candidate
git checkout -- coding/p021_expiring_login_tokens/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so you can practice again. Copy the file to another place first if you want to keep your fixed copy.

**After you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
