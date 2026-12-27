# b032 AI review card

**Task:** The prompt asked for the longest contiguous piece of a string that reads the same in both directions. It asked for a first method of any kind and then for Manacher's algorithm. It also asked for the practice variants: a table version, the list of all longest pieces, a count of palindromic pieces, a checker for many range queries, and a class that takes the text in chunks. Read `question.md` for the full statement, and treat its Assumptions section as the specification.

**What you have:** An AI assistant produced `ai_candidate.py` in one pass. It has the same public names as the reference solution. Nobody has reviewed it yet, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything. Write down what looks wrong.
2. Find the problems. Consider wrong answers, and also consider the time and memory limits that the statement and the docstrings promise.
3. Prove each problem with a small failing input. Give the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing or too weak, and write at least one new test.

**Commands:** Run these from the root of the bank.

```bash
practicebank test b032 --target candidate
git checkout -- coding/b032_longest_palindrome/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until your time is up. A passing test run is evidence, but it does not prove that the code meets every promise in the statement.

**Say it aloud:** For each problem, state the rule that the code breaks, the input that shows it, and the fix. Interviewers score the explanation as well as the patch.
