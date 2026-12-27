# s015 AI review card

**Task:** Build an org chart from pairs of manager and employee. It answers how many people report to a person, directly or through other managers, and it supports a new reporting line and a move of a whole organization. Reads are far more frequent than writes. The module also covers the extensions: a list of everyone below a person, a chart for a huge org that changes constantly, and an in-memory user store with REST-style calls. Read `question.md` for the full statement, and treat its rules, variants and assumptions as the specification.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code and compare it with the statement.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them if time allows.

Speak your reasoning aloud, as you would with an interviewer. Read the code before you run the tests, because a passing test does not prove that the code is right.

**Commands:** Run these from the root of the bank.

```text
practicebank test s015 --target candidate
git checkout -- coding/s015_org_chart_report_count/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second one restores the original candidate, and it works once the card is committed.

**After the attempt:** Open `ai_review_answers.md` only when your time is up.
