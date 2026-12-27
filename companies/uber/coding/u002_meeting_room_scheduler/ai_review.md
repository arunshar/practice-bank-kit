# u002 AI review card

**Task:** Build a scheduler for a fixed list of meeting rooms. It books the first free room, cancels a booking by room and start time, and lists the newest bookings. The same file also answers questions about a full list of meetings: whether one person can attend them all, how many rooms they need, and which room each one gets. The last part covers the busy profile, merged blocks of time, and meetings that arrive as a stream. The full statement is in [question.md](question.md), and its Assumptions section is part of the contract.

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same public names as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read question.md first, and then read the code. Write down what you suspect before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that the code gives and the output that the contract requires.
4. Fix each problem in ai_candidate.py with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk through your reasoning aloud, as you would in the live round. A green test run is evidence, but it does not prove that the code is right.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test u002 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```bash
git checkout -- coding/u002_meeting_room_scheduler/ai_candidate.py
```

Open ai_review_answers.md only after you finish.
