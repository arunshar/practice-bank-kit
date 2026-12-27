# g009 AI review card

**Task:** A web server registers handler patterns such as `/users/delete` or `/users/{userId}/photo/{photoId}`, and then it must map each concrete request URL to the pattern that handles it. A literal segment matches only the same text, and a placeholder in braces matches any one segment. When two patterns match, a literal segment beats a placeholder at the leftmost position where they differ. The file also supports a catch-all tail such as `{*path}`, a list of all matches in precedence order, and a most-specific lookup. Read `question.md` for the full statement and the stated assumptions.

**What you get:** An AI assistant was asked to solve this problem, and it produced `ai_candidate.py`. The file has the same public API as the reference solution, and it looks complete and confident.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom before you run anything.
2. Find every problem you can, in correctness, in the stated rules and in complexity.
3. Prove each problem with a small failing input, the output the code gives and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing, and write a test for any problem that the existing tests miss.

Talk through your reasoning as you go, as you would with an interviewer watching.

**Commands:** Run these from the root of the bank.

```
practicebank test g009 --target candidate
git checkout -- coding/g009_url_request_handler_router/ai_candidate.py
```

The first command runs the candidate against `test_solution.py`. The second command restores the original candidate after you have edited it.
