# n003 AI review card

**Task:** Write a crawler that starts at one URL and returns every page it can reach on the same hostname. No page is fetched twice, and pages on other hostnames are never fetched. The parser that downloads a page is supplied. The file holds a serial version, a thread pool version, a version that ignores fragments, a coroutine version and a version with hand-made threads. Read `question.md` for the full statement, and read its Assumptions section with care, because it is the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is tidy and it runs. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input. State the output or behavior you expected and the one you got.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing from `test_solution.py`, and write them.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you have finished.

**Commands:** Run these from the root of the bank.

```
practicebank test n003 --target candidate
git checkout -- coding/n003_same_host_web_crawler/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**Reading the test output:** Many tests loop over several functions. When one function fails, the loop stops, and the report can also show a `GeneratorExit` entry that names a different function. Trust the traceback that ends in `ai_candidate.py`.

**Talk while you work:** Say what each function promises, which assumption in `question.md` each part of the code relies on, and how you would test it.
