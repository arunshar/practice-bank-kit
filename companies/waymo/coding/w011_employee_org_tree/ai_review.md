# w011 AI review card

**Task:** A company stores its reporting lines as a tree. The program must report the size of any employee's organization, report any employee's direct manager, and place new hires. No manager may have more than `k` direct reports. A hire who is sent to a full manager goes to the nearest open level below that manager, and the order within a level is fixed. `OrgTree`, `FastAddOrgTree` and `DeepOrgTree` share one interface and must give the same answers. `run_commands` handles the text input. Read `question.md` for the full statement, the assumptions and the follow-ups.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. The code looks finished, and nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and compare it with the rules and the follow-ups in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem with a small change, and run the tests again.
5. Say which tests were missing, and write at least one of them.

Talk while you work, as you would in the real round. Say what you expect a piece of code to do before you run it. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test w011 --target candidate

# Restore the original candidate. This works once the card is committed.
git checkout -- coding/w011_employee_org_tree/ai_candidate.py
```
