# x002 AI review card

**Task:** A home page is a list of shelves, and each shelf is an ordered list of titles. The code must remove unwanted repeats and keep the order of the titles that stay. Part 1 makes every title unique on the whole page. Part 2 makes titles unique only in the first `x` positions of each shelf, and a hidden title restricts only its own shelf. The code also covers the text format, different widths per device and per shelf, inserting a shelf at any position, and a scroll session that never serves a title twice. Read `question.md` for the full statement, the examples and the assumptions.

**The code:** An AI assistant produced `ai_candidate.py` from this prompt. It has the same public names as the reference solution. Treat it as a pull request from a teammate whom you do not know yet.

**Your job in 30 minutes:**

1. Read the code and say aloud what each part promises.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them if time allows.

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Try to form your own list from reading before you run the tests. A green test run does not prove that the code is right.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test x002 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/x002_home_page_shelf_dedupe/ai_candidate.py
```
