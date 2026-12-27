# i005 AI review card

**Task:** A building has several elevators, and each one has a floor and a state. The code must pick the closest elevator that may take a passenger. It must then answer the same question for requests that arrive over time. The five parts are one snapshot, timed requests, calls from floor 1, overlapping calls and a fast dispatcher. The full statement, with every rule and assumption, is in `question.md`.

**Setting:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions and class as the reference. Treat it as a pull request from a colleague whom you cannot ask.

**Your job in 30 minutes:**

1. Read the code, and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output of the code and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Read the code before you run the tests. Passing tests do not prove that the code is right, so keep looking after the run is green. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test i005 --target candidate

# restore the candidate, once the card is committed
git checkout -- coding/i005_elevator_assignment/ai_candidate.py
```

**Say aloud:** Explain what each part should guarantee before you judge its code. For each problem, name the rule that the code breaks.
