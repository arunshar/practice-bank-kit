# e003 AI review card

**Task:** A stop sequence is a string that marks where a text must end. The code must return the text before the stop sequence that begins earliest. It must do this for a whole string, and also for a stream of chunks where a stop sequence may cross a chunk boundary. The stream must show each character as early as possible, and it must stop reading once the end is settled. The module also covers the four variants: a relaxed delay, first to finish wins, raw UTF-8 bytes, and token ids. The full statement, with every rule and assumption, is in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code reads well, and the assistant says that it is complete. You are the reviewer, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output you get, and the output you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would in the interview. Read the code before you run the tests. A passing test suite does not prove that the code is right, so keep checking the statement after the tests pass. Leave `solution.py` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test e003 --target candidate
```

Restore the original candidate, once the card is committed:

```
git checkout -- coding/e003_text_before_stop_sequence/ai_candidate.py
```
