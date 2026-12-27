# g006 AI review card

**Task:** A traveler starts at a source station at a given start time and may ride any sequence of trains from a timetable. A train can be boarded only from the station where the traveler stands, and only when it departs no earlier than the traveler's ready time. The ready time is the start time at the source and the arrival time plus a minimum transfer time everywhere else. The code must answer whether the destination is reachable, the earliest arrival time, one earliest itinerary, and the minimum total waiting time. The full statement, the variants and the assumptions are in `question.md`.

**Setup:** An AI coding assistant was asked to implement the public API of this question. It produced `ai_candidate.py`. The file runs, it reads cleanly, and the assistant was confident in it.

**Your job:** You have 30 minutes. Do these steps in order.

1. Read `ai_candidate.py` and compare its behavior with the rules in `question.md`.
2. Find the problems. A problem can be a wrong answer, a crash, or a cost that breaks the stated limits.
3. Prove each problem with a small failing input, the output the code gives, and the output it should give.
4. Fix each problem in `ai_candidate.py` with the smallest change that makes it right.
5. Say which tests were missing, and describe a test that would have caught each problem.

Talk through your reasoning out loud, as you would with an interviewer watching. A false alarm costs you points, so prove a problem before you call it one.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g006 --target candidate                                                         # run ai_candidate.py against the tests
git checkout -- coding/g006_train_flight_reachability/ai_candidate.py      # restore the original candidate
```

Passing every test at the end does not prove that you found every problem. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.
