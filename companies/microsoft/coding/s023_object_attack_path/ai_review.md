# s023 AI review card

**Task:** Model cloud resources and the directed steps between them as classes, and write `build_attack_path`, which turns unordered nodes and edges into one ordered path or returns `None`. The module also checks a list that is already in order, checks a path between two given ends, searches a larger graph for an attack path, and reads the input as JSON. Read `question.md` for the full statement, and treat its rules, variants and assumptions as the specification.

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
practicebank test s023 --target candidate
git checkout -- coding/s023_object_attack_path/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second one restores the original candidate, and it works once the card is committed.

**After the attempt:** Open `ai_review_answers.md` only when your time is up.
