# k005 AI review card

**Task:** The code is an in-memory service for crypto orders. It reads one text line per event, where a line places an order, reports an execution or asks for a cancel. It returns one outcome for each line, and it reports the status and the details of any order by id. A second class reads lines that carry an idempotency key, and a paging method lists the stored orders with the newest first. The full statement, the examples and the assumptions are in `question.md`. Treat the assumptions as part of the specification.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public API as the reference solution. The author wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**
1. Read the code before you run anything, and say what each part is meant to do.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that the specification requires.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is right, so compare the code with the statement as well.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test k005 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/k005_crypto_order_messages/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Explain your reasoning aloud, as you would to an interviewer.
