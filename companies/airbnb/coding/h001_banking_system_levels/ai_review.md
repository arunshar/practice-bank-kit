# h001 AI review card

**Task:** Write an in-memory bank in four levels. Level 1 opens accounts and moves money. Level 2 ranks accounts by outgoing money. Level 3 adds payments that run later, and Level 4 adds account merges and balances at a past time. The file also holds three variants of the same system: `ActivityBank`, `ScheduledWorkspaces` and `CashbackWorkspaces`. The full statement, the examples and the assumptions are in [question.md](question.md). Treat the assumptions there as the contract.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public classes and constants as the reference. Nobody has reviewed it yet.

**Your job in 30 minutes:**
1. Read `ai_candidate.py` against the contract, and find the problems.
2. Prove each problem with a short failing input. Write down the expected output and the output that you get.
3. Fix each problem with the smallest change that you can defend.
4. Say which tests were missing, and write at least one of them.

Say your reasoning aloud while you work. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. A green test run does not prove that the code is correct, so compare the code with the contract as well.

**Commands:** Run these from the root of the bank.

```
practicebank test h001 --target candidate
```

This command runs the candidate against the tests in `test_solution.py`.

```
git checkout -- coding/h001_banking_system_levels/ai_candidate.py
```

This command restores the original candidate, once the card is committed. It discards your fixes, so copy the file to another place first if you want to keep a copy.
