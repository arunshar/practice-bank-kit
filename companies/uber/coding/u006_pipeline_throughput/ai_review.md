# u006 AI review card

An AI assistant produced `ai_candidate.py` as its answer to this question. It has not been reviewed. You decide whether it can ship.

**The task it was given:** Items pass through a chain of services, and the slowest service sets the speed of the whole chain. Each scaling step adds a service's starting throughput to it again and costs a fixed price for that service. The code must find the best speed of the slowest service that the budget can pay for. It must also return a cheapest plan, price a given target, and handle a limit on the number of steps per service. The full statement, the examples and the assumptions are in `question.md`.

**Your job (30 minutes):**

1. Read the code before you run it, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that is expected.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write them. A green test run does not prove that the code is correct.

Say your reasoning out loud, as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test u006 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/u006_pipeline_throughput/ai_candidate.py
```
