# g011 AI review card

**Task:** The program adds up the sizes of every file under a node in a file system tree. It also covers the follow-ups from the interview. These are a walk that stays safe under hard links and cycles, the same walk over plain dict records, a query by entity id over a flat list of lines, a validity check for that list, and a cache that keeps each directory's total correct while files are added, resized and removed. The full statement and the stated assumptions are in `question.md`.

**Setup:** An AI coding assistant was given this prompt and produced `ai_candidate.py`. The file implements the same public API that `test_solution.py` imports. It looks clean and confident, and its docstrings describe what each function is supposed to do.

**Your job (30 minutes):**

1. Read `ai_candidate.py` the way you would read a teammate's pull request.
2. Find every problem you can. A problem is any behavior that disagrees with `question.md`, including the stated assumptions and the validity rules.
3. Prove each problem with a minimal failing input. Write down the input, the output the candidate gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing. For any problem that the current tests do not catch, write a `unittest` test method that would catch it.

Talk through your reasoning out loud as you go, because the interviewer grades how you find and prove problems as much as the fixes.

**Commands:** Run these from the root of the bank.

```
practicebank test g011 --target candidate
```

This runs the candidate against the existing tests. Passing tests do not prove the file is correct.

```
git checkout -- coding/g011_file_system_total_size/ai_candidate.py
```

This restores the original candidate after you edit it.

When you are done, compare your notes with `ai_review_answers.md`.
