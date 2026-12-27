# p022 AI review card

**Task:** Turn a binary tree of integers into one string, and turn that string back into an equal tree. The text lists the tree level by level and writes `#` for each missing child. The module also holds the same pair of functions for trees with any number of children, and a small in-memory `TreeStore` that many threads can read and write. Read [question.md](question.md) for the full statement, the format, the follow-ups and the assumptions.

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same public names as the reference solution, and nobody has reviewed it.

**Your job:** You have 30 minutes.

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Check the results, and also check every promise that the docstrings make.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them. A green test run is not proof that the code is right.

Talk aloud as you work, because the interviewer grades how you check the code as well as what you find.

**Commands:** Run these from the root of the bank.

```bash
practicebank test p022 --target candidate
git checkout -- coding/p022_tree_to_string_codec/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so you can practice again. Copy the file to another place first if you want to keep your fixed copy.

**After you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
