# a008 AI review card

**Task:** Build a small file search library. The caller gives a start folder and a filter, and the library returns every file at or below that folder that the filter accepts. Filters cover size, name and document type, and `AllOf` joins them with AND. The same search runs on folders held in memory (`search_library`) and on real directories (`search_files`), where it has options for symbolic links, repeated files and errors. Two helpers, `find_by_name_part` and `find_exact`, cover the name search variants. The full statement, with every rule on order, paths, links and errors, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. Treat it as a pull request that you must approve or send back. The code reads well, but nobody has checked it.

**Your job in 30 minutes:**

1. Read `question.md`, including the Assumptions section, and then read `ai_candidate.py`.
2. Find the problems. Try to do this by reading before you run anything.
3. Prove each problem with a small failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk aloud while you work, as you would in the real round. A passing test suite does not prove that the code is correct, so compare the code with the written rules as well.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a008 --target candidate
```

Restore the original candidate after you have edited it. This works once the card is committed.

```bash
git checkout -- coding/a008_extensible_file_search/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
