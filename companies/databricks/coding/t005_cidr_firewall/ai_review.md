# t005 AI review card

**Task:** A firewall has an ordered list of ALLOW and DENY rules, and each rule targets one IPv4 address or one CIDR block. The first rule that contains an address decides it, and an address that no rule contains is denied. The code answers this for a single address and for a whole query block. It also offers a class form, a function that returns the position of the deciding rule, and a prepared form for a very large rule list. The full statement and its assumptions are in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code, including its docstrings, and compare it with `question.md`.
2. Find the problems.
3. Prove each problem with a failing input and the expected output. Someone else must be able to rerun your proof.
4. Fix each problem with a small change.
5. Say which tests were missing.

Read the code before you run the tests, and talk through your reasoning as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the top folder of the bank.

Run the candidate against the tests:

```bash
practicebank test t005 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/t005_cidr_firewall/ai_candidate.py
```
