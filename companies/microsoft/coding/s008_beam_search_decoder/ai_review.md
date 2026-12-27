# s008 AI review card

**Task:** Write the decoding logic for a language model whose network is a stub. The stub takes a list of token ids and returns one log probability per possible next token. The module needs greedy decoding and beam search with a fixed width. It also needs the three variants: versions that report the probability of the sentence, a beam search with length normalization, and a wrapper that avoids repeated model calls. Read `question.md` for the full statement, and treat its rules, constraints and assumptions as the specification.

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
practicebank test s008 --target candidate
git checkout -- coding/s008_beam_search_decoder/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second one restores the original candidate, and it works once the card is committed.

**After the attempt:** Open `ai_review_answers.md` only when your time is up.
