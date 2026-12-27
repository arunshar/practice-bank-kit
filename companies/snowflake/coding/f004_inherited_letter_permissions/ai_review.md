# f004 AI review card

**Task:** Each node of a directed acyclic graph allows some letters and disallows others, and both kinds of rule reach all of its descendants. For every node, return the sorted letters that the node or an ancestor allows, without the letters that the node or an ancestor disallows. The code also covers three variants: one with no disallow rules, one where a disallow rule affects only its own node, and one where a node passes on only its final set. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f004 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f004_inherited_letter_permissions/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
