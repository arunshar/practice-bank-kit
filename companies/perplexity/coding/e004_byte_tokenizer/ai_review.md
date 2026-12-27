# e004 AI review card

**Task:** A byte tokenizer turns text into UTF-8 bytes and then joins adjacent ids by an ordered list of merges. The slow reference is correct, and the fast version must return the same ids on every input. The module also decodes ids, finds safe cut positions, and estimates token counts when only a limited number of characters may be sent to the tokenizer. Read [question.md](question.md) for the full statement, the variants and the assumptions.

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py). It has the same public names and signatures as the statement asks for. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code and compare it with the statement, function by function.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Read the code before you run the tests. A passing test suite does not prove that the code is correct, so explain why you trust each part that you leave alone.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test e004 --target candidate

# Restore the candidate. This works once the card is committed.
git checkout -- coding/e004_byte_tokenizer/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
