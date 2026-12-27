# p017 AI review card

**Task:** Build a bounded first-in, first-out queue that many producer threads and many consumer threads can share. A put blocks while the queue is full, and a get blocks while it is empty. The module also holds a small driver with one producer and one consumer, a queue with time limits and shutdown, and a queue that serves blocked calls in order with plain locks only. Read [question.md](question.md) for the full statement, the variants and the assumptions.

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same public names as the reference solution, and nobody has reviewed it.

**Your job:** You have 30 minutes.

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Check the code against the statement, the variants and every numbered assumption.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected. For threaded code, the input is a schedule, so write down which thread does what and in which order.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them. A green test run is not proof that the code is right.

Talk aloud as you work, because the interviewer grades how you check the code as well as what you find.

**Commands:** Run these from the root of the bank.

```bash
practicebank test p017 --target candidate
git checkout -- coding/p017_bounded_blocking_queue/ai_candidate.py
```

The first command runs the candidate against the tests. A stuck call fails after five seconds, so a run can take longer than usual. The second command restores the original candidate once the card is committed, so you can practice again. Copy the file to another place first if you want to keep your fixed copy.

**After you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
