# p002 AI review card

**Task:** The code implements the forward pass of Transformer attention on plain nested Python lists. It has a softmax, helpers that split and merge the heads, causal and padding masks, a function that combines the masks, scaled dot-product attention, and a `MultiHeadAttention` layer that supports self-attention and cross-attention. In every mask, `True` means that the query may read the key. Read `question.md` for the full statement, the shapes, the examples and the assumptions.

**Where the code came from:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet. Treat it like a pull request that you must approve or reject.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the statement.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that is correct.
5. Say what tests were missing from `test_solution.py`.

Read the code before you run the tests, and say your reasoning out loud. A passing test suite does not prove that the code is right. Do not open `ai_review_answers.md` or `solution.py` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test p002 --target candidate
```

Restore the original candidate after your edits, once the card is committed:

```
git checkout -- coding/p002_attention_masks_and_heads/ai_candidate.py
```
