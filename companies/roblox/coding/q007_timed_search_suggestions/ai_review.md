# q007 AI review card

An AI assistant produced `ai_candidate.py` in answer to the prompt in `question.md`. Your job is to review that code as you would review a pull request from a colleague.

**Task:** The code ranks search suggestions from a log of timestamped searches. Each request gives a prefix and a time. The answer lists the texts that start with the prefix and were searched by that time. Texts with more searches come first, then texts with an earlier first search, and then alphabetical order decides. The file also holds a batch version without request times, a version that reads and writes JSON text, and a class that accepts searches one at a time. The full statement, with all assumptions, is in `question.md`.

**Your job (30 minutes):**

1. Read `question.md` and then `ai_candidate.py`. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` yet.
2. Find the problems in the code.
3. Prove each problem with a failing input, the output of the code, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work. Explain what each part of the code relies on, and say how you checked it.

**Commands:** Run the candidate against the tests from the top folder of the repository.

```
practicebank test q007 --target candidate
```

Once the card is committed, this command restores the original candidate, so save your own version first.

```
git checkout -- coding/q007_timed_search_suggestions/ai_candidate.py
```

When you finish, compare your findings with `ai_review_answers.md`.
