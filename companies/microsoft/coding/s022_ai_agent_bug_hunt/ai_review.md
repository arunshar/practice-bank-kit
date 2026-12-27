# s022 AI review card

**Task:** Build a ticket tracker for a support desk in one module. `TicketStore` holds tickets with a title, a priority, tags and a due time. It answers questions such as `ranked()`, `find_by_tag()` and `due_before()`. `save(path)` and `load_store(path)` move the whole store to one file and back. `DurableTicketStore(folder)` has the same methods, and it puts each change on disk before the call returns. `question.md` has the full statement. Read the rules, the variant and the assumptions closely, because they define the exact behavior.

**The code:** An AI assistant produced `ai_candidate.py` from the rules, the feature and the variant in that statement. It is a finished module, and it is separate from the project in `starter/`. It has the same public API as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against `question.md`, and find the problems.
2. Prove each problem with a failing input, the output that the code gives and the output that you expect.
3. Fix each problem with the smallest change that works.
4. Say which tests were missing, and write them.

Say your reasoning out loud as you work. Explain why a suspicious line is correct when you decide to leave it alone.

**Suggested split:**

| Minutes | Step |
|---|---|
| 0 to 12 | Read the statement and the code, and note each suspicion before you run anything. |
| 12 to 20 | Run the tests, and write a small failing input for each problem. |
| 20 to 27 | Fix the code and run the tests again. |
| 27 to 30 | Name the missing tests and sum up. |

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test s022 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/s022_ai_agent_bug_hunt/ai_candidate.py
```

The number of failing tests says nothing about the number of problems in the code.

Open `ai_review_answers.md` only after you finish.
